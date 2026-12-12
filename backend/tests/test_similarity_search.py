"""B1-B4 source contracts; no browser, fixture account, downloads or training."""
from copy import deepcopy
import itertools
import json
import math
import numpy as np
import pytest
from app.services import similarity_core as core, similarity_matching as matching, similarity_service as service
from app.services.similarity_subtypes import classify
from app.api.schemas.similarity import SimilaritySearchResponse


def profile(pid=1,typ='FF',**updates):
    p=dict(player_id=pid,pitch_type=typ,pitch_name='4-Seam Fastball',hand='R',eligible_core=True,pitch_count=100,
        core_n=100,usage_pct=100.,hb_in=5.,arm_side_hb_in=5.,ivb_in=12.,velocity=90.,rpm=2200.,spin_direction=359.,
        observed_direction=80.,direction_deviation=10.,arm_angle=40.,extension=6.,spin_joint_n=100,pose_joint_n=100,source_through='2026-09-27')
    p.update({f.support:100 for f in core.FEATURES.values()});p.update(updates);return p


def sample():
    rows=[profile(),profile(2,hb_in=7.,ivb_in=15.,velocity=94.,rpm=2300.,spin_direction=1.,direction_deviation=20.,arm_angle=45.,extension=6.2),
        profile(3,hb_in=11.,ivb_in=19.,velocity=98.,rpm=2500.,spin_direction=160.,direction_deviation=40.,arm_angle=55.,extension=6.6),
        profile(4,hand='L',hb_in=-8.,rpm=None)]
    players=[dict(player_id=p['player_id'],name=f"Player {p['player_id']}",teams=['X' if p['player_id']%2 else 'Y'],latest_team='X',hand=p['hand'],role='SP',games=20,starts=15,pitches=150,core_n=130,eligible_core=True,source_through='2026-09-27') for p in rows]
    return dict(year=2026,dataset_version='fixture',profiles=rows,players=players,thresholds={'player_core':120})


def test_vectorized_distance_matches_frozen_core_circular_and_mirror():
    s=sample()
    for mode in ['same','arm_side']:
        pool=matching.prepare_pool(s,'spin_pose',mode,'R');q=pool['players'][1];c=pool['players'][2]
        d=matching.pair_distances(q,c,pool['reference'])[0,0]
        expected=core.compare_vectors(q['profiles'][0],c['profiles'][0],pool['reference'],dataset_version='fixture')
        assert d==pytest.approx(expected['distance'])
        assert expected['feature_terms'][4]['delta']==2 # 359 -> 1, not -358.
    s['profiles'][3].update(rpm=2300.,spin_direction=359.,hb_in=-7.,ivb_in=15.,velocity=94.,direction_deviation=20.,arm_angle=45.,extension=6.2)
    pool=matching.prepare_pool(s,'spin_pose','arm_side','R')
    assert matching.pair_distances(pool['players'][2],pool['players'][4],pool['reference'])[0,0]==pytest.approx(0)


def arsenal(types,masses,vectors):
    return dict(profiles=[dict(pitch_type=t) for t in types],mass=np.array(masses,float),vectors=np.array(vectors,float))


def test_mass_assignment_global_optimum_symmetry_permutation_and_named():
    ref=core.fit_reference(sample()['profiles'][:3],year=2026,dataset_version='fixture')
    q=arsenal(['FF','SL'],[.6,.3],[[5,12,90],[7,15,94]])
    c=arsenal(['CH','FF','CU'],[.2,.5,.2],[[11,19,98],[5,12,90],[7,15,94]])
    d=matching.pair_distances(q,c,ref)
    # Independent exhaustive enumeration of partial injections (including every dummy choice).
    costs=[]
    for assignment in itertools.product([-1,0,1,2],repeat=2):
        used=[j for j in assignment if j>=0]
        if len(used)!=len(set(used)):continue
        cost=.5*matching.GAP_COST*(2-q['mass'].sum()-c['mass'].sum())
        for i,j in enumerate(assignment):
            cost+=.5*q['mass'][i]*matching.GAP_COST if j<0 else min(q['mass'][i],c['mass'][j])*d[i,j]+.5*abs(q['mass'][i]-c['mass'][j])*matching.GAP_COST
        cost+=sum(.5*c['mass'][j]*matching.GAP_COST for j in range(3) if j not in used)
        costs.append(cost)
    result=matching.match_arsenals(q,c,ref)
    assert result['distance']==pytest.approx(min(costs))
    assert sum(result['decomposition'].values())==pytest.approx(result['distance'])
    assert matching.match_arsenals(c,q,ref)['distance']==pytest.approx(result['distance'])
    reverse={k:list(reversed(v)) if k=='profiles' else v[::-1] for k,v in c.items()}
    assert matching.match_arsenals(q,reverse,ref)['distance']==pytest.approx(result['distance'])
    named=matching.match_arsenals(q,c,ref,'named')
    assert all(q['profiles'][p['query_index']]['pitch_type']==c['profiles'][p['candidate_index']]['pitch_type'] for p in named['pairs'])
    assert named['distance']>=result['distance']
    assert named['unknown_query_mass']==pytest.approx(.1)
    assert matching.match_arsenals(q,q,ref)['score']<100 # Unknown source mass does not magically become a perfect match.
    full=arsenal(['FF'],[1],[[5,12,90]])
    assert matching.match_arsenals(full,full,ref)['score']==100
    far=arsenal(['FF'],[1],[[200,200,200]])
    assert not matching.match_arsenals(full,far,ref,'named')['pairs']
    with pytest.raises(ValueError,match='weights'):matching.match_arsenals(arsenal(['FF'],[1.1],[[5,12,90]]),full,ref)


def test_no_exact_arsenal_priority_and_no_advanced_feature_discount():
    s=sample();s['profiles'][1].update(pitch_type='CH',hb_in=5.,ivb_in=12.,velocity=90.)
    pool=matching.prepare_pool(s)
    q=pool['players'][1]
    assert matching.match_arsenals(q,pool['players'][2],pool['reference'])['distance']<matching.match_arsenals(q,pool['players'][3],pool['reference'])['distance']
    s['profiles'][1]['rpm']=None
    s['profiles'][3].update(hand='R',rpm=2400.,hb_in=8.,ivb_in=14.,velocity=93.)
    s['players'][3]['hand']='R'
    spin=matching.prepare_pool(s,'spin')
    assert 2 not in spin['players'] and 'missing:rpm' in spin['excluded'][2]
    s['profiles'][1]['rpm']=2300.;s['profiles'][1]['usage_pct']=79
    assert 2 not in matching.prepare_pool(s)['players']


@pytest.fixture
def inventory(tmp_path,monkeypatch):
    s=sample();s['source']={'frozen':'source'};s['dataset_version']=service._hash({k:v for k,v in s.items() if k!='dataset_version'})
    path=tmp_path/'research/player_similarity_v1/inventory/2026.json';path.parent.mkdir(parents=True);path.write_text(json.dumps(s),encoding='utf-8')
    monkeypatch.setattr(service,'signature',lambda year,root:{'frozen':'source'})
    return tmp_path,path


def test_read_only_service_identity_display_filters_versions_and_subtypes(inventory):
    root,path=inventory
    result=service.search(2026,1,limit=1000,root=root)
    SimilaritySearchResponse.model_validate(result)
    assert 1 not in [r['player_id'] for r in result['candidates']]
    filtered=service.search(2026,1,team='Y',find='Player 2',root=root)
    assert filtered['reference']==result['reference'] and filtered['result_version']==result['result_version']
    assert filtered['candidates']==[r for r in result['candidates'] if r['player_id']==2]
    detail=service.comparison(2026,1,2,root=root,expected_version=result['result_version'])
    assert detail['candidate']['player_id']==2 and detail['matching']['distance']==result['candidates'][0]['distance']
    with pytest.raises(service.SnapshotUnavailable):service.comparison(2026,1,2,root=root,expected_version='stale')
    with pytest.raises(ValueError):service.comparison(2026,1,1,root=root)
    with pytest.raises(KeyError):service.search(2026,9999,root=root)
    unavailable=service.search(2026,4,'spin','shape','arm_side',root=root)
    assert unavailable['state']=='unavailable' and not unavailable['candidates']
    opts=service.get_options(2026,root=root)
    assert not next(f for f in opts['feature_sets'] if f['key']=='ml_spin')['available']
    page=service.subtypes(2026,hand='R',limit=1,root=root)
    assert page['total']==3 and len(page['rows'])==1 and page['rows'][0]['ml_active_spin'] is None
    assert page['rows']!=service.subtypes(2026,hand='R',offset=1,limit=1,root=root)['rows']
    before=path.read_bytes();service.search(2026,1,root=root);assert path.read_bytes()==before


def test_stale_corrupt_missing_snapshot_refuses_without_build(inventory,monkeypatch):
    root,path=inventory
    monkeypatch.setattr(service,'signature',lambda year,root:{'changed':'source'})
    with pytest.raises(service.SnapshotUnavailable):service.search(2026,1,root=root)
    monkeypatch.setattr(service,'signature',lambda year,root:{'frozen':'source'})
    s=json.loads(path.read_text());s['profiles'][0]['velocity']=999;path.write_text(json.dumps(s))
    with pytest.raises(service.SnapshotUnavailable):service.get_options(2026,root=root)
    path.unlink()
    with pytest.raises(service.SnapshotUnavailable):service.get_options(2026,root=root)
    assert not path.exists()


@pytest.mark.parametrize('updates,expected',[
    ({'arm_side_hb_in':-8},'Sweeper-like Slider'),({'arm_side_hb_in':-7,'velocity':89},'Hard Slider'),
    ({'arm_side_hb_in':-7,'velocity':88,'ivb_in':-1.5},'Depth Slider'),
    ({'pitch_name':'Curveball','arm_side_hb_in':-4.5,'ivb_in':-5},'12-6 Curve'),
    ({'pitch_name':'Curveball','arm_side_hb_in':0},'Arm-Side Curve')])
def test_subtype_boundaries(updates,expected):
    assert classify(profile(**{'pitch_name':'Slider',**updates}))==expected


def test_missing_ml_does_not_claim_gyro_or_traditional():
    assert classify(profile(pitch_name='Slider',arm_side_hb_in=-5,velocity=85,ivb_in=1))=='Slider · 旋轉細分類未判定'
