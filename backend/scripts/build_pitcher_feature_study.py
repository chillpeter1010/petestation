"""Execute bounded21.1-21.6 feature representations, policy and risk study."""
from __future__ import annotations
import argparse
import json
import warnings
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import review_pitcher_stamina_bridge as prev
from app.services import pitcher_feature_study as core

b=prev.b;ROOT=b.ROOT
OUT=ROOT/'data/research/pitcher_feature_study_v1'
SAMPLE=ROOT/'data/sample/petehub_pitcher_feature_study_v1.json'
YEARS=[2021,2022,2023,2024]
REPS=1000;SEED=2112026
REPS_NAMES=['A','B','C']
POLICIES=['P0','P1','P2']

def read(p):return b.read(p)
def save(n,x):b.old.prev.battery.old.save(OUT/n,x)
def digest(p):return b.digest(p)
def con():return duckdb.connect(config={'threads':2,'memory_limit':'2GB'})

def protocol():
    return dict(version=OUT.name,date='2026-11-25',slices=[f'21.{i}' for i in range(1,7)],
      target='Original20.5 future SP20/RP5 physical window quality level, same reference, >=80% measured, strict future clocks; low event <=-5. Original disjoint monitors unchanged; all-PA labels for alert PPV only. SP all/RP short_profile all phases primary; models train full role. Removed/short/missing futures unknown, not negatives.',
      representations={v:dict(numeric=core.fields(v),categorical=core.CATS) for v in REPS_NAMES},
      raw='Ten prespecified channels, current last eligible workload bucket/early/past exact-type reference means, fixed opening type weights among available types normalized by observed weight, coverage explicit. Per-type current>=2 and total>=15 SP/5 RP, mix>=.8; past per-type>=20. Counts/coverage kept in ledger; no learned score numeric inB. Raw set is bounded, not every possible physical feature.',
      common='Same13 context/workload/source support numerics and5 categories forA/B/C; keep all cases and native NaN. A eight summaries excludes algebraic Quality=observed-expected triple and duplicated physical composites. No outcome/exit/season-end/future feature. No cross-representation complete-case filtering.',
      chronology='2021H2/2022/2023 features use respective historical available measurement models and before-cutoff reference; exactly original20.5 fit/cal IDs and completed-label clocks.2022/23 reused development,2024 already exposed diagnostic only after guards;2025 sealed. Reference in-sample remeasurement is disclosed measurement, not independent validation. Original studies untouched.',
      fit='Same original HGB60/7leaves/minleaf200/L2=10/lr.05/bins63/seed1552026, original whole-game80/20 and natural60000 cap. OHE train-only; late-cal intercept shift n/(n+2000). A/B/C only, no search, archival original S2(SP)/S0(RP) fixed reference.',
      learning_curve='After dev representation selection, diagnostic only: selected representation refit on fixed25%/50%/100% subsets of original fit IDs, same HGB and unchanged late-cal cases; report uncalibrated train/cal RMSE.2022/23 only; never select representation, policies or hyperparameters from these curves. Separate diagnostic fits counted.',
      selection='Both development folds support>=500/50games/30pitchers, calibration slope .8-1.2. A eligible simplification if relative RMSE to archive<=.5% AND upper relativeMSE98.75%<=1.0025%. B chosen overA only if same noninferiority to archive andA; B removes learned score numeric but label still requires frozen teacher. C chosen overA only >=1% RMSE gain with interval upper<0 bothdev and noninferior archive. Priority B thenA thenC; otherwise ARCH. No2024 selection. Four main role contrasts B-A/C-A98.75%; archive simplification intervals also conservative98.75%.',
      policy='After representation selection freeze. P0 exact legacy2adjacent/2observedlow release/once-appearance/>2PA teamcooldown; P1 only allows re-arm after observed release; P2 only changes persistence to2of3 with current high. Unknown/half/gap resets, no early inning deletion. No representation x policy x architecture grid.',
      thresholds='Per original past late-cal role stream, P0 bottom10% selected regression score establishes primary alerts/100appearances budget. For each fixed policy/scorer choose largest q in [.02,.05,.10] whose past-cal primary alert rate<=budget+.5; if none, alerts disabled explicitly. Fit q from past label-free burden only; false/unknown alert rates evaluated separately. Equal PA quantiles not falsely called equal actual alerts.',
      classifier='One L2 LogisticRegression C=.1 max_iter1000, train-only median imputer/missing flags/standardization/OHE, same selected representation/fit IDs, no class resampling. Low future level<=-5. Separate late-cal sigmoid C=1 max_iter500 for classifier logit and regression negative point score; nonpositive slope or insufficient classes>=10 =>constant smoothed train prevalence, explicit fallback. No new features/window changes.',
      comparisons='Selected-regression P1/P2 vs P0 and classifier P0 vs regression P0 at same monitor endpoint. Clean current known level>-5 and activation_clean for early capture. Three capture comparisons x2roles plus classifier AP x2roles =>8 family99.375% fixed-model game x pitcher Poisson1000 intervals. Measurement completion latency not lead-value proof.',
      alert_gate='Both dev: clean n>=500/50games/30pitchers/30positives; capture gain>=2pp with interval lower>0, observed emitted>=30, PPV>=baseline-.02, false observed alerts/100apps<=baseline+.5, alerts/100apps<=baseline+.5, unknown fraction<=baseline+.05. Classifier also relativeAP>=5% lower>0, Brier not worse and ECE<=.03.2024 direction only no rescue. Product alerts/causal/physiology/holdout remain off even exploratory pass.',
      dependence='Grouped lineage/observed-expected identities and same-source light associations descriptive, not independent evidence. Conditional sampling intervals omit upstream full-refit/early-reference uncertainty. More bootstrap replicates only improve endpoint numerical precision.',
      stop='21.6, no22+ execution',test2025_outcomes_examined=False,recommendation_allowed=False)

def audit():
    OUT.mkdir(parents=True,exist_ok=True)
    source=ROOT/'data/research/pitcher_feature_review_plan_v1'
    frozen=read(source/'frozen_inputs.json');frozen.update(read(source/'manifest.json')['files'])
    for i,(name,sha) in enumerate(frozen.items()):
        assert digest(ROOT/name)==sha,name
        if i%60==0:print(f'21.1 frozen history {i+1}/{len(frozen)} intact',flush=True)
    save('frozen_inputs.json',frozen)
    p=next(x for x in read(ROOT/'docs/PROJECT_TRACKER.json')['projects'] if x['id']=='pitcher-decision-support')
    assert p['workflow_replan']['version']=='pitcher_feature_review_plan_v1'
    save('project_at_start.json',p)
    findings=[];lineage=[];clocks=[]
    for y in YEARS:
        f=pd.read_parquet(b.OUT/f'features_{y}.parquet')
        for role,g in f.groupby('role'):
            joint=g[['bridge_quality','bridge_observed','bridge_expected']].dropna()
            delta=joint.bridge_quality-(joint.bridge_observed-joint.bridge_expected)
            lineage.append(dict(year=y,role=role,joint_known=len(joint),identity_fraction=float(delta.abs().lt(1e-8).mean()),median_error=float(delta.abs().median())))
            for target in ['available_at_bridge','bridge_reference_at','battery_latest_input_at','pe_reference_at','forecast1_history_at']:
                valid=g[target].notna();bad=int((g.loc[valid,target]>=g.loc[valid,'anchor_at']).sum())
                # 2021 preJuly carries a future reference cutoff but is outside admissible domain.
                bad_domain=int(((g[target]>=g.anchor_at)&prev.domain(g)&valid).sum())
                clocks.append(dict(year=y,role=role,field=target,all_violations=bad,in_domain_violations=bad_domain))
                assert bad_domain==0,(y,role,target,bad_domain)
        if y>=2022:
            for role in ['SP','RP']:
                q=pd.read_parquet(prev.OUT/f'labels_{y}_{role}.parquet');l=pd.read_parquet(prev.OUT/f'replay_{y}_{role}_S2.parquet')
                q=q.merge(l,on='decision_id',validate='one_to_one');q=q.sort_values(['game_pk','team_id','anchor_at','decision_id'])
                earlier=q.groupby(['game_pk','team_id'])[['appearance_id','inning','half','seen_pa_count','high']].shift()
                q['previous_adjacent_high']=(earlier.appearance_id.eq(q.appearance_id)&earlier.inning.eq(q.inning)&earlier.half.eq(q.half)&(earlier.seen_pa_count+1).eq(q.seen_pa_count)&earlier.high.fillna(False))
                first=q[q.emitted].groupby('appearance_id').anchor_at.min();q['used_before']=q.appearance_id.map(first).lt(q.anchor_at)
                for label,m in [('positive',q.future_low.fillna(False)),('negative',~q.future_low.fillna(False)),('unknown',~q.future_known)]:
                    mask=q.primary&q.monitor&q.clean&(m if label=='unknown' else q.future_known&m)
                    e=q[mask]
                    findings.append(dict(year=y,role=role,label=label,n=len(e),captured=int((e.active&e.activation_clean).sum()),active_already_low=int((e.active&~e.activation_clean).sum()),high_not_active=int((e.high&~e.active).sum()),not_high_not_active=int((~e.high&~e.active).sum()),
                        prior_emission_blocks=int((e.high&~e.active&e.used_before).sum()),persistence_blocks=int((e.high&~e.active&~e.used_before&~e.previous_adjacent_high).sum())))
        print(f'21.1 {y}: clocks, algebraic overlap and observed/unknown funnel saved',flush=True)
    refs=[]
    for y in YEARS:
        for r in read(b.OUT/f'reference_metadata_{y}.json'):
            assert r['curve_reference_last_at']<r['available_at'];refs.append(r)
        bundle=joblib.load(b.temporal.OUT/'models'/b.FOLDS[y]/'plus.joblib')
        assert pd.Timestamp(bundle['train_end'],tz='UTC').timestamp()==b.cutoff(y)
    inventory=[dict(group='physical_raw',fields=core.RAW,source='strictly prior raw pitch observations, current/early/past reference'),
      dict(group='summary',fields=core.SUMMARY,source='frozen research Plus -> prior baseline/curve -> observed prefix'),
      dict(group='excluded_redundancy',fields=['bridge_quality','bridge_population_expected','bridge_physical','bridge_command'],source='omitted from new A/C main inputs; Q=observed-expected often redundant; composites remain observational diagnostics'),
      dict(group='mandatory_support',fields=['raw_prefix_n','raw_age_minutes','raw_overall_coverage','raw_reference_coverage'],source='raw clocks/counts only, common to all representations')]
    save('lineage_audit.json',dict(groups=inventory,identities=lineage,clock_checks=clocks,reference_clocks=refs,blocking_error_found=False,
        formal='Formal Location excludes physics; formal Stuff scores standardized contexts. No production score numeric loaded.',
        research='Research Stuff physical model learns same-training-set residual after Location model; residualization is not proof of independent signals or OOF validation. Deployment/current-year observations are scored by earlier available model.',
        reference='Reference remeasurement is in-sample measurement, not independent predictive evidence; conditional SE omits model/trait/early uncertainty.',
        light_rule='Stuff/velocity/Physical are shared-source observations, not three independent votes. No forced composite.',
        external_exposure=read(b.OUT/'source_audit.json')['external_exposure'],
        gate='No demonstrated future-input violation within admitted domain; proceed new bounded study. This is not physiological/causal validation.'))
    save('funnel.json',findings)
    if (OUT/'protocol.json').exists():assert read(OUT/'protocol.json')==protocol()
    else:save('protocol.json',protocol())
    save('code_at_protocol.json',{p.relative_to(ROOT).as_posix():digest(p) for p in [Path(__file__),Path(core.__file__)]})
    print('21.1-21.2 audit passed; finite protocol frozen before new feature/model outputs;2025 sealed',flush=True)

def raw_features(year):
    features=pd.read_parquet(b.OUT/f'features_{year}.parquet');frames=[]
    for role in ['SP','RP']:
        e=b.core.EARLY[role];u=b.core.UNIT[role];minimum=b.core.LATE[role]
        cols=['appearance_id','pitcher_id','event_id','pitch_type','pos','observed_at','source_valid','roster_pitcher','alignment_status']+core.RAW
        p=core.raw_valid(pd.read_parquet(b.OUT/f'prepared_{year}_{role}.parquet',columns=cols))
        ref=core.raw_valid(pd.read_parquet(b.OUT/f'reference_{year}.parquet',columns=['pitcher_id','pitch_type','role','source_valid','roster_pitcher','alignment_status']+core.RAW))
        ref=ref[ref.role.eq(role)]
        prior=ref.groupby(['pitcher_id','pitch_type'])[core.RAW].agg(['mean','count'])
        prior.columns=['ref_'+c+'_'+s for c,s in prior.columns];prior=prior.reset_index()
        early=p[p.pos.le(e)].groupby(['appearance_id','pitch_type']).agg(pitcher_id=('pitcher_id','first'),early_n=('event_id','size'),early_end=('observed_at','max'),**{('early_'+c):(c,'mean') for c in core.RAW}).reset_index()
        early['mix']=early.early_n/e
        end=early.groupby('appearance_id').early_end.max();early['early_end']=early.appearance_id.map(end)
        early=early.merge(prior,on=['pitcher_id','pitch_type'],how='left',validate='many_to_one')
        main=early.sort_values(['appearance_id','mix','pitch_type']).drop_duplicates('appearance_id',keep='last')[['appearance_id','pitch_type']].rename(columns={'pitch_type':'raw_main_type'})
        p['bucket']=((p.pos-e-1)//u).astype(int)
        with con() as c:
            c.register('p',p);c.register('ee',early)
            sums=[]
            for k in core.RAW:sums.extend([f'count({k}) over w n_{k}',f'avg({k}) over w m_{k}'])
            c.execute('create temp table tp as select appearance_id,pitch_type,pos,bucket,'+','.join(sums)+f' from p where pos>{e} and pos<={b.core.MAX[role]} window w as(partition by appearance_id,bucket,pitch_type order by pos rows unbounded preceding)')
            c.execute(f'create temp table probes as select appearance_id,bucket,pos,observed_at,(pos-{e}-1)%{u}+1 physical_n from p where pos>{e} and pos<={b.core.MAX[role]}')
            agg=[]
            for k in core.RAW:
                gate=f't.n_{k}>=2'
                agg.extend([f'sum(case when {gate} then x.mix else 0 end) cov_{k}',f'sum(coalesce(t.n_{k},0)) n_{k}',
                    f'sum(case when {gate} then x.mix*t.m_{k} else 0 end)/nullif(sum(case when {gate} then x.mix else 0 end),0) raw_current_{k}',
                    f'sum(case when x.early_{k} is not null then x.mix*x.early_{k} else 0 end)/nullif(sum(case when x.early_{k} is not null then x.mix else 0 end),0) raw_early_{k}',
                    f'sum(case when x.ref_{k}_count>=20 then x.mix*x.ref_{k}_mean else 0 end)/nullif(sum(case when x.ref_{k}_count>=20 then x.mix else 0 end),0) raw_reference_{k}',
                    f'sum(case when x.ref_{k}_count>=20 then x.mix else 0 end) refcov_{k}'])
            s=c.execute('''with req as(select q.*,e.* exclude(appearance_id) from probes q join ee e using(appearance_id))
               select x.appearance_id,x.pos bridge_raw_pos,max(greatest(x.observed_at,x.early_end)) raw_available_at,max(x.physical_n) raw_prefix_n,'''+','.join(agg)+'''
               from req x asof left join tp t on x.appearance_id=t.appearance_id and x.bucket=t.bucket and x.pitch_type=t.pitch_type and x.pos>=t.pos
               where x.physical_n>=? group by x.appearance_id,x.pos''',[minimum]).fetchdf()
        for k in core.RAW:
            s['raw_current_'+k]=s['raw_current_'+k].where(s['cov_'+k].ge(.8)&s['n_'+k].ge(minimum))
            s['raw_reference_'+k]=s['raw_reference_'+k].where(s['refcov_'+k].ge(.8))
        s['raw_overall_coverage']=s[['cov_'+k for k in core.RAW]].mean(axis=1)
        s['raw_reference_coverage']=s[['refcov_'+k for k in core.RAW]].mean(axis=1)
        s=s.sort_values(['appearance_id','raw_available_at','bridge_raw_pos']).drop_duplicates(['appearance_id','raw_available_at'],keep='last')
        s=s.merge(main,on='appearance_id',validate='many_to_one')
        s.to_parquet(OUT/f'raw_states_{year}_{role}.parquet',index=False,compression='zstd')
        q=features[features.role.eq(role)].copy()
        with con() as c:
            c.register('queries',q);c.register('ss',s)
            a=c.execute('select q.decision_id,s.* exclude(appearance_id) from queries q asof left join ss s on q.appearance_id=s.appearance_id and q.anchor_at>s.raw_available_at').fetchdf()
        q=q.merge(a,on='decision_id',validate='one_to_one');q['raw_age_minutes']=(q.anchor_at-q.raw_available_at)/60
        frames.append(q)
        print(f'21.3 {year}/{role}: raw-only current/early/past features at strict anchors',flush=True)
    f=pd.concat(frames,ignore_index=True).set_index('decision_id').loc[features.decision_id].reset_index()
    f.to_parquet(OUT/f'features_{year}.parquet',index=False,compression='zstd')

def design(f):
    f=b.design(f)
    for k in core.fields('C'):f[k]=pd.to_numeric(f[k],errors='coerce').replace([np.inf,-np.inf],np.nan).astype(float)
    for k in core.CATS:f[k]=f[k].astype('string').fillna('unknown').astype(str)
    return f.copy()

def partition(year,role):
    past=pd.concat([design(pd.read_parquet(OUT/f'features_{y}.parquet')) for y in range(2021,year)],ignore_index=True)
    past=past[past.role.eq(role)&past.game_closed_at.lt(b.cutoff(year))]
    fa,ca,flow=b.old.prev.old.q.temporal_partition(past)
    train=fa[b.domain(fa)&fa.bridge_target_observed&fa.game_closed_at.lt(flow['boundary'])].copy()
    cal=ca[b.domain(ca)&ca.bridge_target_observed].copy()
    if len(train)>60000:train=train.sample(60000,random_state=b.old.prev.old.SEED).sort_values(['anchor_at','decision_id'])
    original=pd.read_parquet(b.OUT/f'split_{year}_{role}.parquet')
    assert set(train.decision_id)==set(original.loc[original.partition.eq('fit'),'decision_id'])
    assert set(cal.decision_id)==set(original.loc[original.partition.eq('calibration'),'decision_id'])
    assert train.future_end.max()<cal.anchor_at.min()
    valid=design(pd.read_parquet(OUT/f'features_{year}.parquet'));valid=valid[valid.role.eq(role)].reset_index(drop=True)
    assert cal.future_end.max()<valid.anchor_at.min()
    return train,cal,ca,valid,flow

def paired_mse(f,new,base,confidence=.9875):
    y=f.bridge_target.to_numpy();a=(np.asarray(new)-y)**2;z=(np.asarray(base)-y)**2
    _,gi=np.unique(f.game_pk,return_inverse=True);_,pi=np.unique(f.outgoing_pitcher_id,return_inverse=True)
    rng=np.random.default_rng(SEED);draw=[]
    for _ in range(REPS):
        w=rng.poisson(1,gi.max()+1)[gi]*rng.poisson(1,pi.max()+1)[pi]
        if w.sum():draw.append(float(np.average(a-z,weights=w)/np.average(z,weights=w)))
    alpha=(1-confidence)/2
    return dict(relative_rmse=float(np.sqrt(a.mean()/z.mean())-1),relative_mse=float(a.mean()/z.mean()-1),interval=np.quantile(draw,[alpha,1-alpha]).tolist(),confidence=confidence,fixed_models=True)

def train_repr(year,role):
    assert read(OUT/'protocol.json')==protocol()
    if year==2024:verify_guard('representation_guard.json')
    train,cal,ca,f,flow=partition(year,role)
    records=[]
    with threadpool_limits(limits=2):
        for v in REPS_NAMES:
            trans=ColumnTransformer([('num','passthrough',core.fields(v)),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),core.CATS)],sparse_threshold=0.)
            model=make_pipeline(trans,HistGradientBoostingRegressor(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,max_bins=63,early_stopping=False,random_state=b.old.prev.old.SEED))
            model.fit(train,train.bridge_target)
            shift=float(np.mean(cal.bridge_target-model.predict(cal))*len(cal)/(len(cal)+2000))
            f['p_'+v]=model.predict(f)+shift;ca['p_'+v]=model.predict(ca)+shift
            joblib.dump(dict(model=model,intercept=shift,representation=v,numeric=core.fields(v),categorical=core.CATS),OUT/f'model_{year}_{role}_{v}.joblib')
            records.append(dict(rep=v,numeric=len(core.fields(v)),fit_metrics=b.metrics(train.bridge_target,model.predict(train)+shift),cal_metrics=b.metrics(cal.bridge_target,model.predict(cal)+shift)))
            print(f'21.3 {year}/{role}/{v}: same fit{len(train)}/cal{len(cal)},numeric{len(core.fields(v))}',flush=True)
    archive='S2' if role=='SP' else 'S0'
    old=pd.read_parquet(b.OUT/f'scored_{year}_{role}.parquet',columns=['decision_id','prediction_'+archive]).set_index('decision_id')
    f['p_ARCH']=old.loc[f.decision_id,'prediction_'+archive].to_numpy()
    f.to_parquet(OUT/f'scored_{year}_{role}.parquet',index=False,compression='zstd')
    ca.to_parquet(OUT/f'calibration_{year}_{role}.parquet',index=False,compression='zstd')
    original=pd.read_parquet(b.OUT/f'split_{year}_{role}.parquet');original.to_parquet(OUT/f'split_{year}_{role}.parquet',index=False)
    g=f[b.domain(f)&f.bridge_target_observed&b.primary(f,role)]
    vals={v:b.metrics(g.bridge_target,g['p_'+v]) for v in REPS_NAMES+['ARCH']}
    contrasts=[dict(new=n,base=z,**paired_mse(g,g['p_'+n],g['p_'+z])) for n,z in [('A','ARCH'),('B','ARCH'),('C','ARCH'),('B','A'),('C','A')]]
    save(f'representation_{year}_{role}.json',dict(year=year,role=role,n=len(g),monitors=int((b.domain(f)&b.primary(f,role)).sum()),games=int(g.game_pk.nunique()),pitchers=int(g.outgoing_pitcher_id.nunique()),metrics=vals,contrasts=contrasts,training=records,flow=flow))
    print(f'21.3 {year}/{role}: paired representation results saved',flush=True)

def verify_guard(name):
    for path,sha in read(OUT/name)['files'].items():assert digest(OUT/path)==sha,path

def select():
    assert not list(OUT.glob('representation_2024*'))
    rows=[]
    for role in ['SP','RP']:
        reports=[read(OUT/f'representation_{y}_{role}.json') for y in [2022,2023]]
        def good(rep,base,improve=False):
            answer=[]
            for r in reports:
                c=next(x for x in r['contrasts'] if x['new']==rep and x['base']==base);s=r['metrics'][rep]['calibration_slope']
                support=r['n']>=500 and r['games']>=50 and r['pitchers']>=30
                answer.append(support and s is not None and .8<=s<=1.2 and (c['relative_rmse']<=-.01 and c['interval'][1]<0 if improve else c['relative_rmse']<=.005 and c['interval'][1]<=.010025))
            return bool(all(answer))
        gates=dict(A=good('A','ARCH'),B=good('B','ARCH') and good('B','A'),C=good('C','ARCH') and good('C','A',True))
        choice='B' if gates['B'] else 'A' if gates['A'] else 'C' if gates['C'] else 'ARCH'
        rows.append(dict(role=role,selected=choice,gates=gates,selection_uses_2024=False,independent_holdout=False))
    save('representation_selection.json',rows)
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name.startswith(('representation_2022','representation_2023','model_2022','model_2023','scored_2022','scored_2023','calibration_2022','calibration_2023','split_2022','split_2023'))]+[OUT/'protocol.json',OUT/'representation_selection.json']
    save('representation_guard.json',dict(files={p.name:digest(p) for p in paths},before2024=True))
    print('21.3 representation selection frozen before new2024 outputs',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['audit','raw','train','select']);p.add_argument('--year',type=int,choices=YEARS);p.add_argument('--role',choices=['SP','RP']);a=p.parse_args()
    assert not (OUT/'manifest.json').exists(),'Frozen study; create a new version'
    if a.stage=='raw':raw_features(a.year)
    elif a.stage=='train':train_repr(a.year,a.role)
    else:globals()[a.stage]()
