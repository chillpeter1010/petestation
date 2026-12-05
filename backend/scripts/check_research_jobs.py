"""Exercise real bounded workers without browser, HTTP, account or login fixtures."""
import argparse,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.api.schemas.research_models import MLJobRequest
from app.services.research_job_service import manager
from app.services.research_model_worker import atomic

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--role',required=True,choices=['batter','pitcher']);args=parser.parse_args()
    jobs=manager();owner='source-only-worker-audit-v1'
    request=MLJobRequest(role=args.role,feature_keys=['avg_ev','hard_hit_pct','whiff_pct','k_pct','bb_pct'])
    job=jobs.submit(owner,request);print(json.dumps({'id':job['id'],'status':job['status'],'role':args.role}),flush=True)
    started=time.monotonic()
    while job['status'] in {'queued','running','cancelling'}:
        time.sleep(2);job=jobs.get(owner,job['id']);print(json.dumps({'status':job['status'],'progress':job['progress'],'elapsed':round(time.monotonic()-started,1)}),flush=True)
        if time.monotonic()-started>110:jobs.cancel(owner,job['id']);raise RuntimeError('Audit wait deadline')
    if job['status']!='completed':raise RuntimeError(job['error'] or job['status'])
    result=jobs.artifact(owner,job['id']);directory=Path(__file__).resolve().parents[2]/'data/research/research_workbench_eg_v1'
    evidence=dict(role=args.role,job_id=job['id'],status=job['status'],selection=result['selection'],coverage=result['coverage'],comparison=result['comparison'],paired_mae_delta=result['paired_mae_delta'],data_sha256=result['data_sha256'],code_sha256=result['code_sha256'],warnings=result['warnings'],note='Real process worker; source-only. No UI acceptance or model publication.')
    archived=directory/'worker_checks';archived.mkdir(exist_ok=True);atomic(archived/f'{job["id"]}.json',evidence)
    atomic(directory/f'worker_check_{args.role}.json',evidence)
    print(json.dumps({'role':args.role,'status':'passed','selected':result['selection']['selected'],'coverage':result['coverage'],'comparison':result['comparison']}),flush=True)

if __name__=='__main__':main()
