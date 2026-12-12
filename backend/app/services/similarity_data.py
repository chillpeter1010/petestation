"""A2 local-only pitcher/pitch-type inventory. No HTTP, training or API wiring."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import uuid

import duckdb

from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table

VERSION = 'similarity_features_v2a'
MIN_PLAYER_CORE = 120
MIN_PITCH_CORE = 20
MIN_TRACKING = .8
PITCH_NAMES = {'FF':'Four-Seam','SI':'Sinker','FT':'Two-Seam','FC':'Cutter','FS':'Splitter',
    'CH':'Changeup','SL':'Slider','ST':'Sweeper','CU':'Curveball','KC':'Knuckle Curve',
    'SV':'Slurve','FO':'Forkball','KN':'Knuckleball','EP':'Eephus','SC':'Screwball','FA':'Fastball (unspecified)'}
NUMERIC = {'hb_in':('pfx_x','in',-12), 'ivb_in':('pfx_z','in',12),
    'velocity':('release_speed','mph',1),'rpm':('release_spin_rate','rpm',1),
    'extension':('release_extension','ft',1),'arm_angle':('arm_angle','deg',1),
    'release_x':('release_pos_x','ft',1),'release_y':('release_pos_y','ft',1),
    'release_z':('release_pos_z','ft',1),'spin_axis':('spin_axis','deg',1)}
FEATURES = {
    **{key:dict(source=col,unit=unit,kind='measured',formula=f'mean finite {col} * {factor}; joint core rows',support=key+'_n') for key,(col,unit,factor) in NUMERIC.items() if key!='spin_axis'},
    'arm_side_hb_in':dict(source='pfx_x,p_throws',unit='in',kind='derived',formula='hb_in for R; -hb_in for L; unknown hand excluded',support='core_n'),
    'spin_direction':dict(source='spin_axis',unit='deg',kind='derived',formula='circular mean (spin_axis-180) mod 360; zero resultant => missing',support='spin_direction_n'),
    'observed_direction':dict(source='pfx_x,pfx_z',unit='deg',kind='derived',formula='circular mean atan2(hb_in,ivb_in); zero vector => missing',support='observed_direction_n'),
    'direction_deviation':dict(source='spin_axis,pfx_x,pfx_z',unit='deg',kind='derived',formula='mean absolute shortest per-pitch spin/observed direction gap',support='direction_deviation_n'),
    'ml_active_spin':dict(source='unadmitted model artifact',unit='%',kind='model',formula='Not calculated or joined in A2; official player/pitch aggregate is not pitch tracking',support=None),
}


def _stamp(path: Path):
    return dict(path=str(path.resolve()),size=path.stat().st_size,mtime_ns=path.stat().st_mtime_ns) if path.exists() else dict(path=str(path.resolve()),missing=True)


def signature(year: int, root: Path):
    db=get_season_duckdb_path(year,root)
    return dict(version=VERSION,year=year,files=[_stamp(db),_stamp(db.with_suffix(db.suffix+'.wal'))],code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


def atomic_json(path: Path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        temp.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def _clean(value):
    if isinstance(value,dict):return {k:_clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [_clean(v) for v in value]
    if isinstance(value,float) and not math.isfinite(value):return None
    return value


def build_summary(year: int, root: Path) -> dict:
    if year not in range(2021,2027):raise ValueError('Supported inventory years: 2021-2026')
    root=Path(root);before=signature(year,root);db=get_season_duckdb_path(year,root)
    if not db.exists():raise FileNotFoundError(db)
    with duckdb.connect(str(db),read_only=True) as c:
        c.execute('SET threads=1');c.execute("SET memory_limit='512MB'")
        table=resolve_pitch_table({r[0] for r in c.execute('SHOW TABLES').fetchall()})
        schema=c.execute(f'DESCRIBE {table}').fetchall();cols={r[0] for r in schema}
        required={'pitcher','game_pk','at_bat_number','pitch_number','game_date','game_type','pitch_type'}
        if not required<=cols:raise ValueError('Missing identity/scope columns: '+','.join(sorted(required-cols)))
        def raw(k):return f'"{k}"' if k in cols else 'NULL'
        def number(k):
            n=f'try_cast({raw(k)} AS DOUBLE)'
            return f'CASE WHEN isfinite({n}) THEN {n} END'
        def integer(k):
            n=number(k)
            return f'CASE WHEN ({n})>0 AND ({n})=floor({n}) THEN try_cast({raw(k)} AS BIGINT) END AS "{k}"'
        numeric=','.join(f'({number(col)})*{factor} AS "{key}"' for key,(col,unit,factor) in NUMERIC.items())
        team=raw('pitcher_team') if 'pitcher_team' in cols else f"CASE WHEN {raw('inning_topbot')}='Top' THEN {raw('home_team')} WHEN {raw('inning_topbot')}='Bot' THEN {raw('away_team')} END"
        scope=c.execute(f"SELECT count(*),count(*) FILTER(WHERE game_type='R'),count(*) FILTER(WHERE game_type='R' AND year(try_cast(game_date AS DATE))={year}) FROM {table}").fetchone()
        c.execute(f'''CREATE TEMP TABLE projected AS SELECT {','.join(integer(k) for k in ['pitcher','game_pk','at_bat_number','pitch_number'])},
            try_cast(game_date AS DATE)::VARCHAR AS game_date, nullif(trim(cast({raw('player_name')} AS VARCHAR)),'') AS player_name,
            nullif(trim(cast({team} AS VARCHAR)),'') AS team,
            upper(trim(cast({raw('p_throws')} AS VARCHAR))) AS p_throws,
            upper(trim(cast(pitch_type AS VARCHAR))) AS pitch_type, cast({raw('pitch_name')} AS VARCHAR) AS legacy_pitch_name,
            {numeric} FROM {table} WHERE game_type='R' AND year(try_cast(game_date AS DATE))={year}''')
        fields=[r[0] for r in c.execute('DESCRIBE projected').fetchall()]
        c.execute(f'''CREATE TEMP TABLE keyed AS SELECT *,hash({','.join('"'+k+'"' for k in fields)}) AS field_hash FROM projected
            WHERE pitcher IS NOT NULL AND game_pk IS NOT NULL AND at_bat_number IS NOT NULL AND pitch_number IS NOT NULL''')
        c.execute('''CREATE TEMP TABLE identified AS SELECT *,count(DISTINCT field_hash) OVER(PARTITION BY game_pk,at_bat_number,pitch_number) AS variants,
            row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number ORDER BY field_hash) AS identity_row FROM keyed''')
        invalid=c.execute('SELECT (SELECT count(*) FROM projected)-(SELECT count(*) FROM keyed)').fetchone()[0]
        conflicts=c.execute('SELECT count(*) FROM identified WHERE variants>1').fetchone()[0]
        duplicates=c.execute('SELECT count(*) FROM identified WHERE variants=1 AND identity_row>1').fetchone()[0]
        c.execute('CREATE TEMP TABLE base AS SELECT * EXCLUDE(field_hash,variants,identity_row) FROM identified WHERE variants=1 AND identity_row=1')
        c.execute('''CREATE TEMP TABLE measured AS SELECT *,
            hb_in IS NOT NULL AND ivb_in IS NOT NULL AND velocity>0 AND p_throws IN ('L','R') AS core,
            CASE WHEN p_throws='L' THEN -hb_in WHEN p_throws='R' THEN hb_in END AS arm_side_hb_in,
            ((spin_axis-180)%360+360)%360 AS spin_direction,
            CASE WHEN hb_in<>0 OR ivb_in<>0 THEN (degrees(atan2(hb_in,ivb_in))+360)%360 END AS observed_direction
            FROM base''')
        c.execute('''CREATE TEMP TABLE derived AS SELECT *,abs(((spin_direction-observed_direction+540)%360)-180) AS direction_deviation FROM measured''')
        def circular(key):
            s=f'avg(sin(radians({key}))) FILTER(WHERE core AND {key} IS NOT NULL)'
            co=f'avg(cos(radians({key}))) FILTER(WHERE core AND {key} IS NOT NULL)'
            return f'CASE WHEN sqrt(pow({s},2)+pow({co},2))>1e-8 THEN ((degrees(atan2({s},{co}))%360)+360)%360 END AS {key}, count({key}) FILTER(WHERE core) AS {key}_n'
        avgs=','.join(f'avg({k}) FILTER(WHERE core) AS {k},count({k}) FILTER(WHERE core) AS {k}_n' for k in NUMERIC if k!='spin_axis')
        cursor=c.execute(f'''SELECT pitcher AS player_id,pitch_type,count(*) AS pitch_count,count(*) FILTER(WHERE core) AS core_n,
            {avgs},avg(arm_side_hb_in) FILTER(WHERE core) AS arm_side_hb_in,
            {circular('spin_direction')},{circular('observed_direction')},
            avg(direction_deviation) FILTER(WHERE core) AS direction_deviation,count(direction_deviation) FILTER(WHERE core) AS direction_deviation_n,
            count(*) FILTER(WHERE core AND rpm IS NOT NULL AND spin_direction IS NOT NULL AND observed_direction IS NOT NULL) AS spin_joint_n,
            count(*) FILTER(WHERE core AND arm_angle IS NOT NULL AND extension IS NOT NULL) AS pose_joint_n,
            list(DISTINCT legacy_pitch_name ORDER BY legacy_pitch_name) FILTER(WHERE legacy_pitch_name IS NOT NULL) AS source_pitch_names,
            max(game_date) AS source_through FROM derived GROUP BY pitcher,pitch_type ORDER BY pitcher,pitch_type''')
        keys=[d[0] for d in cursor.description];profiles=[dict(zip(keys,r)) for r in cursor.fetchall()]
        cursor=c.execute('''SELECT pitcher AS player_id,count(*) AS pitches,count(*) FILTER(WHERE core) AS core_n,
            count(DISTINCT game_pk) AS games,count(DISTINCT p_throws) FILTER(WHERE p_throws IN ('L','R')) AS known_hands,
            min(p_throws) FILTER(WHERE p_throws IN ('L','R')) AS hand,
            count(*) FILTER(WHERE p_throws IS NULL OR p_throws NOT IN ('L','R')) AS unknown_hand_pitches,
            arg_max(player_name,struct_pack(d:=game_date,g:=game_pk,a:=at_bat_number,p:=pitch_number)) AS source_name,
            arg_max(team,struct_pack(d:=game_date,g:=game_pk,a:=at_bat_number,p:=pitch_number)) AS latest_team,
            list(DISTINCT team ORDER BY team) FILTER(WHERE team IS NOT NULL) AS teams,max(game_date) AS source_through,
            count(DISTINCT game_pk) FILTER(WHERE team IS NULL) AS games_missing_team
            FROM derived GROUP BY pitcher ORDER BY pitcher''')
        keys=[d[0] for d in cursor.description];players=[dict(zip(keys,r)) for r in cursor.fetchall()]
        starts=dict(c.execute('''WITH teams AS (SELECT game_pk,team,min(at_bat_number*1000+pitch_number) AS first_seq FROM base WHERE team IS NOT NULL GROUP BY game_pk,team),
            appearances AS (SELECT pitcher,game_pk,team,min(at_bat_number*1000+pitch_number) AS first_seq FROM base WHERE team IS NOT NULL GROUP BY pitcher,game_pk,team)
            SELECT pitcher,count(DISTINCT game_pk) FILTER(WHERE a.first_seq=t.first_seq) FROM appearances a JOIN teams t USING(game_pk,team) GROUP BY pitcher''').fetchall())
        raw_coverage={key:c.execute(f'SELECT count({key}) FROM base').fetchone()[0] for key in NUMERIC}
    if before!=signature(year,root):raise RuntimeError('Source changed during read; previous artifact retained')
    by_id={p['player_id']:p for p in players}
    for p in players:
        name=p.pop('source_name') or str(p['player_id']);p['name']=' '.join(reversed([s.strip() for s in name.split(',',1)])) if ',' in name else name
        p['hand']=p['hand'] if p['known_hands']==1 else None
        p['starts']=starts.get(p['player_id'],0)
        p['role']='Unknown' if p['games_missing_team'] else ('SP' if p['games'] and p['starts']/p['games']>.3 else 'RP')
        p['eligible_core']=p['core_n']>=MIN_PLAYER_CORE and p['hand'] in {'R','L'}
    for row in profiles:
        p=by_id[row['player_id']];row['pitch_name']=PITCH_NAMES.get(row['pitch_type'],'Unclassified')
        row['hand']=p['hand'];row['ml_active_spin']=None;row['ml_active_spin_n']=0
        row['usage_pct']=100*row['pitch_count']/p['pitches'] if p['pitches'] else None
        row['core_tracking_fraction']=row['core_n']/row['pitch_count'] if row['pitch_count'] else 0
        row['eligible_core']=p['eligible_core'] and row['pitch_type'] in PITCH_NAMES and row['core_n']>=MIN_PITCH_CORE and row['core_tracking_fraction']>=MIN_TRACKING
    payload=dict(version=VERSION,year=year,scope=dict(game_type='R',grain='pitcher_pitch_type_season',identity=['game_pk','at_bat_number','pitch_number'],aggregation='All teams combined; latest team is display metadata'),
        source=before,table=table,schema=[dict(column=r[0],type=r[1]) for r in schema],
        audit=dict(source_rows=scope[0],regular_rows_all_years=scope[1],regular_rows_in_year=scope[2],invalid_identity_rows=invalid,
            conflicting_analysis_identity_rows=conflicts,exact_duplicate_rows=duplicates,deduplicated_rows=sum(p['pitches'] for p in players),raw_tracking_n=raw_coverage,
            players=len(players),eligible_players=sum(p['eligible_core'] for p in players),profiles=len(profiles),eligible_profiles=sum(r['eligible_core'] for r in profiles)),
        definitions=FEATURES,players=players,profiles=profiles,
        thresholds=dict(player_core=MIN_PLAYER_CORE,pitch_core=MIN_PITCH_CORE,tracking_fraction=MIN_TRACKING),
        warnings=['Retrospective revised local snapshots; no certified historical as-of availability.',
            'HB=-12*pfx_x and IVB=12*pfx_z; arm-side HB flips L only. Source signed arm angles retained.',
            'Usage uses all deduplicated regular-season pitches; eligible subset weights require explicit renormalization.',
            'Conflicting identities quarantined on analysis fields; exact duplicates removed. Raw source files are not rewritten.',
            'ML Active Spin unavailable: official aggregates are not interchangeable with model estimates; no training or automatic join.',
            'DB/WAL size+mtime are change signatures, not immutable full raw-file hashes; aggregate content has a SHA256.'])
    payload=_clean(payload)
    payload['dataset_version']=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
    return payload


def get_summary(year: int, root: Path, *, rebuild=False) -> dict:
    path=Path(root)/f'research/player_similarity_v1/inventory/{year}.json'
    expected=signature(year,Path(root))
    if path.exists() and not rebuild:
        saved=json.loads(path.read_text(encoding='utf-8'))
        if saved.get('source')==expected:return saved
    result=build_summary(year,Path(root));atomic_json(path,result);return result
