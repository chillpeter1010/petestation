"""Small actual-data C1-C3 audit; no raw aggregation, training or browser."""
from pathlib import Path
import json
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.api.schemas.similarity_manual import ManualShapeRequest
from app.services import similarity_manual as manual,similarity_service as observed

def main():
    cases=[]
    for year in range(2021,2027):
        key=observed.inventory_key(year);before=Path(key[0]).read_bytes()
        for mode in ['core','spin','pose','spin_pose']:
            pitches=[dict(pitch_type='FF',hb=8.,ivb=16.,velocity=94.,rpm=2300.,spin_direction=25.,direction_deviation=10.,arm_angle=45.,extension=6.)]
            if mode!='core':pitches.append(dict(pitch_type='CH',hb=12.,ivb=8.,velocity=85.,rpm=1700.,spin_direction=65.,direction_deviation=15.,arm_angle=42.,extension=6.))
            req=ManualShapeRequest(year=year,feature_set=mode,hand_mode='arm_side',match_mode='named' if mode=='spin' else 'shape',pitches=pitches)
            start=time.perf_counter();ranked=manual.search(req);elapsed=(time.perf_counter()-start)*1000
            assert ranked['query_identity']['kind']=='synthetic' and 'player_id' not in ranked['query_identity']
            assert ranked['candidates'] and ranked['candidates']==sorted(ranked['candidates'],key=lambda p:(p['distance'],p['player_id']))
            selected=ranked['candidates'][0];detail=manual.comparison(req,selected['player_id'],ranked['result_version'])
            assert abs(detail['matching']['distance']-selected['distance'])<1e-10
            assert all(p['core_n'] is None and not p['supports'] for p in detail['query_profiles'])
            assert all(t['query_n'] is None and t['candidate_n']>=20 for pair in detail['matching']['pairs'] for t in pair['features'])
            pool=observed._pool(key,mode,'arm_side','R');assert detail['reference']['reference_id']==pool['reference']['reference_id']
            json.dumps(detail,allow_nan=False)
            cases.append(dict(year=year,mode=mode,candidates=ranked['total_candidates'],first=selected['player_id'],source_service_ms=round(elapsed,2),
                dataset_version=ranked['dataset_version'],result_version=ranked['result_version'],reference_id=ranked['reference']['reference_id'],payload_bytes=len(json.dumps(ranked).encode())))
        assert Path(key[0]).read_bytes()==before
        print(f'{year}: synthetic origins, fixed reference, score/decomposition and source preservation passed',flush=True)
    dest=Path(__file__).resolve().parents[2]/'data/sample/petehub_similarity_c1_c3_v1.json'
    dest.write_text(json.dumps(dict(version='similarity_manual_source_v1',date='2026-12-06',cases=cases,checks=len(cases),
        scope='Direct service only. No HTTP/browser/interaction acceptance or model quality certification.',
        conversion='Geometry available; ML conversion not admitted. See petehub_similarity_conversion_audit_v1.json.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(cases)} actual-data cases saved: {dest.name}')

if __name__=='__main__':main()
