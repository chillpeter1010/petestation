import sys
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_pitcher_feature_study as s
from scripts import evaluate_pitcher_feature_study as e

def test_frozen_development_guards_and_implementations():
    s.verify_guard('representation_guard.json');s.verify_guard('analysis_development_guard.json')
    for file in ['representation_implementation.json','analysis_implementation.json']:
        d=s.read(s.OUT/file);d=d.get('files',d)
        for name,sha in d.items():assert s.digest(s.ROOT/name)==sha

def test_saved_representations_reproduce_without_targets():
    with warnings.catch_warnings(),threadpool_limits(limits=2):
        warnings.simplefilter('ignore',DeprecationWarning)
        for role in ['SP','RP']:
            f=s.design(pd.read_parquet(s.OUT/f'scored_2024_{role}.parquet')).iloc[::3000].copy()
            for rep in ['A','B','C']:
                model=e.joblib.load(s.OUT/f'model_2024_{role}_{rep}.joblib')
                expected=model['model'].predict(f)+model['intercept']
                np.testing.assert_allclose(expected,f['p_'+rep],rtol=0,atol=1e-12)
                assert model['numeric']==s.core.fields(rep)

def test_archival_policy_zero_reproduced_full_stream():
    for role,original in [('SP','S2'),('RP','S0')]:
        new=pd.read_parquet(s.OUT/f'replay_2024_{role}_REG_P0.parquet')
        old=pd.read_parquet(s.prev.OUT/f'replay_2024_{role}_{original}.parquet')
        pd.testing.assert_frame_equal(new,old,check_dtype=False)
        threshold=next(t for t in s.read(s.OUT/f'analysis_2024_{role}.json')['thresholds'] if t['name']=='REG_P0')
        assert threshold['selected']['q']==.1
        assert threshold['selected']['alerts_per100']<=threshold['budget']+.5

def test_rearming_extra_emissions_require_actual_release():
    for role in ['SP','RP']:
        f=pd.read_parquet(s.OUT/f'analysis_scored_2024_{role}.parquet',columns=['decision_id','appearance_id','anchor_at'])
        l=pd.read_parquet(s.OUT/f'replay_2024_{role}_REG_P1.parquet').merge(f,on='decision_id')
        for _,g in l.groupby('appearance_id'):
            if g.emitted.sum()<2:continue
            g=g.sort_values('anchor_at').reset_index(drop=True);positions=np.flatnonzero(g.emitted)
            for start,end in zip(positions[:-1],positions[1:]):assert g.iloc[start+1:end].released.any()

def test_probability_predictions_and_clocks_reproduce():
    with warnings.catch_warnings(),threadpool_limits(limits=2):
        warnings.simplefilter('ignore',DeprecationWarning)
        for role in ['SP','RP']:
            f=s.design(pd.read_parquet(s.OUT/f'analysis_scored_2024_{role}.parquet')).iloc[::3000]
            bundle=e.joblib.load(s.OUT/f'classifier_2024_{role}.joblib')
            p=np.full(len(f),bundle['prior']) if bundle['model'] is None else bundle['model'].predict_proba(f)[:,1]
            logit=np.log(np.clip(p,1e-8,1-1e-8)/np.clip(1-p,1e-8,1))
            expected=e.sigmoid_predict(bundle['calibration'],logit)
            np.testing.assert_allclose(expected,f.risk_classifier,rtol=0,atol=1e-12)
            report=s.read(s.OUT/f'analysis_2024_{role}.json')
            assert report['fit_last_label']<report['cal_first_anchor']
            assert report['cal_last_label']<report['evaluation_first_anchor']
            assert np.isfinite(expected).all() and ((expected>=0)&(expected<=1)).all()

def test_early_capture_and_unknown_counts_independent_join():
    for role in ['SP','RP']:
        f=pd.read_parquet(s.OUT/f'analysis_scored_2024_{role}.parquet').set_index('decision_id')
        report=s.read(s.OUT/f'analysis_2024_{role}.json')
        for a in report['primary']:
            l=pd.read_parquet(s.OUT/f'replay_2024_{role}_{a["name"]}.parquet').set_index('decision_id')
            q=f[f.primary];l=l.loc[q.index]
            events=q.monitor&q.clean&q.future_known&q.future_low.fillna(False)
            assert int(events.sum())==a['clean_low_events']
            assert int((events&l.active&l.activation_clean).sum())==a['early_captured']
            assert int((l.emitted&~q.future_known).sum())==a['unknown_alerts']
            assert int(l.emitted.sum())==a['alerts']

def test_representation_selection_not_rescued_by_diagnostic():
    selection=s.read(s.OUT/'representation_selection.json')
    assert all(not x['selection_uses_2024'] for x in selection)
    a=s.read(s.OUT/'adoption.json')
    assert a['old19_run_predictor']=='R0' and not a['recommendation_allowed']
    assert not any(x['automatic_alerts'] or x['independent_holdout'] for x in a['roles'])
    assert all(not any(x['warning_exploratory_support'].values()) for x in a['roles'])
    assert not s.read(s.OUT/'handoff22.json')['inference_package_completed']

def test_learning_curve_prespecified_and_not_used_for_selection():
    for year in [2022,2023]:
        for role in ['SP','RP']:
            c=s.read(s.OUT/f'learning_{year}_{role}.json')
            assert not c['selection_used'] and c['new_fits']==2
            assert [x['fraction'] for x in c['rows']]==[.25,.5,1.]
            assert len({x['fit_n'] for x in c['rows']})==3
    d=s.read(s.OUT/'feature_dependence.json')
    assert d['method_sha256']==s.digest(s.ROOT/'backend/scripts/diagnose_pitcher_feature_dependence.py')
