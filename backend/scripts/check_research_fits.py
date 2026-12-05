"""Actual role-specific frozen-case fit checks; no browser or model publication."""
import argparse,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.api.schemas.research_models import ModelFitRequest
from app.services.research_model_service import get_dataset,fit_model
from app.services.research_model_worker import atomic

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--role',required=True,choices=['batter','pitcher']);args=parser.parse_args()
    start=time.perf_counter();dataset=get_dataset(args.role,2026)
    feature_keys=['avg_ev','avg_velocity'] if args.role=='pitcher' else ['avg_ev','whiff_rate']
    directory=Path(__file__).resolve().parents[2]/'data/research/research_workbench_eg_v1/fits';directory.mkdir(exist_ok=True)
    summary=[]
    for method in ['ols','ridge','elastic_net','spline','binomial','poisson','negative_binomial']:
        glm=method in {'binomial','poisson','negative_binomial'}
        target=('so' if args.role=='pitcher' else 'strikeouts') if glm else 'woba'
        trials=('pa' if args.role=='pitcher' else 'plate_appearances') if glm else None
        request=ModelFitRequest(role=args.role,year=2026,dataset_version=dataset.dataset_version,observation_ids=[r.observation_id for r in dataset.rows],feature_keys=feature_keys,target_key=target,method=method,trials_key=trials,alpha=.01 if method=='elastic_net' else 1)
        result=fit_model(request,dataset);atomic(directory/f'{args.role}-{result["fit_id"]}.json',result)
        summary.append(dict(method=method,fit_id=result['fit_id'],n=result['diagnostics']['n'],mae=result['diagnostics']['mae'],rmse=result['diagnostics']['rmse']))
        print(json.dumps(summary[-1]),flush=True)
    atomic(directory/f'checks-{args.role}.json',dict(role=args.role,status='passed',dataset_version=dataset.dataset_version,methods=summary,elapsed_seconds=time.perf_counter()-start,note='Source-only actual data fits, no UI acceptance or predictive publication.'))

if __name__=='__main__':main()
