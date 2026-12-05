"""D3/D4 source evidence, coverage and service timings. No browser or visual QA."""
import json
from pathlib import Path
import sys
from time import perf_counter

import duckdb
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path,resolve_pitch_table
from app.services.batter_spray_service import load_sources,get_batter_spray,verified_official_point,_spray_json
from app.services.ballpark_refresh_service import read_player_source,source_targets
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS,sql_values
from app.services.pipeline_reliability_service import write_json_atomic,utc_now


def main():
    year=2026;manifest=load_sources();targets=source_targets(year)
    with duckdb.connect(str(get_season_duckdb_path(year,settings.data_dir)),read_only=True) as conn:
        table=resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
        frame=conn.execute(f"SELECT batter,game_date,events,hc_x,hc_y,balls,strikes,play_id FROM {table} WHERE game_type='R' AND description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) QUALIFY row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number,batter)=1").fetchdf()
    frame['game_date']=pd.to_datetime(frame.game_date).dt.strftime('%Y-%m-%d')
    total=0;matched=0;players=[];reasons={};historical={}
    for index,(pid,group) in enumerate(frame.groupby('batter'),1):
        source=read_player_source(int(pid));official={str(row['play_id']):row for row in source['rows'] if int(row['year'])==year} if source else {}
        for row in (source or {}).get('rows',[]):historical[str(row['year'])]=historical.get(str(row['year']),0)+1
        valid=0
        for row in group.astype(object).where(pd.notna(group),None).to_dict('records'):
            xy,reason=verified_official_point(row,official.get(str(row['play_id'])))
            valid+=int(xy is not None)
            if reason:reasons[reason]=reasons.get(reason,0)+1
        total+=len(group);matched+=valid
        players.append(dict(player_id=int(pid),local_bbe=len(group),verified_points=valid,source_available=source is not None,version=source['version'] if source else None))
        if index%100==0:print(f'Verified {index}/{len(targets)} player event joins',flush=True)
    timings=[]
    for pid in [680779,592450,665742,669257]:
        _spray_json.cache_clear();started=perf_counter();one=get_batter_spray(year,pid);first=perf_counter()-started
        started=perf_counter();two=get_batter_spray(year,pid);warm=perf_counter()-started
        assert one['version']==two['version']
        timings.append(dict(player_id=pid,first_service_s=round(first,4),warm_service_s=round(warm,4),json_bytes=len(json.dumps(one).encode()),coverage=one['coverage']))
        print(f'Service {pid}: first={first:.4f}s warm={warm:.4f}s',flush=True)
    geometries=manifest['geometries'][str(year)]
    homes=[]
    for team in manifest['years'][str(year)]['team_home_coverage']:
        geometry=next((g for g in geometries if g['venue_id']==team['primary_venue_id']),None)
        homes.append(dict(team_id=team['team_id'],venue_id=team['primary_venue_id'],name=team.get('venue_name'),
            enabled=bool(geometry and geometry['enabled']),state=geometry['state'] if geometry else 'source_missing',
            anchor_residuals_ft=geometry.get('anchor_residuals_ft') if geometry else None,manual_acceptance='pending'))
    audit=dict(schema='ballpark_d3_d4_v1',generated_at=utc_now(),year=year,manifest_version=manifest['version'],
        primary_homes=homes,primary_homes_enabled=sum(g['enabled'] for g in homes),source_venue_count=len(geometries),
        targets=len(targets),sources_available=sum(p['source_available'] for p in players),local_bbe=total,verified_points=matched,
        missing_reasons=reasons,players=players,collected_official_points_by_year=historical,
        timings=timings,service_only='Not HTTP latency or browser rendering measurements; first read may hit persistent disk cache.',
        historical_geometry='2021-2025 use generic reference; no year-specific official outline evidence acquired.',
        manual_acceptance='pending; source checks cannot certify visual alignment or interaction')
    path=settings.data_dir/'sample/petehub_ballpark_d3_d4_v1.json';write_json_atomic(path,audit)
    print(f'Saved {path}; {matched}/{total} points, {sum(g["enabled"] for g in homes)}/30 primary home outlines',flush=True)


if __name__=='__main__':main()
