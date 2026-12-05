"""C1 official source snapshots; collection only, never request-time downloads."""
from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path
from uuid import uuid4

import pandas as pd
import requests

from app.core.config import settings
from app.services.pipeline_reliability_service import utc_now, write_json_atomic
from app.services.pitch_refresh_service import mlb_source_date

BATTED_RATES = ['gb_rate','air_rate','fb_rate','ld_rate','pu_rate','pull_rate','straight_rate','oppo_rate',
    'pull_gb_rate','straight_gb_rate','oppo_gb_rate','pull_air_rate','straight_air_rate','oppo_air_rate']
BAT_RATES = ['percent_swings_competitive','hard_swing_rate','squared_up_per_bat_contact','squared_up_per_swing',
    'blast_per_bat_contact','blast_per_swing','whiff_per_swing','batted_ball_event_per_swing']
COUNTS = {'bat_tracking':['swings_competitive','contact','swords','whiffs','batted_ball_events'], 'batted_ball':['bbe']}


def source_spec(kind, year):
    if kind == 'bat_tracking':
        return 'https://baseballsavant.mlb.com/leaderboard/bat-tracking', dict(type='batter',seasonStart=year,
            seasonEnd=year,gameType='R',minSwings=1,minGroupSwings=1,groupBy='playerid',csv='true')
    if kind == 'batted_ball':
        return 'https://baseballsavant.mlb.com/leaderboard/batted-ball', {'type':'batter','season[]':year,
            'gameType[]':'R','min':1,'minSplit':1,'splitYear':1,'csv':'true'}
    raise ValueError('Unknown batter supplement source')


def parse_source(content: bytes, kind: str, year: int):
    rates = BAT_RATES if kind == 'bat_tracking' else BATTED_RATES
    counts = COUNTS[kind]
    metrics = [*rates,*counts, *(['avg_bat_speed','swing_length','batter_run_value'] if kind == 'bat_tracking' else [])]
    required = {'id','name',*metrics, *(['year'] if kind == 'batted_ball' else [])}
    frame = pd.read_csv(io.BytesIO(content),encoding='utf-8-sig')
    if frame.empty or not required.issubset(frame.columns):
        raise ValueError('Official CSV is empty or missing required columns')
    for key in required - {'name'}:
        original = frame[key]
        frame[key] = pd.to_numeric(original,errors='coerce')
        if (original.notna() & frame[key].isna()).any() or frame[key].dropna().map(lambda v:not math.isfinite(v)).any():
            raise ValueError('Malformed/nonfinite official numeric value')
    if frame.id.isna().any() or frame.id.le(0).any() or frame.id.mod(1).ne(0).any() or frame.id.duplicated().any():
        raise ValueError('Invalid/duplicate MLBAM identity')
    if kind == 'batted_ball' and (frame.year.isna().any() or frame.year.ne(year).any()):
        raise ValueError('Official CSV season mismatch')
    for key in counts:
        if frame[key].isna().any() or frame[key].lt(0).any() or frame[key].mod(1).ne(0).any():
            raise ValueError('Invalid official support count')
    for key in rates:
        if ((frame[key].dropna()<0)|(frame[key].dropna()>1)).any():
            raise ValueError('Official rate outside fraction 0..1')
    if kind == 'batted_ball':
        for total, parts in [('air_rate',['fb_rate','ld_rate','pu_rate']),
            ('pull_rate',['pull_gb_rate','pull_air_rate']),('straight_rate',['straight_gb_rate','straight_air_rate']),
            ('oppo_rate',['oppo_gb_rate','oppo_air_rate'])]:
            valid=frame[[total,*parts]].notna().all(axis=1)
            if (frame.loc[valid,total]-frame.loc[valid,parts].sum(axis=1)).abs().gt(1e-8).any():
                raise ValueError('Official batted-ball denominator identity mismatch')
    rows=[]
    for raw in frame.to_dict('records'):
        rows.append(dict(player_id=int(raw['id']),name=str(raw['name']),year=year,
            values={key:float(raw[key]) if pd.notna(raw[key]) else None for key in metrics}))
    return rows,metrics


def source_directory(kind,year,data_dir=None):
    source_spec(kind,year)
    return Path(data_dir or settings.data_dir)/'Batter/supplement_sources'/kind/str(year)


def refresh_supplement_source(kind: str,year: int,data_dir=None):
    if not 2015 <= year <= mlb_source_date().year or kind == 'bat_tracking' and year < 2023:
        raise ValueError('Season outside source availability/date cap')
    url,params=source_spec(kind,year)
    folder=source_directory(kind,year,data_dir)
    pointer=folder/'current.json'
    try:
        response=requests.get(url,params=params,headers={'User-Agent':'Petehub/1.0'},timeout=(5,20))
        response.raise_for_status()
        rows,metrics=parse_source(response.content,kind,year)
        digest=hashlib.sha256(response.content).hexdigest()
        raw=folder/f'{digest}.csv'; snapshot=folder/f'{digest}.json'
        folder.mkdir(parents=True,exist_ok=True)
        fetched=utc_now()
        payload=dict(schema_version=1,kind=kind,year=year,role='batter',grain='player_season',game_type='R',
            scope_filters={},parameters=params,source_url=response.url,fetched_at=fetched,source_through=None,
            source_date_cap=mlb_source_date().isoformat(),snapshot_id=digest,raw_path=str(raw),
            year_evidence='CSV year column' if kind=='batted_ball' else 'request seasonStart=seasonEnd; CSV has no year column',
            scale='fraction_1 for rates; native for other metrics',fields=metrics,rows=rows,
            field_contracts={key:dict(scale='fraction_1' if key in (BAT_RATES if kind=='bat_tracking' else BATTED_RATES) else 'native',
                denominator='all BBE' if kind=='batted_ball' and key!='bbe' else
                    'contact' if key.endswith('_per_bat_contact') else
                    'swings_competitive' if key.endswith('_per_swing') or key in {'hard_swing_rate','avg_bat_speed','swing_length'} else
                    'all tracked swings (denominator not exported)' if key=='percent_swings_competitive' else 'source-defined count/value',
                admission='source reference only; consumer must verify compatible scope') for key in metrics},
            note='Source populations differ. Bat Tracking BBE is not all BBE; batter_run_value is not certified season BRV. Fetch time is not source-through.')
        if not raw.exists():
            temp=raw.with_name(f'{raw.name}.{uuid4().hex}.tmp')
            try:
                temp.write_bytes(response.content); temp.replace(raw)
            finally:
                temp.unlink(missing_ok=True)
        if not snapshot.exists():
            write_json_atomic(snapshot,payload)
        previous=json.loads(pointer.read_text(encoding='utf-8')) if pointer.exists() else None
        result=dict(status='partial' if any(v is None for r in rows for v in r['values'].values()) else 'available',
            kind=kind,year=year,snapshot_id=digest,snapshot_path=str(snapshot),fetched_at=fetched,
            source_through=None,rows=len(rows),previous_snapshot_id=previous.get('snapshot_id') if previous else None,
            revision_changed=bool(previous and previous.get('snapshot_id')!=digest))
        write_json_atomic(pointer,result)
        write_json_atomic(folder/'last_attempt.json',result)
        return result
    except Exception as error:
        write_json_atomic(folder/'last_attempt.json',dict(status='stale' if pointer.exists() else 'unavailable',
            kind=kind,year=year,source_url=url,parameters=params,attempted_at=utc_now(),error_type=type(error).__name__,message=str(error)))
        raise


def read_supplement_source(kind,year,data_dir=None):
    folder=source_directory(kind,year,data_dir)
    if not (folder/'current.json').exists():
        return None
    pointer=json.loads((folder/'current.json').read_text(encoding='utf-8'))
    payload=json.loads(Path(pointer['snapshot_path']).read_text(encoding='utf-8'))
    payload['collection_state']=json.loads((folder/'last_attempt.json').read_text(encoding='utf-8'))
    return payload
