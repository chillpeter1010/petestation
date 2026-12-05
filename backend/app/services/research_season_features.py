"""Shared bounded season aggregates for pitcher inventory and temporal research.

Only local immutable inputs are read. No summaries are expanded into pitch rows.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from threading import Lock
from uuid import uuid4

import duckdb

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_direction_service import direction_path, _read_labels
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, SWING_DESCRIPTIONS, WHIFF_DESCRIPTIONS, sql_values, bunt_sql

VERSION = "local_season_research_v1"
LOCK = Lock()
NON_AB = {"walk", "intent_walk", "hit_by_pitch", "sac_fly", "sac_fly_double_play", "sac_bunt", "sac_bunt_double_play", "catcher_interf", "truncated_pa"}
HITS = {"single", "double", "triple", "home_run"}
# key, label, category, unit, denominator, formula (counts remain selectable).
DEFINITIONS = [
    (k, label, "Sample and outcomes", "count", "pitches", label)
    for k, label in [("pitches","Pitches"),("pa","Terminal PA / BF"),("ab","AB"),("hits","H"),("hr","HR"),("bb","BB"),("so","SO"),("bbe","BBE"),("swings","Swings"),("whiffs","Whiffs"),("hard_hits","Hard-hit BBE"),("barrels","Barrels")]
] + [
    ("avg","AVG","Batting outcomes","rate","ab","H / AB"),
    ("obp","OBP","Batting outcomes","rate","obp_n","(H+BB+HBP)/(AB+BB+HBP+SF)"),
    ("slg","SLG","Batting outcomes","rate","ab","TB / AB"),
    ("ops","OPS","Batting outcomes","rate","ab","OBP + SLG"),
    ("iso","ISO","Batting outcomes","rate","ab","(TB-H)/AB"),
    ("babip_local","BABIP · local","Batting outcomes","rate","bip_n","(H-HR)/(AB-SO-HR+SF)"),
    ("woba","wOBA · local","Batting outcomes","rate","woba_n","sum terminal source woba_value / sum woba_denom; complete contributions required"),
    ("xba_local","xBA · local","Expected outcomes","rate","ab","BBE estimated BA, K=0; all AB contributions required"),
    ("xslg_local","xSLG · local","Expected outcomes","rate","ab","BBE estimated SLG, K=0; all AB contributions required"),
    ("xwoba_local","xwOBA · local","Expected outcomes","rate","woba_n","BBE estimated wOBA + terminal non-BBE woba contributions; complete coverage required"),
    ("xwobacon","xwOBAcon · tracked","Expected outcomes","rate","xwoba_bbe_n","mean tracked BBE estimated wOBA; tracked support only"),
    ("k_pct","K%","Discipline","%","pa","100 SO/PA"),
    ("bb_pct","BB%","Discipline","%","pa","100 BB/PA"),
    ("k_minus_bb_pct","K-BB%","Discipline","pp","pa","100 (SO-BB)/PA"),
    ("swing_pct","Swing%","Discipline","%","pitches","100 swings/pitches; shared A4 taxonomy"),
    ("whiff_pct","Whiff%","Discipline","%","swings","100 whiffs/swings; shared A4 taxonomy"),
    ("chase_pct","Chase%","Discipline","%","out_zone_n","100 outside swings / located outside pitches"),
    ("zone_pct","Zone% · located","Discipline","%","located_n","100 inside / located pitches; geometric batter-specific sz bounds"),
    ("contact_pct","Contact%","Discipline","%","swings","100 (swings-whiffs)/swings"),
    ("avg_ev","Avg EV · non-bunt tracked","Contact quality","mph","ev_n","mean finite non-bunt BBE EV"),
    ("max_ev","Max EV · non-bunt tracked","Contact quality","mph","ev_n","max finite non-bunt BBE EV"),
    ("avg_la","Avg LA · tracked","Contact quality","deg","la_n","mean finite BBE launch angle"),
    ("hard_hit_pct","Hard-Hit%","Contact quality","%","bbe","100 EV>=95 / all BBE; no EV support => missing"),
    ("barrel_pct","Barrel%","Contact quality","%","bbe","100 launch_speed_angle=6 / all BBE; no classification support => missing"),
    ("sweet_spot_pct","LA Sweet-Spot% · tracked","Contact quality","%","la_n","100 tracked LA 8..32 / tracked LA"),
    ("hr_per_pa","HR/PA","Contact quality","%","pa","100 HR/PA"),
    ("hr_per_bbe","HR/BBE","Contact quality","%","bbe","100 HR/BBE"),
    *[(k+"_pct", label, "Batted-ball distribution", "%", "bbe", "100 "+k+" / all BBE; missing type remains unclassified") for k,label in [("gb","GB%"),("fb","FB%"),("ld","LD%"),("pu","PU%"),("air","AIR%")]],
    *[(d.lower()+"_pct",d+"%","Official direction","%","bbe","100 official "+d+" / all BBE; no labels => missing") for d in ["Pull","Straight","Oppo"]],
    *[(d.lower()+"_"+t.lower()+"_pct",d+" "+t+"%","Official direction","%","bbe","100 official direction x "+t+" / all BBE") for d in ["Pull","Straight","Oppo"] for t in ["GB","AIR"]],
    *[(key,label,"Pitch tracking",unit,key+"_n","mean finite source "+col+"; native signed coordinates, no ability grade") for key,label,col,unit in [
        ("avg_velocity","Avg velocity","release_speed","mph"),("avg_spin","Avg spin","release_spin_rate","rpm"),
        ("avg_extension","Avg extension","release_extension","ft"),("avg_pfx_x","Avg horizontal movement","pfx_x","ft"),
        ("avg_pfx_z","Avg induced vertical movement","pfx_z","ft"),("avg_release_x","Avg release X","release_pos_x","ft"),
        ("avg_release_z","Avg release Z","release_pos_z","ft"),("avg_arm_angle","Avg arm angle","arm_angle","deg")]],
    ("tracked_bat_speed","Opponent/batter tracked bat speed","Swing tracking","mph","bat_n","mean tracked non-bunt swing bat speed; NOT competitive top90% official bat speed"),
]


def _stamp(p: Path):
    return [str(p.resolve()),p.stat().st_mtime_ns,p.stat().st_size] if p.exists() else [str(p.resolve()),0,0]


def source_signature(year: int, root: Path):
    db=get_season_duckdb_path(year,root)
    return [_stamp(p) for p in [db,db.with_suffix(db.suffix+".wal"),direction_path(year,root),root/f"Batter/direction/{year}/last_attempt.json",Path(__file__),Path(__file__).with_name('batter_metric_contract.py')]]


def _finite(value):
    try:
        return float(value) if value is not None and math.isfinite(float(value)) else None
    except (ValueError,TypeError):
        return None


def _divide(n,d,scale=1):
    return scale*n/d if d and n is not None else None


def aggregate_local(year:int,role:str,root:Path) -> dict:
    if role not in {"batter","pitcher"} or year not in range(2021,2027):
        raise ValueError("Unsupported role/year")
    db=get_season_duckdb_path(year,root)
    if not db.exists(): raise FileNotFoundError(f"No local season {year}")
    with duckdb.connect(str(db),read_only=True) as c:
        c.execute("SET threads=1")
        c.execute("SET memory_limit='512MB'")
        table=resolve_pitch_table({r[0] for r in c.execute("SHOW TABLES").fetchall()})
        columns={r[0] for r in c.execute(f"DESCRIBE {table}").fetchall()}
        def raw(key): return f'"{key}"' if key in columns else 'NULL'
        def num(key): return f"CASE WHEN isfinite(try_cast({raw(key)} AS DOUBLE)) THEN try_cast({raw(key)} AS DOUBLE) END"
        direction=direction_path(year,root)
        if direction.exists():
            stat=direction.stat();labels=_read_labels(str(direction),stat.st_mtime_ns,stat.st_size).reset_index()
            c.register("official_direction",labels)
            direction_join="LEFT JOIN official_direction d USING(game_pk,at_bat_number,pitch_number,batter)"
            direction_expr="d.direction"
        else:
            direction_join="";direction_expr="NULL::VARCHAR"
        numeric=["launch_speed","launch_angle","launch_speed_angle","estimated_ba_using_speedangle","estimated_slg_using_speedangle","estimated_woba_using_speedangle","woba_value","woba_denom","plate_x","plate_z","sz_top","sz_bot","release_speed","release_spin_rate","release_extension","pfx_x","pfx_z","release_pos_x","release_pos_z","arm_angle","bat_speed"]
        numeric_sql=','.join((f"CASE WHEN events IN ('intent_walk','sac_bunt','sac_bunt_double_play') THEN 0 ELSE {num(k)} END" if k=='woba_denom' else num(k))+f' AS "{k}"' for k in numeric)
        team=role+'_team'
        data=c.execute(f"""
        WITH dedup AS (
          SELECT * FROM {table} WHERE game_type='R' AND {role} IS NOT NULL AND year(try_cast(game_date AS DATE))={int(year)}
          QUALIFY row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number ORDER BY {role})=1
        ), base AS (
          SELECT {role} AS player_id,game_pk,game_date,at_bat_number,pitch_number,{raw(team)} AS team,
            lower(coalesce(description,'')) AS description, events, bb_type,
            {numeric_sql}, {bunt_sql(columns)} AS bunt, {direction_expr} AS direction,
            row_number() OVER(PARTITION BY game_pk,at_bat_number ORDER BY pitch_number DESC)=1 AND events IS NOT NULL AND events<>'truncated_pa' AS terminal
          FROM dedup {direction_join}
        ), flags AS (
          SELECT *,terminal AND events NOT IN ({sql_values(NON_AB)}) AS ab_flag,
            description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) AS bbe_flag,
            description IN ({sql_values(SWING_DESCRIPTIONS)}) AS swing_flag,
            description IN ({sql_values(WHIFF_DESCRIPTIONS)}) AS whiff_flag,
            plate_x IS NOT NULL AND plate_z IS NOT NULL AND sz_top>sz_bot AS located,
            abs(plate_x)<=0.83 AND plate_z BETWEEN sz_bot AND sz_top AS inside
          FROM base
        ) SELECT player_id,list(DISTINCT team) FILTER(WHERE team IS NOT NULL) AS teams,
          CAST(max(game_date) AS VARCHAR) AS through,count(*) AS pitches,
          count(*) FILTER(WHERE terminal) AS pa,count(*) FILTER(WHERE ab_flag) AS ab,
          count(*) FILTER(WHERE terminal AND events IN ({sql_values(HITS)})) AS hits,
          count(*) FILTER(WHERE terminal AND events='home_run') AS hr,
          count(*) FILTER(WHERE terminal AND events IN ('walk','intent_walk')) AS bb,
          count(*) FILTER(WHERE terminal AND events='hit_by_pitch') AS hbp,
          count(*) FILTER(WHERE terminal AND events IN ('sac_fly','sac_fly_double_play')) AS sf,
          count(*) FILTER(WHERE terminal AND events IN ('strikeout','strikeout_double_play')) AS so,
          sum(CASE WHEN terminal THEN CASE events WHEN 'single' THEN 1 WHEN 'double' THEN 2 WHEN 'triple' THEN 3 WHEN 'home_run' THEN 4 ELSE 0 END ELSE 0 END) AS tb,
          count(*) FILTER(WHERE bbe_flag) AS bbe,
          count(*) FILTER(WHERE swing_flag) AS swings,count(*) FILTER(WHERE whiff_flag) AS whiffs,
          count(*) FILTER(WHERE located) AS located_n,count(*) FILTER(WHERE located AND inside) AS zone_n,
          count(*) FILTER(WHERE located AND NOT inside) AS out_zone_n,
          count(*) FILTER(WHERE located AND NOT inside AND swing_flag) AS chase_n,
          avg(launch_speed) FILTER(WHERE bbe_flag AND NOT bunt) AS avg_ev,
          max(launch_speed) FILTER(WHERE bbe_flag AND NOT bunt) AS max_ev,
          count(launch_speed) FILTER(WHERE bbe_flag AND NOT bunt) AS ev_n,
          count(launch_speed) FILTER(WHERE bbe_flag) AS all_ev_n,
          avg(launch_angle) FILTER(WHERE bbe_flag) AS avg_la,count(launch_angle) FILTER(WHERE bbe_flag) AS la_n,
          count(*) FILTER(WHERE bbe_flag AND launch_speed>=95) AS hard_hits,
          count(*) FILTER(WHERE bbe_flag AND launch_speed_angle=6) AS barrels,
          count(launch_speed_angle) FILTER(WHERE bbe_flag AND launch_speed_angle BETWEEN 1 AND 6) AS quality_n,
          count(*) FILTER(WHERE bbe_flag AND launch_angle BETWEEN 8 AND 32) AS sweet_n,
          count(*) FILTER(WHERE bbe_flag AND bb_type='ground_ball') AS gb,
          count(*) FILTER(WHERE bbe_flag AND bb_type='fly_ball') AS fb,
          count(*) FILTER(WHERE bbe_flag AND bb_type='line_drive') AS ld,
          count(*) FILTER(WHERE bbe_flag AND bb_type='popup') AS pu,
          count(direction) FILTER(WHERE bbe_flag) AS direction_n,
          {','.join(f"count(*) FILTER(WHERE bbe_flag AND direction='{d}') AS {d.lower()}" for d in ['Pull','Straight','Oppo'])},
          {','.join(f"count(*) FILTER(WHERE bbe_flag AND direction='{d}' AND bb_type {'=' if t=='GB' else 'IN'} {chr(39)+'ground_ball'+chr(39) if t=='GB' else chr(40)+chr(39)+'fly_ball'+chr(39)+','+chr(39)+'line_drive'+chr(39)+','+chr(39)+'popup'+chr(39)+chr(41)}) AS {d.lower()}_{t.lower()}" for d in ['Pull','Straight','Oppo'] for t in ['GB','AIR'])},
          sum(woba_value) FILTER(WHERE terminal AND woba_denom>0) AS woba_sum,
          sum(woba_denom) FILTER(WHERE terminal) AS woba_n,
          count(*) FILTER(WHERE terminal AND woba_denom>0) AS woba_rows,
          count(woba_value) FILTER(WHERE terminal AND woba_denom>0) AS woba_known,
          count(woba_denom) FILTER(WHERE terminal) AS woba_denom_known,
          sum(CASE WHEN bbe_flag THEN estimated_woba_using_speedangle ELSE woba_value END) FILTER(WHERE terminal AND woba_denom>0) AS xwoba_sum,
          count(CASE WHEN bbe_flag THEN estimated_woba_using_speedangle ELSE woba_value END) FILTER(WHERE terminal AND woba_denom>0) AS xwoba_known,
          avg(estimated_woba_using_speedangle) FILTER(WHERE bbe_flag) AS xwobacon,
          count(estimated_woba_using_speedangle) FILTER(WHERE bbe_flag) AS xwoba_bbe_n,
          sum(CASE WHEN events IN ('strikeout','strikeout_double_play') THEN 0 ELSE estimated_ba_using_speedangle END) FILTER(WHERE ab_flag) AS xba_sum,
          count(CASE WHEN events IN ('strikeout','strikeout_double_play') THEN 0 ELSE estimated_ba_using_speedangle END) FILTER(WHERE ab_flag) AS xba_n,
          sum(CASE WHEN events IN ('strikeout','strikeout_double_play') THEN 0 ELSE estimated_slg_using_speedangle END) FILTER(WHERE ab_flag) AS xslg_sum,
          count(CASE WHEN events IN ('strikeout','strikeout_double_play') THEN 0 ELSE estimated_slg_using_speedangle END) FILTER(WHERE ab_flag) AS xslg_n,
          {','.join(f'avg({col}) AS {key}, count({col}) AS {key}_n' for key,col in [('avg_velocity','release_speed'),('avg_spin','release_spin_rate'),('avg_extension','release_extension'),('avg_pfx_x','pfx_x'),('avg_pfx_z','pfx_z'),('avg_release_x','release_pos_x'),('avg_release_z','release_pos_z'),('avg_arm_angle','arm_angle')])},
          avg(bat_speed) FILTER(WHERE swing_flag AND NOT bunt) AS tracked_bat_speed,
          count(bat_speed) FILTER(WHERE swing_flag AND NOT bunt) AS bat_n
        FROM flags GROUP BY player_id ORDER BY player_id
        """).fetchdf()
        names=dict(c.execute("SELECT player_id,player_name FROM player_master").fetchall()) if 'player_master' in {r[0] for r in c.execute('SHOW TABLES').fetchall()} else {}
    rows=[]
    for original in data.to_dict('records'):
        teams=original.pop('teams');row={k:_finite(v) for k,v in original.items() if k not in {'through'}}
        row.update(player_id=int(original['player_id']),name=str(names.get(int(original['player_id']),f'Player #{int(original["player_id"])}')),teams=sorted(str(t) for t in (teams if teams is not None else []) if t),through=str(original['through'])[:10])
        row['obp_n']=row['ab']+row['bb']+row['hbp']+row['sf'];row['bip_n']=row['ab']-row['so']-row['hr']+row['sf'];row['air']=row['fb']+row['ld']+row['pu']
        for key,n,d,scale in [('avg','hits','ab',1),('obp',None,'obp_n',1),('slg','tb','ab',1),('iso',None,'ab',1),('babip_local',None,'bip_n',1),('k_pct','so','pa',100),('bb_pct','bb','pa',100),('k_minus_bb_pct',None,'pa',100),('swing_pct','swings','pitches',100),('whiff_pct','whiffs','swings',100),('chase_pct','chase_n','out_zone_n',100),('zone_pct','zone_n','located_n',100),('contact_pct',None,'swings',100),('sweet_spot_pct','sweet_n','la_n',100),('hr_per_pa','hr','pa',100),('hr_per_bbe','hr','bbe',100)]:
            numerator=row[n] if n else {'obp':row['hits']+row['bb']+row['hbp'],'iso':row['tb']-row['hits'],'babip_local':row['hits']-row['hr'],'k_minus_bb_pct':row['so']-row['bb'],'contact_pct':row['swings']-row['whiffs']}[key]
            row[key]=_divide(numerator,row[d],scale)
        row['ops']=row['obp']+row['slg'] if row['obp'] is not None and row['slg'] is not None else None
        row['hard_hit_pct']=_divide(row['hard_hits'],row['bbe'],100) if row['all_ev_n'] else None
        row['barrel_pct']=_divide(row['barrels'],row['bbe'],100) if row['quality_n'] else None
        for t in ['gb','fb','ld','pu','air']: row[t+'_pct']=_divide(row[t],row['bbe'],100)
        for d in ['pull','straight','oppo']:
            for suffix in ['', '_gb','_air']: row[d+suffix+'_pct']=_divide(row[d+suffix],row['bbe'],100) if row['direction_n'] else None
        row['woba']=_divide(row['woba_sum'],row['woba_n']) if row['woba_known']==row['woba_rows'] and row['woba_denom_known']==row['pa'] else None
        row['xwoba_local']=_divide(row['xwoba_sum'],row['woba_n']) if row['xwoba_known']==row['woba_rows'] and row['woba_denom_known']==row['pa'] else None
        row['xba_local']=_divide(row['xba_sum'],row['ab']) if row['xba_n']==row['ab'] else None
        row['xslg_local']=_divide(row['xslg_sum'],row['ab']) if row['xslg_n']==row['ab'] else None
        rows.append(row)
    direction_state='available' if direction.exists() else 'not_collected'
    try:
        attempt=json.loads((root/f'Batter/direction/{year}/last_attempt.json').read_text(encoding='utf-8'))
        if direction.exists() and attempt.get('status') not in {'available','completed'}:direction_state='stale'
    except (OSError,ValueError):pass
    return {'version':VERSION,'role':role,'year':year,'rows':rows,'source_through':max((r['through'] for r in rows),default=None),'columns':sorted(columns),'direction_state':direction_state}


def get_local_features(year:int,role:str,data_dir:Path|None=None):
    root=Path(data_dir or settings.data_dir);signature=source_signature(year,root)
    code_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    version=hashlib.sha256(json.dumps([VERSION,role,signature,code_hash],sort_keys=True).encode()).hexdigest()
    path=root/f'research/workbench_eg_v1/local_{role}_{year}.json'
    with LOCK:
        try:
            cached=json.loads(path.read_text(encoding='utf-8'))
            if cached['dataset_version']==version:return cached
        except (OSError,ValueError,KeyError): pass
        result=aggregate_local(year,role,root);result.update(dataset_version=version,signature=signature)
        if source_signature(year,root)!=signature:raise RuntimeError('Season inputs changed; retry')
        path.parent.mkdir(parents=True,exist_ok=True);temporary=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
        try:temporary.write_text(json.dumps(result,allow_nan=False,separators=(',',':')),encoding='utf-8');temporary.replace(path)
        finally:temporary.unlink(missing_ok=True)
        return result
