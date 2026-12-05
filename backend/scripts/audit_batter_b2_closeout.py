"""Current-year B2 admission and source-to-registry inventory; no downloads or six-year scans."""
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.core.config import settings
from app.services.batter_regression_service import get_batter_regression,SEASON_AXES,DEFERRED_AXES,EXTRA_AXES,EVENT_RATES,BAT_REFERENCE_FIELDS
from app.services.batter_metric_inventory import metric_catalog
from app.services.batter_supplement_source_service import read_supplement_source
from app.services.batter_swing_path_source_service import path as swing_path
from app.services.pipeline_reliability_service import write_json_atomic,utc_now

# Conceptual relationships only. These exports have their own grouped scope and
# support; matching a name is not permission to replace a local season metric.
SWING_PATH_MAPPING={
    'avg_bat_speed':('avg_bat_speed','mph','Related competitive-swing concept; official support and local cutoff differ'),
    'swing_tilt':('avg_swing_path_tilt','deg','Grouped official mean; measurement support/weighting must be admitted'),
    'attack_angle':('avg_attack_angle','deg','Grouped official mean; do not mix with unfiltered local observations'),
    'attack_direction':('avg_attack_direction','deg','Signed degrees; grouped official population is separate from local season'),
    'ideal_attack_angle_rate':('ideal_attack_angle_pct','fraction_1 -> percent_100','Convert once; verify metric-specific support before weighting; competitive_swings is not a universal denominator'),
    'avg_intercept_y_vs_plate':(None,'in','New plate-relative intercept concept; origin/reference definition required'),
    'avg_intercept_y_vs_batter':('avg_intercept_y','in','Related candidate only; verify batter-reference origin/sign before aliasing'),
    'avg_batter_y_position':(None,'in','New stance-depth concept; not defensive positioning'),
    'avg_batter_x_position':(None,'in','New distance-off-plate concept; not defensive positioning'),
    'competitive_swings':(None,'count','Source support counter, distinct from all swings and Timing n_swings'),
}


if __name__=='__main__':
    print('Preparing current2026 B2 admission snapshot',flush=True)
    dataset=get_batter_regression(2026)
    definitions={m.key:m for m in dataset.metrics}
    coverage={m.key:dict(Counter(r.values[m.key].status for r in dataset.rows)) for m in dataset.metrics}
    available=[key for key,counts in coverage.items() if counts.get('available',0)]
    bat=read_supplement_source('bat_tracking',2026)
    source_coverage=[]
    for year in range(2021,2027):
        for hand in ['R','L']:
            csv=swing_path(year,hand)
            meta=csv.with_suffix('.meta.json')
            raw=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
            source_coverage.append(dict(year=year,hand=hand,path=str(csv),exists=csv.exists(),
                status=raw.get('status','not_collected'),rows=raw.get('rows'),
                note='Metadata inspection only; no historical raw scan or download'))
    catalog=metric_catalog()
    added=EXTRA_AXES|EVENT_RATES|set(BAT_REFERENCE_FIELDS)
    inventory=dict(version='batter_metric_inventory_v3_admission',generated_at=utc_now(),year=2026,
        dataset_version=dataset.dataset_version,rows=len(dataset.rows),catalog_concepts=len(definitions),
        available_axes=len(available),unavailable={key:dict(coverage=coverage[key],
            reason=next((r.values[key].reason for r in dataset.rows if r.values[key].reason),None))
            for key in definitions if key not in available},
        original_eight=dict(admitted=sorted(SEASON_AXES),explicit_deferred=DEFERRED_AXES),
        newly_admitted=sorted(added),
        metrics=[dict(entry,regression_2026_status=coverage[entry['key']],
            current_admission='available' if entry['key'] in available else
                next(r.values[entry['key']].status for r in dataset.rows)) for entry in catalog],
        bat_tracking_reference=dict(snapshot_id=bat['snapshot_id'],state=bat['collection_state']['status'],
            fields=bat['fields'],admission='Reference collected; not all fields mapped to Regression') if bat else None,
        swing_path_mapping=[dict(source_field=key,related_canonical_key=value[0],scale=value[1],
            admission='not_admitted_from_grouped_source',reason=value[2],
            identity=['year','pitcher_hand','player_id','batter_side','pitch_type']) for key,value in SWING_PATH_MAPPING.items()],
        swing_path_coverage=source_coverage,
        notes=['Catalog concepts are not all independent scalar axes.',
            'Matching source fields does not license mixing populations or averaging grouped means without support.',
            'Source collection state, metric admission and user UI acceptance are separate.',
            'Static catalog state describes a declaration; current_admission and regression_2026_status govern current-year availability.'])
    write_json_atomic(ROOT/'data/research/batter_metric_inventory_v3/catalog_admission_2026.json',inventory)
    davis=next(r for r in dataset.rows if r.player_id==680779)
    sample=dict(generated_at=inventory['generated_at'],year=2026,dataset_version=dataset.dataset_version,
        rows=len(dataset.rows),catalog_concepts=len(definitions),available_axes=len(available),
        original_eight=inventory['original_eight'],newly_admitted=sorted(added),
        henry_davis={key:davis.values[key].model_dump() for key in sorted(added|SEASON_AXES|set(DEFERRED_AXES))},
        unavailable=inventory['unavailable'],inventory_path='data/research/batter_metric_inventory_v3/catalog_admission_2026.json')
    write_json_atomic(ROOT/'data/sample/petehub_batter_b2_available_2026_v1.json',sample)
    print(json.dumps({key:sample[key] for key in ['rows','catalog_concepts','available_axes','henry_davis']}),flush=True)
