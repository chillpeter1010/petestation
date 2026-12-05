"""Read-only source audit for the B2 dataset; no browser or visual acceptance."""
from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
from app.services.batter_regression_service import get_batter_regression
from app.services.pipeline_reliability_service import utc_now, write_json_atomic


def main():
    evidence = dict(generated_at=utc_now(), purpose='source_only_audit', visual_acceptance='pending_user', years=[])
    manifest = json.loads((ROOT/'frontend/data/playerHeadshots.json').read_text(encoding='utf-8'))
    evidence['headshots'] = dict(mapped_players=len(manifest['players']), fetched_at=manifest['fetched_at'],
        mlb_shared_placeholder=manifest['mlb_shared_placeholder'], identity_rule=manifest['identity_rule'])
    for year in range(2021, 2027):
        started = time.perf_counter()
        data = get_batter_regression(year)
        cold = time.perf_counter() - started
        availability = {m.key: sum(r.values[m.key].status == 'available' for r in data.rows) for m in data.metrics}
        entry = dict(year=year, dataset_version=data.dataset_version, scope_id=data.scope_id,
            rows=len(data.rows), unique_players=len({r.player_id for r in data.rows}), catalog=len(data.metrics),
            available_axes=sum(n > 0 for n in availability.values()), availability=availability,
            cell_statuses=dict(Counter(c.status for r in data.rows for c in r.values.values())),
            sources={k:v.model_dump(mode='json') for k,v in data.sources.items()}, cold_seconds=round(cold,3))
        if year == 2026:
            started = time.perf_counter()
            again = get_batter_regression(year)
            entry['warm_seconds'] = round(time.perf_counter()-started,3)
            entry['serialized_bytes'] = len(again.model_dump_json().encode('utf-8'))
            qualified = [r for r in data.rows if (r.values['plate_appearances'].value or 0) >= 100]
            entry['qualified_headshot_mapping'] = dict(players=len(qualified), mapped=sum(str(r.player_id) in manifest['players'] for r in qualified))
        evidence['years'].append(entry)
        print(json.dumps({k:entry[k] for k in ['year','rows','catalog','available_axes','cold_seconds']}), flush=True)
    files = ['backend/app/services/batter_regression_service.py','frontend/components/research/RegressionWorkbench.vue',
        'frontend/utils/researchWorkbench.ts','frontend/utils/batterResearchAdapter.ts','frontend/pages/batters/lab/regression.vue',
        'frontend/components/MlbPlayerHeadshot.vue','frontend/utils/playerHeadshots.ts','frontend/data/playerHeadshots.json']
    evidence['code_sha256'] = {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}
    output = ROOT/'data/sample/petehub_batter_regression_v1.json'
    write_json_atomic(output,evidence)
    print(str(output),flush=True)


if __name__ == '__main__':
    main()
