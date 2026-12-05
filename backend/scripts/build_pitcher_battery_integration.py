"""19.1-19.6: temporal risk ablations and noncausal warning replay. No2025."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
import joblib
from threadpoolctl import threadpool_limits
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from scipy.optimize import minimize_scalar

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_pe_models as old
from scripts import build_pitcher_battery_revision as battery
from app.services.pitcher_battery_integration import RAW,CAP,STATE,replay_probes

ROOT=battery.ROOT
OUT=ROOT/'data/research/pitcher_battery_integration_v1'
SAMPLE=ROOT/'data/sample/petehub_pitcher_battery_integration_v1.json'
VARIANTS=['R0','R1','Rcap','R2']
SEED=1912026
REPS=500

def read(p):return battery.old.read(p)
def save(name,value):battery.old.save(OUT/name,value)
def digest(p):return battery.old.digest(p)
def fields(variant):
    return list(dict.fromkeys(old.f.GROUPS['full']+([] if variant=='R0' else RAW)+ (CAP if variant in ['Rcap','R2'] else [])+(STATE if variant=='R2' else [])))

def protocol():
    return dict(version=OUT.name,slices=[f'19.{i}' for i in range(1,7)],date='2026-11-23',
        primary='Next organic PA any run scored, conditional actual incumbent continuation and original15.5 target_observed. Same target/IDs; no removed-pitcher counterfactual labels.',
        populations='Original15.5 SP all; RP within_inning short_profile primary. Full RP and between-inning diagnostics only, no subgroup search/promotion.',
        main_contrast='R2-R1 relative Brier. Rcap-R1 and R2-Rcap descriptive decomposition; R0 frozen full-risk baseline; old base/full PA/run reproduced, secondary nine-class PA reference retained without new PA fits.',
        variants={v:fields(v) for v in VARIANTS},cats=old.f.FULLCAT,
        fit='Same fixed HGB60/7leaves/minleaf200/L2=10/lr.05/bins63, legacy seed1552026; shared original split IDs/natural60000 cap. Training-only OHE and late-cal temperature[.5,3]. No hyperparameter search.',
        folds='2021->2022,2021-22->2023 development. Whole-game80/20 fit/cal with spanning-game purge. 2021-23->2024 reused diagnostic only after guard;2025 sealed.',
        support=dict(min_observed=500,min_games=50,min_pitchers=30,min_positive=30),
        promotion='Per-role both development folds R2 vs R1 relative Brier<=-.01 and Bonferroni97.5% paired game x pitcher fixed-model bootstrap upper<0; ECE<=.03; no fitting warnings. 2024 same sign and ECE<=.03, confirmation diagnostic only. Failure keeps R0 unless R1 beats R0 under same development/diagnostic rules; no Rcap best-subgroup rescue.',
        uncertainty='500 independent game/pitcher Poisson product resamples, fixed models/temperature.97.5% main role intervals,95% descriptive comparisons. Not full-refit or causal uncertainty.',
        thresholds='For each fixed model,90th percentile of ALL disjoint late calibration-boundary risks; label-free equal10% high-risk-boundary budget, realized persistent-alert budget can differ. Threshold frozen before evaluation, never2024 tuning.',
        warnings='Legacy two adjacent same-half same-appearance PA, one/appearance, team2PA cooldown within role stream. Unknown labels separate. Primary subgroup burden counted AFTER full-role replay, not a new isolated replay. Early<=3 not suppressed. Match actual change only retrospective.',
        prefix='Physical available_at strictly<anchor, probes precede same-time pitches/closures. Entry-frozen capacity. Opening warmup/source mask retained plus encountered unreliable load unknown28d; no own terminal count/exit/current outcome input. Season raw summary at entry;3/5day prefix recorded stream includes All-Star. No candidate live/medical readiness inferred.',
        secondary='Previously frozen PA nine-class prediction and18 first10 quality results remain separate archival references, not additional searched promotion endpoints.',
        test2025_outcomes_examined=False,recommendation_allowed=False,causal_efficacy_passed=False,stop='19.6;20/21 not executed')

def freeze():
    OUT.mkdir(parents=True,exist_ok=True)
    p=protocol()
    if (OUT/'protocol.json').exists():assert read(OUT/'protocol.json')==p
    else:
        save('protocol.json',p)
        frozen={}
        for folder in [old.OUT,battery.old.OUT,battery.FOUND,battery.OUT]:
            manifest=read(folder/'manifest.json')
            entries=manifest.get('files',manifest.get('input_sha256',{}))
            # Legacy manifests use their own path/hash layout; explicit paths below anchor all old inputs.
            if isinstance(entries,dict):
                for name,sha in entries.items():
                    path=ROOT/name
                    if path.is_file() and isinstance(sha,str):frozen[path.relative_to(ROOT).as_posix()]=sha
        for y in [2021,2022,2023,2024]:
            paths=[old.f.OUT/f'features_{y}.parquet',battery.OUT/f'replay_1.0_{y}.parquet']
            if y>=2022:
                paths += [old.OUT/f'{stem}_{y}_{r}.{ext}' for r in ['SP','RP'] for stem,ext in [('scored','parquet'),('split','parquet')]]
                paths += [old.OUT/f'model_{y}_{r}_{task}_{config}.joblib' for r in ['SP','RP'] for task in ['pa','run'] for config in ['hgb_base','hgb_full']]
            for path in paths:frozen[path.relative_to(ROOT).as_posix()]=digest(path)
        save('frozen_inputs.json',frozen)
    c=duckdb.connect()
    coverage=[]
    for y in [2021,2022,2023,2024]:
        f=pd.read_parquet(old.f.OUT/f'features_{y}.parquet')
        assert f.decision_id.is_unique
        for (role,phase),g in f.groupby(['role','phase']):
            coverage.append(dict(year=y,role=role,phase=phase,n=len(g),observed=int(g.target_observed.sum()),
                primary_n=int(old.primary_mask(g,role).sum()),feature_clock_known=int(g.anchor_at.notna().sum())))
    save('coverage_before_prefix.json',coverage)
    print('19.1 frozen primary/support/1% gate/roles/splits/four candidates before new scores',flush=True)

def features():
    apps=pd.concat([pd.read_parquet(battery.OUT/f'replay_1.0_{y}.parquet') for y in [2021,2022,2023,2024]],ignore_index=True)
    requests=pd.concat([pd.read_parquet(old.f.OUT/f'features_{y}.parquet',columns=['decision_id','outgoing_pitcher_id','appearance_id','anchor_at']) for y in [2021,2022,2023,2024]],ignore_index=True)
    c=duckdb.connect(config={'threads':2,'memory_limit':'1GB'})
    physical=c.execute('select pitcher_id,appearance_id,available_at,time_reliable from read_parquet(?) where year between 2021 and 2024',[str(battery.old.SOURCE/'physical_history.parquet')]).fetchdf()
    physical=pd.concat([physical,pd.DataFrame(read(battery.old.OUT/'allstar.json')['pitches'])],ignore_index=True)
    pg={pid:g.to_dict('records') for pid,g in physical.groupby('pitcher_id')}
    qg={pid:g.to_dict('records') for pid,g in requests.groupby('outgoing_pitcher_id')}
    result=[]
    for i,(pid,g) in enumerate(apps.groupby('pitcher_id')):
        rows=g.astype(object).where(g.notna(),None).to_dict('records')
        result.extend(replay_probes(rows,pg.get(pid,[]),qg.get(pid,[])))
        if i%100==0:print(f'19.2 prefix probes {i+1} pitchers/{len(result)} PA',flush=True)
    probes=pd.DataFrame(result)
    assert probes.decision_id.is_unique and set(probes.decision_id)==set(requests.decision_id)
    reports=[]
    for y in [2021,2022,2023,2024]:
        f=pd.read_parquet(old.f.OUT/f'features_{y}.parquet').merge(probes,on='decision_id',validate='one_to_one')
        assert (f.battery_feature_at==f.anchor_at).all()
        assert (f.battery_latest_input_at.dropna()<f.loc[f.battery_latest_input_at.notna(),'anchor_at']).all()
        assert (f.battery_capacity_at.dropna()<f.loc[f.battery_capacity_at.notna(),'anchor_at']).all()
        assert f.target_available_at[f.target_observed].gt(f.anchor_at[f.target_observed]).all()
        f.to_parquet(OUT/f'features_{y}.parquet',index=False,compression='zstd')
        for role,g in f.groupby('role'):
            mask=old.primary_mask(g,role)
            reports.append(dict(year=y,role=role,n=len(g),observed=int(g.target_observed.sum()),primary_n=int(mask.sum()),
                primary_observed=int((mask&g.target_observed).sum()),known=int(g.battery_known.sum()),
                primary_observed_known=int((mask&g.target_observed&g.battery_known.eq(1)).sum()),statuses=g.battery_status.value_counts().to_dict()))
        print(f'19.2 {y}: {len(f)} shared PA saved',flush=True)
    save('coverage.json',reports)

def design(frame):
    f=old.design(frame)
    for key in RAW+CAP+STATE:f[key]=pd.to_numeric(f[key],errors='coerce').replace([np.inf,-np.inf],np.nan).astype(float)
    return f.copy()

def fit_bundle(train,cal,variant):
    trans=ColumnTransformer([('num','passthrough',fields(variant)),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),old.f.FULLCAT)],sparse_threshold=0.)
    model=make_pipeline(trans,HistGradientBoostingClassifier(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,max_bins=63,early_stopping=False,random_state=old.SEED))
    model.fit(train,train.y_run.to_numpy(int))
    p=old.raw_probability(model,cal,2)
    opt=minimize_scalar(lambda t:float(-np.log(old.temperature(p,t)[np.arange(len(cal)),cal.y_run.to_numpy(int)]).mean()),bounds=(.5,3.),method='bounded',options={'xatol':1e-4})
    prior=(np.bincount(train.y_run.to_numpy(int),minlength=2)+1)/(len(train)+2)
    return dict(model=model,temperature=float(opt.x),prior=prior,variant=variant,warning=False)

def predict(bundle,f):return old.predict(bundle,f)[:,1]

def train(year,role):
    assert read(OUT/'protocol.json')==protocol()
    if year==2024:
        assert (OUT/'development_guard.json').exists()
        for name,sha in read(OUT/'development_guard.json')['files'].items():assert digest(OUT/name)==sha
    past=pd.concat([design(pd.read_parquet(OUT/f'features_{y}.parquet')) for y in range(2021,year)],ignore_index=True)
    cutoff=pd.Timestamp(f'{year}-01-01',tz='UTC').timestamp()
    past=past[past.role.eq(role)&past.game_closed_at.lt(cutoff)]
    fit_all,cal_all,flow=old.q.temporal_partition(past)
    fit=fit_all[fit_all.target_observed];cal=cal_all[cal_all.target_observed]
    if len(fit)>old.FIT_CAP:fit=fit.sample(old.FIT_CAP,random_state=old.SEED).sort_values(['anchor_at','decision_id'])
    split=pd.read_parquet(old.OUT/f'split_{year}_{role}.parquet')
    assert set(split.loc[split.fit_used,'decision_id'])==set(fit.decision_id)
    assert set(split.loc[split.partition.eq('calibration'),'decision_id'])==set(cal_all.decision_id)
    valid=design(pd.read_parquet(OUT/f'features_{year}.parquet'));valid=valid[valid.role.eq(role)].reset_index(drop=True)
    assert set(fit.game_pk).isdisjoint(cal.game_pk) and fit.game_closed_at.max()<cal.anchor_at.min() and cal_all.game_closed_at.max()<valid.anchor_at.min()
    tasks=[];reproduction=[]
    with threadpool_limits(limits=2):
        original=pd.read_parquet(old.OUT/f'scored_{year}_{role}.parquet').set_index('decision_id').loc[valid.decision_id]
        for config in ['hgb_base','hgb_full']:
            for task in ['run','pa']:
                bundle=joblib.load(old.OUT/f'model_{year}_{role}_{task}_{config}.joblib')
                p=old.predict(bundle,valid)
                stored=original[[f'{config}_p{k}' for k in range(9)]].to_numpy() if task=='pa' else original[[config+'_run']].to_numpy()
                reproduced=p if task=='pa' else p[:,1:2]
                delta=float(np.max(np.abs(reproduced-stored)))
                assert delta<1e-12,(year,role,config,task,delta)
                reproduction.append(dict(config=config,task=task,max_abs_delta=delta,n=len(valid)))
        for variant in VARIANTS:
            print(f'19.3 {year}/{role}/{variant}: shared fit{len(fit)},cal{len(cal)}',flush=True)
            if variant=='R0':bundle=joblib.load(old.OUT/f'model_{year}_{role}_run_hgb_full.joblib')
            else:bundle=fit_bundle(fit,cal,variant)
            valid['p_'+variant]=predict(bundle,valid)
            calp=predict(bundle,cal_all)
            threshold=float(np.quantile(calp,.9))
            bundle['warning_threshold']=threshold
            joblib.dump(bundle,OUT/f'model_{year}_{role}_{variant}.joblib')
            tasks.append(dict(variant=variant,threshold=threshold,temperature=bundle['temperature'],warning=bundle.get('warning',False)))
            print(f'19.3 {year}/{role}/{variant}: saved',flush=True)
    valid.to_parquet(OUT/f'scored_{year}_{role}.parquet',index=False,compression='zstd')
    save(f'fit_{year}_{role}.json',dict(year=year,role=role,flow=flow,fit_n=len(fit),cal_n=len(cal),
        fit_last_available=float(fit.game_closed_at.max()),cal_first_anchor=float(cal.anchor_at.min()),
        cal_last_available=float(cal_all.game_closed_at.max()),evaluation_first_anchor=float(valid.anchor_at.min()),tasks=tasks,reproduction=reproduction))
    evaluate(year,role)

def metrics(y,p):
    y=np.asarray(y,int);p=np.asarray(p,float)
    ece=0.
    bins=np.minimum((p*10).astype(int),9)
    for b in range(10):
        m=bins==b
        if m.any():ece+=m.mean()*abs(y[m].mean()-p[m].mean())
    return dict(n=len(y),positive=int(y.sum()),brier=float(np.mean((p-y)**2)),ece=float(ece),mean_risk=float(p.mean()),rate=float(y.mean()),
        log_loss=float(-np.mean(y*np.log(np.clip(p,1e-12,1))+(1-y)*np.log(np.clip(1-p,1e-12,1)))))

def paired(frame,pnew,pbase,confidence=.975):
    y=frame.y_run.to_numpy(int);a=(np.asarray(pnew)-y)**2;b=(np.asarray(pbase)-y)**2
    _,gi=np.unique(frame.game_pk,return_inverse=True);_,pi=np.unique(frame.outgoing_pitcher_id,return_inverse=True)
    rng=np.random.default_rng(SEED);draws=[]
    for _ in range(REPS):
        w=rng.poisson(1,gi.max()+1)[gi]*rng.poisson(1,pi.max()+1)[pi]
        if w.sum():draws.append(float(np.average(a-b,weights=w)/np.average(b,weights=w)))
    alpha=(1-confidence)/2
    return dict(relative_brier_delta=float(a.mean()/b.mean()-1),interval=np.quantile(draws,[alpha,1-alpha]).tolist(),confidence=confidence,
        n=len(frame),games=int(frame.game_pk.nunique()),pitchers=int(frame.outgoing_pitcher_id.nunique()),fixed_models=True)

def support(g):
    s=protocol()['support']
    return len(g)>=s['min_observed'] and g.game_pk.nunique()>=s['min_games'] and g.outgoing_pitcher_id.nunique()>=s['min_pitchers'] and g.y_run.sum()>=s['min_positive']

def evaluate(year,role):
    f=pd.read_parquet(OUT/f'scored_{year}_{role}.parquet')
    primary=old.primary_mask(f,role);g=f[primary&f.target_observed]
    vals={v:metrics(g.y_run,g['p_'+v]) for v in VARIANTS}
    contrasts=[]
    for new,base in [('R1','R0'),('Rcap','R1'),('R2','Rcap'),('R2','R1')]:
        contrasts.append(dict(new=new,base=base,**paired(g,g['p_'+new],g['p_'+base],.975 if (new,base) in [('R2','R1'),('R1','R0')] else .95)))
    strata=[]
    f['early_band']=np.where(f.inning.le(3),'innings1-3','innings4+')
    f['rest_band']=pd.cut(f.load_entry_rest,[-1,36,72,144,np.inf],labels=['<=36h','36-72h','72-144h','>144h']).astype(str)
    f['streak_band']=f.load_streak.clip(upper=3).astype(str)
    for dim in ['phase','battery_usage','battery_sustained_sp','early_band','rest_band','streak_band','battery_status','battery_capacity_source']:
        for key,part in f[f.target_observed].groupby(dim,dropna=False):
            supported=support(part)
            strata.append(dict(dimension=dim,group=str(key),n=len(part),positive=int(part.y_run.sum()),supported=bool(supported),
                 scores={v:metrics(part.y_run,part['p_'+v]) for v in VARIANTS} if supported else None))
    save(f'results_{year}_{role}.json',dict(year=year,role=role,n=len(f),primary_n=int(primary.sum()),observed_n=len(g),support=bool(support(g)),metrics=vals,contrasts=contrasts,strata=strata,
         common_numeric={v:metrics(g[g.battery_known.eq(1)].y_run,g.loc[g.battery_known.eq(1),'p_'+v]) for v in VARIANTS},test2025_outcomes_examined=False))
    print(f'19.4 {year}/{role}: paired Brier and strata saved',flush=True)

def development():
    assert not list(OUT.glob('scored_2024*'))
    decisions=[]
    for role in ['SP','RP']:
        reports=[read(OUT/f'results_{y}_{role}.json') for y in [2022,2023]]
        gates={}
        for new,base in [('R2','R1'),('R1','R0')]:
            passed=[]
            for r in reports:
                contrast=next(x for x in r['contrasts'] if x['new']==new and x['base']==base)
                passed.append(r['support'] and contrast['relative_brier_delta']<=-.01 and contrast['interval'][1]<0 and r['metrics'][new]['ece']<=.03)
            gates[new]=all(passed)
        choice='R2' if gates['R2'] else 'R1' if gates['R1'] else 'R0'
        decisions.append(dict(role=role,development_gates=gates,selected=choice,selection_uses_2024=False))
    save('development_selection.json',dict(decisions=decisions,parameters_changed=False))
    paths=[p for p in OUT.iterdir() if p.name.startswith(('results_2022','results_2023','fit_2022','fit_2023','model_2022','model_2023'))]+[OUT/'protocol.json',OUT/'development_selection.json']
    save('development_guard.json',dict(files={p.name:digest(p) for p in paths},before2024=True))
    print('19.3 development choice/hash locked BEFORE2024; no alternate rescue',flush=True)

def warnings():
    reports=[]
    for year in [2022,2023,2024]:
        for role in ['SP','RP']:
            f=pd.read_parquet(OUT/f'scored_{year}_{role}.parquet')
            primary_ids=set(f.loc[old.primary_mask(f,role),'decision_id'])
            for v in VARIANTS:
                print(f'19.5 {year}/{role}/{v}: persistent warning replay',flush=True)
                fit=read(OUT/f'fit_{year}_{role}.json')
                threshold=next(t['threshold'] for t in fit['tasks'] if t['variant']==v)
                replay=old.warning_replay(f,f['p_'+v],threshold)
                # Primary filtering AFTER replay preserves original cooldown/reset history.
                ledger=f[['decision_id','target_observed','y_run','changed','old_decision_at','outgoing_pitcher_id','battery_status','battery_level']].merge(replay,on='decision_id',validate='one_to_one')
                ledger['primary']=ledger.decision_id.isin(primary_ids)
                ledger['prediction']=f.set_index('decision_id').loc[ledger.decision_id,'p_'+v].to_numpy()
                ledger['threshold']=threshold
                ledger.to_parquet(OUT/f'warnings_{year}_{role}_{v}.parquet',index=False,compression='zstd')
                p=ledger[ledger.primary];alerts=p[p.emitted];known=alerts[alerts.target_observed]
                reports.append(dict(year=year,role=role,variant=v,threshold=threshold,n=len(p),appearances=int(p.appearance_id.nunique()),alerts=len(alerts),
                    alerts_per100=100*len(alerts)/max(1,p.appearance_id.nunique()),early_alerts=int(alerts.inning.le(3).sum()),
                    unknown_alerts=int((~alerts.target_observed).sum()),observed_alerts=len(known),true_observed=int(known.y_run.sum()),
                    precision_observed=float(known.y_run.mean()) if len(known) else None,
                    events_observed=int(p.y_run.sum()),captured_events=int(known.y_run.sum()),
                    missed_observed_events=int(p.y_run.sum()-known.y_run.sum()),
                    first_alert_pitch_count=float(f.set_index('decision_id').loc[alerts.decision_id,'current_pitches'].median()) if len(alerts) else None,
                    historical_match=old.warning_summary(f,f['p_'+v],threshold),
                    limits='Same calibration10% high-risk boundary budget, not forced equal persistent alerts. PPV/event recall only immediate next-PA observed labels, not physiological truth; missed events not onset detection. Role streams separate.'))
            print(f'19.5 {year}/{role}: all four full-role warning ledgers saved',flush=True)
    save('warnings.json',reports)

def finish():
    selection=read(OUT/'development_selection.json')['decisions'];decisions=[]
    results=[read(OUT/f'results_{y}_{r}.json') for y in [2022,2023,2024] for r in ['SP','RP']]
    for row in selection:
        role=row['role'];v=row['selected'];r=next(r for r in results if r['year']==2024 and r['role']==role)
        base='R1' if v=='R2' else 'R0'
        diag=True if v=='R0' else next(c for c in r['contrasts'] if c['new']==v and c['base']==base)['relative_brier_delta']<0 and r['metrics'][v]['ece']<=.03
        adopted=v if diag else 'R0'
        decisions.append(dict(**row,diagnostic_direction_ok=bool(diag),adopted=adopted,battery_increment_passed=bool(v=='R2' and diag),
            reason='Keep frozen original predictor; battery remains descriptive' if adopted=='R0' else 'Development-supported raw-load revision only' if adopted=='R1' else 'Limited observed-population state predictor candidate; not independent holdout or policy qualification'))
    structure=[]
    for year in [2022,2023,2024]:
        for role in ['SP','RP']:
            for v in ['R1','Rcap','R2']:
                model=joblib.load(OUT/f'model_{year}_{role}_{v}.joblib')['model'][-1]
                names=fields(v)
                counts={k:0 for k in ['old','raw','capacity','state','categorical']}
                for iteration in model._predictors:
                    for tree in iteration:
                        for node in tree.nodes:
                            if node['is_leaf']:continue
                            idx=int(node['feature_idx']);key=names[idx] if idx<len(names) else None
                            group='raw' if key in RAW else 'capacity' if key in CAP else 'state' if key in STATE else 'old' if key is not None else 'categorical'
                            counts[group]+=1
                structure.append(dict(year=year,role=role,variant=v,split_counts=counts,meaning='Structural split counts only; not importance or causal attribution'))
    save('structural_feature_usage.json',structure)
    sample=dict(version=OUT.name,date='2026-11-23',completed_slices=[f'19.{i}' for i in range(1,7)],decisions=decisions,
        coverage=read(OUT/'coverage.json'),folds=[{k:v for k,v in r.items() if k not in ['strata','common_numeric']} for r in results],
        warnings=[{k:v for k,v in w.items() if k!='historical_match'} for w in read(OUT/'warnings.json')],
        model_fits=18,old_prediction_reproductions=24,structural_feature_usage=structure,
        next_step='20 research display may use adopted predictor, battery explanatory only unless its separate gate passed.21 efficacy remains separate and not started.',
        predictive_battery_passed=any(r['battery_increment_passed'] for r in decisions),independent_holdout_passed=False,
        recommendation_allowed=False,causal_efficacy_passed=False,test2025_outcomes_examined=False,ui_acceptance='pending_user',
        limitations=['Conditional observed continuation; removed-pitcher outcomes unknown','2024 reused diagnosis; no fresh confirmation','Fixed-model cluster intervals exclude refit uncertainty','Rule battery not physiological truth; history/health/warmup incomplete','No SMD/ESS or actual bullpen-availability qualification gained'])
    battery.old.save(SAMPLE,sample)
    save('summary.json',sample)
    save('slice20_21_handoff.json',dict(decisions=decisions,feature_contract=dict(raw=RAW,capacity=CAP,state=STATE),
        source_keys=['decision_id','game_pk','appearance_id','outgoing_pitcher_id','anchor_at','battery_feature_at','battery_latest_input_at','battery_status'],
        display='State descriptors only; unknown gray, no forced fatigue red thresholds or change-pitcher advice. Adopted risks retain locked calibration/replay.',
        stopped_at='19.6',slice20_started=False,slice21_started=False,legacy_strategy_gates_unchanged=True))
    print('19.6 adoption decisions and handoff published;20/21 not started',flush=True)

def audit():
    for name,sha in read(OUT/'frozen_inputs.json').items():assert digest(ROOT/name)==sha,name
    for name,sha in read(OUT/'development_guard.json')['files'].items():assert digest(OUT/name)==sha,name
    for y in [2021,2022,2023,2024]:
        f=pd.read_parquet(OUT/f'features_{y}.parquet');orig=pd.read_parquet(old.f.OUT/f'features_{y}.parquet')
        assert f.decision_id.equals(orig.decision_id)
        assert f.target_observed.equals(orig.target_observed) and f.y_run.equals(orig.y_run)
        assert f.loc[f.battery_known.eq(0),'battery_level'].isna().all()
        assert f.battery_level.dropna().between(0,100).all()
        matched=f.current_pitches.notna()
        assert f.loc[matched,'current_pitches'].equals(f.loc[matched,'load_prefix_pitches'].astype(float))
    reproductions=[]
    for y in [2022,2023,2024]:
        for role in ['SP','RP']:
            fit=read(OUT/f'fit_{y}_{role}.json')
            assert all(v['max_abs_delta']<1e-12 for v in fit['reproduction'])
            original=pd.read_parquet(old.OUT/f'warning_{y}_{role}_hgb_full.parquet').set_index('decision_id').sort_index()
            replay=pd.read_parquet(OUT/f'warnings_{y}_{role}_R0.parquet').set_index('decision_id').sort_index()
            assert original.emitted.equals(replay.emitted)
            reproductions.append(dict(year=y,role=role,prediction_max_error=max(x['max_abs_delta'] for x in fit['reproduction']),warning_reproduced=True))
    forbidden=['y_run','y_pa','changed','target_runs','exit','exit_ceiling','actual_target_batter_id']
    assert not set(fields('R2'))&set(forbidden)
    save('audit.json',dict(passed=True,frozen_inputs_unchanged=True,development_guard_intact=True,common_ids_labels=True,
        legacy_reproductions=reproductions,physical_prefix_counts_match=True,
        test2025_outcomes_examined=False,causal_efficacy_passed=False,ui_acceptance='pending_user'))
    files=[p for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json']+[SAMPLE,Path(__file__),ROOT/'backend/app/services/pitcher_battery_integration.py',ROOT/'backend/tests/test_pitcher_battery_integration.py',ROOT/'backend/scripts/export_pitcher_battery_integration.py']
    save('manifest.json',dict(files={p.relative_to(ROOT).as_posix():digest(p) for p in files}))
    print('19 source/clock/common-label/old-version/selection audit passed',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['freeze','features','train','development','warnings','finish','audit']);parser.add_argument('--year',type=int,choices=[2022,2023,2024]);parser.add_argument('--role',choices=['SP','RP'])
    args=parser.parse_args()
    if args.stage=='train':train(args.year,args.role)
    else:globals()[args.stage]()
