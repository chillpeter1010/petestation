"""C1 explicit one-year collection; not a scheduler or automatic historical backfill."""
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.services.batter_supplement_source_service import refresh_supplement_source,read_supplement_source
from app.services.batter_regression_service import get_batter_regression
from app.services.pipeline_reliability_service import write_json_atomic,utc_now

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,required=True)
    args=parser.parse_args()
    results=[]
    for kind in ['bat_tracking','batted_ball']:
        result=refresh_supplement_source(kind,args.year);results.append(result)
        print(json.dumps(result),flush=True)
    local=get_batter_regression(args.year)
    local_ids={r.player_id for r in local.rows}
    audit=dict(generated_at=utc_now(),year=args.year,collection=results,sources={},admission='C1 collection only; not yet wired into UI/Regression')
    for kind in ['bat_tracking','batted_ball']:
        source=read_supplement_source(kind,args.year)
        ids={r['player_id'] for r in source['rows']}
        audit['sources'][kind]=dict(rows=len(ids),matched_local=len(ids&local_ids),official_only=sorted(ids-local_ids),
            local_only=sorted(local_ids-ids),source_through=source['source_through'],year_evidence=source['year_evidence'],
            field_nonnull={key:sum(r['values'][key] is not None for r in source['rows']) for key in source['fields']},
            henry_davis=next((r for r in source['rows'] if r['player_id']==680779),None))
    audit['year_coverage']={}
    for year in range(2021,2027):
        audit['year_coverage'][str(year)]={}
        for kind in ['bat_tracking','batted_ball']:
            collected=read_supplement_source(kind,year)
            audit['year_coverage'][str(year)][kind]=dict(
                status=collected['collection_state']['status'] if collected else 'unavailable' if kind=='bat_tracking' and year<2023 else 'not_collected',
                rows=len(collected['rows']) if collected else 0,
                note='Bat tracking starts in second half2023; no invented2021/2022 values' if kind=='bat_tracking' and year<=2023 else 'Only explicitly requested year collected')
    write_json_atomic(ROOT/'data/sample'/f'petehub_batter_c1_sources_{args.year}_v1.json',audit)
    print('C1 source audit written',flush=True)
