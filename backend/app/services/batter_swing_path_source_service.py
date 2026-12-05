import io,json,hashlib
from pathlib import Path
import pandas as pd
import requests
from app.core.config import settings
from app.services.pipeline_reliability_service import write_json_atomic,utc_now

URL='https://baseballsavant.mlb.com/leaderboard/bat-tracking/swing-path-attack-angle'
METRICS=['avg_bat_speed','swing_tilt','attack_angle','attack_direction','ideal_attack_angle_rate','avg_intercept_y_vs_plate','avg_intercept_y_vs_batter','avg_batter_y_position','avg_batter_x_position','competitive_swings']
def path(year,hand):return settings.data_dir/'Batter/swing_path'/f'swing-path_{"rhp" if hand=="R" else "lhp"}{year}.csv'
def parse(content):
    data=pd.read_csv(io.BytesIO(content),encoding='utf-8-sig')
    if not {'id','name','side','api_pitch_type',*METRICS}.issubset(data):raise ValueError('Missing required pitch-type grouping or swing-path columns')
    if data.duplicated(['id','side','api_pitch_type']).any():raise ValueError('Duplicate player-side-pitch identity')
    for key in ['id',*METRICS]:data[key]=pd.to_numeric(data[key],errors='raise')
    if data.id.isna().any() or data.id.le(0).any():raise ValueError('Invalid identity')
    return data
def collect(year,hand):
    params=dict(type='batter',seasonStart=year,seasonEnd=year,gameType='Regular',minSwings=1,minGroupSwings=1,pitchHand=hand,groupBy='api_pitch_type_group03',csv='true')
    response=requests.get(URL,params=params,timeout=(5,20));response.raise_for_status();data=parse(response.content)
    target=path(year,hand);target.parent.mkdir(parents=True,exist_ok=True);sha=hashlib.sha256(response.content).hexdigest()
    archive=target.parent/'raw'/f'{year}_{hand}_{sha}.csv';archive.parent.mkdir(exist_ok=True)
    if not archive.exists():archive.write_bytes(response.content)
    if not data.empty or not target.exists():
        temporary=target.with_suffix('.tmp');temporary.write_bytes(response.content);temporary.replace(target)
    meta=dict(year=year,pitcher_hand=hand,status='available' if len(data) else 'unavailable',rows=len(data),players=int(data.id.nunique()),
        source_url=response.url,parameters=params,fetched_at=utc_now(),source_through=None,snapshot_id=sha,
        grain='player_season_pitcher_hand_batting_side_pitch_type',year_evidence='request-bound; CSV has no year column')
    write_json_atomic(target.with_suffix('.meta.json'),meta)
    return meta
def read(year,hand):
    target=path(year,hand)
    if not target.exists():return dict(rows=[],status='not_collected',source=None)
    data=parse(target.read_bytes());rows=[]
    for raw in data.to_dict('records'):
        pid=int(raw['id']);parts=str(raw['name']).split(',',1)
        rows.append(dict(row_id=f'{year}:{hand}:{pid}:{raw["side"]}:{raw["api_pitch_type"]}',player_id=pid,
            name=f'{parts[1].strip()} {parts[0].strip()}' if len(parts)==2 else raw['name'],side=raw['side'],pitch_type=raw['api_pitch_type'],
            **{k:float(raw[k])*100 if k=='ideal_attack_angle_rate' and pd.notna(raw[k]) else float(raw[k]) if pd.notna(raw[k]) else None for k in METRICS}))
    meta=json.loads(target.with_suffix('.meta.json').read_text(encoding='utf-8'))
    return dict(rows=rows,status=meta['status'],source=meta)
