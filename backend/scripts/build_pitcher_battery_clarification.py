"""Bounded19.7-19.9 diagnostics; retain failed19 promotion and sealed2025."""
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
from scripts import build_pitcher_battery_integration as prev
from app.services.pitcher_battery_clarification import DECOMP,decompose_probes,select_monitors

ROOT=prev.ROOT
OUT=ROOT/'data/research/pitcher_battery_clarification_v1'
SAMPLE=ROOT/'data/sample/petehub_pitcher_battery_clarification_v1.json'
SEED=1972026
REPS=500
TARGETS=['stuff','location']
BODY=list(dict.fromkeys(prev.RAW+prev.CAP+prev.STATE+DECOMP))
OBSERVED=prev.old.f.GROUPS['full']
DIRECT=['prior_stuff','prior_location','prior_stuff_n','prior_location_n']
LOAD_BASE=['inning','defense_lead','current_pitches','current_bf','entry_rest_hours','pitch_rest_hours',
           'prior_games_pitches_3d','prior_games_pitches_5d','ability_log_n','pitcher_k_rate','pitcher_bb_rate','pitcher_hr_rate']+BODY
CATS_LOAD=['outs','base_state','pitcher_hand','scheduled_innings','phase']

def read(p):return prev.read(p)
def save(name,v):prev.battery.old.save(OUT/name,v)
def digest(p):return prev.digest(p)
def cols(v):
    return list(dict.fromkeys(LOAD_BASE if v=='B' else OBSERVED+prev.RAW+DIRECT+(BODY if v=='OB' else [])))
def cats(v):return CATS_LOAD if v=='B' else prev.old.f.FULLCAT

def protocol():
    return dict(version=OUT.name,date='2026-11-23',slices=['19.7','19.8','19.9'],
        decomposition='Carry-in plus current-appearance fast/chronic debt tracks identical decay/charges. Exact identity against frozen19 prefix; opening is explicit, no terminal count or exit inputs. New run-risk model RD adds DECOMP to frozen19 R2, same fit/cal IDs and architecture.',
        quality_target='At PA anchor: future10 mean exact-type/model entry-reference residual MINUS preceding10 mean residual <=-5 research Plus points. Stuff and Location separately fixed; both windows physical10 and>=8 valid each, same exact-type/model>=20 prior valid before entry, measurement train cutoff<entry, future window completes within8h. Missing/removed/short outings unknown.',
        monitoring='Greedy past-only per appearance first PA anchor after>=10 completed pitches, later anchors at least10 additional completed pitches. Nonoverlap future pitch windows; no selection on future label/support.',
        quality_models={'B':dict(numeric=cols('B'),cats=cats('B')),'O':dict(numeric=cols('O'),cats=cats('O')),'OB':dict(numeric=cols('OB'),cats=cats('OB'))},
        contrasts='RD vs frozen19 R2 on unchanged run task; OB vs O primary on each quality target/role. B vs O and before-current-decline subset are descriptive. No best target/group promotion or overwrite19.',
        fit='Fixed legacy HGB60/7leaf/minleaf200/L2=10/lr.05/seed1552026, natural60000 cap, same whole-game80/20 temporal fit/cal, late temperature[.5,3]. Constant fallback if train/cal lacks both classes>=10. No search.',
        folds='2021->22,2021-22->23 development; all finite variants fixed before outputs; save dev hashes before2024, exposed diagnostic only;2025 sealed.',
        evidence='Each declared target/role needs observed>=500,>=50games,>=30pitchers,>=30positives; both dev folds relative Brier<=-.01 and interval upper<0, ECE<=.03. Quality4 contrasts98.75% Bonferroni; run2 contrasts97.5%.2024 same direction only, not independent confirmation. No production promotion in this clarification.',
        intervals='500 game x pitcher Poisson product weights, fixed fit/temperature; descriptive early subset95%, no full-refit/causal uncertainty.',
        early='Current prior10 entry-reference deviation>-5: no same-channel measured decline yet. Report conditional OB-vs-O loss and alerts. Cal90th percentile on all past supported-prior monitor risks; forecast-to-future-window-completion latency only among correct observed positives, not proven lead-time benefit. Need incremental accuracy plus burden evidence; unknown outcomes not negatives.',
        role_assumptions='Fixed SP/RP/use-proxy/sustained-SP groups. Entry-first10 Stuff target from18, within-pitcher-year centered association with opening deficit; cluster intervals descriptive. Opening dispersion/role capacity/low-readiness support and observability shown; cannot identify physiological rates or tune rule constants from these associations.',
        test2025_outcomes_examined=False,recommendation_allowed=False,old19_selection_unchanged=True,stop='19.9;20/21 not executed')

def freeze():
    OUT.mkdir(parents=True,exist_ok=True)
    p=protocol()
    if (OUT/'protocol.json').exists():assert read(OUT/'protocol.json')==p
    else:
        save('protocol.json',p)
        frozen=read(prev.OUT/'manifest.json')['files'].copy()
        frozen.update(read(prev.battery.OUT/'manifest.json')['files'])
        for y in [2021,2022,2023,2024]:
            path=prev.battery.old.SOURCE/f'pitch_observations_{y}.parquet';frozen[path.relative_to(ROOT).as_posix()]=digest(path)
        save('frozen_inputs.json',frozen)
    print('19.7-19.9 finite diagnosis protocol frozen before new labels/fits;19 retained',flush=True)

def features():
    apps=pd.concat([pd.read_parquet(prev.battery.OUT/f'replay_1.0_{y}.parquet') for y in [2021,2022,2023,2024]],ignore_index=True)
    frames=[pd.read_parquet(prev.OUT/f'features_{y}.parquet') for y in [2021,2022,2023,2024]]
    probes=pd.concat([f[['decision_id','outgoing_pitcher_id','appearance_id','anchor_at','battery_known','battery_level']] for f in frames],ignore_index=True)
    c=duckdb.connect(config={'threads':2,'memory_limit':'1GB'})
    physical=c.execute('select pitcher_id,appearance_id,available_at,time_reliable from read_parquet(?) where year between 2021 and 2024',[str(prev.battery.old.SOURCE/'physical_history.parquet')]).fetchdf()
    physical=pd.concat([physical,pd.DataFrame(read(prev.battery.old.OUT/'allstar.json')['pitches'])],ignore_index=True)
    pg={pid:g.to_dict('records') for pid,g in physical.groupby('pitcher_id')}
    qg={pid:g.to_dict('records') for pid,g in probes.groupby('outgoing_pitcher_id')}
    result=[]
    for i,(pid,g) in enumerate(apps.groupby('pitcher_id')):
        result.extend(decompose_probes(g.astype(object).where(g.notna(),None).to_dict('records'),pg.get(pid,[]),qg.get(pid,[])))
        if i%100==0:print(f'19.7 exact decomposition {i+1} pitchers/{len(result)} probes',flush=True)
    r=pd.DataFrame(result);assert r.decision_id.is_unique and len(r)==len(probes)
    for y,f in zip([2021,2022,2023,2024],frames):
        f=f.merge(r,on='decision_id',validate='one_to_one');f['monitor']=select_monitors(f)
        f.to_parquet(OUT/f'features_{y}.parquet',index=False,compression='zstd')
        print(f'19.7 {y}: decomposed {len(f)} anchors/{f.monitor.sum()} past-only monitors',flush=True)

def labels():
    c=duckdb.connect(config={'threads':2,'memory_limit':'1GB'})
    for year in [2021,2022,2023,2024]:
        c.execute('create or replace temp table p as select * from read_parquet(?)',[str(prev.battery.old.SOURCE/f'pitch_observations_{year}.parquet')])
        c.execute('create or replace temp table entries as select appearance_id,entry_at from read_parquet(?)',[str(prev.battery.OUT/f'replay_1.0_{year}.parquet')])
        # One row per type/model/time; independent validity for Stuff and Location.
        c.execute('''create or replace temp table refs as
          select pitcher_id,plus_model_id,pitch_type,available_at,sum(ns) over w ns,sum(ss) over w ss,sum(nl) over w nl,sum(sl) over w sl
          from(select pitcher_id,plus_model_id,pitch_type,available_at,
          count(research_stuff_plus) filter(where isfinite(research_stuff_plus)) ns,
          sum(research_stuff_plus) filter(where isfinite(research_stuff_plus)) ss,
          count(research_location_plus) filter(where isfinite(research_location_plus)) nl,
          sum(research_location_plus) filter(where isfinite(research_location_plus)) sl
          from p where time_reliable and plus_train_cutoff<prior_at group by all)
          window w as(partition by pitcher_id,plus_model_id,pitch_type order by available_at rows unbounded preceding)''')
        c.execute('''create or replace temp table residual as select p.*,
          case when r.ns>=20 and p.time_reliable and p.plus_train_cutoff<e.entry_at and isfinite(p.research_stuff_plus) then p.research_stuff_plus-r.ss/r.ns end ds,
          case when r.nl>=20 and p.time_reliable and p.plus_train_cutoff<e.entry_at and isfinite(p.research_location_plus) then p.research_location_plus-r.sl/r.nl end dl
          from p join entries e using(appearance_id) asof left join refs r on p.pitcher_id=r.pitcher_id and p.plus_model_id=r.plus_model_id and p.pitch_type=r.pitch_type and e.entry_at>r.available_at''')
        c.execute('''create or replace temp table windows as select appearance_id,appearance_pitch_position,available_at,
          max(available_at) over w window_available_at,min(available_at) over w window_started_at,
          count(*) over w physical_n,count(ds) over w stuff_n,avg(ds) over w stuff_mean,
          count(dl) over w location_n,avg(dl) over w location_mean
          from residual window w as(partition by appearance_id order by appearance_pitch_position rows between9 preceding and current row)'''.replace('between9','between 9'))
        f=pd.read_parquet(OUT/f'features_{year}.parquet')
        q=f.loc[f.monitor,['decision_id','appearance_id','anchor_at','load_prefix_pitches','game_closed_at']].copy()
        c.register('q',q)
        prior=c.execute('''select q.decision_id,w.window_available_at prior_available_at,w.physical_n prior_physical_n,
          w.stuff_n prior_stuff_n,w.stuff_mean prior_stuff,w.location_n prior_location_n,w.location_mean prior_location
          from q left join windows w on q.appearance_id=w.appearance_id and q.load_prefix_pitches=w.appearance_pitch_position and w.window_available_at<q.anchor_at''').fetchdf()
        future=c.execute('''select q.decision_id,w.window_available_at future_available_at,w.window_started_at future_started_at,w.physical_n future_physical_n,
          w.stuff_n future_stuff_n,w.stuff_mean future_stuff,w.location_n future_location_n,w.location_mean future_location
          from q left join windows w on q.appearance_id=w.appearance_id and q.load_prefix_pitches+10=w.appearance_pitch_position''').fetchdf()
        l=q.merge(prior,on='decision_id',validate='one_to_one').merge(future,on='decision_id',validate='one_to_one')
        for target in TARGETS:
            ps=l.prior_physical_n.eq(10)&l['prior_'+target+'_n'].ge(8)
            fs=l.future_physical_n.eq(10)&l['future_'+target+'_n'].ge(8)&l.future_started_at.gt(l.anchor_at)&l.future_available_at.le(l.anchor_at+8*3600)&l.future_available_at.le(l.game_closed_at)
            l['observed_'+target]=ps&fs
            l['y_'+target]=(l['future_'+target]-l['prior_'+target]).le(-5).where(ps&fs).astype(float)
            l['prior_'+target]=l['prior_'+target].where(ps)
            l['reason_'+target]=np.select([~ps,l.future_physical_n.isna(),~fs],['prior_measurement_or_reference','no_complete_future10','future_measurement_or_clock'],default='observed')
        l=l.drop(columns=['appearance_id','anchor_at','load_prefix_pitches','game_closed_at'])
        f=f.merge(l,on='decision_id',how='left',validate='one_to_one')
        f.to_parquet(OUT/f'features_{year}.parquet',index=False,compression='zstd')
        print(f'19.8 {year}: monitor{len(q)}, observed '+','.join(t+':'+str(int(f['observed_'+t].eq(True).sum())) for t in TARGETS),flush=True)

def design(f):
    f=prev.design(f)
    for k in DECOMP+DIRECT:f[k]=pd.to_numeric(f[k],errors='coerce').replace([np.inf,-np.inf],np.nan).astype(float)
    return f.copy()

def fit_fixed(train,cal,numeric,categorical,label):
    if len(train)<100 or any(train[label].value_counts().reindex([0,1],fill_value=0)<10) or any(cal[label].value_counts().reindex([0,1],fill_value=0)<10):
        return dict(kind='constant',prior=np.array([1.,1.])+np.bincount(train[label].to_numpy(int),minlength=2),reason='insufficient train/cal class support')
    tr=ColumnTransformer([('num','passthrough',list(dict.fromkeys(numeric))),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),categorical)],sparse_threshold=0.)
    model=make_pipeline(tr,HistGradientBoostingClassifier(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,max_bins=63,early_stopping=False,random_state=prev.old.SEED))
    model.fit(train,train[label].to_numpy(int));p=prev.old.raw_probability(model,cal,2)
    opt=minimize_scalar(lambda t:float(-np.log(prev.old.temperature(p,t)[np.arange(len(cal)),cal[label].to_numpy(int)]).mean()),bounds=(.5,3.),method='bounded',options={'xatol':1e-4})
    return dict(kind='hgb',model=model,temperature=float(opt.x),prior=(np.bincount(train[label].to_numpy(int),minlength=2)+1)/(len(train)+2))

def predict(b,f):
    if b['kind']=='constant':return np.full(len(f),b['prior'][1]/sum(b['prior']))
    return prev.predict(b,f)

def paired(f,pnew,pbase,label,confidence):
    g=f.rename(columns={'y_run':'archived_y_run'}) if label!='y_run' else f
    if label!='y_run':g=g.rename(columns={label:'y_run'})
    return prev.paired(g,pnew,pbase,confidence)

def train(year,role):
    if year==2024:
        for name,sha in read(OUT/'development_guard.json')['files'].items():assert digest(OUT/name)==sha
    f=pd.concat([design(pd.read_parquet(OUT/f'features_{y}.parquet')) for y in range(2021,year)],ignore_index=True)
    f=f[f.role.eq(role)&f.game_closed_at.lt(pd.Timestamp(f'{year}-01-01',tz='UTC').timestamp())]
    allfit,allcal,flow=prev.old.q.temporal_partition(f)
    v=design(pd.read_parquet(OUT/f'features_{year}.parquet'));v=v[v.role.eq(role)].reset_index(drop=True)
    fit=allfit[allfit.target_observed];cal=allcal[allcal.target_observed]
    if len(fit)>prev.old.FIT_CAP:fit=fit.sample(prev.old.FIT_CAP,random_state=prev.old.SEED).sort_values(['anchor_at','decision_id'])
    print(f'19.7 {year}/{role}: explicit opening/current run-risk ablation',flush=True)
    with threadpool_limits(limits=2):
        rd=fit_fixed(fit,cal,prev.fields('R2')+DECOMP,prev.old.f.FULLCAT,'y_run')
        rd_p=predict(rd,v);joblib.dump(rd,OUT/f'run_{year}_{role}.joblib')
    frozen=pd.read_parquet(prev.OUT/f'scored_{year}_{role}.parquet').set_index('decision_id').loc[v.decision_id]
    mask=prev.old.primary_mask(v,role)&v.target_observed;part=v[mask]
    run=dict(year=year,role=role,n=len(part),new=prev.metrics(part.y_run,rd_p[mask]),base=prev.metrics(part.y_run,frozen.loc[part.decision_id,'p_R2']),
             contrast=paired(part,rd_p[mask],frozen.loc[part.decision_id,'p_R2'],'y_run',.975),kind=rd['kind'])
    save(f'run_results_{year}_{role}.json',run)
    runledger=v[['decision_id','game_pk','outgoing_pitcher_id','anchor_at','target_observed','y_run']].copy()
    runledger['p_RD']=rd_p;runledger['p_R2']=frozen.p_R2.to_numpy();runledger['primary']=prev.old.primary_mask(v,role)
    runledger.to_parquet(OUT/f'run_scores_{year}_{role}.parquet',index=False,compression='zstd')
    results=[];scored=[]
    for target in TARGETS:
        label='y_'+target
        train_all=allfit[allfit.monitor.fillna(False)];cal_all=allcal[allcal.monitor.fillna(False)]
        ft=train_all[train_all['observed_'+target].eq(True)];ca=cal_all[cal_all['observed_'+target].eq(True)]
        if len(ft)>60000:ft=ft.sample(60000,random_state=prev.old.SEED).sort_values(['anchor_at','decision_id'])
        monitor=v[v.monitor.fillna(False)].copy().reset_index(drop=True)
        observed=monitor['observed_'+target].eq(True)
        predictions={};modelmeta={}
        for variant in ['B','O','OB']:
            print(f'19.8 {year}/{role}/{target}/{variant}: fit{len(ft)}/cal{len(ca)}/observed{observed.sum()}',flush=True)
            with threadpool_limits(limits=2):
                bundle=fit_fixed(ft,ca,cols(variant),cats(variant),label)
                predictions[variant]=predict(bundle,monitor)
                supported_cal=cal_all[cal_all['prior_'+target].notna()]
                cp=predict(bundle,supported_cal)
            threshold=float(np.quantile(cp,.9)) if len(cp) else 1.
            bundle['threshold']=threshold;joblib.dump(bundle,OUT/f'model_{year}_{role}_{target}_{variant}.joblib')
            modelmeta[variant]=dict(kind=bundle['kind'],threshold=threshold)
            monitor['p_'+variant]=predictions[variant]
        g=monitor[observed]
        if len(g):
            metric={k:prev.metrics(g[label],monitor.loc[observed,'p_'+k]) for k in ['B','O','OB']}
            contrast=paired(g,g.p_OB,g.p_O,label,.9875)
            early=g[g['prior_'+target].gt(-5)]
            earlycontrast=paired(early,early.p_OB,early.p_O,label,.95) if len(early)>=200 and early[label].nunique()==2 else None
        else:metric={};contrast=earlycontrast=None
        alerts=[]
        for variant in ['B','O','OB']:
            high=monitor['p_'+variant].ge(modelmeta[variant]['threshold'])&monitor['prior_'+target].notna()
            known=high&observed;correct=known&monitor[label].eq(1)
            early=monitor['prior_'+target].gt(-5)
            latency=(monitor.loc[correct,'future_available_at']-monitor.loc[correct,'anchor_at'])
            alerts.append(dict(variant=variant,alerts=int(high.sum()),unknown=int((high&~observed).sum()),observed_alerts=int(known.sum()),
                precision=float(monitor.loc[known,label].mean()) if known.any() else None,recall=float(monitor.loc[known,label].sum()/monitor.loc[observed,label].sum()) if monitor.loc[observed,label].sum()>0 else None,
                early_alerts=int((high&early).sum()),early_correct=int((correct&early).sum()),
                forecast_to_measurement_seconds=float(latency.median()) if len(latency) else None))
        support=len(g)>=500 and g.game_pk.nunique()>=50 and g.outgoing_pitcher_id.nunique()>=30 and g[label].sum()>=30
        results.append(dict(year=year,role=role,target=target,monitors=len(monitor),observed=int(observed.sum()),positive=int(g[label].sum()),
            support=bool(support),metrics=metric,contrast=contrast,early_contrast=earlycontrast,models=modelmeta,alerts=alerts,
            missing=monitor.loc[~observed,'reason_'+target].fillna('unavailable').value_counts().to_dict(),
            caveat='Latency is future-window completion delay, not proof of earlier useful alerts; incremental skill and burden required.'))
        monitor['target_name']=target;scored.append(monitor)
    pd.concat(scored,ignore_index=True).to_parquet(OUT/f'scored_{year}_{role}.parquet',index=False,compression='zstd')
    save(f'results_{year}_{role}.json',results)
    print(f'19.7/8 {year}/{role}: fixed diagnostics saved',flush=True)

def development():
    assert not list(OUT.glob('*2024*.joblib')) and not list(OUT.glob('scored_2024*'))
    paths=[p for p in OUT.iterdir() if p.name.startswith(('results_2022','results_2023','run_results_2022','run_results_2023','model_2022','model_2023','run_2022','run_2023'))]+[OUT/'protocol.json']
    save('development_guard.json',dict(files={p.name:digest(p) for p in paths},no_selection=True,before2024=True))
    print('All predefined dev results/models locked; no best target/group selection',flush=True)

def within_association(g):
    g=g[g.opening.notna()&g.target.notna()].copy()
    if len(g)<200 or g.pitcher_id.nunique()<30 or g.game_pk.nunique()<50:
        return dict(n=len(g),supported=False)
    g['deficit']=1-g.opening/100
    centers=g.groupby(['pitcher_id','year','role'])[['deficit','target']].transform('mean')
    x=(g.deficit-centers.deficit).to_numpy();y=(g.target-centers.target).to_numpy()
    if np.mean(x*x)<1e-8:return dict(n=len(g),supported=False,reason='insufficient within-player variation')
    _,gi=np.unique(g.game_pk,return_inverse=True);_,pi=np.unique(g.pitcher_id,return_inverse=True)
    rng=np.random.default_rng(SEED);draws=[]
    for _ in range(REPS):
        w=rng.poisson(1,gi.max()+1)[gi]*rng.poisson(1,pi.max()+1)[pi]
        den=np.sum(w*x*x)
        if den>0:draws.append(float(.1*np.sum(w*x*y)/den))
    return dict(n=len(g),supported=True,pitchers=int(g.pitcher_id.nunique()),
        plus_change_per10pp_deficit=float(.1*np.sum(x*y)/np.sum(x*x)),interval95=np.quantile(draws,[.025,.975]).tolist(),
        meaning='Retrospective within pitcher-year-role centering; fixed centers and game/pitcher weights. Conditional association, no physiological recovery or causal identification.')

def roles():
    frames=[]
    for year in [2021,2022,2023,2024]:
        a=pd.read_parquet(prev.battery.OUT/f'replay_1.0_{year}.parquet')
        l=pd.read_parquet(prev.battery.OUT/f'labels_{year}.parquet')[['appearance_id','target']]
        frames.append(a.merge(l,on='appearance_id',validate='one_to_one'))
    a=pd.concat(frames,ignore_index=True);a=a[a.game_type.eq('R')].copy()
    a['age_band']=pd.cut(a.age,[0,27,34,100],labels=['<=27','28-34','35+']).astype(str)
    a['opening_band']=pd.cut(a.opening,[-1,80,90,100],labels=['<=80','80-90','90-100']).astype(str)
    rows=[]
    for scope in ['development2021-23','diagnostic2024']:
        f=a[a.year.lt(2024)] if scope.startswith('development') else a[a.year.eq(2024)]
        for dim in ['role','usage_proxy','sustained_SP_observed','capacity_source','age_band','opening_band']:
            for key,g in f.groupby(['role',dim] if dim!='role' else ['role','game_type'],dropna=False):
                known=g[g.opening.notna()]
                rows.append(dict(scope=scope,role=key[0],dimension=dim,group=str(key[1]),n=len(g),opening_known=len(known),
                    entry_quality_observed=int(g.target.notna().sum()),both_known=int((g.target.notna()&g.opening.notna()).sum()),
                    opening_quantiles=known.opening.quantile([.1,.25,.5,.75,.9]).to_list() if len(known) else None,
                    capacity_median=float(g.capacity_units.median()),below80=int(g.opening.lt(80).sum()),
                    association=within_association(g)))
        print(f'19.9 {scope}: fixed role/usage/capacity/age diagnostics',flush=True)
    selection=[];decomp=[]
    for year in [2021,2022,2023,2024]:
        f=pd.read_parquet(OUT/f'features_{year}.parquet')
        f['level_band']=pd.cut(f.battery_level,[-1,30,70,100],labels=['<=30','30-70','70+']).astype(str)
        f['pitch_band_diag']=pd.cut(f.load_prefix_pitches,[-1,20,60,np.inf],labels=['<=20','21-60','61+']).astype(str)
        for (role,band,pband),g in f.groupby(['role','level_band','pitch_band_diag'],observed=True):
            selection.append(dict(year=year,role=role,level_band=band,pitch_band=pband,n=len(g),changed_rate=float(g.changed.mean()),observed_rate=float(g.target_observed.mean()),
                limitation='Historical association conditional model bands, confounded by role/game progress; removed continuation outcomes remain unknown.'))
        for role,g in f.groupby('role'):
            k=g[g.battery_known.eq(1)]
            identity=k.inherited_fast_fraction+k.ingame_fast_fraction-k.battery_fast_units/k.battery_capacity
            decomp.append(dict(year=year,role=role,n=len(k),max_fraction_identity_error=float(abs(identity).max()),
                opening_median_PAweighted=float(k.opening_level.median()),
                current_burden_vs_pitch_correlation=float(k.ingame_fast_fraction.corr(k.load_prefix_pitches/k.battery_capacity)),
                current_readiness_vs_opening_correlation=float(k.battery_readiness.corr(k.opening_level)),
                inherited_fraction_mean=float(k.inherited_fast_fraction.mean()),ingame_fraction_mean=float(k.ingame_fast_fraction.mean())))
    save('role_diagnostics.json',rows);save('selection_diagnostics.json',selection);save('decomposition_diagnostics.json',decomp)

def finish():
    run=[read(OUT/f'run_results_{y}_{r}.json') for y in [2022,2023,2024] for r in ['SP','RP']]
    quality=[row for y in [2022,2023,2024] for r in ['SP','RP'] for row in read(OUT/f'results_{y}_{r}.json')]
    coupling=[]
    for year in [2021,2022,2023,2024]:
        f=pd.read_parquet(OUT/f'features_{year}.parquet')
        for role,g in f.groupby('role'):
            for target in TARGETS:
                k=g[g['observed_'+target].eq(True)]
                delta=k['future_'+target]-k['prior_'+target]
                coupling.append(dict(year=year,role=role,target=target,n=len(k),
                    prior_future_correlation=float(k['prior_'+target].corr(k['future_'+target])),
                    prior_change_correlation=float(k['prior_'+target].corr(delta)),
                    meaning='Posthoc descriptive algebra check only. Change target shares the prior window with observed predictors and includes regression to mean; not new endpoint selection or physiological decline proof.'))
    save('measurement_coupling.json',coupling)
    verdicts=[]
    for role in ['SP','RP']:
        rr=[r for r in run if r['role']==role and r['year']<2024]
        run_supported=all(r['kind']=='hgb' and r['contrast']['relative_brier_delta']<=-.01 and r['contrast']['interval'][1]<0 and r['new']['ece']<=.03 for r in rr)
        verdicts.append(dict(role=role,task='decomposed_run',development_support=bool(run_supported),old19_overwritten=False))
        for target in TARGETS:
            rows=[q for q in quality if q['role']==role and q['target']==target and q['year']<2024]
            passed=all(q['support'] and q['contrast'] is not None and q['contrast']['relative_brier_delta']<=-.01 and q['contrast']['interval'][1]<0 and q['metrics']['OB']['ece']<=.03 for q in rows)
            verdicts.append(dict(role=role,task=target,development_support=bool(passed),old19_overwritten=False))
    sample=dict(version=OUT.name,date='2026-11-23',completed_slices=['19.7','19.8','19.9'],run=run,quality=quality,verdicts=verdicts,
        decomposition=read(OUT/'decomposition_diagnostics.json'),
        roles=[r for r in read(OUT/'role_diagnostics.json') if r['dimension']=='role'],
        details='role_diagnostics.json,selection_diagnostics.json and per-case scores remain in full study',
        model_fits=sum(r['kind']=='hgb' for r in run)+sum(m['kind']=='hgb' for q in quality for m in q['models'].values()),
        measurement_coupling=coupling,old19_selection_unchanged=True,recommendation_allowed=False,physiological_calibration_passed=False,
        test2025_outcomes_examined=False,ui_acceptance='pending_user',stop='19.9;20/21 not started',
        interpretation=['Decomposition verified exactly; any gain is representation, not new physiological measurement',
          'Quality targets are observed proxy changes among complete surviving windows; short RP censoring remains',
          'Forecast-to-measurement delay is not proof of early-warning benefit; require incremental skill and burden evidence',
          'Within-player centered associations are descriptive; capacity/recovery constants remain unidentified',
          'Change targets share prior measurement with observed predictors; regression to mean is not physiological decline',
          'Do not reinterpret a new target as success of the failed19 run-risk comparison'])
    prev.battery.old.save(SAMPLE,sample);save('summary.json',sample)
    print('19.9 clarification findings saved, old19 selection and20/21 boundary unchanged',flush=True)

def audit():
    print('Auditing frozen19 evidence and immutable inputs',flush=True)
    for i,(name,sha) in enumerate(read(OUT/'frozen_inputs.json').items()):
        assert digest(ROOT/name)==sha,name
        if i%100==0:print(f'Frozen inputs checked {i+1}',flush=True)
    for name,sha in read(OUT/'development_guard.json')['files'].items():assert digest(OUT/name)==sha,name
    for year in [2021,2022,2023,2024]:
        f=pd.read_parquet(OUT/f'features_{year}.parquet');old=pd.read_parquet(prev.OUT/f'features_{year}.parquet')
        assert f.decision_id.equals(old.decision_id) and f.y_run.equals(old.y_run)
        assert (f[DECOMP].notna().all(axis=1)==f.battery_known.eq(1)).all()
        m=f[f.monitor]
        stride=m[['appearance_id','anchor_at','load_prefix_pitches']].sort_values(['appearance_id','anchor_at']).groupby('appearance_id').load_prefix_pitches.diff()
        assert stride.dropna().ge(10).all()
        for t in TARGETS:
            known=f['observed_'+t].eq(True)
            assert f.loc[known,'prior_available_at'].lt(f.loc[known,'anchor_at']).all()
            assert f.loc[known,'future_started_at'].gt(f.loc[known,'anchor_at']).all()
            assert f.loc[known,'future_available_at'].le(f.loc[known,'game_closed_at']).all()
            assert f.loc[known,'prior_'+t+'_n'].ge(8).all() and f.loc[known,'future_'+t+'_n'].ge(8).all()
            assert f.loc[~known,'y_'+t].isna().all()
        print(f'{year}: exact identities,missingness,window clocks and nonoverlap passed',flush=True)
    assert not any(k.startswith(('future_','y_')) for k in cols('OB'))
    checkpoint=pd.read_parquet(OUT/'monitor_selection_checkpoint_2021.parquet',columns=['decision_id','monitor'])
    current=pd.read_parquet(OUT/'features_2021.parquet',columns=['decision_id','monitor'])
    assert checkpoint.equals(current)
    save('audit.json',dict(passed=True,old19_inputs_and_selection_unchanged=True,strict_windows=True,nonoverlap=True,
        decomp_identity=True,monitor_checkpoint_identical=True,test2025_outcomes_examined=False,ui_acceptance='pending_user',
        execution_note='Initial monitor grouping on full wide rows exceeded60s without progress; stopped own worker, kept complete2021 checkpoint, optimized to four-column pass. Exact checkpoint and unit-test equality passed, no rule/parameter change. First concurrent checkpoint comparison encountered in-progress Parquet footer; retried after label writer completed and passed.'))
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json']+[SAMPLE,Path(__file__),ROOT/'backend/app/services/pitcher_battery_clarification.py',ROOT/'backend/scripts/export_pitcher_battery_clarification.py',ROOT/'backend/tests/test_pitcher_battery_clarification.py']
    save('manifest.json',dict(files={p.relative_to(ROOT).as_posix():digest(p) for p in paths}))
    print('Frozen evidence, decomposition, target clocks and nonoverlap audit passed',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['freeze','features','labels','train','development','roles','finish','audit']);parser.add_argument('--year',type=int,choices=[2022,2023,2024]);parser.add_argument('--role',choices=['SP','RP']);a=parser.parse_args()
    if a.stage=='train':train(a.year,a.role)
    else:globals()[a.stage]()
