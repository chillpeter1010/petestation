"""Audit16.4-7 identities, clocks, probability mass and reproducible OPE."""
from pathlib import Path
import sys
import json
import joblib
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_formal_evaluation as m
from scripts import evaluate_decision_formal as e


def main():
    assert m.read(m.OUT/'protocol.json')==m.protocol()
    assert m.read(m.OUT/'evaluation_protocol.json')==e.evaluation_protocol()
    previous=m.read(m.old.OUT/'prior_hashes.json')
    print(f'Checking {len(previous)} prior artifact hashes',flush=True)
    for path,digest in previous.items():assert m.old.b.digest(m.ROOT/path)==digest,path
    print('Prior artifacts unchanged; checking exploration and final study manifests',flush=True)
    old_manifest=m.read(m.old.OUT/'manifest.json')
    for path in old_manifest['files']:assert m.old.b.digest(m.old.OUT/path['path'])==path['sha256'],path['path']
    manifest=m.read(m.OUT/'manifest.json')
    for path,digest in manifest['files'].items():assert m.old.b.digest(m.OUT/path)==digest,path
    for path,digest in manifest['sources'].items():assert m.old.b.digest(m.ROOT/path)==digest,path
    total=0
    for year in [2021,2022,2023,2024]:
        f=pd.read_parquet(m.OUT/f'boundaries_{year}.parquet');c=pd.read_parquet(m.OUT/f'candidates_{year}.parquet')
        assert f.decision_id.is_unique and not c.duplicated(['decision_id','pitcher_id']).any()
        known=f.endpoint_observed.eq(1)
        assert f.loc[known,'endpoint_at'].ge(f.loc[known,'anchor_at']).all()
        assert f.loc[known,'endpoint_at'].le(f.loc[known,'game_closed_at']).all()
        assert f.loc[~known,['y_wpa','y_re24']].isna().all().all()
        assert f.loc[f.end_outs.ge(3),'end_bases'].eq(0).all()
        assert f.loc[known,'y_wpa'].between(-1,1).all()
        for clock in ['ability_at','pitch_at','snapshot_at']:assert (c[clock].isna()|c[clock].lt(c.anchor_at)).all()
        selected=c[c.chosen.eq(1)].merge(f[['decision_id','actual_actor']],on='decision_id',validate='one_to_one')
        assert selected.pitcher_id.eq(selected.actual_actor).all()
        if year==2021:assert f.loc[known,'anchor_at'].ge(pd.Timestamp('2021-07-01',tz='UTC').timestamp()).all()
        total+=len(f)
        print(f'{year}: endpoint/actor/candidate-clock contracts passed',flush=True)
    with m.threadpool_limits(limits=2):
        for year in [2022,2023,2024]:
            fit=m.read(m.OUT/f'fit_{year}.json')
            assert fit['fit_last_label']<fit['cal_first_anchor']<=fit['cal_last_label']<fit['validation_first_anchor']
            split=pd.read_parquet(m.OUT/f'split_{year}.parquet')
            assert split.groupby('game_pk').partition.nunique().max()==1
            assert split.anchor_at.ge(pd.Timestamp('2021-07-01',tz='UTC').timestamp()).all()
            f=pd.read_parquet(m.OUT/f'scored_{year}.parquet');c=pd.read_parquet(m.OUT/f'choices_{year}.parquet')
            e.audit_joint(f,c)
            assert c.loc[c.supported,'joint_probability'].ge(.005).all()
            sums=c.groupby('decision_id').q.sum()
            assert np.isclose(sums,0).any() or np.isclose(sums,1).all()
            assert np.all(np.isclose(sums,0)|np.isclose(sums,1))
            d=pd.read_parquet(m.OUT/f'evaluation_ledger_{year}.parquet')
            summary=m.read(m.OUT/f'evaluation_{year}.json')
            assert len(d)==summary['support_n']
            assert d.propensity.between(.05,.95).all() and d.supported_pool_n.ge(2).all()
            for row in summary['policy_values']:
                metric=row['metric'];policy=row['policy'];current=d['mu_continue_'+metric].to_numpy()
                mu=d['mu_behavior_'+metric].to_numpy() if policy=='historical_behavior' else np.where(d['alert_'+policy],d['mu_pool_'+metric],current)
                base=np.where(d.changed.eq(0),1/(1-d.propensity),0)/d.endpoint_observed_prob
                point=e.estimators(d['y_'+metric].to_numpy(),d['mu_actual_'+metric].to_numpy(),mu,current,
                    d[policy+'_ratio'].to_numpy(),np.asarray(base),d.endpoint_observed.eq(1).to_numpy())
                assert all(np.isclose(value,row['estimates'][key]) for key,value in point.items())
    sample=m.read(m.ROOT/'data/sample/petehub_pitcher_decision_formal_evaluation_v1.json')
    assert sample['completed_slices']==['16.4','16.5','16.6','16.7']
    assert not sample['formal_efficacy_passed'] and not sample['slice17_entry_allowed'] and not sample['recommendation_allowed'] and not sample['test2025_outcomes_examined']
    tracker=m.read(m.ROOT/'docs/PROJECT_TRACKER.json');project=next(p for p in tracker['projects'] if p['id']=='pitcher-decision-support')
    assert len(project['slices'])==62 and sum(s['status']=='done' for s in project['slices'])==56
    states={s['id']:s['status'] for s in project['slices']}
    assert all(states[s]=='done' for s in ['16','16.4','16.5','16.6','16.7'])
    assert all(states[str(s)]=='planned' for s in range(17,22))
    front=m.read(m.ROOT/'frontend/data/pitcherDecisionPlan.json')
    assert front['formalEvaluation']==sample and front['project']==project
    report={'version':m.OUT.name,'source_only_passed':True,'prior_artifacts_unchanged':len(previous),
        'exploration_artifacts_unchanged':len(old_manifest['files']),'new_artifacts_verified':len(manifest['files']),
        'boundaries':total,'fits':33,'progress':'56/62','formal_efficacy_passed':False,'slice17_entry_allowed':False,
        'test2025_outcomes_examined':False,'visual_acceptance':'pending_user'}
    m.save('audit.json',report);m.old.b.save_json(m.ROOT/'data/sample/petehub_pitcher_decision_formal_evaluation_audit_v1.json',report)
    print(report,flush=True)


if __name__=='__main__':main()
