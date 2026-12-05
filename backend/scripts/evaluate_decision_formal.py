"""16.5-7 common-support policy diagnostics with explicit assumptions/gates."""
from pathlib import Path
import argparse
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_formal_evaluation as model

OUT=model.OUT
SEED=model.SEED


def estimators(truth,mu_actual,mu_policy,mu_continue,ratio,baseline_ratio,observed,cap=None,weights=None):
    w=np.ones(len(truth)) if weights is None else np.asarray(weights,float)
    if cap is not None:
        ratio=np.minimum(ratio,cap);baseline_ratio=np.minimum(baseline_ratio,cap)
    residual=np.where(observed,np.nan_to_num(truth)-mu_actual,0.)
    wr=w*ratio*observed;wb=w*baseline_ratio*observed
    direct=float(np.average(mu_policy-mu_continue,weights=w))
    dr=float(np.average(mu_policy-mu_continue+(ratio-baseline_ratio)*residual,weights=w))
    snips=float(np.dot(wr,np.nan_to_num(truth))/wr.sum()-np.dot(wb,np.nan_to_num(truth))/wb.sum()) if wr.sum()>0 and wb.sum()>0 else None
    return {'direct':direct,'SNIPS':snips,'DR':dr}


def interval(frame,arrays,reps=200):
    rng=np.random.default_rng(SEED)
    gi,games=pd.factorize(frame.game_pk);pi,pitchers=pd.factorize(frame.outgoing_pitcher_id)
    samples={key:[] for key in ['direct','SNIPS','DR']}
    for _ in range(reps):
        weights=rng.multinomial(len(games),np.full(len(games),1/len(games)))[gi]*rng.multinomial(len(pitchers),np.full(len(pitchers),1/len(pitchers)))[pi]
        if not weights.sum():continue
        values=estimators(*arrays,weights=weights)
        for key,value in values.items():
            if value is not None:samples[key].append(value)
    return {key:[float(v) for v in np.quantile(values,[.025,.975])] if values else None for key,values in samples.items()}


def add_policies(frame,year):
    risks=[];limits={r['role']:r for r in model.read(OUT/f'thresholds_{year}.json')}
    for role in ['SP','RP']:
        part=pd.read_parquet(model.old.pe.OUT/f'scored_{year}_{role}.parquet',columns=['decision_id','hgb_full_run'])
        bundle=joblib.load(model.old.pe.OUT/f'model_{year}_{role}_run_hgb_full.joblib')
        part['risk_threshold']=bundle['warning_threshold'];risks.append(part)
    result=frame.merge(pd.concat(risks),on='decision_id',validate='one_to_one')
    scores={'risk':result.hgb_full_run,'pitch':result.current_pitches,'li':result.li_proxy}
    for name,score in scores.items():
        result['risk']=score
        result['threshold']=result.risk_threshold if name=='risk' else result.role.map({role:limits[role][name] for role in limits})
        replay_columns=['decision_id','game_pk','team_id','appearance_id','role','inning','half','anchor_at','seen_pa_count','risk','threshold']
        replay=model.old.replay_frame(result[replay_columns])
        mapping=replay.set_index('decision_id').emitted
        result['alert_'+name]=result.decision_id.map(mapping).astype(bool)
    return result


def audit_joint(frame,candidates):
    csum=candidates.groupby('decision_id').choice_probability.sum()
    assert np.allclose(csum,1.)
    full=candidates.groupby('decision_id').joint_probability.sum()
    mass=(1-frame.propensity)+frame.propensity*(1-frame.pool_member_prob)+frame.decision_id.map(full).fillna(0.)
    assert np.allclose(mass,1.)
    assert frame.propensity.between(0,1).all() and frame.endpoint_observed_prob.between(0,1).all()
    for key in ['ability_at','pitch_at','snapshot_at']:
        assert (candidates[key].isna()|candidates[key].lt(candidates.anchor_at)).all()


def evaluation_protocol():
    return {'source_sha256':model.old.b.digest(Path(__file__)),'fit_protocol_sha256':model.old.b.digest(OUT/'protocol.json'),
            'methods':'direct, self-normalized IPS, DR on same fixed support;200 game*player conditional bootstrap; ratios include endpoint observation',
            'scope':'nominal single-index diagnostics; original confirmed-availability strategy not identified'}


def evaluate(year):
    assert model.read(OUT/'protocol.json')==model.protocol()
    assert model.read(OUT/'evaluation_protocol.json')==evaluation_protocol(),'Initialize protocol once with --freeze before parallel evaluation'
    frame=pd.read_parquet(OUT/f'scored_{year}.parquet')
    candidates=pd.read_parquet(OUT/f'choices_{year}.parquet')
    print(f'16.5/6 {year}: joint mass and candidate clocks',flush=True)
    audit_joint(frame,candidates)
    frame=add_policies(frame,year)
    print(f'16.5 {year}: risk/pitch/LI replay complete',flush=True)
    primary=frame.role.eq('SP')|(frame.role.eq('RP')&frame.phase.eq('within_inning')&frame.usage_profile.eq('short_profile'))
    support=primary&frame.past_cell_support&frame.propensity.between(.05,.95)&frame.endpoint_observed_prob.ge(.1)&frame.supported_pool_n.ge(2)
    frame['evaluation_support']=support
    chosen=candidates[candidates.chosen.eq(1)].set_index('decision_id')
    frame['actual_joint']=np.where(frame.changed.eq(0),1-frame.propensity,
        frame.decision_id.map(chosen.joint_probability).fillna(frame.propensity*(1-frame.pool_member_prob)))
    frame['chosen_q']=frame.decision_id.map(chosen.q).fillna(0.)
    #Behavior-policy means retain explicit outside-pool probability mass.
    with threadpool_limits(limits=2):
        outside=frame.copy()
        outside[model.ACTOR]=np.nan;outside['action_kind']='outside'
        for metric in ['wpa','re24']:
            bundle=joblib.load(OUT/f'outcome_{year}_bounded_{metric}.joblib')
            outside_mu=bundle.predict(model.design(outside,True))
            pool_mu=(candidates['mu_'+metric]*candidates.choice_probability).groupby(candidates.decision_id).sum()
            frame['mu_behavior_'+metric]=(1-frame.propensity)*frame['mu_continue_'+metric]+frame.propensity*(frame.pool_member_prob*frame.decision_id.map(pool_mu).fillna(0.)+(1-frame.pool_member_prob)*outside_mu)
    balance_rows=[]
    for role,phase in [('SP','between_innings'),('SP','within_inning'),('RP','within_inning')]:
        group=frame[support&frame.role.eq(role)&frame.phase.eq(phase)].reset_index(drop=True)
        if not len(group):continue
        for key in model.balance.FULLCAT:group[key]=group[key].astype('string').fillna('unknown').astype(str)
        for scheme in ['overlap','ipw']:
            row=model.balance.diagnostics(group,group.propensity.to_numpy(),scheme)
            row.update(role=role,phase=phase)
            row['action_ece']=model.balance.old.binary_metrics(group.changed.to_numpy(int),group.propensity.to_numpy(),float(group.changed.mean()))['ece']
            row['full_gate']=bool(row['diagnostic_gate'] and row['action_ece']<=.03)
            balance_rows.append(row)
    risk_rows=[]
    for role,g in frame.groupby('role'):
        known=g.target_observed.fillna(False).astype(bool)
        common_known=known&g.hgb_full_run.notna()&g.current_pitches.notna()&g.li_proxy.notna()
        for name,score in [('risk',g.hgb_full_run),('pitch',g.current_pitches),('li',g.li_proxy)]:
            usable=common_known;alerts=g['alert_'+name];ak=alerts&known
            risk_rows.append({'role':role,'policy':name,'boundaries':len(g),'alerts':int(alerts.sum()),'early':int((alerts&g.inning.le(3)).sum()),
                'unknown_alerts':int((alerts&~known).sum()),'observed_run_positive':int(g.loc[ak,'y_run'].sum()),
                'observed_ppv':float(g.loc[ak,'y_run'].mean()) if ak.any() else None,
                'same_case_auc':float(roc_auc_score(g.loc[usable,'y_run'],score[usable])) if g.loc[usable,'y_run'].nunique()==2 else None,
                'known_cases':int(usable.sum()),'burden_note':'past-cal90th-percentile cutoffs with identical persistence/cooldown; realized alert counts differ; PPV must be read with burden'})
    evaluation=frame[support].copy().reset_index(drop=True)
    rows=[]
    for policy in ['risk','pitch','li','historical_behavior']:
        print(f'16.7 {year}/{policy}: direct/SNIPS/DR diagnostics on {len(evaluation):,} support cases',flush=True)
        g=evaluation
        if not len(g):continue
        change=g['alert_'+policy].astype(float).to_numpy() if policy!='historical_behavior' else None
        baseline_ratio=np.where(g.changed.eq(0),1/(1-g.propensity),0.)/g.endpoint_observed_prob
        if policy=='historical_behavior':
            ratio=1/g.endpoint_observed_prob.to_numpy()
        else:
            pi=np.where(g.changed.eq(0),1-change,change*g.chosen_q)
            ratio=pi/np.maximum(g.actual_joint.to_numpy(),1e-12)/g.endpoint_observed_prob.to_numpy()
        actual_known=g.endpoint_observed.eq(1).to_numpy()
        for metric in ['wpa','re24']:
            current=g['mu_continue_'+metric].to_numpy()
            mu=g['mu_behavior_'+metric].to_numpy() if change is None else np.where(change,g['mu_pool_'+metric],current)
            arrays=(g['y_'+metric].to_numpy(),g['mu_actual_'+metric].to_numpy(),mu,current,np.asarray(ratio),np.asarray(baseline_ratio),actual_known)
            point=estimators(*arrays)
            bounds=interval(g,arrays)
            rows.append({'policy':policy,'metric':metric,'n':len(g),'games':int(g.game_pk.nunique()),'pitchers':int(g.outgoing_pitcher_id.nunique()),
                'policy_change_points':int(change.sum()) if change is not None else None,
                'estimates':point,'intervals95':bounds,'policy_weights':model.balance.old.weight_summary(np.asarray(ratio)[actual_known]),
                'continue_weights':model.balance.old.weight_summary(np.asarray(baseline_ratio)[actual_known]),
                'caps':[{'cap':cap,**estimators(*arrays,cap=cap)} for cap in [10,20,50]],
                'residual_shift_sensitivity_wpa':[{'shift':shift,'DR':point['DR']+shift*float(np.mean(np.asarray(ratio)-baseline_ratio))} for shift in [-.01,-.005,.005,.01]] if metric=='wpa' else [],
                'status':'nominal_single_index_assumption_dependent_diagnostic'})
        #Retain per-row weights and nuisance values to reproduce comparisons and paired contrasts.
        evaluation[policy+'_ratio']=np.asarray(ratio)
    comparisons=[]
    if len(evaluation):
        g=evaluation
        for metric in ['wpa','re24']:
            change=g.alert_risk.to_numpy(bool);risk_mu=np.where(change,g['mu_pool_'+metric],g['mu_continue_'+metric])
            arrays=(g['y_'+metric].to_numpy(),g['mu_actual_'+metric].to_numpy(),risk_mu,g['mu_behavior_'+metric].to_numpy(),
                    g.risk_ratio.to_numpy(),g.historical_behavior_ratio.to_numpy(),g.endpoint_observed.eq(1).to_numpy())
            comparisons.append({'comparison':'risk_minus_historical_behavior','metric':metric,'estimates':estimators(*arrays),'intervals95':interval(g,arrays)})
    group_reports=[]
    for role,g in evaluation.groupby('role'):
        group_reports.append({'role':role,'n':len(g),'risk_change_points':int(g.alert_risk.sum()),
            'observed_endpoints':int(g.endpoint_observed.sum()),'later_actor_changes':int(g.later_actor_changes.gt(0).sum())})
    write_frame=evaluation
    model.write(write_frame,f'evaluation_ledger_{year}.parquet')
    model.write(frame[['decision_id','game_pk','role','phase','evaluation_support','alert_risk','alert_pitch','alert_li']],f'policy_ledger_{year}.parquet')
    summary={'year':year,'boundaries':len(frame),'primary_n':int(primary.sum()),'support_n':int(support.sum()),'groups':group_reports,
        'balance':balance_rows,'warnings':risk_rows,'policy_values':rows,'coach_comparison':comparisons,
        'formal_nominal_balance_passed':bool(balance_rows and all(r['full_gate'] for r in balance_rows if r['scheme']=='ipw')),
        'original_confirmed_availability_policy_status':'not_identified_missing_availability_and_validated_multilight_value_rule',
        'recommendation_allowed':False,'test2025_outcomes_examined':False}
    model.save(f'evaluation_{year}.json',summary)
    print(f'16.7 {year}: complete; nominal balance={summary["formal_nominal_balance_passed"]}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,choices=[2022,2023,2024]);parser.add_argument('--freeze',action='store_true');args=parser.parse_args()
    if args.freeze:
        value=evaluation_protocol()
        if (OUT/'evaluation_protocol.json').exists():assert model.read(OUT/'evaluation_protocol.json')==value
        else:model.save('evaluation_protocol.json',value)
        print('16.5-7 evaluation protocol initialized',flush=True)
    elif args.year:
        with threadpool_limits(limits=2):evaluate(args.year)
    else:parser.error('Provide --freeze or --year')
