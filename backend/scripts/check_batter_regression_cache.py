"""One-season cache measurement; no browser or multi-year rebuild."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'backend'))
from app.services.batter_regression_service import get_batter_regression, _build_cached, dataset_cache_path
from app.services.pipeline_reliability_service import write_json_atomic, utc_now

if __name__ == '__main__':
    year = int(sys.argv[1]) if len(sys.argv)>1 else 2026
    print(f'Preparing {year} persisted aggregate (one season only)',flush=True)
    started=time.perf_counter()
    data=get_batter_regression(year)
    build=round(time.perf_counter()-started,3)
    _build_cached.cache_clear()
    started=time.perf_counter()
    persisted=get_batter_regression(year)
    disk=round(time.perf_counter()-started,3)
    result=dict(generated_at=utc_now(),year=year,prepare_seconds=build,disk_load_seconds=disk,
        rows=len(data.rows),catalog=len(data.metrics),dataset_version=data.dataset_version,
        same_version_after_memory_clear=data.dataset_version==persisted.dataset_version,
        available_axes=sum(any(r.values[m.key].status=='available' for r in data.rows) for m in data.metrics),
        cache_path=str(dataset_cache_path(year)),visual_acceptance='pending_user')
    write_json_atomic(ROOT/'data/sample/petehub_batter_regression_cache_v1.json',result)
    print(json.dumps(result),flush=True)
