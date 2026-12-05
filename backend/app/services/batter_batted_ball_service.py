"""C2 shared all-BBE accounting; official direction reference remains separate from hc research bins."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock

import duckdb
import numpy as np

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path,resolve_pitch_table
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS,sql_values
from app.services.batter_supplement_source_service import read_supplement_source,source_directory,BATTED_RATES

METRICS=[key.replace('_rate','_pct') for key in BATTED_RATES]
TYPES={'gb':'ground_ball','fb':'fly_ball','ld':'line_drive','pu':'popup'}
_CACHE_LOCK=Lock()


def local_bbe_summary(frame):
    """Input is deduplicated regular-season fair BBE. All rates retain ALL-BBE denominators."""
    data=frame.copy()
    angle=np.degrees(np.arctan2(data.hc_x-125.42,198.27-data.hc_y))
    relative=angle.where(data.stand.eq('R'),-angle)
    known=data.hc_x.notna() & data.hc_y.notna() & data.stand.isin(['L','R'])
    data['_direction']=np.where(relative < -15,'pull',np.where(relative > 15,'oppo','straight'))
    data.loc[~known,'_direction']=None
    rows={}
    for player,group in data.groupby('batter'):
        n=len(group)
        counts={key:int(group.bb_type.eq(value).sum()) for key,value in TYPES.items()}
        counts['air']=counts['fb']+counts['ld']+counts['pu']
        directions={key:int(group._direction.eq(key).sum()) for key in ['pull','straight','oppo']}
        for direction in ['pull','straight','oppo']:
            for kind in ['gb','air']:
                type_mask=group.bb_type.eq('ground_ball') if kind=='gb' else group.bb_type.isin(['fly_ball','line_drive','popup'])
                directions[f'{direction}_{kind}']=int((group._direction.eq(direction)&type_mask).sum())
        rows[int(player)]=dict(bbe=n,counts=counts,local_values={f'{key}_pct':value/n*100 for key,value in counts.items()},
            classified_bbe=sum(counts[k] for k in TYPES),xy_stand_bbe=int(group._direction.notna().sum()),
            research_direction_values={f'{key}_pct':value/n*100 for key,value in directions.items()})
    return rows


def batted_ball_signature(year):
    db=get_season_duckdb_path(year,settings.data_dir)
    folder=source_directory('batted_ball',year)
    pointer=folder/'current.json'
    snapshot=Path(json.loads(pointer.read_text(encoding='utf-8'))['snapshot_path']) if pointer.exists() else pointer
    paths=[db,db.with_suffix(db.suffix+'.wal'),pointer,folder/'last_attempt.json',snapshot,Path(__file__)]
    return tuple((str(p.resolve()),p.stat().st_mtime_ns,p.stat().st_size) if p.exists() else (str(p.resolve()),0,0) for p in paths)


def get_batted_ball_dataset(year):
    signature=batted_ball_signature(year)
    with _CACHE_LOCK:result=_dataset(year,signature)
    if batted_ball_signature(year)!=signature:
        raise RuntimeError('BBE source changed during aggregation; retry')
    return result


@lru_cache(maxsize=3)
def _dataset(year,signature):
    from app.services.ballpark_refresh_service import write_derived_cache
    path=settings.data_dir/'Batter/batted_ball_cache'/f'{year}.json'
    try:
        cached=json.loads(path.read_text(encoding='utf-8'))
        if cached['signature']==[list(s) for s in signature]:return cached['dataset']
    except (OSError,ValueError,KeyError,TypeError):pass
    result=_compute_dataset(year,signature)
    if batted_ball_signature(year)!=signature:raise RuntimeError('BBE inputs changed during cache build; retry')
    write_derived_cache(path,dict(signature=signature,dataset=result))
    return result


def _compute_dataset(year,signature):
    with duckdb.connect(signature[0][0],read_only=True) as conn:
        table=resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
        frame=conn.execute(f"""SELECT batter,game_pk,at_bat_number,pitch_number,bb_type,hc_x,hc_y,stand FROM {table}
            WHERE game_type='R' AND batter IS NOT NULL AND description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})
            QUALIFY row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number ORDER BY batter)=1""").fetchdf()
    local=local_bbe_summary(frame)
    source=read_supplement_source('batted_ball',year)
    official={r['player_id']:r for r in source['rows']} if source else {}
    # Reuse player identity/PA from the existing season reader, no duplicate actual-stat formulas.
    from app.services.batter_service import list_batter_leaderboard
    players=list_batter_leaderboard(year)
    rows=[]
    mismatches=[]
    for player in players:
        pid=player['player_id']; own=local.get(pid); reference=official.get(pid)
        if own is None: continue
        values={key:None for key in METRICS}
        if reference:
            values.update({key.replace('_rate','_pct'):value*100 if value is not None else None
                for key,value in reference['values'].items() if key in BATTED_RATES})
            bbe=int(reference['values']['bbe']);origin='official_summary'
            if bbe!=own['bbe']:mismatches.append(dict(player_id=pid,local_bbe=own['bbe'],official_bbe=bbe))
        else:
            # Publish only known local type counts; do not release uncalibrated hc direction bins.
            if own['classified_bbe']==own['bbe']:
                values.update(own['local_values'])
            bbe=own['bbe'];origin='local_types_only'
        rows.append(dict(player_id=pid,name=player['name'],team=player['team'],year=year,
            plate_appearances=player['plate_appearances'],bbe=bbe,source=origin,values=values,**{'local':own}))
    return dict(year=year,version=hashlib.sha256(json.dumps(signature).encode()).hexdigest(),metrics=METRICS,rows=rows,
        source=dict(snapshot_id=source['snapshot_id'],source_url=source['source_url'],fetched_at=source['fetched_at'],
            source_through=source['source_through'],state=source['collection_state']['status']) if source else None,
        audit=dict(local_players=len(local),official_players=len(official),bbe_mismatches=mismatches,
            event_identity_fields=['game_pk','at_bat_number','pitch_number'],venue_mapping='Resolve actual game venue in D1; never infer from team',
            local_direction_formula='atan2(hc_x-125.42,198.27-hc_y), mirrored by pitch stand; ±15deg candidate only',
            local_direction_status='research_only_not_calibrated'),
        warnings=['All percentages use ALL BBE, including Pull AIR%; not AIR-only.',
            'Direction columns use official season summary; local hc direction bins are research-only and not released as equivalent.',
            'Team/search filter players; transferred players retain combined season values. Source revisions may differ from local BBE.'])
