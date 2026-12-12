from copy import deepcopy
import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from app.services import similarity_core as core
from app.services import similarity_data as data
from app.services import similarity_legacy_v1 as legacy


def profile(player_id=1,**updates):
    row=dict(player_id=player_id,pitch_type='FF',hand='R',eligible_core=True,pitch_count=100,
        hb_in=5.,ivb_in=12.,velocity=90.,rpm=2200.,spin_direction=90.,observed_direction=80.,direction_deviation=10.,
        arm_angle=40.,extension=6.,release_x=2.,release_y=54.,release_z=6.,spin_joint_n=100,pose_joint_n=100)
    row.update({spec.support:100 for spec in core.FEATURES.values()});row.update(updates);return row


def rows():return [profile(1),profile(2,hb_in=7.,ivb_in=15.,velocity=94.,spin_direction=130.),profile(3,hb_in=11.,ivb_in=19.,velocity=98.,spin_direction=160.)]


def reference(sample=None,**kw):return core.fit_reference(sample or rows(),year=2026,dataset_version='fixture-data',**kw)


def test_distance_identity_symmetry_fixed_scope_and_explanation():
    sample=rows();ref=reference(sample);result=core.compare_vectors(sample[0],sample[1],ref,dataset_version='fixture-data')
    reverse=core.compare_vectors(sample[1],sample[0],ref,dataset_version='fixture-data')
    assert result['distance']==pytest.approx(reverse['distance'])
    assert result['distance']>0 and 0<result['score']<100
    # Independent arithmetic: sample variances are 28/3, 37/3 and 16.
    expected=(((4/(28/3)+9/(37/3))/2+.15*(16/16))/1.15)**.5
    assert result['distance']==pytest.approx(expected)
    assert result['coverage']==1 and len(result['feature_terms'])==3
    assert core.compare_vectors(sample[0],sample[0],ref,dataset_version='fixture-data')['score']==100
    assert ref==reference(list(reversed(sample)))
    assert ref['family_weights']['shape']==1 and ref['family_weights']['velocity']==.15


@pytest.mark.parametrize('update,reason',[
    ({'hb_in':None},'missing'),({'velocity_n':10},'insufficient_support'),
    ({'velocity_n':79},'insufficient_support'),({'hand':None},'unknown'),
    ({'hand':'L'},'different_throwing_hand'),({'velocity':float('nan')},'missing'),
    ({'hb_in':True},'missing'),({'velocity':0},'invalid_domain'),({'ivb_in_n':101},'insufficient_support')])
def test_missing_or_invalid_candidate_never_gets_discount(update,reason):
    with pytest.raises(core.IneligibleVector,match=reason):core.compare_vectors(rows()[0],profile(4,**update),reference(),dataset_version='fixture-data')


def test_zero_hand_mirror_and_circular_wrap():
    sample=rows();ref=reference(sample,keys=('hb_in','ivb_in','velocity','spin_direction'),hand_mode='arm_side')
    mirrored=profile(4,hand='L',hb_in=-5.,spin_direction=270.)
    result=core.compare_vectors(sample[0],mirrored,ref,dataset_version='fixture-data')
    assert result['distance']==pytest.approx(0)
    q=profile(5,hb_in=0.,spin_direction=359.);c=profile(6,hb_in=0.,spin_direction=1.)
    terms=core.compare_vectors(q,c,ref,dataset_version='fixture-data')['feature_terms']
    assert terms[0]['query']==0 and terms[-1]['delta']==2
    assert core.signed_circular_gap(1,359)==-2


def test_reference_rejects_constant_unknown_duplicate_and_version():
    with pytest.raises(ValueError,match='Zero-variation'):reference([profile(1),profile(2),profile(3)])
    with pytest.raises(ValueError,match='Unadmitted'):reference(keys=('ml_active_spin',))
    with pytest.raises(ValueError,match='Duplicate'):reference(rows()+[rows()[0]])
    with pytest.raises(ValueError,match='unique'):reference(keys=('hb_in','hb_in'))
    with pytest.raises(ValueError,match='identity'):reference([profile(None)]+rows())
    ref=reference()
    with pytest.raises(ValueError,match='Dataset'):core.compare_vectors(rows()[0],rows()[1],ref,dataset_version='changed')
    ref['scales']['hb_in']['scale']=100
    with pytest.raises(ValueError,match='modified'):core.compare_vectors(rows()[0],rows()[1],ref,dataset_version='fixture-data')


def test_joint_tracking_and_reference_exclusion():
    sample=rows()+[profile(4,hand='L'),profile(5,velocity=None),profile(6,pitch_type=None,eligible_core=False)]
    ref=reference(sample)
    assert ref['reference_n']==3 and sum(ref['excluded'].values())==3
    spin=reference(rows(),keys=('hb_in','spin_direction'))
    with pytest.raises(core.IneligibleVector,match='joint'):core.compare_vectors(rows()[0],profile(4,spin_joint_n=0),spin,dataset_version='fixture-data')


@pytest.mark.parametrize('value,source,target',[(1,'in','cm'),(90,'mph','kmh'),(-2,'ft','m'),(359,'deg','rad')])
def test_units_roundtrip(value,source,target):
    converted=core.convert_unit(value,source,target)
    assert core.convert_unit(converted,target,source)==pytest.approx(value)


def test_complete_query_mass_and_legacy_unmatched_bug_are_explicit():
    query=pd.DataFrame([dict(pitch_name='Four-Seam',hb_in=5.,ivb_in=12.,release_speed=90.,query_usage_weight=.5),
        dict(pitch_name='Slider',hb_in=-8.,ivb_in=-3.,release_speed=84.,query_usage_weight=.5)])
    candidate=query.iloc[:1].copy()
    pairs,distance,_=legacy.compute_shape_assignment(query,candidate,{},'movement')
    assert len(pairs)==1 and distance==0  # Frozen v1 silently omits the unmatched 50%.
    with pytest.raises(core.IneligibleVector,match='explicit B2'):core.weighted_query_distance([(0.,.5),(None,.5)])
    with pytest.raises(ValueError,match='complete'):core.weighted_query_distance([(0.,.5)])
    assert core.weighted_query_distance([(0.,.5),(2.75,.5)])==1.375


def test_legacy_missing_spin_discount_preserved_only_in_frozen_code():
    q=pd.Series(dict(pitch_name='Four-Seam',hb_in=5.,ivb_in=12.,release_speed=90.,release_spin_rate=2000.))
    c=q.copy();c['release_spin_rate']=2500.
    complete=legacy.calculate_pitch_feature_distance(q,c,{},'movement_spin')[0]
    c['release_spin_rate']=None
    assert legacy.calculate_pitch_feature_distance(q,c,{},'movement_spin')[0]<complete


def database(root,source_rows,missing_optional=False):
    path=root/'MLB2026/mlb_2026.duckdb';path.parent.mkdir(parents=True)
    columns={'pitcher':'DOUBLE','game_pk':'DOUBLE','at_bat_number':'DOUBLE','pitch_number':'DOUBLE','game_date':'VARCHAR','game_type':'VARCHAR','pitch_type':'VARCHAR'}
    if not missing_optional:columns.update(dict(player_name='VARCHAR',pitcher_team='VARCHAR',p_throws='VARCHAR',pitch_name='VARCHAR',**{c:'DOUBLE' for c,u,f in data.NUMERIC.values()}))
    with duckdb.connect(str(path)) as c:
        c.execute('CREATE TABLE pitches('+','.join('"'+k+'" '+t for k,t in columns.items())+')')
        for row in source_rows:c.execute('INSERT INTO pitches VALUES('+','.join('?' for k in columns)+')',[row.get(k) for k in columns])
    return path


def raw(**updates):
    r=dict(pitcher=1,game_pk=1,at_bat_number=1,pitch_number=1,game_date='2026-04-01',game_type='R',pitch_type='FF',
        player_name='Tester, One',pitcher_team='AZ',p_throws='R',pitch_name='4-Seam Fastball',pfx_x=0.,pfx_z=1.,release_speed=90.,release_spin_rate=2000.,spin_axis=179.,release_extension=6.,arm_angle=0.)
    r.update(updates);return r


def test_inventory_scope_identity_transfer_and_circular_support(tmp_path):
    first=raw();second=raw(pitch_number=2,spin_axis=181.)
    source=[first,dict(first),second,raw(game_pk=2,release_speed=91.),raw(game_pk=2,release_speed=92.),
        raw(game_pk=3,pitcher=-1),raw(game_pk=4,game_date='2025-04-01'),raw(game_pk=5,game_type='S'),
        raw(game_pk=6,game_date='2026-08-01',pitcher_team='PIT',pfx_x=None)]
    path=database(tmp_path,source);before=hashlib.sha256(path.read_bytes()).hexdigest()
    result=data.build_summary(2026,tmp_path);audit=result['audit'];player=result['players'][0];p=result['profiles'][0]
    assert audit['regular_rows_in_year']==7 and audit['invalid_identity_rows']==1
    assert audit['conflicting_analysis_identity_rows']==2 and audit['exact_duplicate_rows']==1
    assert audit['deduplicated_rows']==3 and player['teams']==['AZ','PIT'] and player['latest_team']=='PIT'
    assert player['name']=='One Tester' and p['core_n']==2
    assert p['hb_in']==0 and p['arm_angle']==0 and p['spin_direction']==pytest.approx(0,abs=1e-8)
    assert p['ml_active_spin'] is None and p['usage_pct']==100
    assert hashlib.sha256(path.read_bytes()).hexdigest()==before


def test_missing_optional_columns_and_cache_no_download(tmp_path,monkeypatch):
    database(tmp_path,[raw()],missing_optional=True)
    result=data.get_summary(2026,tmp_path)
    assert result['audit']['eligible_profiles']==0 and result['profiles'][0]['hb_in'] is None
    monkeypatch.setattr(data,'build_summary',lambda *a:pytest.fail('Cache hit must not rebuild'))
    assert data.get_summary(2026,tmp_path)['dataset_version']==result['dataset_version']
    cached=tmp_path/'research/player_similarity_v1/inventory/2026.json';previous=cached.read_bytes()
    (tmp_path/'MLB2026/mlb_2026.duckdb').touch()
    def failed_rebuild(*args):raise RuntimeError('Source read failed')
    monkeypatch.setattr(data,'build_summary',failed_rebuild)
    with pytest.raises(RuntimeError,match='Source read failed'):data.get_summary(2026,tmp_path)
    assert cached.read_bytes()==previous
    output=tmp_path/'previous.json';data.atomic_json(output,{'valid':True})
    with pytest.raises(ValueError):data.atomic_json(output,{'bad':float('nan')})
    assert json.loads(output.read_text())=={'valid':True} and not list(tmp_path.glob('*.tmp'))
