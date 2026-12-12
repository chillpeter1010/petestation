"""C1-C3 synthetic queries reuse the observed reference and B2 matching, without fake tracking."""
from collections import defaultdict
from functools import lru_cache
import json
import math
import numpy as np
from app.api.schemas.similarity_manual import ManualShapeRequest,ShapeGeometryRequest
from app.services.similarity_core import convert_unit,_features,signed_circular_gap
from app.services.similarity_data import PITCH_NAMES
from app.services.similarity_matching import match_arsenals,FEATURE_SETS
from app.services import similarity_service as observed

VERSION='similarity_manual_v1'

def geometry(request:ShapeGeometryRequest):
    hb=convert_unit(request.hb,request.length_unit,'in');ivb=convert_unit(request.ivb,request.length_unit,'in')
    direction=math.degrees(math.atan2(hb,ivb))%360 if hb or ivb else None
    spin=(request.spin_direction-(180 if request.spin_convention=='statcast_axis' else 0))%360 if request.spin_direction is not None else None
    return dict(kind='synthetic_geometry',version=VERSION,hb_in=hb,ivb_in=ivb,observed_direction=direction,spin_direction=spin,
        direction_deviation=abs(signed_circular_gap(spin,direction)) if direction is not None and spin is not None else None,
        reason='Zero movement vector has no direction' if direction is None else None,
        notice='假想單球幾何；不是物理旋轉反推，也不等於整季逐球方向差平均。')

def normalize(request:ManualShapeRequest):
    profiles=[]
    for p in sorted(request.pitches,key=lambda p:p.pitch_type):
        geom=geometry(ShapeGeometryRequest(hb=p.hb,ivb=p.ivb,length_unit=request.length_unit,spin_direction=p.spin_direction,spin_convention=request.spin_convention))
        profiles.append(dict(kind='synthetic',pitch_type=p.pitch_type,pitch_name=PITCH_NAMES[p.pitch_type],hand=request.hand,
            hb_in=geom['hb_in'],ivb_in=geom['ivb_in'],velocity=convert_unit(p.velocity,request.speed_unit,'mph'),
            rpm=p.rpm,spin_direction=geom['spin_direction'],observed_direction=geom['observed_direction'],direction_deviation=p.direction_deviation,
            arm_angle=p.arm_angle,extension=convert_unit(p.extension,request.extension_unit,'ft') if p.extension is not None else None,
            usage_pct=100/len(request.pitches) if request.usage_mode=='equal' else p.usage_pct,
            core_n=None,pitch_count=None,supports={},source_through=None))
    return dict(version=VERSION,year=request.year,hand=request.hand,feature_set=request.feature_set,match_mode=request.match_mode,
        hand_mode=request.hand_mode,usage_mode=request.usage_mode,profiles=profiles)

def vector_values(profile,reference):
    values={}
    for f in _features(reference['keys']):
        v=profile[f.key]
        # Only validated synthetic requests enter here. No pretend pitch counts, IDs or support fields.
        if v is None or not math.isfinite(v):raise ValueError(f'Missing synthetic feature: {f.key}')
        if reference['hand_mode']=='arm_side' and profile['hand']=='L':
            if f.mirror_sign or f.mirror_angle:v=-v
        values[f.key]=v%f.period if f.period else v
    return values

def arsenal(canonical,reference):
    values=[vector_values(p,reference) for p in canonical['profiles']]
    return dict(profiles=canonical['profiles'],mass=np.array([p['usage_pct']/100 for p in canonical['profiles']]),
        vectors=np.array([[v[k] for k in reference['keys']] for v in values]))

def reference_view(reference):
    return {k:reference[k] for k in ['reference_id','reference_n','keys','family_weights','scales','weighting','excluded']}

@lru_cache(maxsize=16)
def _ranking(key,canonical_json):
    canonical=json.loads(canonical_json);snapshot=observed.read_inventory(key)
    pool=observed._pool(key,canonical['feature_set'],canonical['hand_mode'],canonical['hand'])
    query=arsenal(canonical,pool['reference']);rows=[]
    for candidate in pool['players'].values():
        match=match_arsenals(query,candidate,pool['reference'],canonical['match_mode'])
        rows.append({**observed.player_view(candidate['player']),**{k:match[k] for k in ['score','distance','query_coverage','candidate_coverage','shared_mass','decomposition']},
            'matched_pairs':len(match['pairs']),'unmatched_query_types':[query['profiles'][i]['pitch_type'] for i in match['unmatched_query']],
            'unmatched_candidate_types':[candidate['profiles'][i]['pitch_type'] for i in match['unmatched_candidate']]})
    rows.sort(key=lambda p:(p['distance'],p['player_id']))
    for rank,p in enumerate(rows,1):p['rank']=rank
    identity=observed._hash(canonical)
    return {**observed.metadata(snapshot),'manual_version':VERSION,'query_identity':dict(kind='synthetic',synthetic_id=identity,label='假想球路',hand=canonical['hand']),
        'result_version':observed._hash([snapshot['dataset_version'],VERSION,pool['reference']['reference_id'],canonical]),
        'feature_set':canonical['feature_set'],'match_mode':canonical['match_mode'],'hand_mode':canonical['hand_mode'],
        'canonical_query':canonical,'candidates':rows,'total_candidates':len(rows),'reference':reference_view(pool['reference']),
        'exclusions':pool['exclusion_counts'],'warnings':observed.metadata(snapshot)['warnings']+[
            'A為假想輸入，沒有MLB球員ID或實測支持球數；不加入參考母體。',
            '等權模式不是預測配球比例；明示使用比例必須合計100%。',
            '輸入邊界是操作限制，不代表模型適用域；極端假想值仍可能全數未配對。']}

def _scope(request,root=None):
    canonical=normalize(request);key=observed.inventory_key(request.year,root)
    encoded=json.dumps(canonical,sort_keys=True,ensure_ascii=True,allow_nan=False)
    return key,canonical,encoded

def search(request:ManualShapeRequest,root=None):
    key,_,encoded=_scope(request,root)
    return _ranking(key,encoded)

def comparison(request:ManualShapeRequest,candidate_id:int,expected_version=None,root=None):
    key,canonical,encoded=_scope(request,root);ranked=_ranking(key,encoded)
    if expected_version and expected_version!=ranked['result_version']:raise observed.SnapshotUnavailable('假想輸入或資料已變更，請重新搜尋。')
    selected=next((p for p in ranked['candidates'] if p['player_id']==candidate_id),None)
    if selected is None:raise ValueError('指定投手不在此假想條件的合格候選中。')
    pool=observed._pool(key,request.feature_set,request.hand_mode,request.hand);reference=pool['reference']
    query=arsenal(canonical,reference);candidate=pool['players'][candidate_id]
    match=match_arsenals(query,candidate,reference,request.match_mode);pairs=[]
    for pair in match['pairs']:
        a=query['profiles'][pair['query_index']];b=candidate['profiles'][pair['candidate_index']]
        qvalues=query['vectors'][pair['query_index']];cvalues=candidate['vectors'][pair['candidate_index']]
        terms=[];families=defaultdict(list)
        for i,f in enumerate(_features(reference['keys'])):
            delta=signed_circular_gap(qvalues[i],cvalues[i],f.period) if f.period else cvalues[i]-qvalues[i]
            scale=reference['scales'][f.key]['scale'];squared=(delta/scale)**2;families[f.family].append(float(squared))
            terms.append(dict(key=f.key,unit=f.unit,query=float(qvalues[i]),candidate=float(cvalues[i]),delta=float(delta),scale=scale,
                standardized_squared=float(squared),query_n=None,candidate_n=b[f.support],query_origin='synthetic'))
        pairs.append({**pair,'query_pitch':a['pitch_type'],'candidate_pitch':b['pitch_type'],'features':terms,
            'family_squared':{k:sum(v)/len(v) for k,v in families.items()}})
    return {**{k:v for k,v in ranked.items() if k not in {'candidates','total_candidates','exclusions'}},'candidate':selected,
        'query_profiles':query['profiles'],'candidate_profiles':[observed.profile_view(p) for p in candidate['profiles']],
        'matching':{**match,'pairs':pairs}}
