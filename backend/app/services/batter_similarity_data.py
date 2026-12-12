"""D1 offline adapter of existing local aggregates and source summaries. API never calls build()."""
import csv
import hashlib
import json
import math
from pathlib import Path
import duckdb
import numpy as np
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path,resolve_pitch_table
from app.services.research_season_features import get_local_features,source_signature
from app.services.batter_swing_timing_service import load_batter_timing_cache,timing_cache_path
from app.services.batter_supplement_source_service import source_directory,read_supplement_source,parse_source
from app.services.batter_metric_inventory import metric_catalog
from app.services.similarity_data import atomic_json
from app.services.batter_similarity_contract import VERSION,MODES,GROUPS,fields

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def stamp(p):
    p=Path(p);return [str(p.resolve()),p.stat().st_mtime_ns,p.stat().st_size] if p.exists() else [str(p.resolve()),0,0]
def directory(root):return Path(root)/'research/player_similarity_v1/batters'
def signature(year,root):
    paths=[timing_cache_path(year,data_dir=root),timing_cache_path(year,data_dir=root).with_suffix('.meta.json'),root/f'MLB{year}/{year}_all_batter_standard.csv']
    for kind in ['batted_ball','bat_tracking']:
        folder=source_directory(kind,year,root);pointer=folder/'current.json';paths.extend([pointer,folder/'last_attempt.json'])
        if pointer.exists():paths.append(Path(json.loads(pointer.read_text(encoding='utf-8'))['snapshot_path']))
    return dict(version=VERSION,year=year,files=source_signature(year,root)+[stamp(p) for p in paths],
        code_sha256=digest([hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),hashlib.sha256(Path(__file__).with_name('batter_similarity_contract.py').read_bytes()).hexdigest()]))

def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def cell(value,n,source,denominator,coverage=1.,reason=None):
    valid=finite(value) and finite(n) and n>0
    return dict(value=float(value) if valid else None,supported_n=int(n) if finite(n) and n>=0 else 0,coverage=float(coverage) if finite(coverage) else 0.,
        source_id=source,denominator=denominator,reason=reason if reason else None if valid else '來源無有效數值或支持量')

def identity_audit(year,root):
    path=get_season_duckdb_path(year,root)
    with duckdb.connect(str(path),read_only=True) as c:
        c.execute("SET threads=1");table=resolve_pitch_table({r[0] for r in c.execute('SHOW TABLES').fetchall()})
        columns={r[0] for r in c.execute(f'DESCRIBE {table}').fetchall()}
        keys=['game_pk','at_bat_number','pitch_number','batter']
        valid=' AND '.join(f'try_cast({k} AS DOUBLE)>0 AND try_cast({k} AS DOUBLE)=floor(try_cast({k} AS DOUBLE))' for k in keys)
        expressions=[f'"{k}"' for k in ['batter','game_date','batter_team','description','events','bb_type','launch_speed','launch_angle','launch_speed_angle','woba_value','woba_denom','estimated_woba_using_speedangle','estimated_ba_using_speedangle','estimated_slg_using_speedangle','plate_x','plate_z','sz_top','sz_bot','bat_speed','stand'] if k in columns]
        where=f"game_type='R' AND batter IS NOT NULL AND year(try_cast(game_date AS DATE))={year}"
        invalid=c.execute(f'SELECT count(*) FROM {table} WHERE {where} AND NOT coalesce(({valid}),false)').fetchone()[0]
        conflicts,duplicates=c.execute(f'''WITH keyed AS (SELECT game_pk,at_bat_number,pitch_number,count(*) AS n,count(DISTINCT hash({','.join(expressions)})) AS variants
            FROM {table} WHERE {where} AND {valid} GROUP BY game_pk,at_bat_number,pitch_number)
            SELECT count(*) FILTER(WHERE variants>1),coalesce(sum(n-1) FILTER(WHERE variants=1),0) FROM keyed''').fetchone()
        side="upper(trim(cast(stand AS VARCHAR)))" if 'stand' in columns else "NULL::VARCHAR"
        sides={int(pid):('S' if set(vals)=={'L','R'} else vals[0] if len(vals)==1 else None) for pid,vals in c.execute(f"SELECT cast(batter AS BIGINT),list(DISTINCT {side}) FILTER(WHERE {side} IN ('L','R')) FROM {table} WHERE {where} AND {valid} GROUP BY batter").fetchall() if vals}
    # The shared local aggregate deduplicates identical identities. Refuse ambiguous/invalid data rather than choosing a conflicting row.
    if invalid or conflicts:raise ValueError(f'Local source identity audit failed: {invalid} invalid rows, {conflicts} conflicting event keys')
    return dict(invalid_rows=invalid,conflicting_keys=conflicts,identical_duplicates=int(duplicates)),sides

def _names(year,root):
    result={};path=root/f'MLB{year}/{year}_all_batter_standard.csv'
    if path.exists():
        with path.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                if int(r['year'])!=year:raise ValueError('Identity CSV year mismatch')
                raw=r.get('last_name, first_name','').strip()
                name=' '.join(reversed([s.strip() for s in raw.split(',',1)])) if ',' in raw else raw
                if name:result[int(r['player_id'])]=name
    return result

def composition(values,n,known,source,denominator):
    if not finite(n) or n<=0 or not finite(known) or known<0 or known>n+1e-6 or any(not finite(v) or v<0 for v in values):return None
    total=sum(values)
    if total>100+1e-6:return None
    # Preserve source mass, including unclassified/untracked residual; never renormalize away missing mass.
    return [cell(v,n,source,denominator,min(1.,known/n)) for v in [*values,max(0.,100-total)]]

def verified_supplement(kind,year,root):
    """A failed fetch does not invalidate an intact, independently verified last-good source."""
    source=read_supplement_source(kind,year,root)
    if source is None:return None
    pointer=json.loads((source_directory(kind,year,root)/'current.json').read_text(encoding='utf-8'))
    if (source['kind']!=kind or source['year']!=year or source['game_type']!='R' or source['scope_filters']
        or source['grain']!='player_season' or source['snapshot_id']!=pointer['snapshot_id']
        or pointer['status'] not in {'available','partial','completed'}):
        raise ValueError('Incompatible official supplement snapshot')
    raw=Path(source['raw_path']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=source['snapshot_id']:raise ValueError('Official supplement raw hash mismatch')
    rows,metrics=parse_source(raw,kind,year)
    if rows!=source['rows'] or metrics!=source['fields']:raise ValueError('Official supplement parsed content mismatch')
    return source

def build(year,root=None):
    root=Path(root or settings.data_dir);before=signature(year,root)
    audit,sides=identity_audit(year,root)
    local=get_local_features(year,'batter',root);names=_names(year,root);sources={
        'local':dict(kind='local_derived',source_through=local['source_through'],fetched_at=None,definition='既有A4 taxonomy的regular同年整季去重事件；轉隊合併',input_version=local['dataset_version'])}
    timing=load_batter_timing_cache(year,data_dir=root)
    timing_groups={}
    raw_keys={'horizontal':['tied_up_percent','centered_percent','flailed_percent'],'timing':['late_percent','on_time_percent','early_percent'],'vertical':['over_percent','lined_up_percent','under_percent']}
    if not timing.empty:
        if not timing.year.eq(year).all():raise ValueError('Timing summary year mismatch')
        identity=['player_id','pitch_code','batter_side','team_name']
        if timing.duplicated(identity).any():raise ValueError('Timing summary has duplicate split identities')
        sources['timing']=dict(kind='official_summary',source_through=None,fetched_at=None,definition='Savant既算比例；完整pitch/side/team分組依n_swings加權，非逐球重建',input_version=digest(stamp(timing_cache_path(year,data_dir=root))))
        for pid,frame in timing.groupby('player_id'):
            n=frame.n_swings.to_numpy(float);positive=np.isfinite(n)&(n>0);total=float(n[positive].sum());groups={}
            for group,cols in raw_keys.items():
                rates=frame[cols].to_numpy(float);valid=positive&np.isfinite(rates).all(axis=1)&(rates>=0).all(axis=1)&(rates<=1).all(axis=1)&(np.abs(rates.sum(axis=1)-1)<1e-6)
                known=float(n[valid].sum());vals=(rates[valid]*n[valid,None]).sum(axis=0)/total*100 if total else np.zeros(3)
                values=composition(vals.tolist(),total,known,'timing','official summary swings')
                if values:groups[group]=dict(zip(GROUPS[group]['keys'],values))
            timing_groups[int(pid)]=groups
    supplements={}
    for kind in ['batted_ball','bat_tracking']:
        source=verified_supplement(kind,year,root)
        if not source:continue
        if source['year']!=year or source['game_type']!='R' or source['scope_filters'] or source['grain']!='player_season':raise ValueError('Incompatible official supplement scope')
        stale=source['collection_state']['status'] not in {'available','partial','completed'}
        sources[kind]=dict(kind='official_summary',source_through=source['source_through'],fetched_at=source['fetched_at'],definition=source['source_url'],input_version=source['snapshot_id'],stale=stale)
        supplements[kind]={r['player_id']:r['values'] for r in source['rows']}
    rows=[]
    for r in local['rows']:
        pid=r['player_id'];values={};bbe=r['bbe'] or 0
        for key,n,denom,coverage in [('swing_pct','pitches','pitches',1.),('chase_pct','out_zone_n','located outside pitches',r['located_n']/r['pitches'] if r['pitches'] else 0),
            ('whiff_pct','swings','swings',1.),('bb_pct','pa','terminal PA',1.),('avg_ev','ev_n','non-bunt tracked BBE / all BBE',r['all_ev_n']/bbe if bbe else 0),
            ('barrel_pct','bbe','all BBE; classified support separate',r['quality_n']/bbe if bbe else 0),('avg_la','la_n','tracked LA BBE / all BBE',r['la_n']/bbe if bbe else 0),
            ('woba','woba_n','complete terminal wOBA denominator',1.),('avg','ab','terminal AB',1.),('iso','ab','terminal AB',1.),('k_pct','pa','terminal PA',1.)]:
            values[key]=cell(r.get(key),r.get(n),'local',denom,coverage)
        trajectory=composition([r.get(k+'_pct') for k in ['gb','fb','ld','pu']],bbe,sum(r.get(k,0) or 0 for k in ['gb','fb','ld','pu']),'local','all local BBE')
        if trajectory:values.update(dict(zip(GROUPS['trajectory']['keys'],trajectory)))
        official=supplements.get('batted_ball',{}).get(pid)
        if official:
            n=official['bbe'];parts=[official.get(k+'_rate') for k in ['pull','straight','oppo']]
            direction=composition([v*100 if finite(v) else None for v in parts],n,n,'batted_ball','official all BBE')
        else:
            direction=composition([r.get(k+'_pct') for k in ['pull','straight','oppo']],bbe,r['direction_n'],'local','all BBE with official event membership') if local['direction_state']=='available' and 'batted_ball' not in sources else None
        if direction:values.update(dict(zip(GROUPS['direction']['keys'],direction)))
        for group in timing_groups.get(pid,{}).values():values.update(group)
        bat=supplements.get('bat_tracking',{}).get(pid)
        if bat:
            n=bat.get('swings_competitive');valid=finite(n) and n>0 and bat.get('contact',0)+bat.get('whiffs',0)==n
            for key,upper in [('avg_bat_speed',100),('swing_length',15)]:
                v=bat.get(key);values[key]=cell(v if valid and finite(v) and 0<v<upper else None,n,'bat_tracking','official competitive swings')
        rows.append(dict(player_id=pid,name=names.get(pid) or (r['name'] if r['name'].lower() not in {'unknown','unknown batter'} else f'Batter #{pid}'),
            teams=r['teams'],bat_side=sides.get(pid),pa=int(r['pa']),pitches=int(r['pitches']),bbe=int(bbe),source_through=r['through'],values=values))
    if before!=signature(year,root):raise RuntimeError('Source changed while building; previous snapshot preserved')
    selected={m['key'] for mode in MODES for m in fields(mode)}
    payload=dict(version=VERSION,year=year,source=before,sources=sources,rows=rows,identity_audit=audit,
        registry_count=len(metric_catalog()),admitted_fields=sorted(selected),catalog={mode:dict(spec,fields=fields(mode)) for mode,spec in MODES.items()},
        coverage={key:sum(1 for row in rows if row['values'].get(key,{}).get('value') is not None) for key in sorted(selected)},
        lineage_note='整季同年；方向／Timing／Bat Tracking按各自官方支持樣本；fetch時間不是資料截止日。')
    payload['dataset_version']=digest(payload)
    atomic_json(directory(root)/f'{year}.json',payload)
    return payload
