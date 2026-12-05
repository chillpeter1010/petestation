import sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'backend'))
from app.services.batter_swing_path_source_service import collect
from app.services.pipeline_reliability_service import write_json_atomic,utc_now
if __name__=='__main__':
    results=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(lambda job:collect(*job),[(y,h) for y in range(2021,2027) for h in ['R','L']]):
            results.append(result);print(json.dumps({k:result[k] for k in ['year','pitcher_hand','status','rows','players']}),flush=True)
    write_json_atomic(ROOT/'data/sample/petehub_swing_path_2021_2026_v1.json',dict(generated_at=utc_now(),sources=results))
