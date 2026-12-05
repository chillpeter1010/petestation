"""D1 source-only coverage and D2 coordinate/anchor evidence; no browser."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.repositories.pitch_repository import available_db_years, get_season_duckdb_path, resolve_pitch_table
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, sql_values


def load_manifest():
    root = settings.data_dir / 'venues'
    pointer = json.loads((root / 'current.json').read_text(encoding='utf-8'))
    return json.loads((root / pointer['snapshot_path']).read_text(encoding='utf-8'))


def wall_anchors(path):
    # Source outer-wall section is a sequence of explicit M/L vertices.
    points = [(float(x), float(y)) for x, y in re.findall(r'[ML](-?[\d.]+)[ ,]+(-?[\d.]+)', path)]
    result = []
    cross = lambda a, b: a[0] * b[1] - a[1] * b[0]
    for key, angle in [('lf_line', -45), ('lf_gap', -22.5), ('cf', 0), ('rf_gap', 22.5), ('rf_line', 45)]:
        ray = (math.sin(math.radians(angle)), math.cos(math.radians(angle)))
        hits = []
        for p, q in zip(points, points[1:]):
            segment = (q[0] - p[0], q[1] - p[1]);denominator = cross(ray, segment)
            if abs(denominator) < 1e-9:
                continue
            radius, fraction = cross(p, segment) / denominator, cross(p, ray) / denominator
            if radius > 0 and -1e-8 <= fraction <= 1+1e-8:
                hits.append(radius)
        if not hits:
            raise ValueError(f'No outline intersection for {key}')
        radius = max(hits)
        result.append(dict(key=key, angle_deg=angle, x_ft=ray[0]*radius, y_ft=ray[1]*radius, outline_distance_ft=radius))
    return result


def main():
    manifest = load_manifest();years = []
    for year in sorted(available_db_years(settings.data_dir)):
        if str(year) not in manifest['years']:
            continue
        with duckdb.connect(str(get_season_duckdb_path(year, settings.data_dir)), read_only=True) as conn:
            table = resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
            cols = {r[1] for r in conn.execute(f"PRAGMA table_info('{table}')").fetchall()}
            video = "(play_id IS NOT NULL AND trim(CAST(play_id AS VARCHAR)) NOT IN ('','nan','None'))" if 'play_id' in cols else 'FALSE'
            mapping = manifest['years'][str(year)]['games']
            conn.register('venue_map', pd.DataFrame([dict(game_pk=int(k), venue_id=v['venue_id']) for k, v in mapping.items()]))
            sql = f"""WITH raw AS (SELECT *, row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number,batter) rn
                 FROM {table} WHERE game_type='R' AND description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})),
                 bbe AS (SELECT * FROM raw WHERE rn=1)
                 SELECT count(*) bbe, count(*) FILTER(WHERE hc_x IS NOT NULL AND hc_y IS NOT NULL AND isfinite(hc_x) AND isfinite(hc_y)) raw_xy,
                        count(*) FILTER(WHERE {video}) play_id, count(*) FILTER(WHERE v.venue_id IS NOT NULL) actual_venue,
                        count(DISTINCT b.game_pk) games FROM bbe b LEFT JOIN venue_map v USING(game_pk)"""
            metrics = dict(zip(['bbe','raw_xy','play_id','actual_venue','games'], conn.execute(sql).fetchone()))
            missing_games = conn.execute(f"SELECT DISTINCT p.game_pk FROM {table} p LEFT JOIN venue_map v USING(game_pk) WHERE p.game_type='R' AND v.venue_id IS NULL").fetchall()
        source = manifest['years'][str(year)]
        years.append(dict(year=year, **metrics, primary_teams=len(source['team_home_coverage']),
                          dimensions_venues=len(source['dimensions']), actual_schedule_venues=len({g['venue_id'] for g in source['games'].values() if g['venue_id']}),
                          missing_venue_game_ids=[r[0] for r in missing_games],
                          missing_venue_reason='official_schedule_conflicting_venues_for_resumed_game' if missing_games else None,
                          source_has_play_id='play_id' in cols, source_has_video_url='video_url' in cols,
                          source_has_raw_xy={'hc_x','hc_y'}.issubset(cols),
                          special_venue_dimension_gaps=source['unmapped_dimension_venues']))
        print(f'{year}: BBE={metrics["bbe"]}, XY={metrics["raw_xy"]}, play_id={metrics["play_id"]}, venue={metrics["actual_venue"]}', flush=True)
    anchors = wall_anchors(manifest['pilot_outline']['path'])
    dimensions = next(r for r in manifest['years']['2026']['dimensions'] if r['venue_id']==31)
    for anchor in anchors:
        anchor['savant_distance_ft'] = dimensions['distance_'+anchor['key']]
        anchor['residual_ft'] = anchor['outline_distance_ft'] - anchor['savant_distance_ft']
        anchor['height_ft'] = dimensions['height_'+anchor['key']]
        anchor['comparison_status'] = ('angle_not_specified_by_dimensions_source_diagnostic_only'
                                       if anchor['key'].endswith('gap') else 'direct_lf_cf_rf_anchor_check')
    # Measure, then explicitly reject legacy-coordinate affine equivalence.
    from app.services.batter_pitch_dataset_service import get_batter_pitch_dataset
    dataset = get_batter_pitch_dataset(2026, 680779)
    local = {row[dataset['columns'].index('play_id')]: dict(zip(dataset['columns'],row)) for row in dataset['rows']}
    joined = [(local[row['play_id']],row) for row in manifest['official_spray']['680779']['rows'] if row['year']=='2026' and row['play_id'] in local]
    # Raw hc values are loaded directly because the accepted Zone dataset omits them.
    with duckdb.connect(str(get_season_duckdb_path(2026,settings.data_dir)),read_only=True) as conn:
        table=resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
        legacy={r[0]:r[1:] for r in conn.execute(f"SELECT play_id,hc_x,hc_y FROM {table} WHERE batter=680779 AND game_type='R' AND hc_x IS NOT NULL AND hc_y IS NOT NULL").fetchall()}
    pairs=np.array([(*legacy[row['play_id']],row['hc_x_ft'],row['hc_y_ft']) for _,row in joined if row['play_id'] in legacy],dtype=float)
    x=np.column_stack((pairs[:,:2],np.ones(len(pairs))));fit=np.linalg.lstsq(x,pairs[:,2:],rcond=None)[0]
    residual=x@fit-pairs[:,2:]
    from app.services.batter_spray_service import get_batter_spray
    validated=get_batter_spray(2026,680779)
    pnc=[row for row in validated['rows'] if row['venue_id']==31]
    audit=dict(schema='ballpark_audit_v1',manifest_version=manifest['version'],years=years,anchor_checks=anchors,
               pilot=dict(year=2026,batter_id=680779,bbe=validated['coverage']['bbe'],official_feet_joined=len(joined),
                          validated_coverage=validated['coverage'],pnc_bbe=len(pnc),
                          pnc_official_feet=sum(row['x_ft'] is not None for row in pnc),
                          coordinate_source='official full_spray hc_x_ft/hc_y_ft joined by validated play_id',
                          legacy_affine=dict(status='rejected',pairs=len(pairs),rmse_ft=float(np.sqrt((residual**2).mean())),
                                             max_abs_error_ft=float(np.abs(residual).max())),
                          enabled_geometry_years=[2026],
                          direction_lines='visual reference only; official event labels are authoritative'),
               outline_anchor_tolerance_ft=1.0,
               direct_anchor_checks_pass=all(abs(a['residual_ft'])<1 for a in anchors if not a['key'].endswith('gap')),
               gap_note='±22.5deg rays are diagnostic only. Source does not specify the LF/RF gap measurement angles; differences are not silently warped away.',
               manual_acceptance='pending; source checks do not certify alignment or interactions')
    path=settings.data_dir/'sample/petehub_ballpark_d1_d2_v1.json'
    path.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Saved',path,flush=True)


if __name__=='__main__':
    main()
