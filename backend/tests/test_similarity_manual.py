"""C1-C3: synthetic origins, canonical units, complete-feature matching and no model side effects."""
from copy import deepcopy
import json
import math
import pytest
from pydantic import ValidationError
from app.api.schemas.similarity_manual import ManualShapeRequest,ShapeGeometryRequest
from app.services import similarity_manual as manual,similarity_service as observed
from app.services.similarity_core import compare_vectors
from app.services.similarity_conversion import options
from test_similarity_search import inventory,sample

def body(**updates):
    value=dict(year=2026,pitches=[dict(pitch_type='FF',hb=5.,ivb=12.,velocity=90.,rpm=2200.,spin_direction=359.,direction_deviation=10.,arm_angle=40.,extension=6.)])
    value.update(updates);return value

def test_canonical_units_angles_and_complete_equal_weights():
    original=ManualShapeRequest(**body());metric=body(length_unit='cm',speed_unit='kmh',extension_unit='cm',spin_convention='statcast_axis')
    p=metric['pitches'][0];p.update(hb=5*2.54,ivb=12*2.54,velocity=90*1.609344,extension=6*30.48,spin_direction=179.)
    a=manual.normalize(original)['profiles'][0];b=manual.normalize(ManualShapeRequest(**metric))['profiles'][0]
    for key in ['hb_in','ivb_in','velocity','extension','spin_direction']:assert a[key]==pytest.approx(b[key])
    assert a['core_n'] is None and a['pitch_count'] is None and a['supports']=={} and 'player_id' not in a
    multiple=ManualShapeRequest(**body(pitches=[dict(pitch_type=t,hb=0.,ivb=10.,velocity=90.) for t in ['FF','CH','SL']]))
    profiles=manual.normalize(multiple)['profiles'];assert sum(p['usage_pct'] for p in profiles)==pytest.approx(100)
    assert len({p['usage_pct'] for p in profiles})==1
    for speed in [20.,120.]:
        edge=body(length_unit='cm',speed_unit='kmh',extension_unit='cm')
        edge['pitches'][0].update(hb=60*2.54,ivb=-60*2.54,velocity=speed*1.609344,extension=12*30.48)
        ManualShapeRequest(**edge)
    assert manual.normalize(ManualShapeRequest(**body(pitches=list(reversed(multiple.model_dump()['pitches'])))))['profiles']==profiles

@pytest.mark.parametrize('mutate',[
    lambda b:b.update(pitcher_id=1),lambda b:b.update(year=2020),lambda b:b.update(hand='S'),
    lambda b:b['pitches'][0].update(hb=True),lambda b:b['pitches'][0].update(hb=float('nan')),
    lambda b:b['pitches'][0].update(velocity=0.),lambda b:b['pitches'][0].update(rpm=-1.),
    lambda b:b['pitches'][0].update(arm_angle=181.),lambda b:b['pitches'][0].update(extension=13.),
    lambda b:b['pitches'][0].update(pitch_type='XX'),lambda b:b['pitches'][0].update(hb=61.),
    lambda b:b['pitches'][0].update(spin_direction=721.),lambda b:b['pitches'].append(deepcopy(b['pitches'][0])),
    lambda b:b.update(usage_mode='explicit'),lambda b:b['pitches'][0].update(usage_pct=10.),
    lambda b:(b.update(usage_mode='explicit'),b['pitches'][0].update(usage_pct=99.)),
    lambda b:(b.update(feature_set='spin'),b['pitches'][0].update(rpm=None)),
    lambda b:(b.update(feature_set='pose'),b['pitches'][0].update(extension=None)),
    lambda b:b.update(pitches=[]),lambda b:b.update(pitches=[dict(pitch_type=t,hb=0.,ivb=10.,velocity=90.) for t in ['FF','SI','FT','CH','SL','CU','ST','KC','FC']])])
def test_invalid_or_missing_inputs_rejected(mutate):
    value=body();mutate(value)
    with pytest.raises(ValidationError):ManualShapeRequest(**value)

def test_geometry_zero_wrap_and_not_inverse_model():
    zero=manual.geometry(ShapeGeometryRequest(hb=0.,ivb=0.,spin_direction=0.))
    assert zero['observed_direction'] is None and zero['direction_deviation'] is None
    point=manual.geometry(ShapeGeometryRequest(hb=-.01,ivb=1.,spin_direction=1.))
    assert point['observed_direction']>359 and point['direction_deviation']<2
    raw=manual.geometry(ShapeGeometryRequest(hb=0.,ivb=1.,spin_direction=180.,spin_convention='statcast_axis'))
    assert raw['spin_direction']==0 and raw['direction_deviation']==0
    assert raw['kind']=='synthetic_geometry' and 'ml_active_spin' not in raw
    metadata=options();assert metadata['geometry_available'] and not metadata['model_available']
    assert all(not d['available'] for d in metadata['directions'])

def test_synthetic_matches_core_without_invented_tracking_and_no_reference_contamination(inventory):
    root,_=inventory
    for feature in ['core','spin','pose','spin_pose']:
        req=ManualShapeRequest(**body(feature_set=feature))
        ranked=manual.search(req,root=root);real=observed.search(2026,1,feature,root=root,limit=1000)
        assert ranked['reference']==real['reference']
        assert ranked['query_identity']['kind']=='synthetic' and 'player_id' not in ranked['query_identity']
        assert next(p for p in ranked['candidates'] if p['player_id']==1)['score']==pytest.approx(100)
        for row in real['candidates']:
            assert next(p for p in ranked['candidates'] if p['player_id']==row['player_id'])['distance']==pytest.approx(row['distance'])
        detail=manual.comparison(req,2,ranked['result_version'],root=root)
        assert detail['candidate']['player_id']==2 and all(t['query_n'] is None for pair in detail['matching']['pairs'] for t in pair['features'])
        assert all(t['candidate_n']>=20 for pair in detail['matching']['pairs'] for t in pair['features'])
        with pytest.raises(observed.SnapshotUnavailable):manual.comparison(req,2,'stale',root=root)
        with pytest.raises(ValueError):manual.comparison(req,999,root=root)
        changed=deepcopy(req);changed.pitches[0].hb=6.
        assert manual.search(changed,root=root)['result_version']!=ranked['result_version']

def test_left_hand_transform_and_explicit_usage(inventory):
    root,_=inventory;value=body(hand='L',hand_mode='arm_side');value['pitches'][0].update(hb=-5.,spin_direction=1.)
    req=ManualShapeRequest(**value);right=ManualShapeRequest(**body(hand_mode='arm_side'))
    assert [(p['player_id'],p['distance']) for p in manual.search(req,root=root)['candidates']]==pytest.approx([(p['player_id'],p['distance']) for p in manual.search(right,root=root)['candidates']])
    req=ManualShapeRequest(**body(usage_mode='explicit',pitches=[dict(pitch_type='FF',hb=5.,ivb=12.,velocity=90.,usage_pct=70.),dict(pitch_type='SL',hb=-5.,ivb=0.,velocity=85.,usage_pct=30.)]))
    ranked=manual.search(req,root=root);assert sum(p['usage_pct'] for p in ranked['canonical_query']['profiles'])==100
    detail=manual.comparison(req,ranked['candidates'][0]['player_id'],root=root)
    assert sum(detail['matching']['decomposition'].values())==pytest.approx(detail['matching']['distance'])

def test_manual_routes_are_bounded_and_do_not_train():
    from app.api.routes.similarity import router
    paths={r.path:r for r in router.routes}
    assert 'POST' in paths['/manual-shape'].methods and 'POST' in paths['/manual-comparison'].methods
    from pathlib import Path
    text=Path(manual.__file__).read_text(encoding='utf-8')
    assert '.fit(' not in text and 'joblib.load' not in text and 'load_cached_statcast' not in text
