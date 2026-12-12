"""Build one bounded year offline; never called by GET."""
import argparse
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.batter_similarity_data import build

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,required=True,choices=range(2021,2027));args=parser.parse_args()
    print(f'{args.year}: auditing identities and adapting existing local/source summaries',flush=True)
    started=time.perf_counter();payload=build(args.year)
    print(json.dumps(dict(year=args.year,rows=len(payload['rows']),fields=len(payload['admitted_fields']),identity_audit=payload['identity_audit'],seconds=round(time.perf_counter()-started,2),dataset_version=payload['dataset_version'])),flush=True)
