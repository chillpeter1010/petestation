import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'backend'))
from app.services.batter_stance_service import publish_stance,refresh_stance
from app.services.pipeline_reliability_service import write_json_atomic,utc_now

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--from-probe',action='store_true');args=parser.parse_args()
    previous=json.loads((ROOT/'data/research/batting_stance_probe/probe_manifest.json').read_text()) if args.from_probe else []
    outputs=[]
    for year in range(2021,2027):
        for hand in ['R','L']:
            if args.from_probe:
                entry=next(r for r in previous if r['year']==year and r['hand']==hand)
                result=publish_stance((ROOT/entry['path']).read_bytes(),year,hand,entry['url'])
            else:result=refresh_stance(year,hand)
            outputs.append(result);print(json.dumps({k:result[k] for k in ['year','pitcher_hand','status','rows','players'] if k in result}),flush=True)
    write_json_atomic(ROOT/'data/sample/petehub_batting_stance_2021_2026_v1.json',dict(generated_at=utc_now(),sources=outputs))
