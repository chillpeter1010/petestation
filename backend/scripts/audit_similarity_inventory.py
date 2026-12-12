"""One-year resumable A2 read-only audit. Does not crawl, train or serve routes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.services.similarity_data import get_summary,atomic_json

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,required=True);parser.add_argument('--rebuild',action='store_true');args=parser.parse_args()
    start=time.perf_counter();result=get_summary(args.year,settings.data_dir,rebuild=args.rebuild)
    report={k:result[k] for k in ['version','year','scope','source','table','schema','audit','definitions','thresholds','warnings','dataset_version']}
    report['profile_feature_coverage']={key:dict(profiles_with_value=sum(row.get(key) is not None for row in result['profiles']),eligible_profiles_with_value=sum(row['eligible_core'] and row.get(key) is not None for row in result['profiles'])) for key in result['definitions']}
    report['unadmitted_sources']=[]
    path=settings.data_dir/f'MLB{args.year}/mlb_{args.year}_active-spin.csv'
    if path.exists():
        with path.open(encoding='utf-8-sig',newline='') as source:
            reader=csv.reader(source);columns=next(reader,[]);row_count=sum(1 for row in reader)
        report['unadmitted_sources'].append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rows=row_count,columns=columns,
            state='not_joined',reason='Official aggregate, not the old ML-estimated Active Spin; scope/identity/model-version adapter remains B3'))
    else:report['unadmitted_sources'].append(dict(path=str(path),state='missing',reason='No local official aggregate; no fetch attempted'))
    report['elapsed_seconds']=time.perf_counter()-start
    atomic_json(settings.data_dir/f'research/player_similarity_v1/coverage/{args.year}.json',report)
    print(json.dumps(dict(year=args.year,audit=result['audit'],seconds=round(report['elapsed_seconds'],2))),flush=True)

if __name__=='__main__':main()
