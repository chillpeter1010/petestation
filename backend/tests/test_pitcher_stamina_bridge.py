"""Temporal, measurement and common-case contracts for the Slice20 bridge."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import SplineTransformer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services import pitcher_stamina_bridge as core
from app.services import stamina_lab_service as legacy
from scripts import build_pitcher_stamina_bridge as b

def pitches(role='SP',n=65):
    p=pd.DataFrame(dict(appearance_id=['a']*n,event_id=[str(i) for i in range(n)],pitcher_id=[1]*n,
        pitch_type=['FF']*n,pos=np.arange(1,n+1),observed_at=np.arange(n,dtype=float),
        research_stuff_plus=np.linspace(99,105,n),research_location_plus=np.linspace(100,90,n),
        release_speed=np.linspace(94,92,n),spin_x=np.linspace(2000,1900,n),spin_y=[0.]*n,
        pfx_x=np.linspace(1,.5,n),pfx_z=[1.]*n,release_pos_x=[-2.]*n,release_pos_z=[6.]*n,
        release_extension=[6.5]*n,arm_angle=[45.]*n))
    return p

@pytest.mark.parametrize('role,n',[('SP',40),('RP',10)])
def test_future_append_cannot_change_completed_opening_or_drift(role,n):
    raw=pitches(role)
    short=core.drifts(core.add_early(raw.iloc[:n],role),role)
    full=core.drifts(core.add_early(raw,role),role).iloc[:n]
    cols=['early_q','early_l','early_v','early_end','mix','velocity_drift','spin_drift','movement_drift']
    pd.testing.assert_frame_equal(short[cols],full[cols])

def test_sp_curve_basis_is_legacy_and_rp_uses_five_pitch_workload_units():
    spline=SplineTransformer(n_knots=5,degree=3,include_bias=False).fit(np.arange(5.).reshape(-1,1))
    for role in ['SP','RP']:
        p=core.add_early(pitches(role),role)
        p['early_pitch_type_baseline']=p.early_q
        np.testing.assert_allclose(core.curve_design(p,spline,['FF']),legacy._game_state_design(p,spline,['FF']))
        i=core.EARLY[role]+core.UNIT[role]-1
        assert p.iloc[i].appearance_pitch_number==40

def test_component_geometry_and_inadequate_early_type_stays_unknown():
    p=core.add_early(pitches(), 'SP');p.loc[25,'pfx_x']=p.loc[25,'early_h']+1
    p.loc[25,'release_pos_x']=p.loc[25,'early_rx']+1
    p.loc[26,'early_n']=2
    f=core.drifts(p,'SP')
    assert abs(f.loc[25,'movement_drift']-12)<1e-10
    assert abs(f.loc[25,'release_point_drift']-12)<1e-10
    assert np.isnan(f.loc[26,'velocity_drift'])
    p.loc[25,'spin_x']=np.nan
    assert np.isnan(core.drifts(p,'SP').loc[25,'spin_drift'])

def test_invalid_sources_do_not_enter_physical_opening_baselines():
    p=pitches(n=40);p['source_valid']=True;p['roster_pitcher']=True;p['alignment_status']='validated_order'
    p.loc[0,'source_valid']=False;p.loc[0,'release_speed']=9000
    f=core.add_early(p,'SP')
    assert np.isnan(f.loc[0,'release_speed'])
    assert f.loc[30,'early_v']==p.loc[1:19,'release_speed'].mean()

def test_monitor_is_past_only_and_disjoint_by_role():
    f=pd.DataFrame(dict(decision_id=list('abcdefghi'),appearance_id=['a']*5+['b']*4,
        role=['SP']*5+['RP']*4,anchor_at=np.arange(9),load_prefix_pitches=[20,35,51,55,81,5,10,14,15]))
    expected=['b','d','e','g','i']
    assert f.loc[core.monitor_mask(f),'decision_id'].tolist()==expected
    f['future_result']=999
    assert f.loc[core.monitor_mask(f),'decision_id'].tolist()==expected

def test_domain_excludes_extrapolation_and_suspended_old_baseline():
    f=pd.DataFrame(dict(role=['SP','SP','SP','RP'],bridge_monitor=[True]*4,
        load_prefix_pitches=[35,81,35,55],anchor_at=[100.,100.,40000.,100.],entry_at=[0.]*4,bridge_reference_at=[-1.]*4))
    assert b.domain(f).tolist()==[True,False,False,True]

def test_predeclared_features_exclude_targets_future_and_other_models_predictions():
    assert set(core.CURVE).isdisjoint(b.fields('S0'))
    assert set(core.QUALITY)<=set(b.fields('S2'))
    assert set(core.PHYSICAL).isdisjoint(b.fields('S2C'))
    assert set(core.COMMAND).isdisjoint(b.fields('S2P'))
    for v in b.VARIANTS:
        assert not any(k.startswith(('y_','future','prediction_')) or k=='bridge_target' for k in b.fields(v))

def test_saved_future_level_independent_of_current_window():
    f=pd.read_parquet(b.OUT/'features_2023.parquet')
    for role in ['SP','RP']:
        row=f[b.domain(f)&f.bridge_target_observed&f.role.eq(role)].sort_values('decision_id').iloc[0]
        p=pd.read_parquet(b.OUT/f'prepared_2023_{role}.parquet')
        future=p[p.appearance_id.eq(row.appearance_id)&p.pos.between(row.load_prefix_pitches+1,row.load_prefix_pitches+core.UNIT[role])]
        assert future.observed_at.min()>row.anchor_at
        assert abs(future.level.mean()-row.bridge_target)<1e-9
        p.loc[p.pos.le(row.load_prefix_pitches),'level']=10000
        after=p[p.appearance_id.eq(row.appearance_id)&p.pos.between(row.load_prefix_pitches+1,row.load_prefix_pitches+core.UNIT[role])]
        assert abs(after.level.mean()-row.bridge_target)<1e-9

def test_saved_prefix_matches_independent_fixed_mix_and_strict_asof():
    f=pd.read_parquet(b.OUT/'features_2023.parquet')
    for role in ['SP','RP']:
        q=f[b.domain(f)&f.role.eq(role)&f.bridge_quality_known.eq(1)].sort_values('decision_id').iloc[0]
        s=pd.read_parquet(b.OUT/f'prefix_states_2023_{role}.parquet')
        s=s[s.appearance_id.eq(q.appearance_id)&s.available_at.lt(q.anchor_at)].sort_values('available_at').iloc[-1]
        assert s.available_at==q.available_at_bridge
        p=pd.read_parquet(b.OUT/f'prepared_2023_{role}.parquet')
        p=p[p.appearance_id.eq(q.appearance_id)]
        pos=int(s.bridge_prefix_pos)
        bucket=(pos-core.EARLY[role]-1)//core.UNIT[role]
        v=p[p.bucket.eq(bucket)&p.pos.le(pos)].groupby('pitch_type').agg(n=('qd','count'),value=('qd','mean'),mix=('mix','first'))
        good=v[v.n.ge(2)]
        assert good.mix.sum()>=.8
        expected=float((good.value*good.mix).sum())
        assert abs(expected-q.bridge_quality)<1e-8

def test_reference_model_uses_only_completed_past_and_reports_partial_history():
    import joblib
    for year in [2021,2022,2023,2024]:
        metadata=b.read(b.OUT/f'reference_metadata_{year}.json')
        for r in metadata:assert r['curve_reference_last_at']<r['available_at']==b.cutoff(year)
        t=joblib.load(b.OUT/f'reference_model_{year}_SP.joblib')['traits']
        assert t.loc[t.seasons.lt(2),'status'].eq('one_or_partial_season_provisional').all()
        if year<2023:assert t.seasons.lt(2).all()

def test_all_original_ids_run_labels_and_missing_channels_preserved():
    for year in [2021,2022,2023,2024]:
        f=pd.read_parquet(b.OUT/f'features_{year}.parquet');prior=pd.read_parquet(b.old.prev.OUT/f'features_{year}.parquet')
        for k in ['decision_id','target_observed','y_run']:pd.testing.assert_series_equal(f[k],prior[k])
        for value,flag in [('bridge_quality','bridge_quality_known'),('bridge_physical','bridge_physical_known'),('bridge_command','bridge_command_known')]:
            assert f.loc[f[flag].eq(0),value].isna().all()
        assert f.loc[~f.bridge_target_observed,'bridge_target'].isna().all()

def test_saved_forecasts_reproduce_and_fit_calibration_labels_precede_next_clock():
    import joblib
    from threadpoolctl import threadpool_limits
    for year in [2022,2023,2024]:
        for role in ['SP','RP']:
            split=pd.read_parquet(b.OUT/f'split_{year}_{role}.parquet')
            train=split[split.partition.eq('fit')];cal=split[split.partition.eq('calibration')]
            assert set(train.game_pk).isdisjoint(cal.game_pk)
            assert train.future_end.max()<cal.anchor_at.min()
            f=b.design(pd.read_parquet(b.OUT/f'scored_{year}_{role}.parquet')).iloc[::4000].copy()
            assert cal.future_end.max()<f.anchor_at.min()
            with threadpool_limits(limits=2):
                for v in b.VARIANTS:
                    model=joblib.load(b.OUT/f'model_{year}_{role}_{v}.joblib')
                    expected=model['model'].predict(f)+model['intercept']
                    np.testing.assert_allclose(expected,f['prediction_'+v],rtol=0,atol=1e-12)

def test_development_guard_not_changed_by_exposed_diagnostic():
    guard=b.read(b.OUT/'development_guard.json')
    assert guard['before2024']
    assert not any('2024' in k for k in guard['files'])
    for name,sha in guard['files'].items():assert b.digest(b.OUT/name)==sha
