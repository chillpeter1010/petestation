import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import review_pitcher_stamina_bridge as r

def test_development_and_original_code_guards_unchanged():
    for name,sha in r.read(r.OUT/'warning_development_guard.json')['files'].items():assert r.b.digest(r.ROOT/name)==sha
    for name,sha in r.read(r.OUT/'code_at_freeze.json').items():assert r.b.digest(r.ROOT/name)==sha

def test_quantile_uses_all_eligible_past_pa_including_unknown_future():
    for role in ['SP','RP']:
        cal=pd.read_parquet(r.OUT/f'calibration_2024_{role}.parquet')
        past=pd.concat([pd.read_parquet(r.b.OUT/f'features_{y}.parquet') for y in [2021,2022,2023]],ignore_index=True)
        f=past.merge(cal,on=['decision_id','game_pk','anchor_at'],validate='one_to_one')
        assert len(f)==len(cal) and f.game_closed_at.max()<r.b.cutoff(2024)
        for t in r.read(r.OUT/f'thresholds_2024_{role}.json')['rows']:
            valid=r.valid(f,t['variant']);values=r.scores(f,t['variant'])[valid]
            assert t['eligible_n']==len(values)
            assert abs(values.quantile(.1)-t['threshold'])<1e-12
        assert (r.domain(f)&~f.bridge_target_observed).any()

def test_ppv_unknown_and_early_capture_against_independent_join():
    for role in ['SP','RP']:
        f=pd.read_parquet(r.OUT/f'labels_2024_{role}.parquet')
        reports=r.read(r.OUT/f'results_2024_{role}.json')
        for v in ['S0','S2']:
            l=pd.read_parquet(r.OUT/f'replay_2024_{role}_{v}.parquet').set_index('decision_id')
            g=f[f.primary].set_index('decision_id');a=l.loc[g.index]
            emitted=a[a.emitted];known=g.loc[emitted.index].future_known
            actual=next(x for x in reports['primary'] if x['variant']==v)
            assert len(emitted)==actual['alerts'] and int((~known).sum())==actual['unknown_alerts']
            truth=g.loc[emitted.index[known],'future_low'].to_numpy(bool)
            assert abs(truth.mean()-actual['ppv'])<1e-12
            events=g.monitor&g.future_known&g.clean&g.future_low.fillna(False)
            assert int(events.sum())==actual['clean_low_events']
            assert int((events&a.active&a.activation_clean).sum())==actual['early_captured']

def test_no_early_inning_or_unknown_source_shortcuts():
    for role in ['SP','RP']:
        f=pd.read_parquet(r.OUT/f'labels_2024_{role}.parquet')
        l=pd.read_parquet(r.OUT/f'replay_2024_{role}_S2.parquet')
        assert l.decision_id.equals(f.decision_id)
        assert l.high[f.inning.le(3)].any()
        assert not l.loc[~f.in_domain,'emitted'].any()
        assert not (l.unknown_reset&l.released).any()

def test_adoption_separates_prediction_monitoring_alerts_and_causal_claims():
    a=r.read(r.OUT/'adoption.json')
    assert a['old19_run_predictor']=='R0'
    assert not any(a[k] for k in ['formal_stamina_replaced','recommendation_allowed','physiological_calibration_passed','causal_efficacy_passed','test2025_outcomes_examined'])
    assert next(x for x in a['roles'] if x['role']=='SP')['research_predictor']=='S2'
    assert next(x for x in a['roles'] if x['role']=='RP')['research_predictor']=='S0'
    assert not any(x['alert_product_enabled'] or x['independent_holdout_passed'] for x in a['roles'])
    assert all(x['use']=='experimental_gray_by_default' for x in a['channels'] if x['channel']=='Command')
    assert all(not x['predictive_increment_qualified'] for x in a['channels'] if x['channel'] in ['Quality','Physical','Command'])

def test_versioned_handoff_and_completed_manifest_integrity():
    c=r.read(r.OUT/'handoff_contract.json')
    assert c['measurement_version']==r.b.OUT.name and c['version']==r.OUT.name
    assert c['identity']==['decision_id','game_pk','team_id','appearance_id','outgoing_pitcher_id','anchor_at']
    assert not c['publication']['recommendation_allowed'] and not c['alerts']['production_enabled']
    for name,sha in r.read(r.OUT/'manifest.json')['files'].items():assert r.b.digest(r.ROOT/name)==sha,name
