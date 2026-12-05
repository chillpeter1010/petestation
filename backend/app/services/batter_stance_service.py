"""Explicit Stance CSV collection and local-only leaderboard reader."""
import hashlib
import io
import json
import math
import re
from pathlib import Path
from uuid import uuid4

import duckdb
import pandas as pd
import requests

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path
from app.services.pipeline_reliability_service import utc_now,write_json_atomic
from app.services.pitch_refresh_service import mlb_source_date

SOURCE='https://baseballsavant.mlb.com/visuals/batting-stance'
METRICS={'avg_batter_y_position':'Depth in Box · in','avg_batter_x_position':'Distance off Plate · in',
    'avg_foot_sep':'Foot Separation · in','avg_stance_angle':'Stance Angle · deg',
    'avg_intercept_y_vs_plate':'Intercept vs Front of Plate · in','avg_intercept_y_vs_batter':'Intercept vs Center of Mass · in'}

def stance_path(year,hand,data_dir=None):
    if hand not in {'R','L'}:raise ValueError('Pitch hand must be R or L')
    return Path(data_dir or settings.data_dir)/'Batter/stance'/f'batting-stance_{"rhp" if hand=="R" else "lhp"}{year}.csv'

def params(year,hand):
    return dict(gameType='Regular',minSwings=1,minGroupSwings=1,pitchHand=hand,seasonStart=year,seasonEnd=year,
        interceptView='true',sortColumn='avg_batter_y_position',sortDirection='asc',csv='true')

def parse_stance(content):
    frame=pd.read_csv(io.BytesIO(content),encoding='utf-8-sig')
    if not {'id','name','bat_side','side',*METRICS}.issubset(frame.columns):raise ValueError('Missing stance columns')
    for key in ['id',*METRICS]:
        original=frame[key];frame[key]=pd.to_numeric(original,errors='coerce')
        if (original.notna() & frame[key].isna()).any() or frame[key].dropna().map(lambda v:not math.isfinite(v)).any():
            raise ValueError('Invalid stance numeric value')
    if frame.id.isna().any() or frame.id.le(0).any() or frame.id.mod(1).ne(0).any() or frame.duplicated(['id','side']).any():
        raise ValueError('Invalid/duplicate player-side identity')
    if not frame.side.isin(['R','L']).all():raise ValueError('Unknown batting side')
    return frame

def publish_stance(content,year,hand,source_url,data_dir=None):
    if not 2021<=year<=mlb_source_date().year:raise ValueError('Outside requested/source-date range')
    path=stance_path(year,hand,data_dir);frame=parse_stance(content);path.parent.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(content).hexdigest()
    raw=path.parent/'raw'/f'{year}_{hand}_{digest}.csv';raw.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        previous=path.read_bytes();old_digest=hashlib.sha256(previous).hexdigest()
        old=raw.parent/f'{year}_{hand}_{old_digest}.csv'
        if not old.exists():old.write_bytes(previous)
        if frame.empty and not parse_stance(previous).empty:
            write_json_atomic(path.with_suffix('.attempt.json'),dict(status='stale',attempted_at=utc_now(),reason='New empty export preserved previous valid CSV'))
            return dict(year=year,hand=hand,status='stale',rows=len(parse_stance(previous)),path=str(path))
    if not raw.exists():raw.write_bytes(content)
    if not path.exists() or path.read_bytes()!=content:
        temporary=path.with_name(f'{path.name}.{uuid4().hex}.tmp')
        try:temporary.write_bytes(content);temporary.replace(path)
        finally:temporary.unlink(missing_ok=True)
    meta=dict(year=year,pitcher_hand=hand,status='available' if len(frame) else 'unavailable',rows=len(frame),
        players=int(frame.id.nunique()),source_url=source_url,parameters=params(year,hand),snapshot_id=digest,
        fetched_at=utc_now(),source_through=None,source_date_cap=mlb_source_date().isoformat(),
        grain='player_season_batting_side_pitcher_hand',year_evidence='request-bound; CSV has no season column',
        support='minSwings=1; per-row swing counts are not exported',units={k:'degrees' if k=='avg_stance_angle' else 'inches' for k in METRICS},
        note='Averages, not per-pitch timing labels. Do not mix pitcher hand and batting side or unweighted-average switch-hitter sides.',path=str(path),raw_path=str(raw))
    write_json_atomic(path.with_suffix('.meta.json'),meta);write_json_atomic(path.with_suffix('.attempt.json'),dict(status=meta['status'],attempted_at=meta['fetched_at']))
    return meta

def refresh_stance(year,hand,data_dir=None):
    response=requests.get(SOURCE,params=params(year,hand),timeout=(5,20));response.raise_for_status()
    return publish_stance(response.content,year,hand,response.url,data_dir)

def get_stance(year,hand):
    path=stance_path(year,hand)
    if not path.exists():return dict(year=year,pitcher_hand=hand,rows=[],status='not_collected',source=None)
    frame=parse_stance(path.read_bytes());meta_path=path.with_suffix('.meta.json')
    meta=json.loads(meta_path.read_text(encoding='utf-8')) if meta_path.exists() else None
    if meta and path.with_suffix('.attempt.json').exists():meta['status']=json.loads(path.with_suffix('.attempt.json').read_text())['status']
    teams={};db=get_season_duckdb_path(year,settings.data_dir)
    if db.exists():
        with duckdb.connect(str(db),read_only=True) as conn:
            if ('player_master',) in conn.execute('SHOW TABLES').fetchall():
                columns={r[0] for r in conn.execute('DESCRIBE player_master').fetchall()}
                field=f'batter_teams_{year}' if f'batter_teams_{year}' in columns else f'teams_{year}'
                if field in columns:teams={int(pid):str(team or '-') for pid,team in conn.execute(f'SELECT player_id,{field} FROM player_master').fetchall()}
    rows=[]
    for raw in frame.sort_values('avg_batter_y_position',na_position='last').to_dict('records'):
        pid=int(raw['id']);parts=str(raw['name']).split(',',1)
        rows.append(dict(row_id=f'{year}:{hand}:{pid}:{raw["side"]}',player_id=pid,name=f'{parts[1].strip()} {parts[0].strip()}' if len(parts)==2 else str(raw['name']),
            team=teams.get(pid,'-'),side=raw['side'],**{k:float(raw[k]) if pd.notna(raw[k]) else None for k in METRICS}))
    return dict(year=year,pitcher_hand=hand,rows=rows,status=meta['status'] if meta else 'unverified_local',source=meta)
