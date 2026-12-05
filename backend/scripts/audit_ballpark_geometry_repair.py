"""Inventory source-checked, user-approved reference, and missing venue shapes."""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.services.batter_spray_service import load_sources,get_batter_spray
from app.services.pipeline_reliability_service import utc_now,write_json_atomic


def main():
    manifest=load_sources();years={}
    for year,rows in sorted(manifest['geometries'].items()):
        season=manifest['years'][year];actual={g['venue_id'] for g in season['games'].values() if g.get('venue_id')}
        primary={t['primary_venue_id'] for t in season['team_home_coverage']}
        entries=[]
        for row in rows:
            entry={key:row.get(key) for key in ['venue_id','name','state','source_family','anchor_residuals_ft','reference_max_anchor_error_ft','reference_scope']}
            entry.update(primary_home=row['venue_id'] in primary,actual_schedule_venue=row['venue_id'] in actual,
                display='source_checked' if row['enabled'] else 'official_reference' if row['reference_outline_path'] else 'generic',manual_acceptance='pending')
            entries.append(entry)
        years[year]=dict(entries=entries,source_checked=sum(r['display']=='source_checked' for r in entries),
            official_reference=sum(r['display']=='official_reference' for r in entries),
            generic_actual=[r for r in entries if r['display']=='generic' and r['actual_schedule_venue']],
            primary_generic=[r for r in entries if r['display']=='generic' and r['primary_home']])
    # Geometry publication must not change any player's event selection or points.
    parity=[]
    for pid in [680779,592450]:
        cache=settings.data_dir/'Batter/spray/cache/2026'/f'{pid}.json'
        prior=json.loads(cache.read_text(encoding='utf-8'))['payload'] if cache.exists() else None
        current=get_batter_spray(2026,pid)
        digest=lambda p:sha256(json.dumps([(r['selected_key'],r['venue_id'],r['x_ft'],r['y_ft']) for r in p['rows']],sort_keys=True).encode()).hexdigest()
        if prior:assert digest(prior)==digest(current),'Geometry update changed event coordinates'
        parity.append(dict(player_id=pid,event_coordinate_sha256=digest(current),unchanged_from_prior_cache=prior is not None,coverage=current['coverage']))
    payload=dict(schema='ballpark_geometry_repair_v1',generated_at=utc_now(),manifest_version=manifest['version'],
        source=manifest['geometry_page_source'],years=years,point_parity=parity,
        policy='User approved official artwork with explicit error/uncalibrated labels; original strict1ft gate remains unchanged.',
        transform='Stadium SVG uses explicit official aZ transform; not a transform of legacy hc hit data.',
        error_definition='Maximum absolute residual across LF/CF/RF anchors only; not an all-wall accuracy bound.',
        previous_point_coverage_evidence='data/sample/petehub_ballpark_d3_d4_v1.json',manual_acceptance='pending')
    target=settings.data_dir/'sample/petehub_ballpark_geometry_repair_v1.json';write_json_atomic(target,payload)
    print('Saved',target,flush=True)
    for year,result in years.items():print(year,'checked',result['source_checked'],'reference',result['official_reference'],'generic_actual',len(result['generic_actual']),flush=True)


if __name__=='__main__':main()
