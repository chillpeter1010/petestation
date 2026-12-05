"""Classify catalog concepts by event support, separately from scalar admission.

Reads the accepted2026 persisted dataset; does not scan raw seasons or download.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.core.config import settings
from app.services.pipeline_reliability_service import utc_now,write_json_atomic

if __name__=='__main__':
    dataset=json.loads((settings.data_dir/'Batter/regression_cache/2026.json').read_text(encoding='utf-8'))['dataset']
    groups=defaultdict(list)
    for metric in dataset['metrics']:
        key=metric['key']
        available=any(row['values'][key]['status']=='available' for row in dataset['rows'])
        if key=='age':
            category='background_metadata'
        elif key.startswith('zone_cell_'):
            category='event_based_spatial_not_season_scalar'
        elif key in {'season_bat_speed','bat_speed_delta'}:
            category='event_based_alias_or_conditioned_scope'
        elif available:
            category='event_recomputable_active' if metric['source_id'] in {'local','batted_ball'} else 'published_summary_only'
        else:
            category='source_or_denominator_unavailable'
        groups[category].append(dict(key=key,label=metric['label'],published_source=metric['source_id'],
            admitted_in_season_mode=available,unit=metric['unit']))
    counts={key:len(rows) for key,rows in groups.items()}
    result=dict(generated_at=utc_now(),year=2026,dataset_version=dataset['dataset_version'],
        catalog_concepts=len(dataset['metrics']),counts=counts,groups=dict(groups),
        event_based_concepts=sum(value for key,value in counts.items() if key.startswith('event_')),
        summary_only_by_source={source:sum(row['published_source']==source for row in groups['published_summary_only'])
            for source in ['timing','expected','bat_tracking_reference']},
        notes=['Counts are metric concepts, not independent raw columns or measurement coverage for every pitch.',
            'A rate/mean/count can be recomputed on a supported event subset; a single pitch does not have a season rate.',
            'The14 batted-ball concepts can use local types and official per-event direction membership. Published season references stay official; source revisions/missing labels can change parity.',
            'Official season xBA/xSLG/xwOBA are summary-only here. Local per-BBE estimated_* values exist but are not interchangeable with those full-season published values.',
            'All figures refer to the2026 Batter registry, not a completed Pitcher E1 inventory.'])
    assert sum(counts.values())==len(dataset['metrics'])
    write_json_atomic(ROOT/'data/sample/petehub_batter_pitch_grain_2026_v1.json',result)
    print(json.dumps({key:result[key] for key in ['catalog_concepts','event_based_concepts','counts','summary_only_by_source']}))
