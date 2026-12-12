"""Read-only actual B1-B4 search audit. Never builds snapshots or opens a browser."""
from pathlib import Path
import json
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services import similarity_service as service
from app.api.schemas.similarity import SimilaritySearchResponse

def main():
    cases=[]
    for year in range(2021,2027):
        options=service.get_options(year)
        for hand in ['R','L']:
            available=[p for p in options['players'] if p['hand']==hand and 'core' in p['feature_sets']]
            query=max(available,key=lambda p:p['pitches'])
            for feature in ['core','spin','pose','spin_pose']:
                for match_mode in ['shape','named']:
                    for hand_mode in ['same','arm_side']:
                        start=time.perf_counter()
                        result=service.search(year,query['player_id'],feature,match_mode,hand_mode,limit=1000)
                        elapsed=1000*(time.perf_counter()-start)
                        SimilaritySearchResponse.model_validate(result)
                        rows=result['candidates']
                        assert all(r['player_id']!=query['player_id'] for r in rows)
                        assert len({r['player_id'] for r in rows})==len(rows)
                        assert all(0<r['score']<=100 and 0<=r['query_coverage']<=1+1e-8 and 0<=r['candidate_coverage']<=1+1e-8 for r in rows)
                        assert rows==sorted(rows,key=lambda r:(r['distance'],r['player_id']))
                        warm_start=time.perf_counter()
                        repeat=service.search(year,query['player_id'],feature,match_mode,hand_mode,limit=1000)
                        warm_ms=1000*(time.perf_counter()-warm_start)
                        assert repeat['candidates']==rows
                        detail=None
                        if rows:
                            detail=service.comparison(year,query['player_id'],rows[0]['player_id'],feature,match_mode,hand_mode,expected_version=result['result_version'])
                            assert detail['candidate']['player_id']==rows[0]['player_id']
                            assert abs(detail['matching']['distance']-rows[0]['distance'])<1e-10
                            for pair in detail['matching']['pairs']:
                                if match_mode=='named':assert pair['query_pitch']==pair['candidate_pitch']
                            assert all(f['query_n']>=20 and f['candidate_n']>=20 for p in detail['matching']['pairs'] for f in p['features'])
                            filtered=service.search(year,query['player_id'],feature,match_mode,hand_mode,team=rows[0]['teams'][0] if rows[0]['teams'] else 'All',find=rows[0]['name'])
                            assert filtered['reference']==result['reference'] and filtered['result_version']==result['result_version']
                            assert rows[0] in filtered['candidates']
                        cases.append(dict(year=year,query_id=query['player_id'],hand=hand,feature=feature,match_mode=match_mode,hand_mode=hand_mode,
                            state=result['state'],reason=result['reason'],candidates=len(rows),first=rows[0]['player_id'] if rows else None,
                            dataset_version=result['dataset_version'],result_version=result['result_version'],source_service_ms=round(elapsed,2),warm_service_ms=round(warm_ms,2),
                            search_payload_bytes=len(json.dumps(result,ensure_ascii=False).encode()),detail_payload_bytes=len(json.dumps(detail,ensure_ascii=False).encode()) if detail else 0))
        page=service.subtypes(year,limit=100)
        assert page['total']>=len(page['rows']) and all(p['ml_active_spin'] is None for p in page['rows'])
        print(f'{year}: search, identities, modes, coverage, filters, subtype and version checks passed',flush=True)
    evidence=dict(contract_version='similarity_b1_b4_source_v1',date='2026-12-05',cases=cases,checks=len(cases),
        scope='Read-only direct service timings. Excludes HTTP, auth, browser, rendering and user acceptance.',
        limitations=['Uncalibrated descriptive score and provisional support thresholds.','ML Active Spin unavailable; no model trained or substituted.',
            'Retrospective local snapshots; no historical as-of guarantee.','UI and interaction acceptance pending user.'])
    output=Path(__file__).resolve().parents[2]/'data/sample/petehub_similarity_b1_b4_v1.json'
    output.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(cases)} actual search cases saved to {output.name}')

if __name__=='__main__':main()
