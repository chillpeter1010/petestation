import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services import pitcher_feature_study as core
from app.services.pitcher_stamina_review import replay as original
from scripts import build_pitcher_feature_study as b

def frame(n):
    return pd.DataFrame(dict(decision_id=[str(i) for i in range(n)],game_pk=[1]*n,team_id=[1]*n,appearance_id=['a']*n,anchor_at=np.arange(n,dtype=float),inning=[1]*n,half=['top']*n,seen_pa_count=np.arange(n)))

def test_p0_exact_legacy_and_future_invariance():
    f=frame(12);scores=[-2,-2,1,1,-2,-2,np.nan,-2,1,-2,-2,1];eligible=[True]*12;clean=[True]*12
    pd.testing.assert_frame_equal(core.alert_replay(f,scores,eligible,0,clean),original(f,scores,eligible,0,clean),check_dtype=False)
    short=core.alert_replay(f.iloc[:5],scores[:5],eligible[:5],0,clean[:5])
    f['future_result']=100
    pd.testing.assert_frame_equal(short,core.alert_replay(f,scores,eligible,0,clean).iloc[:5])

def test_rearm_requires_observed_release_and_preserves_cooldown():
    f=frame(8);score=[-2,-2,1,1,-2,-2,-2,-2]
    assert core.alert_replay(f,score,[True]*8,0,[True]*8,'P0').emitted.sum()==1
    r=core.alert_replay(f,score,[True]*8,0,[True]*8,'P1')
    assert r.emitted.tolist()==[False,True,False,False,False,True,False,False]
    score[2]=np.nan
    assert core.alert_replay(f,score,[True]*8,0,[True]*8,'P1').emitted.sum()==1

def test_two_of_three_changes_only_persistence():
    f=frame(4);score=[-2,1,-2,1]
    assert not core.alert_replay(f,score,[True]*4,0,[True]*4,'P0').emitted.any()
    r=core.alert_replay(f,score,[True]*4,0,[True]*4,'P2')
    assert r.emitted.tolist()==[False,False,True,False]

def test_representations_keep_common_context_and_exclude_algebraic_triple():
    assert set(core.fields('A'))&set(core.fields('B'))==set(core.COMMON)
    assert set(core.fields('C'))==set(core.fields('A'))|set(core.fields('B'))
    assert not any(k.startswith('bridge_') for k in core.fields('B'))
    assert 'bridge_quality' not in core.fields('A')
    assert not any(k.startswith(('future','y_','prediction_')) for k in core.fields('C'))

def test_raw_invalid_sources_mask_location_and_physics():
    p=pd.DataFrame({k:[1.,2.] for k in core.RAW});p['source_valid']=[False,True];p['roster_pitcher']=True;p['alignment_status']='validated_order'
    q=core.raw_valid(p)
    assert q.loc[0,core.RAW].isna().all() and q.loc[1,core.RAW].notna().all()

def test_saved_raw_window_against_independent_fixed_mix():
    f=pd.read_parquet(b.OUT/'features_2021.parquet')
    for role in ['SP','RP']:
        q=f[f.role.eq(role)&f.raw_current_release_speed.notna()].sort_values('decision_id').iloc[0]
        p=core.raw_valid(pd.read_parquet(b.b.OUT/f'prepared_2021_{role}.parquet'))
        p=p[p.appearance_id.eq(q.appearance_id)]
        early=p[p.pos.le(b.b.core.EARLY[role])].groupby('pitch_type').size()/b.b.core.EARLY[role]
        bucket=(q.bridge_raw_pos-b.b.core.EARLY[role]-1)//b.b.core.UNIT[role]
        current=p[p.bucket.eq(bucket)&p.pos.le(q.bridge_raw_pos)].groupby('pitch_type').release_speed.agg(['mean','count'])
        current=current[current['count'].ge(2)].join(early.rename('mix')).dropna()
        expected=float((current['mean']*current.mix).sum()/current.mix.sum())
        assert abs(expected-q.raw_current_release_speed)<1e-8
        assert q.raw_available_at<q.anchor_at

def test_original_ids_labels_and_all_unknown_cases_retained():
    for y in [2021,2022]:
        f=pd.read_parquet(b.OUT/f'features_{y}.parquet');old=pd.read_parquet(b.b.OUT/f'features_{y}.parquet')
        for k in ['decision_id','bridge_target','bridge_target_observed','y_run']:pd.testing.assert_series_equal(f[k],old[k])
        assert f.loc[f.raw_available_at.notna(),'raw_available_at'].lt(f.loc[f.raw_available_at.notna(),'anchor_at']).all()
