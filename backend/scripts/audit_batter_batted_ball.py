import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'backend'))
from app.services.batter_batted_ball_service import get_batted_ball_dataset
from app.services.pipeline_reliability_service import write_json_atomic,utc_now

if __name__=='__main__':
    data=get_batted_ball_dataset(2026)
    differences={}
    for key in ['gb_pct','air_pct','fb_pct','ld_pct','pu_pct']:
        deltas=[abs(r['values'][key]-r['local']['local_values'][key]) for r in data['rows'] if r['source']=='official_summary' and r['values'][key] is not None]
        differences[key]=dict(n=len(deltas),exact=sum(d<1e-8 for d in deltas),maximum_percentage_points=max(deltas,default=0))
    davis=next(r for r in data['rows'] if r['player_id']==680779)
    evidence=dict(generated_at=utc_now(),year=2026,version=data['version'],rows=len(data['rows']),source=data['source'],
        audit=data['audit'],type_parity=differences,henry_davis=davis,
        direction_release='official summary only; candidate hc bins failed Davis parity, not tuned to one player')
    write_json_atomic(ROOT/'data/sample/petehub_batter_c2_batted_ball_2026_v1.json',evidence)
    print({key:evidence[key] for key in ['rows','type_parity','direction_release']},flush=True)
