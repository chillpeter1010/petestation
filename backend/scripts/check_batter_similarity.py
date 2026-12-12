"""Actual D1-D3 source audit. Reads prebuilt summaries; no raw aggregation, HTTP or browser."""
import json
import math
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services import batter_similarity_service as service

def main():
    cases=[];coverage=[]
    for year in range(2021,2027):
        start=time.perf_counter();options=service.options(year);option_ms=(time.perf_counter()-start)*1000
        assert len({p['player_id'] for p in options['players']})==len(options['players'])
        coverage.append(dict(year=year,players=len(options['players']),missing_names=sum(p['name'].startswith('Batter #') for p in options['players']),
            registry=options['inventory']['registry_count'],admitted_fields=options['inventory']['admitted_fields'],modes={m['key']:m['eligible_count'] for m in options['modes']},
            identity_audit=options['inventory']['identity_audit'],dataset_version=options['dataset_version'],options_service_ms=round(option_ms,2)))
        for mode in options['modes']:
            qualified=[p for p in options['players'] if mode['key'] in p['available_modes']]
            if not qualified:
                query=max(options['players'],key=lambda p:p['pa']);ranked=service.search(year,query['player_id'],mode['key'])
                assert ranked['state']=='unavailable' and not ranked['candidates'];cases.append(dict(year=year,mode=mode['key'],state='unavailable',reason=ranked['reason']));continue
            # Fixed examples cover left/right/switch identities and a second query, without selecting on attractive rankings.
            examples=[max(qualified,key=lambda p:p['pa']),qualified[len(qualified)//2]]
            for query in examples:
                start=time.perf_counter();ranked=service.search(year,query['player_id'],mode['key']);elapsed=(time.perf_counter()-start)*1000
                assert ranked['state']=='available' and all(c['player_id']!=query['player_id'] for c in ranked['candidates'])
                assert ranked['candidates']==sorted(ranked['candidates'],key=lambda p:(p['distance'],p['player_id']))
                assert len({p['player_id'] for p in ranked['candidates']})==len(ranked['candidates'])
                target=ranked['candidates'][0];detail=service.comparison(year,query['player_id'],target['player_id'],mode['key'],expected_version=ranked['result_version'])
                assert abs(sum(f['distance_squared_contribution'] for f in detail['features'])-target['distance']**2)<1e-10
                assert all(f['query_cell']['supported_n']>=f['minimum_support'] and f['candidate_cell']['coverage']>=.8-1e-8 for f in detail['features'])
                reverse=service.comparison(year,target['player_id'],query['player_id'],mode['key']);assert abs(reverse['candidate']['distance']-target['distance'])<1e-12
                before=ranked['reference']['reference_id'];display=[p for p in ranked['candidates'] if p['teams']==target['teams']]
                assert target in display and before==service.search(year,query['player_id'],mode['key'])['reference']['reference_id']
                json.dumps(detail,allow_nan=False)
                cases.append(dict(year=year,mode=mode['key'],state='available',query_id=query['player_id'],candidate_id=target['player_id'],candidates=ranked['total_candidates'],
                    reference_id=before,result_version=ranked['result_version'],service_ms=round(elapsed,2),payload_bytes=len(json.dumps(ranked,ensure_ascii=False).encode())))
        print(f'{year}: fixed modes, eligible identities, independent contribution/symmetry, missing sources and display invariance passed',flush=True)
    path=Path(__file__).resolve().parents[2]/'data/sample/petehub_batter_similarity_d1_d3_v1.json'
    path.write_text(json.dumps(dict(version='batter_similarity_source_audit_v1',date='2026-12-06',coverage=coverage,cases=cases,checks=len(cases),
        scope='Direct read-only service checks only. No UI, HTTP/auth, predictive quality, uncertainty or ranking stability certification.',
        methodology='Fixed same-year complete profiles. Scalar families use standardized distances; compositions use group Hellinger, retaining unknown mass.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(cases)} actual cases saved to {path.name}')

if __name__=='__main__':main()
