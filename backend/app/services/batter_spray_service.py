"""Source-backed spray points and versioned venue geometry. No network on GET."""
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
from threading import Lock

import duckdb
import pandas as pd

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, sql_values
from app.services.batter_direction_service import attach_directions, direction_path
from app.services.ballpark_refresh_service import player_source_path, read_player_source, read_json, write_derived_cache

SCHEMA = 'batter_spray_v1'
BUILDER = 'spray_d3_d4_v1'
_LOCKS = [Lock() for _ in range(16)]
FIELDS = ['game_pk','at_bat_number','pitch_number','batter','pitcher','player_name','game_date',
          'inning','inning_topbot','outs_when_up','home_team','away_team','stand','p_throws',
          'balls','strikes','pitch_name','pitch_type','release_speed','description','events','des',
          'bb_type','launch_speed','launch_angle','hit_distance_sc','hc_x','hc_y',
          'estimated_ba_using_speedangle','estimated_woba_using_speedangle',
          'estimated_slg_using_speedangle','bat_speed','play_id','video_url']


def load_sources():
    root = settings.data_dir / 'venues'
    pointer_path = root / 'current.json'
    if not pointer_path.exists():
        raise FileNotFoundError('Venue sources have not been collected')
    pointer = json.loads(pointer_path.read_text(encoding='utf-8'))
    return _manifest(str(root / pointer['snapshot_path']), pointer['version'])


@lru_cache(maxsize=2)
def _manifest(path, version):
    manifest = json.loads(open(path, encoding='utf-8').read())
    if manifest['version'] != version:
        raise ValueError('Venue snapshot version mismatch')
    return manifest


def verified_official_point(row, official):
    """A play UUID alone is insufficient when sources have revised records."""
    if not official:
        return None, 'official_point_missing'
    if str(row.get('game_date',''))[:10] != official.get('game_date') or row.get('events') != official.get('events'):
        return None, 'official_identity_mismatch'
    for key in ['hc_x','hc_y']:
        a,b=row.get(key),official.get(key)
        if a is None or b is None or not math.isfinite(float(a)) or not math.isfinite(float(b)) or abs(float(a)-float(b)) > .011:
            return None, 'official_raw_coordinate_mismatch'
    for key, source_key in [('balls','pre_ball_count'),('strikes','pre_strike_count')]:
        if official.get(source_key) is not None and row.get(key) is not None and int(row[key]) != int(official[source_key]):
            return None, 'official_count_mismatch'
    x,y=official.get('hc_x_ft'),official.get('hc_y_ft')
    if x is None or y is None or not math.isfinite(float(x)) or not math.isfinite(float(y)):
        return None, 'official_feet_missing'
    return (float(x),float(y)), None


def get_batter_spray(year, batter_id):
    source=load_sources();db=get_season_duckdb_path(year,settings.data_dir);direction=direction_path(year)
    if not db.exists():
        raise FileNotFoundError(f'No pitch source for {year}')
    signature=tuple((str(path),path.stat().st_mtime_ns,path.stat().st_size) if path.exists() else (str(path),0,0)
                    for path in [db,db.with_suffix(db.suffix+'.wal'),direction,player_source_path(batter_id),
                                 settings.data_dir/'Batter/spray'/f'{year}.status.json',settings.data_dir/'venues/last_attempt.json'])
    with _LOCKS[hash((year,batter_id)) % len(_LOCKS)]:
        result = json.loads(_spray_json(year,batter_id,source['version'],signature))
    current=load_sources()
    now=tuple((name,Path(name).stat().st_mtime_ns,Path(name).stat().st_size) if Path(name).exists() else (name,0,0) for name,_,_ in signature)
    if current['version']!=source['version'] or now!=signature:
        raise RuntimeError('Spray inputs changed during request; retry')
    return result


@lru_cache(maxsize=32)
def _spray_json(year,batter_id,source_version,signature):
    source=load_sources()
    if source['version'] != source_version:
        raise RuntimeError('Venue sources changed during request; retry')
    cache=settings.data_dir/'Batter/spray/cache'/str(year)/f'{batter_id}.json'
    try:cached=read_json(cache)
    except (OSError,ValueError,TypeError):cached={}
    if not isinstance(cached,dict):cached={}
    if cached.get('builder')==BUILDER and cached.get('source_version')==source_version and cached.get('signature')==[list(s) for s in signature]:
        return json.dumps(cached['payload'],ensure_ascii=False,allow_nan=False)
    db=get_season_duckdb_path(year,settings.data_dir)
    with duckdb.connect(str(db),read_only=True) as conn:
        table=resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
        if not table:
            raise FileNotFoundError(f'No pitch table for {year}')
        cols={r[1] for r in conn.execute(f"PRAGMA table_info('{table}')").fetchall()}
        selected=','.join(f'"{key}"' if key in cols else f'NULL AS "{key}"' for key in FIELDS)
        frame=conn.execute(f"""SELECT {selected} FROM {table} WHERE game_type='R' AND batter=?
              AND description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})
              QUALIFY row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number,batter)=1
              ORDER BY game_date,game_pk,at_bat_number,pitch_number""",[batter_id]).fetchdf()
    frame=attach_directions(frame,year)
    frame['game_date']=pd.to_datetime(frame.game_date,errors='coerce').dt.strftime('%Y-%m-%d')
    records=frame.astype(object).where(pd.notna(frame),None).to_dict('records')
    season=source['years'].get(str(year),{})
    games=season.get('games',{})
    official=read_player_source(batter_id) or source['official_spray'].get(str(batter_id))
    points={str(row['play_id']):row for row in official['rows'] if int(row['year'])==year} if official else {}
    reasons={};venues={};home_counts={};raw_xy=0;physical=0;venue_count=0;video_count=0
    for row in records:
        key=str(row.get('play_id') or '')
        if row.get('video_url') is None and key:
            row['video_url']='https://baseballsavant.mlb.com/sporty-videos?playId='+key
        if row.get('video_url'):
            video_count+=1
        raw_xy+=int(all(row[k] is not None and math.isfinite(float(row[k])) for k in ['hc_x','hc_y']))
        row['selected_key']='-'.join(str(int(row[k])) for k in ['game_pk','at_bat_number','pitch_number','batter'])
        game=games.get(str(int(row['game_pk'])),{})
        row['venue_id']=game.get('venue_id');row['venue_name']=game.get('venue_name') if row['venue_id'] else None
        if row['venue_id']:
            venue_count+=1;venues[row['venue_id']]=row['venue_name']
            if row.get('inning_topbot')=='Bot':home_counts[row['venue_id']]=home_counts.get(row['venue_id'],0)+1
        xy,reason=verified_official_point(row,points.get(key))
        row['x_ft'],row['y_ft']=xy if xy else (None,None)
        row['coordinate_state']=reason or 'official_feet'
        physical+=int(xy is not None)
        if reason:reasons[reason]=reasons.get(reason,0)+1
    pilot=source['pilot_outline']
    enabled=year in pilot['valid_years']
    geometries=source.get('geometries',{}).get(str(year),[])
    if geometries:
        enabled=any(g['venue_id']==31 and g['enabled'] for g in geometries)
    dimensions=next((d for d in season.get('dimensions',[]) if d['venue_id']==31),None)
    source_attempt=read_json(settings.data_dir/'venues/last_attempt.json')
    spray_attempt=read_json(settings.data_dir/'Batter/spray'/f'{year}.status.json')
    failed_players={r['player_id'] for r in spray_attempt.get('failures',[])}
    payload=dict(schema=SCHEMA,version=sha256(repr((BUILDER,source_version,year,batter_id,signature)).encode()).hexdigest(),
                 year=year,batter_id=batter_id,data_through=max((r['game_date'] for r in records if r['game_date']),default=None),
                 rows=records,coverage=dict(bbe=len(records),raw_xy=raw_xy,official_feet=physical,
                     actual_venue=venue_count,video_identity=video_count,coordinate_missing_reasons=reasons,
                     official_player_snapshot=official is not None),
                 venues=[dict(venue_id=k,name=v) for k,v in sorted(venues.items())],
                 geometries=geometries,default_venue_id=max(home_counts,key=home_counts.get) if home_counts else None,
                 source_state=dict(venues='stale' if source_attempt.get('status') in ['stale','failed'] else 'available',
                     points='stale' if official and batter_id in failed_players else 'available' if official else 'unavailable',
                     fetched_at=official['source']['fetched_at'] if official else None,source_through=None),
                 pilot=dict(venue_id=31,name='PNC Park',enabled=enabled,outline_path=pilot['path'] if enabled else None,
                     units='feet',geometry_year=2026,source_url=pilot['source']['url'],dimensions=dimensions,
                     geometry_state='source_pilot_pending_user_alignment' if enabled else 'historical_geometry_unverified'),
                 calibration=dict(source='official full_spray hc_x_ft/hc_y_ft',legacy_affine='rejected',
                     home=[0,0],basepath_ft=90,direction_lines='reference_only_not_official_classification'),
                 warnings=['僅繪製同事件驗證相符的官方英尺圖點；缺座標的球保留在總數及明細中。',
                           '實際球場模式只呈現該場發生的球；官方示意輪廓不等同通過精準核對或歷史配置認證。缺示意來源才用通用圖。整季模式不套用主場圍牆。',
                           '方向線為視覺參考，官方逐球方向標籤優先；HR距離為預估距離，不當作落點半徑。',
                           '球場來源輪廓不是地籍測量，左右中外野gap標籤位置尚未認證。畫面對位仍待人工。'],
                 sources=dict(manifest=source_version,dimensions_url=season.get('sources',{}).get('dimensions',{}).get('url'),
                              schedule_url=season.get('sources',{}).get('schedule',{}).get('url'),
                              official_spray=official['source'] if official else None))
    encoded=json.dumps(payload,ensure_ascii=False,allow_nan=False,default=lambda value:value.item())
    write_derived_cache(cache,dict(builder=BUILDER,source_version=source_version,signature=signature,payload=json.loads(encoded)))
    return encoded
