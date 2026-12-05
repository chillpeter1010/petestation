"""21.4-21.6 fixed-representation risk/policy evaluation; no Cartesian search."""
from __future__ import annotations
import argparse
import warnings
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import average_precision_score
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_pitcher_feature_study as s

OUT=s.OUT;ROOT=s.ROOT;b=s.b;core=s.core;prev=s.prev
read=s.read;save=s.save

def choice(role):return next(x['selected'] for x in read(OUT/'representation_selection.json') if x['role']==role)
def columns(rep,role):return (b.fields('S2' if role=='SP' else 'S0'),b.old.prev.old.f.FULLCAT) if rep=='ARCH' else (core.fields(rep),core.CATS)
def regression(year,role,rep,f):
    path=b.OUT/f'model_{year}_{role}_{"S2" if role=="SP" else "S0"}' if rep=='ARCH' else OUT/f'model_{year}_{role}_{rep}'
    bundle=joblib.load(str(path)+'.joblib')
    return bundle['model'].predict(f)+bundle['intercept']

def trans(numeric,cats,linear=False):
    num=make_pipeline(SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True),StandardScaler()) if linear else 'passthrough'
    return ColumnTransformer([('num',num,numeric),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),cats)],sparse_threshold=0.)

def learning(year,role):
    assert year in [2022,2023]
    train,cal,_,_,_=s.partition(year,role);rep=choice(role);numeric,cats=columns(rep,role);rows=[]
    with threadpool_limits(limits=2):
        for frac in [.25,.5,1.]:
            t=train.sample(frac=frac,random_state=s.SEED).sort_values(['anchor_at','decision_id']) if frac<1 else train
            if frac==1:
                path=b.OUT/f'model_{year}_{role}_{"S2" if role=="SP" else "S0"}' if rep=='ARCH' else OUT/f'model_{year}_{role}_{rep}'
                model=joblib.load(str(path)+'.joblib')['model']
            else:
                model=make_pipeline(trans(numeric,cats),HistGradientBoostingRegressor(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,max_bins=63,early_stopping=False,random_state=b.old.prev.old.SEED))
                model.fit(t,t.bridge_target);joblib.dump(model,OUT/f'learning_model_{year}_{role}_{frac}.joblib')
            rows.append(dict(fraction=frac,fit_n=len(t),fit_games=int(t.game_pk.nunique()),train_rmse=b.metrics(t.bridge_target,model.predict(t))['rmse'],cal_rmse=b.metrics(cal.bridge_target,model.predict(cal))['rmse']))
    save(f'learning_{year}_{role}.json',dict(year=year,role=role,representation=rep,rows=rows,selection_used=False,new_fits=2,
        scope='Uncalibrated fit vs unchanged later calibration; fixed-capacity descriptive curve, not independent validation or proof of a causal missing factor.'))
    print(f'21.5 {year}/{role}: prespecified learning diagnostic saved',flush=True)

def sigmoid_fit(score,y,prior):
    y=np.asarray(y,int)
    if min(int(y.sum()),len(y)-int(y.sum()))<10:return dict(model=None,prior=prior,reason='calibration_class_support')
    model=LogisticRegression(C=1.,max_iter=500).fit(np.asarray(score).reshape(-1,1),y)
    if model.coef_[0,0]<=0:return dict(model=None,prior=prior,reason='nonpositive_calibration_slope')
    return dict(model=model,prior=prior,reason=None)
def sigmoid_predict(bundle,score):
    return np.full(len(score),bundle['prior']) if bundle['model'] is None else bundle['model'].predict_proba(np.asarray(score).reshape(-1,1))[:,1]

def make_labels(f,year,role):
    cols=['decision_id','future_known','future_level','future_low','starts','ends','primary','monitor','clean','in_domain']
    labels=pd.read_parquet(prev.OUT/f'labels_{year}_{role}.parquet',columns=cols)
    f=f.merge(labels,on='decision_id',validate='one_to_one')
    assert f.monitor.equals(b.domain(f).rename('monitor'))
    return f

def ppv_metrics(y,p):
    m=b.old.prev.metrics(y,p)
    return {k:m[k] for k in ['n','positive','brier','ece','log_loss']}

def rate(f,l):
    mask=b.primary(f,str(f.role.iloc[0]));g=f[mask];ledger=l.set_index('decision_id').loc[g.decision_id]
    return 100*int(ledger.emitted.sum())/max(1,g.appearance_id.nunique())

def choose_threshold(cal,score,policy,budget):
    eligible=prev.domain(cal)&np.isfinite(score);candidates=[]
    for q in [.02,.05,.1]:
        threshold=float(np.quantile(np.asarray(score)[eligible],q))
        ledger=core.alert_replay(cal,score,eligible,threshold,prev.clean(cal),policy)
        actual=rate(cal,ledger);candidates.append(dict(q=q,threshold=threshold,alerts_per100=actual,within_budget=bool(actual<=budget+.5)))
    allowed=[c for c in candidates if c['within_budget']]
    chosen=allowed[-1] if allowed else dict(q=None,threshold=None,alerts_per100=0.,within_budget=True)
    return dict(policy=policy,budget=budget,selected=chosen,candidates=candidates,disabled=not bool(allowed))

def pair(f,base,new,metric,confidence=.99375):
    g=f[f.monitor&f.primary&f.future_known&f.clean].copy();y=g.future_low.to_numpy(int)
    if metric=='capture':
        a=new.set_index('decision_id').loc[g.decision_id];z=base.set_index('decision_id').loc[g.decision_id]
        da=(a.active&a.activation_clean).to_numpy(float);dz=(z.active&z.activation_clean).to_numpy(float)
    else:da=g.risk_classifier.to_numpy();dz=-g.selected_prediction.to_numpy()
    _,gi=np.unique(g.game_pk,return_inverse=True);_,pi=np.unique(g.outgoing_pitcher_id,return_inverse=True)
    rng=np.random.default_rng(s.SEED);draw=[]
    def value(w):
        if metric=='capture':return float(np.sum(w*y*(da-dz))/np.sum(w*y))
        baseline=average_precision_score(y,dz,sample_weight=w)
        return float(average_precision_score(y,da,sample_weight=w)/baseline-1)
    if y.sum():
        point=value(np.ones(len(g)))
        for _ in range(s.REPS):
            w=rng.poisson(1,gi.max()+1)[gi]*rng.poisson(1,pi.max()+1)[pi]
            if (w*y).sum():draw.append(value(w))
    else:point=None
    alpha=(1-confidence)/2
    return dict(metric=metric,n=len(g),positive=int(y.sum()),games=int(g.game_pk.nunique()),pitchers=int(g.outgoing_pitcher_id.nunique()),
        support=bool(len(g)>=500 and y.sum()>=30 and g.game_pk.nunique()>=50 and g.outgoing_pitcher_id.nunique()>=30),
        difference=point,interval=np.quantile(draw,[alpha,1-alpha]).tolist() if draw else None,confidence=confidence,fixed_models=True,
        ap_baseline=float(average_precision_score(y,dz)) if metric=='ap' and y.sum() else None,ap_new=float(average_precision_score(y,da)) if metric=='ap' and y.sum() else None)

def run(year,role):
    assert read(OUT/'protocol.json')==s.protocol()
    if year==2024:s.verify_guard('analysis_development_guard.json')
    implementation={p.relative_to(ROOT).as_posix():s.digest(p) for p in [Path(__file__),ROOT/'backend/app/services/pitcher_feature_study.py']}
    if (OUT/'analysis_implementation.json').exists():assert read(OUT/'analysis_implementation.json')==implementation
    else:save('analysis_implementation.json',implementation)
    train,cal,ca,f,flow=s.partition(year,role);rep=choice(role);numeric,cats=columns(rep,role)
    with threadpool_limits(limits=2):
        rp=regression(year,role,rep,f);rc=regression(year,role,rep,cal);rca=regression(year,role,rep,ca)
        y=train.bridge_target.le(-5).to_numpy(int);yc=cal.bridge_target.le(-5).to_numpy(int);prior=float((y.sum()+1)/(len(y)+2))
        model=None;caught=[]
        if min(int(y.sum()),len(y)-int(y.sum()))>=10:
            model=make_pipeline(trans(numeric,cats,True),LogisticRegression(C=.1,max_iter=1000,random_state=b.old.prev.old.SEED))
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always',ConvergenceWarning);model.fit(train,y)
        def probability(q):return np.full(len(q),prior) if model is None else model.predict_proba(q)[:,1]
        logit=lambda q:np.log(np.clip(q,1e-8,1-1e-8)/np.clip(1-q,1e-8,1))
        regcal=sigmoid_fit(-rc,yc,prior);clfcal=sigmoid_fit(logit(probability(cal)),yc,prior)
        f['risk_regression']=sigmoid_predict(regcal,-rp);f['risk_classifier']=sigmoid_predict(clfcal,logit(probability(f)))
        cap=probability(ca);classifier_cal_score=-sigmoid_predict(clfcal,logit(cap))
        joblib.dump(dict(model=model,calibration=clfcal,regression_calibration=regcal,representation=rep,numeric=numeric,categorical=cats,prior=prior),OUT/f'classifier_{year}_{role}.joblib')
    f['selected_prediction']=rp
    f=make_labels(f,year,role)
    f.to_parquet(OUT/f'analysis_scored_{year}_{role}.parquet',index=False,compression='zstd')
    ca=ca.copy();baseline_threshold=float(np.quantile(rca[prev.domain(ca)],.1))
    basecal=core.alert_replay(ca,rca,prev.domain(ca),baseline_threshold,prev.clean(ca),'P0');budget=rate(ca,basecal)
    rows=[];thresholds=[];ledgers={};diagnostics=[]
    tasks=[('REG_P0','P0',rp,rca),('REG_P1','P1',rp,rca),('REG_P2','P2',rp,rca),('CLF_P0','P0',-f.risk_classifier.to_numpy(),classifier_cal_score)]
    for name,policy,score,calscore in tasks:
        t=choose_threshold(ca,calscore,policy,budget);t['name']=name;thresholds.append(t)
        l=core.alert_replay(f,score,prev.domain(f),t['selected']['threshold'],f.clean,policy);ledgers[name]=l
        l.to_parquet(OUT/f'replay_{year}_{role}_{name}.parquet',index=False,compression='zstd')
        result=prev.summary(f,l,f.primary);result['false_observed_per100']=100*result['false_observed_alerts']/max(1,result['appearances'])
        rows.append(dict(name=name,**result))
        for label,mask in [('full_role',pd.Series(True,index=f.index)),('innings1_3',f.inning.le(3)),('short_prefix_le20',f.load_prefix_pitches.le(20)),('extended_profile',f.usage_profile.eq('extended_profile')),('within_inning',f.phase.eq('within_inning'))]:
            diagnostics.append(dict(name=name,population=label,**prev.summary(f,l,mask)))
        print(f'21.4 {year}/{role}/{name}: q{t["selected"]["q"]},past budget{budget:.3f},full stream replay',flush=True)
    comparisons=[]
    for name in ['REG_P1','REG_P2','CLF_P0']:
        comparisons.append(dict(new=name,base='REG_P0',**pair(f,ledgers['REG_P0'],ledgers[name],'capture')))
    ap=pair(f,None,None,'ap')
    known=f[f.monitor&f.primary&f.future_known]
    risks={name:ppv_metrics(known.future_low.to_numpy(int),known[column]) for name,column in [('REG','risk_regression'),('CLF','risk_classifier')]}
    save(f'analysis_{year}_{role}.json',dict(year=year,role=role,representation=rep,thresholds=thresholds,primary=rows,diagnostics=diagnostics,
        capture_comparisons=comparisons,classifier_ap=ap,risk_metrics=risks,train_n=len(train),cal_n=len(cal),flow=flow,
        classifier_fitted=model is not None,convergence_warning=any(isinstance(w.message,ConvergenceWarning) for w in caught),
        classifier_fallback=clfcal['reason'],regression_fallback=regcal['reason'],fit_last_label=float(train.future_end.max()),cal_first_anchor=float(cal.anchor_at.min()),cal_last_label=float(cal.future_end.max()),evaluation_first_anchor=float(f.anchor_at.min())))
    print(f'21.5 {year}/{role}: calibrated risk, paired capture/AP and burden saved',flush=True)

def development():
    assert not list(OUT.glob('analysis_2024*'))
    roles=[]
    for role in ['SP','RP']:
        reports=[read(OUT/f'analysis_{y}_{role}.json') for y in [2022,2023]];gates={}
        for name in ['REG_P1','REG_P2','CLF_P0']:
            cases=[]
            for r in reports:
                a=next(x for x in r['primary'] if x['name']==name);z=next(x for x in r['primary'] if x['name']=='REG_P0');c=next(x for x in r['capture_comparisons'] if x['new']==name)
                checks=dict(support=c['support'],capture=c['difference'] is not None and c['difference']>=.02 and c['interval'][0]>0,
                    ppv=a['observed_alerts']>=30 and a['ppv'] is not None and z['ppv'] is not None and a['ppv']>=z['ppv']-.02,
                    false_alerts=a['false_observed_per100']<=z['false_observed_per100']+.5,
                    burden=a['alerts_per100']<=z['alerts_per100']+.5,
                    unknown=a['unknown_alert_fraction'] is not None and z['unknown_alert_fraction'] is not None and a['unknown_alert_fraction']<=z['unknown_alert_fraction']+.05)
                if name=='CLF_P0':
                    ap=r['classifier_ap'];checks['ap']=ap['difference'] is not None and ap['difference']>=.05 and ap['interval'][0]>0
                    checks['calibration']=r['risk_metrics']['CLF']['ece']<=.03 and r['risk_metrics']['CLF']['brier']<=r['risk_metrics']['REG']['brier'] and not r['convergence_warning'] and r['classifier_fallback'] is None
                cases.append(dict(year=r['year'],checks=checks,passed=bool(all(checks.values()))))
            gates[name]=dict(folds=cases,passed=bool(all(c['passed'] for c in cases)))
        roles.append(dict(role=role,representation=choice(role),gates=gates,product_alerts=False,independent_holdout=False))
    save('analysis_development.json',roles)
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name.startswith(('analysis_2022','analysis_2023','classifier_2022','classifier_2023','replay_2022','replay_2023','learning_'))]
    paths += [OUT/'analysis_implementation.json',OUT/'protocol.json',OUT/'analysis_development.json',OUT/'representation_selection.json']
    save('analysis_development_guard.json',dict(files={p.name:s.digest(p) for p in paths},before_new2024_analysis=True,prior_2024_exposed=True))
    print('21.4-21.5 development evidence frozen before new2024 diagnostic; no additional search',flush=True)

def adopt():
    roles=[]
    for d in read(OUT/'analysis_development.json'):
        role=d['role'];r=read(OUT/f'analysis_2024_{role}.json');rep=choice(role)
        base='S2' if role=='SP' else 'S0';bundle=(b.OUT/f'model_2024_{role}_{base}.joblib') if rep=='ARCH' else OUT/f'model_2024_{role}_{rep}.joblib'
        direction=True
        if rep!='ARCH':
            x=read(OUT/f'representation_2024_{role}.json');c=next(c for c in x['contrasts'] if c['new']==rep and c['base']=='ARCH')
            direction=c['relative_rmse']<=.005
        provisional_rep=rep if direction else 'ARCH'
        if not direction:bundle=b.OUT/f'model_2024_{role}_{base}.joblib'
        policies={}
        for name,g in d['gates'].items():
            c=next(c for c in r['capture_comparisons'] if c['new']==name)
            policies[name]=bool(g['passed'] and c['difference'] is not None and c['difference']>=0)
        roles.append(dict(role=role,development_representation=rep,research_representation=provisional_rep,diagnostic_noninferior=bool(direction),
            model=bundle.relative_to(ROOT).as_posix(),numeric=len(columns(provisional_rep,role)[0]),categorical=len(columns(provisional_rep,role)[1]),
            warning_exploratory_support=policies,automatic_alerts=False,individual_recommendations=False,independent_holdout=False,
            classifier_use='research_only' if policies.get('CLF_P0') else 'not_adopted',
            raw_representation_caveat='B contains no learned score numeric, but outcome definition/past support/feature lineage still depends on frozen research measurement pipeline.'))
    save('adoption.json',dict(roles=roles,old19_run_predictor='R0',formal_plus_unchanged=True,physiological_calibration_passed=False,causal_efficacy_passed=False,recommendation_allowed=False,test2025_outcomes_examined=False,
        lights='Quality/Physical observational only, Command experimental gray. Shared physical causes are not independent votes; uncertainty not fully propagated.',
        handoff22='Use explicit selected representation+upstream lineage+same as-of feature builder. This study is not the22 deployable inference package.',
        stop='21 completed;22+ not executed'))
    print('21.6 representation/monitoring/risk/alert split adoption saved;22 not executed',flush=True)

def finish():
    for i,(name,sha) in enumerate(read(OUT/'frozen_inputs.json').items()):
        assert s.digest(ROOT/name)==sha,name
        if i%60==0:print(f'21 audit: old artifacts {i+1} intact',flush=True)
    s.verify_guard('representation_guard.json');s.verify_guard('analysis_development_guard.json')
    for name,sha in read(OUT/'representation_implementation.json')['files'].items():assert s.digest(ROOT/name)==sha,name
    audit=[]
    for y in s.YEARS:
        f=pd.read_parquet(OUT/f'features_{y}.parquet');old=pd.read_parquet(b.OUT/f'features_{y}.parquet')
        for k in ['decision_id','bridge_target','bridge_target_observed','y_run']:pd.testing.assert_series_equal(f[k],old[k])
        m=f.raw_available_at.notna();assert f.loc[m,'raw_available_at'].lt(f.loc[m,'anchor_at']).all()
        assert not any(x.startswith('bridge_') for x in core.fields('B'))
        audit.append(dict(year=y,n=len(f),ids_labels_and_raw_clock_passed=True))
        if y>=2022:
            for role in ['SP','RP']:
                a=read(OUT/f'analysis_{y}_{role}.json')
                assert a['fit_last_label']<a['cal_first_anchor'] and a['cal_last_label']<a['evaluation_first_anchor']
                q=pd.read_parquet(OUT/f'analysis_scored_{y}_{role}.parquet')
                for name in ['REG_P0','REG_P1','REG_P2','CLF_P0']:
                    l=pd.read_parquet(OUT/f'replay_{y}_{role}_{name}.parquet')
                    assert l.decision_id.equals(q.decision_id)
                    assert l.loc[l.active,'activation_at'].le(q.loc[l.active,'anchor_at']).all()
    adoption=read(OUT/'adoption.json')
    fit_counts=dict(representation=18,classifier=sum(read(OUT/f'analysis_{y}_{r}.json')['classifier_fitted'] for y in [2022,2023,2024] for r in ['SP','RP']),learning_diagnostic=8,
        probability_calibration=sum(int(read(OUT/f'analysis_{y}_{r}.json')[k] is None) for y in [2022,2023,2024] for r in ['SP','RP'] for k in ['classifier_fallback','regression_fallback']))
    sample=dict(version=OUT.name,date='2026-11-25',completed_slices=[f'21.{i}' for i in range(1,7)],protocol=s.protocol(),
        lineage=read(OUT/'lineage_audit.json'),funnel=read(OUT/'funnel.json'),representation_selection=read(OUT/'representation_selection.json'),
        representations=[read(OUT/f'representation_{y}_{r}.json') for y in [2022,2023,2024] for r in ['SP','RP']],
        analysis=[read(OUT/f'analysis_{y}_{r}.json') for y in [2022,2023,2024] for r in ['SP','RP']],
        learning=[read(OUT/f'learning_{y}_{r}.json') for y in [2022,2023] for r in ['SP','RP']],
        development=read(OUT/'analysis_development.json'),adoption=adoption,fit_counts=fit_counts,recommendation_allowed=False,test2025_outcomes_examined=False,ui_acceptance='pending_user')
    b.old.prev.battery.old.save(s.SAMPLE,sample)
    save('handoff22.json',dict(version=OUT.name,roles=adoption['roles'],common_fields=core.COMMON,raw_fields=core.RAW_FIELDS,summary_fields=core.SUMMARY,
        identity=['decision_id','game_pk','team_id','appearance_id','outgoing_pitcher_id','anchor_at'],
        source=['raw_available_at','bridge_reference_at','raw_age_minutes'],
        policies='Research only; production alerts/recommendations remain off. Artifact contains future targets solely for offline evaluation; these are never inference inputs.',
        inference_package_completed=False,test2025_outcomes_examined=False))
    save('audit.json',dict(passed=True,checks=audit,old_files_unchanged=len(read(OUT/'frozen_inputs.json')),fit_counts=fit_counts,browser_used=False,test2025_outcomes_examined=False))
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json']+[s.SAMPLE,Path(__file__),ROOT/'backend/scripts/build_pitcher_feature_study.py',ROOT/'backend/app/services/pitcher_feature_study.py']
    save('manifest.json',dict(version=OUT.name,files={p.relative_to(ROOT).as_posix():s.digest(p) for p in paths}))
    print('21.1-21.6 completed audit/sample/manifest;22+ not started;2025 sealed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['learning','run','development','adopt','finish']);p.add_argument('--year',type=int,choices=[2022,2023,2024]);p.add_argument('--role',choices=['SP','RP']);a=p.parse_args()
    assert not (OUT/'manifest.json').exists(),'Frozen completed study; create new version'
    if a.stage in ['learning','run']:globals()[a.stage](a.year,a.role)
    else:globals()[a.stage]()
