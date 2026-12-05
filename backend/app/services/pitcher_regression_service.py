"""E1/E2 adapter: shared observation contract; preserve the legacy Explorer API."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from threading import Lock
from uuid import uuid4

from app.api.schemas.research_workbench import ResearchDataset
from app.core.config import settings
from app.services.pitcher_metric_explorer_service import METRICS, get_pitcher_metric_explorer, _dashboard_path
from app.services.pitcher_service import _outs_from_ip
from app.services.stuff_leaderboard_service import snapshot_path
from app.services.stamina_lab_service import stamina_adjusted_season_summary_path, stamina_season_bias_repair_path, stamina_meta_path
from app.services.research_season_features import DEFINITIONS, get_local_features, source_signature, _stamp, _finite

VERSION='pitcher_research_e1_v1'
LOCK=Lock()


def signature(year,root):
    paths=[root/f'MLB{year}/mlb_{year}_pitcher_game_lines.csv.gz',snapshot_path(year,root),stamina_adjusted_season_summary_path(year,root),stamina_season_bias_repair_path(year,root),stamina_meta_path(year,root),_dashboard_path(year,root),Path(__file__),Path(__file__).with_name('pitcher_metric_explorer_service.py')]
    return source_signature(year,root)+[_stamp(p) for p in paths if p is not None]


def _definition(key,label,category,unit,denom,formula,source='local',kind=None):
    return dict(key=key,aliases=[],label=label,description=formula,category=category,role='pitcher',unit=unit,
        scale='percent_100' if unit=='%' else 'native',kind=kind or ('count' if unit=='count' else 'rate'),numerator=formula,denominator=denom,
        formula=formula,formula_version=VERSION,grains=['player_season'],aggregation='whole-season player aggregate; not valid as arbitrary pitch/date split',supported_filters=[],
        support_unit=denom or 'source record',minimum_support=1,source_id=source,favorable_direction=None,lineage=[key],research_only=True)


def compute_dataset(year,root,version):
    local=get_local_features(year,'pitcher',root)
    legacy=get_pitcher_metric_explorer(year,root)
    scope=dict(role='pitcher',grain='player_season',season=year,start_date=None,end_date=None,filters={})
    scope_id=hashlib.sha256(json.dumps(scope,sort_keys=True).encode()).hexdigest()[:24]
    sources={key:dict(kind=kind,locator=locator,version=version,input_fingerprint=version,source_through=through,fetched_at=None,scope=scope) for key,kind,locator,through in [
        ('local','local_derived',f'MLB{year}/mlb_{year}.duckdb',local['source_through']),
        ('direction','raw',str(root/f'Batter/direction/{year}/events.csv.gz'),None),
        ('legacy','local_derived',str(root/f'MLB{year}/mlb_{year}_pitcher_game_lines.csv.gz'),None),
        ('advanced','official_summary',str(_dashboard_path(year,root) or 'dashboard not collected'),None),
        ('plus','research_model',str(snapshot_path(year,root)),legacy.get('data_as_of')),
        ('stamina','research_model',str(stamina_adjusted_season_summary_path(year,root)),None)]}
    definitions=[_definition(m['key'],m['label'],m['category'],m['unit'],'source record',m['description']+' Legacy source; supports season only. IP converted from baseball notation to outs/3.' if m['key']=='ip' else m['description']+' Legacy source record, underlying row support not certified by this adapter.',source='legacy',kind='model' if m['category'] in {'Petehub Plus','Stamina & stability'} else None) for m in METRICS]
    for metric in definitions:
        metric['source_id']={'Standard advanced':'advanced','Petehub Plus':'plus','Stamina & stability':'stamina'}.get(metric['category'],'legacy')
    raw_definitions=[]
    for key,label,category,unit,denom,formula in DEFINITIONS:
        target='local_'+key if key in {m['key'] for m in METRICS} else key
        raw_definitions.append((key,target,denom))
        definitions.append(_definition(target,label+(' allowed' if category in {'Batting outcomes','Expected outcomes','Contact quality','Official direction','Batted-ball distribution'} else ' · local'),category,unit,denom,formula))
        if category=='Official direction':definitions[-1]['source_id']='direction'
    # Explicit non-available candidates belong in inventory, never invented numbers.
    unavailable={'ev50_allowed':'Lowest-half EV source definition/odd-sample/bunt parity not yet admitted',
        'opponent_competitive_bat_speed':'Tracked mean is exposed separately; opponent competitive cutoff not validated',
        'fielding_adjusted_contact':'Requires a separately validated fielding/park adjustment model',
        'pitch_level_pop_time':'No compatible measured throw-level source'}
    definitions.extend(_definition(k,k.replace('_',' '),'Source gaps','native','source record',why) for k,why in unavailable.items())
    old={int(row['player_id']):row for row in legacy['rows']}
    rows=[]
    for row in local['rows']:
        previous=old.get(row['player_id'],{});cells={}
        for m in METRICS:
            value=_finite(previous.get('metrics',{}).get(m['key']))
            if m['key']=='ip' and value is not None:value=_outs_from_ip(value)/3
            status='available' if value is not None else 'missing'
            source_state=legacy['source_status'].get('plus' if m['category']=='Petehub Plus' else 'stamina' if m['category']=='Stamina & stability' else 'advanced' if m['category']=='Standard advanced' else 'basic')
            if value is not None and source_state not in {'current','fresh','available','ready'}:status='stale'
            cells[m['key']]=dict(value=value,status=status,supported_n=1 if value is not None else 0,reason=None if status=='available' else f'Legacy source state: {source_state}; no supported value' if value is None else f'Legacy source state: {source_state}')
        for key,target,denom in raw_definitions:
            value=_finite(row.get(key));n=int(row.get(denom) or 0)
            status='available' if value is not None and n else 'limited' if value is not None else 'missing'
            if value is not None and local.get('direction_state')=='stale' and key.startswith(('pull_','straight_','oppo_')):status='stale'
            cells[target]=dict(value=value,status=status,supported_n=n,reason=None if status=='available' else 'No compatible measured support or complete expected contribution; see definition')
        for key,reason in unavailable.items():cells[key]=dict(value=None,status='not_collected',supported_n=0,reason=reason)
        rows.append(dict(observation_id=f'pitcher:{year}:{row["player_id"]}',player_id=row['player_id'],name=previous.get('name') or row['name'],teams=row['teams'],pitch_type=None,values=cells))
    return ResearchDataset.model_validate(dict(contract_version='research_workbench_v1',purpose='production',dataset_version=version,scope_id=scope_id,scope=scope,sources=sources,metrics=definitions,rows=rows,warnings=[
        'One player per full season, traded-player teams combined. Legacy metrics retain their source definitions; local metrics have separate keys.',
        'IP is numeric outs/3. SP/RP/mixed UI uses starts/games; no game or pitch-type repeated rows in this dataset.',
        'Allowed results aggregate the events faced by this pitcher, not season averages of opponent batters. Direction uses official event membership, not inferred hc angles.',
        'Expected values require complete compatible contributions; partial tracked metrics disclose support. No official summary is expanded to date/hand/pitch splits.',
        'Descriptive, research-only. Revised local snapshots are not historical as-of vintages. '+ '; '.join(legacy.get('warnings',[]))]))


def get_pitcher_regression(year=2026,data_dir=None):
    if year not in range(2021,2027):raise ValueError('Unsupported year')
    root=Path(data_dir or settings.data_dir);sig=signature(year,root)
    version=hashlib.sha256(json.dumps([VERSION,sig],sort_keys=True).encode()).hexdigest()
    path=root/f'research/workbench_eg_v1/pitcher_regression_{year}.json'
    with LOCK:
        try:
            cached=json.loads(path.read_text(encoding='utf-8'))
            if cached['dataset_version']==version:return ResearchDataset.model_validate(cached)
        except (OSError,ValueError,KeyError):pass
        result=compute_dataset(year,root,version)
        if signature(year,root)!=sig:raise RuntimeError('Research source changed; retry')
        path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
        try:tmp.write_text(result.model_dump_json(),encoding='utf-8');tmp.replace(path)
        finally:tmp.unlink(missing_ok=True)
        return result
