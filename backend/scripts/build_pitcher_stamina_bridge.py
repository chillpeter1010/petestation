"""Execute20.1-20.5 only: audited temporal Stamina-method research bridge."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
import joblib
from sklearn.preprocessing import SplineTransformer,StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_pitcher_battery_clarification as old
from app.services import decision_temporal_common as temporal
from app.services import pitcher_stamina_bridge as core
from app.services import stamina_lab_service as stamina
from app.services.physical_stability_service import SIGNALS,_robust_center_scale

ROOT=old.ROOT
OUT=ROOT/'data/research/pitcher_stamina_bridge_v1'
SAMPLE=ROOT/'data/sample/petehub_pitcher_stamina_bridge_v1.json'
YEARS=[2021,2022,2023,2024]
SEED=2052026
REPS=500
FOLDS={2021:'2021_h2',2022:'2022',2023:'2023',2024:'frozen_2024'}
VARIANTS=['S0','S1','S2','S2P','S2C','S2PC']
RAW_KEEP=['year','game_pk','event_id','appearance_id','pitcher_id','role','entry_at','closed_at','game_completed_at','observed_at','pitch_type',
          'source_valid','roster_pitcher','alignment_status','spin_axis']

def read(p):return old.read(p)
def save(n,v):old.prev.battery.old.save(OUT/n,v)
def digest(p):return old.digest(p)
def cutoff(year):return pd.Timestamp('2021-07-01' if year==2021 else f'{year}-01-01',tz='UTC').timestamp()
def connect():return duckdb.connect(config={'threads':2,'memory_limit':'2GB'})

def initial_protocol():
    return dict(version=OUT.name,date='2026-11-23',slices=[f'20.{i}' for i in range(1,6)],years=YEARS,
        source='Only raw temporal features2021-24, physical identity and frozen research Plus models. No production score columns or2025/26 outcomes.',
        chronology='Each model/role curve/trait/scales fitted using completed reference games strictly before July1 2021 or Jan1 thereafter. Re-score at most two prior seasons with that available measurement model; old reference scoring is in-sample measurement, not holdout evidence. Current features read only completed windows before anchor.',
        bridge='Reuse old exact-type EB opening-baseline and spline design helpers; role-specific expected curves and shrunk personal residual workload slopes. Physical uses published component geometry/weights and past robust scales; Command uses own type/workload spline. This new PIT adapter is not numerically identical to published Stamina+ or a production replacement.',
        adaptations='Research Plus differs from formal Peter score. Exact-type fixed opening mix is stricter than old family mix. RP early5/unit5/minlate5 is an explicit research extension of SP-only Physical/Game Quality. No pre2021 raw source: one/partial-season slopes provisional, two completed seasons separately flagged.',
        windows=dict(early=core.EARLY,unit=core.UNIT,min_late=core.LATE,max_pitch=core.MAX,min_exact={'SP':3,'RP':2},mix_coverage=.8,physical_coverage=.75),
        priors='Early exact-type EB from past reference, Command early shrink5. Personal weighted slopes require>=5 closed appearances and>=30 valid late pitches; role-type EB shrink, absent stays NaN with group fallback. No 100 imputation. No health or recovery percentage claim.',
        observation='Reference-only two-fold game-hash crossfit logistic probability of reaching workload bucket; first-early predictors only, inverse probability clip.1/cap10 and appearance-balanced curve fitting. Corrects measured selection only. Current windows use fixed opening type mix; missing type weight not renormalized, coverage/uncertainty explicit.',
        finite_comparison='Six fixed same-capacity regressors: full raw/observed S0, S1 adds trait/expected curves, S2 adds Quality deviation, S2P/S2C independent Physical/Command, S2PC combined diagnostic. No search or forced Plus composite.',
        measurement_gate='20.4 before forecast fits: fixed SP20/RP5 future level windows, not future-minus-prior. Prior development repeatability and source support decide forecast eligibility; no picking windows by2024 model results. Original19 run task stays separate.',
        stop='20.5;20.6/20.7 and21+ not started',test2025_outcomes_examined=False,recommendation_allowed=False,formal_stamina_replaced=False)

def audit_sources():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'initial_protocol.json').exists():assert read(OUT/'initial_protocol.json')==initial_protocol()
    else:save('initial_protocol.json',initial_protocol())
    files={};reports=[]
    for folder in [old.OUT,old.prev.OUT,old.prev.battery.OUT]:files.update(read(folder/'manifest.json')['files'])
    with connect() as c:
        for y in YEARS:
            path=temporal.OUT/f'features_{y}.parquet';files[path.relative_to(ROOT).as_posix()]=digest(path)
            model=temporal.OUT/'models'/FOLDS[y]/'plus.joblib';files[model.relative_to(ROOT).as_posix()]=digest(model)
            columns=[r[0] for r in c.execute('describe select * from read_parquet(?)',[str(path)]).fetchall()]
            assert set(RAW_KEEP+temporal.PHYSICAL+temporal.LOCATION)<=set(columns)
            row=c.execute('select count(*),min(observed_at),max(observed_at),count(spin_axis),count(arm_angle) from read_parquet(?)',[str(path)]).fetchone()
            reports.append(dict(year=y,rows=row[0],first_at=row[1],last_at=row[2],spin_axis=row[3],arm_angle=row[4],prior_raw_years=[r for r in range(max(2021,y-2),y)] or ['2021 preJuly'],
                                model_id=FOLDS[y],model_available_at=cutoff(y),official_stamina_dataset_exists=(ROOT/f'data/derived/stamina_lab_{y}.parquet').exists()))
    for name in ['backend/app/services/stamina_lab_service.py','backend/app/services/physical_stability_service.py','backend/app/services/command_retention_service.py']:
        files[name]=digest(ROOT/name)
    save('frozen_inputs.json',files)
    save('source_audit.json',dict(years=reports,pre2021_raw_available=False,network_backfill=False,
        existing_inputs='13–19 have reconstructed research quality/physical/command and raw/smoothed signals;19 selected columns do not contain published stamina_plus_trait or all three final product scores.',
        external_exposure='Stamina used2025 training/2026 validation; Performance State has prior2025 development. Decision Support2025 outcomes remain sealed; any later global untouched-test claim needs usage audit.',
        method_inventory=initial_protocol()['adaptations'],production_untouched=True))
    print('20.1 sources/model chronology audited, bridge rules frozen; no production scores or2025 rows',flush=True)

def raw(years):
    cols=list(dict.fromkeys(RAW_KEEP+temporal.PHYSICAL+temporal.LOCATION))
    with connect() as c:
        sources=[str(temporal.OUT/f'features_{y}.parquet') for y in years]
        p=c.execute('select '+','.join('f.'+k for k in cols)+',h.appearance_pitch_position pos from read_parquet(?) f join read_parquet(?) h using(event_id) where h.year between 2021 and 2024 and f.role in (\'SP\',\'RP\')',[sources,str(old.prev.battery.old.SOURCE/'physical_history.parquet')]).fetchdf()
    p['spin_x']=p.release_spin_rate*np.cos(np.deg2rad(p.spin_axis));p['spin_y']=p.release_spin_rate*np.sin(np.deg2rad(p.spin_axis))
    return p

def rescore(year):
    bundle=joblib.load(temporal.OUT/'models'/FOLDS[year]/'plus.joblib')
    assert pd.Timestamp(bundle['train_end'],tz='UTC').timestamp()==cutoff(year)
    years=list(range(max(2021,year-2),year+1))
    p=raw(years);cut=cutoff(year)
    ref=p[p.observed_at.lt(cut)&p.game_completed_at.lt(cut)&p.closed_at.lt(cut)].copy()
    cur=p[p.year.eq(year)&p.observed_at.ge(cut)].copy()
    del p
    for label,f in [('reference',ref),('current',cur)]:
        f['research_stuff_plus']=np.nan;f['research_location_plus']=np.nan
        common=f.source_valid.fillna(False)&f.roster_pitcher&f.alignment_status.eq('validated_order')&f.pitch_type_code.notna()
        qm=common&f.release_speed.notna()&f.pfx_x.notna()&f.pfx_z.notna()
        lm=common&f.plate_x.notna()&f.plate_z_norm.between(-2,4)
        with threadpool_limits(limits=2):
            for start in range(0,len(f),50000):
                ix=f.index[start:start+50000]
                for key,mask,cols in [('stuff',qm,temporal.PHYSICAL),('location',lm,temporal.LOCATION)]:
                    chosen=ix[mask.loc[ix]]
                    if len(chosen):
                        scale=bundle['scales'][key];f.loc[chosen,'research_'+key+'_plus']=100+10*(bundle[key].predict(f.loc[chosen,cols])-scale['mean'])/scale['sd']
                print(f'20.2 {year}/{label} remeasured {min(start+50000,len(f))}/{len(f)}',flush=True)
        f['measurement_model_id']=bundle['model_id'];f['measurement_available_at']=cut
        f.to_parquet(OUT/f'{label}_{year}.parquet',index=False,compression='zstd')
    print(f'20.2 {year}: same-version prior and current measurements saved',flush=True)

def reach_weights(p,role):
    p=core.valid_measurements(p)
    e=core.EARLY[role];unit=core.UNIT[role]
    starts=p[p.pos.le(e)].groupby('appearance_id').agg(game_pk=('game_pk','first'),q=('research_stuff_plus','mean'),l=('research_location_plus','mean'),v=('release_speed','mean'),n=('event_id','size'))
    total=p.groupby('appearance_id').pos.max();starts['total']=total
    starts=starts[starts.n.ge(e)].copy()
    weights={};metadata=[]
    for bucket in range((core.MAX[role]-e+unit-1)//unit):
        y=starts.total.ge(e+(bucket+1)*unit).astype(int).to_numpy();pred=np.zeros(len(starts))
        folds=starts.game_pk.to_numpy()%2
        for fold in [0,1]:
            train=folds!=fold;test=folds==fold
            if not test.any():continue
            if len(np.unique(y[train]))<2:pred[test]=(y[train].sum()+1)/(train.sum()+2)
            else:
                model=make_pipeline(SimpleImputer(strategy='median'),StandardScaler(),LogisticRegression(C=.1,max_iter=300))
                model.fit(starts.loc[train,['q','l','v']],y[train]);pred[test]=model.predict_proba(starts.loc[test,['q','l','v']])[:,1]
        pred=np.clip(pred,.1,1.)
        for aid,pr in zip(starts.index,pred):weights[(aid,bucket)]=1/pr
        metadata.append(dict(bucket=bucket,cohort=len(starts),reached=int(y.sum()),min_p=float(pred.min()) if len(pred) else None))
    return weights,metadata

def references(year):
    p=pd.read_parquet(OUT/f'reference_{year}.parquet');meta=[]
    for role in ['SP','RP']:
        f=p[p.role.eq(role)].copy();e=core.EARLY[role];u=core.UNIT[role]
        f=core.add_early(f,role)
        params=stamina._game_state_baseline_parameters(f)
        prior=f.groupby('pitch_type').agg(prior_l=('research_location_plus','mean'),prior_q=('research_stuff_plus','mean')).reset_index()
        params=params.merge(prior,on='pitch_type',validate='one_to_one')
        f=core.attach_early_prior(f,params)
        late=f[f.pos.gt(e)&f.pos.le(core.MAX[role])&f.early_count.ge(e)&f.early_end.lt(cutoff(year))].copy()
        late['bucket']=((late.pos-e-1)//u).astype(int)
        weights,reach=reach_weights(p[p.role.eq(role)],role)
        late['obs_w']=[weights.get((a,b),1.) for a,b in zip(late.appearance_id,late.bucket)]
        late['fit_w']=late.obs_w/late.groupby('appearance_id').event_id.transform('count')
        spline=SplineTransformer(n_knots=5,degree=3,include_bias=False)
        spline.fit(((late.pos-e)/u).to_numpy().reshape(-1,1))
        types=sorted(late.pitch_type.dropna().unique().tolist())
        valid=late[['early_pitch_type_baseline','early_pitch_type_velocity','early_location','research_stuff_plus']].notna().all(axis=1)
        with threadpool_limits(limits=2):
            quality=Ridge(alpha=10).fit(core.curve_design(late[valid],spline,types),late.loc[valid,'research_stuff_plus'],sample_weight=late.loc[valid,'fit_w'])
            command_ok=late[['early_l_shrunk','research_location_plus']].notna().all(axis=1)
            command=Ridge(alpha=10).fit(core.command_design(late[command_ok],spline,types),late.loc[command_ok,'research_location_plus'],sample_weight=late.loc[command_ok,'fit_w'])
        q=late[valid].copy();q['residual']=q.research_stuff_plus-quality.predict(core.curve_design(q,spline,types));q['x']=(q.pos-e)/u
        traits=[]
        for (pid,ptype),g in q.groupby(['pitcher_id','pitch_type']):
            apps=g.appearance_id.nunique()
            if apps<5 or len(g)<30:continue
            w=g.fit_w.to_numpy();x=g.x.to_numpy();y=g.residual.to_numpy();xm=np.average(x,weights=w);ym=np.average(y,weights=w)
            den=np.sum(w*(x-xm)**2)
            if den<1e-8:continue
            slope=np.sum(w*(x-xm)*(y-ym))/den
            error=y-ym-slope*(x-xm)
            # Appearance dependence reduces effective precision; no pitch independence claim.
            variance=max(float(np.average(error*error,weights=w)),.01)/max(apps-2,1)/max(float(np.average((x-xm)**2,weights=w)),.01)
            traits.append(dict(pitcher_id=int(pid),pitch_type=ptype,raw_slope=float(slope),variance=variance,appearances=int(apps),seasons=int(g.year.nunique()),pitches=len(g)))
        t=pd.DataFrame(traits)
        if len(t):
            for ptype,g in t.groupby('pitch_type'):
                tau=max(float(g.raw_slope.var(ddof=1)-g.variance.mean()) if len(g)>1 else .01,.01)
                mu=float(np.average(g.raw_slope,weights=1/g.variance.clip(lower=.01)))
                t.loc[g.index,'reliability']=tau/(tau+g.variance)
                t.loc[g.index,'slope']=mu+t.loc[g.index,'reliability']*(g.raw_slope-mu)
            t['status']=np.where(t.seasons.ge(2),'two_prior_seasons_research','one_or_partial_season_provisional')
        t.to_parquet(OUT/f'traits_{year}_{role}.parquet',index=False)
        personal=f.groupby(['pitcher_id','pitch_type']).agg(q_sum=('research_stuff_plus','sum'),q_n=('research_stuff_plus','count'),l_sum=('research_location_plus','sum'),l_n=('research_location_plus','count')).reset_index()
        late=core.drifts(late,role)
        physical={}
        for k,s in SIGNALS.items():
            # Fit exactly the same fixed-opening-type-mix quantity used by current prefixes.
            x=late.groupby(['appearance_id','bucket','pitch_type']).agg(value=(s['column'],'mean'),n=(s['column'],'count'),mix=('mix','first')).reset_index()
            x['weight']=x.mix.where(x.n.ge(2)&x.value.notna(),0.)
            x['weighted']=x.weight*x.value.fillna(0)
            windows=x.groupby(['appearance_id','bucket']).agg(value=('weighted','sum'),coverage=('weight','sum'),n=('n','sum')).reset_index()
            windows=windows[windows.coverage.ge(.8)&windows.n.ge(core.LATE[role])]
            for bucket,g in windows.groupby('bucket'):
                center,scale=_robust_center_scale(g.value);physical[(k,int(bucket))]=(center,scale)
        qsd=max(float(q.residual.std()),.1)
        cmd_res=late.loc[command_ok,'research_location_plus'].to_numpy()-command.predict(core.command_design(late[command_ok],spline,types))
        bundle=dict(year=year,role=role,available_at=cutoff(year),spline=spline,types=types,quality=quality,command=command,
                    parameters=params,traits=t,personal=personal,physical=physical,q_sd=qsd,c_sd=max(float(np.std(cmd_res)),.1),reach=reach)
        joblib.dump(bundle,OUT/f'reference_model_{year}_{role}.joblib')
        meta.append(dict(year=year,role=role,reference_pitches=len(f),curve_pitches=int(valid.sum()),traits=len(t),
            two_season_traits=int(t.seasons.ge(2).sum()) if len(t) else 0,curve_reference_last_at=float(f.game_completed_at.max()),available_at=cutoff(year)))
        print(f'20.2 {year}/{role}: EB/spline and{len(t)} personal-type slopes frozen',flush=True)
    save(f'reference_metadata_{year}.json',meta)

def prepared(year,role):
    b=joblib.load(OUT/f'reference_model_{year}_{role}.joblib')
    f=pd.read_parquet(OUT/f'current_{year}.parquet');f=f[f.role.eq(role)].copy()
    f=core.attach_early_prior(core.add_early(f,role),b['parameters'])
    f=f.merge(b['personal'],on=['pitcher_id','pitch_type'],how='left',validate='many_to_one')
    f['personal_q']=(f.q_sum/f.q_n).where(f.q_n.ge(20))
    # Avoid collisions with independently accumulated prefix q_n/q_sum SQL aliases.
    f=f.drop(columns=['q_sum','q_n','l_sum','l_n'])
    t=b['traits'].rename(columns={'slope':'trait_slope','reliability':'trait_r','appearances':'trait_n','seasons':'trait_seasons'})
    f=f.merge(t[['pitcher_id','pitch_type','trait_slope','trait_r','trait_n','trait_seasons','status']],on=['pitcher_id','pitch_type'],how='left',validate='many_to_one')
    f['pop_expected']=np.nan;f['expected']=np.nan;f['cmd_expected']=np.nan
    valid=f[['early_pitch_type_baseline','early_pitch_type_velocity','early_location']].notna().all(axis=1)
    cv=f.early_l_shrunk.notna()
    with threadpool_limits(limits=2):
        for start in range(0,len(f),100000):
            ix=f.index[start:start+100000];qix=ix[valid.loc[ix]];cix=ix[cv.loc[ix]]
            if len(qix):
                f.loc[qix,'pop_expected']=b['quality'].predict(core.curve_design(f.loc[qix],b['spline'],b['types']))
                f.loc[qix,'expected']=f.loc[qix,'pop_expected']+f.loc[qix,'trait_slope'].fillna(0)*(f.loc[qix,'pos']-core.EARLY[role]).clip(lower=0)/core.UNIT[role]
            if len(cix):f.loc[cix,'cmd_expected']=b['command'].predict(core.command_design(f.loc[cix],b['spline'],b['types']))
    f['qd']=f.research_stuff_plus-f.expected;f['cd']=f.research_location_plus-f.cmd_expected
    f['level']=f.research_stuff_plus-f.personal_q
    f['expected_level']=f.expected-f.personal_q;f['pop_level']=f.pop_expected-f.personal_q
    f=core.drifts(f,role)
    f['bucket']=((f.pos-core.EARLY[role]-1)//core.UNIT[role]).astype(int)
    f.to_parquet(OUT/f'prepared_{year}_{role}.parquet',index=False,compression='zstd')
    return f,b

def prefix(year):
    features=pd.read_parquet(old.prev.OUT/f'features_{year}.parquet')
    rows=[]
    with connect() as c:
        for role in ['SP','RP']:
            p,b=prepared(year,role);e=core.EARLY[role];minimum=core.LATE[role]
            c.register('p',p)
            sums=[]
            for name,col in [('q','qd'),('c','cd'),('obs','level'),('exp','expected_level'),('pop','pop_level')]+[(k,s['column']) for k,s in SIGNALS.items()]:
                sums += [f'count({col}) over w {name}_n',f'sum({col}) over w {name}_sum',f'sum({col}*{col}) over w {name}_sq']
            c.execute('''create or replace temp table tp as select *,'''+','.join(sums)+f''' from p
              where pos>{e} and pos<={core.MAX[role]} window w as(partition by appearance_id,bucket,pitch_type order by pos rows unbounded preceding)''')
            c.execute(f'''create or replace temp table probes as select appearance_id,bucket,pos,observed_at,
              (pos-{e}-1)%{core.UNIT[role]}+1 physical_n from p where pos>{e} and pos<={core.MAX[role]}''')
            c.execute('''create or replace temp table types as select appearance_id,pitch_type,max(mix) mix,max(early_end) early_end,
              max(trait_slope) trait_slope,max(trait_r) trait_r,max(trait_n) trait_n,max(trait_seasons) trait_seasons,
              max(early_q) early_q,max(early_l) early_l,max(early_v) early_v from p where mix is not null group by all''')
            aggregate=[]
            for name in ['q','c','obs','exp','pop']+list(SIGNALS):
                gate=f't.{name}_n>=2'
                aggregate += [f'sum(case when {gate} then x.mix else 0 end) {name}_coverage',
                    f'sum(case when {gate} then x.mix*t.{name}_sum/t.{name}_n else 0 end) {name}_mean',
                    f'sum(coalesce(t.{name}_n,0)) {name}_n',
                    f'sum(case when {gate} then x.mix*x.mix*greatest(0.,t.{name}_sq/t.{name}_n-pow(t.{name}_sum/t.{name}_n,2))/t.{name}_n else 0 end) {name}_var']
            c.execute('''create or replace temp table states as with requests as(select q.*,x.* exclude(appearance_id)
              from probes q join types x using(appearance_id))
              select x.appearance_id,x.bucket,x.pos,max(greatest(x.observed_at,x.early_end)) available_at,max(x.physical_n) physical_n,
              sum(case when x.trait_slope is not null then x.mix else 0 end) trait_coverage,
              sum(coalesce(x.mix*x.trait_slope,0)) trait_slope,sum(coalesce(x.mix*x.trait_r,0)) trait_r,
              sum(coalesce(x.mix*x.trait_n,0)) trait_n,sum(coalesce(x.mix*x.trait_seasons,0)) trait_seasons,
              sum(coalesce(x.mix*x.early_q,0)) early_q,sum(coalesce(x.mix*x.early_l,0)) early_l,sum(coalesce(x.mix*x.early_v,0)) early_v,
              '''+','.join(aggregate)+''' from requests x asof left join tp t
              on x.appearance_id=t.appearance_id and x.bucket=t.bucket and x.pitch_type=t.pitch_type and x.pos>=t.pos
              group by x.appearance_id,x.bucket,x.pos''')
            s=c.execute('select * from states where physical_n>=?',[minimum]).fetchdf()
            for name,scale in [('q',b['q_sd']),('c',b['c_sd'])]:
                known=s[name+'_coverage'].ge(.8)&s[name+'_n'].ge(minimum)
                s[name+'_se']=np.sqrt(s[name+'_var']+(1-s[name+'_coverage'])**2*scale**2)
                s[name+'_known']=known.astype(int)
                s[name+'_mean']=s[name+'_mean'].where(known)
            s['q_reliability']=1/(1+(s.q_se/max(b['q_sd']/3,.1))**2)
            s['c_reliability']=1/(1+(s.c_se/max(b['c_sd']/3,.1))**2)
            coverage=np.zeros(len(s));instability=np.zeros(len(s));physical_var=np.zeros(len(s))
            for key,spec in SIGNALS.items():
                z=np.full(len(s),np.nan)
                for bucket in s.bucket.unique():
                    center,scale=b['physical'].get((key,int(bucket)),(None,None))
                    mask=s.bucket.eq(bucket)&s[key+'_coverage'].ge(.8)&s[key+'_n'].ge(minimum)
                    if scale is not None:
                        z[mask]=np.clip((s.loc[mask,key+'_mean']-center)/scale,-4,4)
                        physical_var[mask]+=spec['weight']**2*s.loc[mask,key+'_var']/scale**2
                coverage+=np.isfinite(z)*spec['weight'];instability+=np.nan_to_num(z)*spec['weight']
                s['bridge_phys_'+key]=100-10*z
            s['bridge_physical_coverage']=coverage;s['bridge_physical_known']=(coverage>=.75).astype(int)
            s['bridge_physical']=np.where(coverage>=.75,100-10*instability,np.nan)
            s['bridge_physical_se']=np.where(coverage>=.75,10*np.sqrt(physical_var+(1-coverage)**2),np.nan)
            s['bridge_physical_reliability']=1/(1+(s.bridge_physical_se/10)**2)
            s=s.rename(columns={'q_mean':'bridge_quality','q_se':'bridge_quality_se','q_coverage':'bridge_quality_coverage','q_known':'bridge_quality_known','q_reliability':'bridge_quality_reliability',
                'c_mean':'bridge_command','c_se':'bridge_command_se','c_reliability':'bridge_command_reliability','c_coverage':'bridge_command_coverage','c_known':'bridge_command_known',
                'exp_mean':'bridge_expected','pop_mean':'bridge_population_expected','trait_slope':'bridge_trait_slope','trait_r':'bridge_trait_reliability',
                'trait_n':'bridge_trait_n','trait_seasons':'bridge_trait_seasons','obs_mean':'bridge_observed','obs_n':'bridge_observed_n',
                'early_q':'bridge_early_quality','early_l':'bridge_early_location','early_v':'bridge_early_velocity'})
            s['bridge_trait_known']=s.trait_coverage.ge(.8).astype(int)
            s['bridge_observed_coverage']=s.obs_coverage
            for k in ['bridge_trait_slope','bridge_trait_reliability']:s[k]=s[k].where(s.bridge_trait_known.eq(1))
            for k in ['bridge_observed','bridge_expected','bridge_population_expected']:s[k]=s[k].where(s.obs_coverage.ge(.8))
            s['bridge_early_quality']=s.bridge_early_quality.where(s.bridge_quality_coverage.ge(.8))
            s['bridge_early_location']=s.bridge_early_location.where(s.bridge_command_coverage.ge(.8))
            s['bridge_early_velocity']=s.bridge_early_velocity.where(s.velocity_coverage.ge(.8))
            s=s.rename(columns={'pos':'bridge_prefix_pos'})
            keep=['appearance_id','available_at','bridge_prefix_pos']+core.CURVE+core.QUALITY+core.PHYSICAL+core.COMMAND+[k for k in core.DIRECT if k!='bridge_age_minutes']
            s=s[keep].copy();s=s.sort_values(['appearance_id','available_at','bridge_prefix_pos']).drop_duplicates(['appearance_id','available_at'],keep='last')
            s.to_parquet(OUT/f'prefix_states_{year}_{role}.parquet',index=False)
            q=features[features.role.eq(role)].copy();c.register('queries',q);c.register('ss',s)
            joined=c.execute('''select q.decision_id,s.* exclude(appearance_id) from queries q asof left join ss s
              on q.appearance_id=s.appearance_id and q.anchor_at>s.available_at''').fetchdf()
            q=q.merge(joined,on='decision_id',validate='one_to_one',suffixes=('','_bridge'))
            q['bridge_age_minutes']=(q.anchor_at-q.available_at_bridge)/60 if 'available_at_bridge' in q else (q.anchor_at-q.available_at)/60
            q['bridge_reference_at']=cutoff(year)
            # Full physical future window, not a difference with the current observed window.
            c.execute('''create or replace temp table fw as select appearance_id,pos,
              count(*) over w physical_n,count(level) over w valid_n,avg(level) over w as "target",
              max(observed_at) over w end_at,min(observed_at) over w start_at
              from p window w as(partition by appearance_id order by pos rows between '''+str(core.UNIT[role]-1)+''' preceding and current row)''')
            c.register('queries',q)
            labels=c.execute('''select q.decision_id,w.physical_n future_physical,w.valid_n future_valid,w."target" bridge_target,w.start_at future_start,w.end_at future_end
              from queries q left join fw w on q.appearance_id=w.appearance_id and q.load_prefix_pitches+?=w.pos''',[core.UNIT[role]]).fetchdf()
            q=q.merge(labels,on='decision_id',validate='one_to_one')
            q['bridge_monitor']=core.monitor_mask(q)
            q['bridge_target_observed']=(q.bridge_monitor&q.future_physical.eq(core.UNIT[role])&q.future_valid.ge(np.ceil(.8*core.UNIT[role]))&q.future_start.gt(q.anchor_at)&q.future_end.le(q.game_closed_at)&q.future_end.le(q.anchor_at+8*3600)&q.bridge_reference_at.lt(q.anchor_at)).fillna(False).astype(bool)
            q['bridge_target']=q.bridge_target.where(q.bridge_target_observed)
            q['bridge_reason']=np.select([~q.bridge_monitor,q.future_physical.isna(),q.future_valid.lt(np.ceil(.8*core.UNIT[role])).fillna(True).to_numpy(dtype=bool)],['not_monitor','no_entire_future_window','prior_reference_or_measurement'],default='observed_or_clock')
            for k in ['bridge_trait_known','bridge_quality_known','bridge_physical_known','bridge_command_known']:q[k]=q[k].fillna(0).astype(int)
            rows.append(q)
            print(f'20.3 {year}/{role}: {len(s)} prefix states,known Q{int(q.bridge_quality_known.eq(1).sum())}/P{int(q.bridge_physical_known.eq(1).sum())}/C{int(q.bridge_command_known.eq(1).sum())}',flush=True)
    f=pd.concat(rows,ignore_index=True)
    # Preserve original ordered IDs; new channels are optional, never a filter.
    f=f.set_index('decision_id').loc[features.decision_id].reset_index()
    f.to_parquet(OUT/f'features_{year}.parquet',index=False,compression='zstd')
    print(f'20.3 {year}: common PA features and fixed future-level labels saved',flush=True)

def fields(variant):
    return list(dict.fromkeys(old.prev.fields('R1')+core.DIRECT+
        (core.CURVE if variant!='S0' else [])+
        (core.QUALITY if variant not in ['S0','S1'] else [])+
        (core.PHYSICAL if variant in ['S2P','S2PC'] else [])+
        (core.COMMAND if variant in ['S2C','S2PC'] else [])))

def forecast_protocol():
    return dict(version='future_level_v1',frozen_before_forecast=True,
        primary='SP all and RP short_profile, all phases. RP full/extended_profile descriptive; models fit all RP. Conditional observed continuation, not removed-pitcher or policy outcomes.',
        target='Future SP20/RP5 physical pitches mean research Stuff minus exact-type pitcher reference mean from before year cutoff (>=20 valid reference pitches). >=80% future valid, strictly after anchor, completes within8h/game close. No subtraction of current window; unknown remains unknown.',
        domain='Past-only greedy monitors; completed prefix>=early+minlate and <=max_pitch-unit, anchor-entry<=8h, measurement reference strictly before anchor. No extrapolation outside curve workload support.',
        repeatability_gate='2021-23 adjacent nonoverlapping complete future-level windows; >=500 pairs,50games,30pitchers, Pearson>=.20 for each role. Channel repeatability descriptive, not a physiological measurement validation.2024 not used to choose windows or gates.',
        variants={v:fields(v) for v in VARIANTS},cats=old.prev.old.f.FULLCAT,
        fit='HGB regressor60/7leaves/minleaf200/L2=10/lr.05/bins63/seed1552026, native numeric missing, training-only categorical OHE. Natural60000 cap. Whole-game chronological80/20 fit/cal, fit game closes before calibration boundary, label clocks separate. Calibration intercept shrunk n/(n+2000); no tuning.',
        contrasts='Primary S2-S0, Physical S2P-S2, Command S2C-S2, two roles =6 family. S1-S0 and S2PC-S2 diagnostic only; current observed level (missing fallback historical0) and historical0 persistence references. No best-subgroup rescue or automatic adoption.',
        evidence='Both2022/23 development folds: RMSE improvement>=1%, paired relative MSE interval upper<0, calibration slope .8-1.2, n>=500,50games,30pitchers.99.1667% Bonferroni fixed-model game x pitcher Poisson intervals500 reps; diagnostics95%. Freeze development before exposed2024 direction diagnostic.20.7 adoption not executed.',
        caveats='Year-specific research measurement coordinates; personal reference removes historic type mean, not all opponent/context effects. Observed survivors only; selection/MAR weighting cannot recover unobserved counterfactual outcomes. Approximate channel SE conditional on estimated reference/early baseline; not full clustered intervals or calibrated reliability probabilities.',
        test2025_outcomes_examined=False,recommendation_allowed=False)

def domain(f):
    e=f.role.map(core.EARLY);u=f.role.map(core.UNIT);mx=f.role.map(core.MAX)
    return (f.bridge_monitor&f.load_prefix_pitches.ge(e+f.role.map(core.LATE))&f.load_prefix_pitches.le(mx-u)&
            (f.anchor_at-f.entry_at).between(0,8*3600)&f.bridge_reference_at.lt(f.anchor_at)).fillna(False)

def primary(f,role):
    return pd.Series(True,index=f.index) if role=='SP' else f.usage_profile.eq('short_profile')

def design(f):
    f=old.prev.design(f)
    for k in fields('S2PC'):f[k]=pd.to_numeric(f[k],errors='coerce').replace([np.inf,-np.inf],np.nan).astype(float)
    return f.copy()

def measure():
    # Freeze all decisions before inspecting repeatability or any forecast output.
    protocol=forecast_protocol()
    if (OUT/'forecast_protocol.json').exists():assert read(OUT/'forecast_protocol.json')==protocol
    else:save('forecast_protocol.json',protocol)
    coverage=[];pairs=[];channels=[]
    for y in YEARS:
        f=pd.read_parquet(OUT/f'features_{y}.parquet');d=domain(f)
        for role in ['SP','RP']:
            g=f[f.role.eq(role)];eligible=d.loc[g.index];observed=eligible&g.bridge_target_observed
            for population,mask in [('full',pd.Series(True,index=g.index)),('primary',primary(g,role))]:
                h=g[eligible&mask];known=h[h.bridge_target_observed]
                coverage.append(dict(year=y,role=role,population=population,all_pa=int(mask.sum()),monitors=int((eligible&mask).sum()),observed=len(known),unknown=len(h)-len(known),
                    quality_known=int(h.bridge_quality_known.sum()),physical_known=int(h.bridge_physical_known.sum()),command_known=int(h.bridge_command_known.sum()),trait_known=int(h.bridge_trait_known.sum()),
                    two_season_trait=int((h.bridge_trait_known.eq(1)&h.bridge_trait_seasons.ge(1.999)).sum()),
                    quality_se_median=float(h.bridge_quality_se.median()),physical_se_median=float(h.bridge_physical_se.median()),command_se_median=float(h.bridge_command_se.median()),
                    quality_reliability_median=float(h.bridge_quality_reliability.median()),physical_reliability_median=float(h.bridge_physical_reliability.median()),command_reliability_median=float(h.bridge_command_reliability.median()),
                    median_age_minutes=float(h.bridge_age_minutes.median()),out_of_domain_monitors=int((g.bridge_monitor&~eligible&mask).sum())))
            p=pd.read_parquet(OUT/f'prepared_{y}_{role}.parquet')
            e=core.EARLY[role];u=core.UNIT[role]
            p=p[p.pos.gt(e)&p.pos.le(core.MAX[role])].copy()
            p['window']=((p.pos-e-1)//u).astype(int)
            w=p.groupby(['appearance_id','window']).agg(game_pk=('game_pk','first'),pitcher_id=('pitcher_id','first'),physical_n=('event_id','size'),valid_n=('level','count'),value=('level','mean')).reset_index()
            w=w[w.physical_n.eq(u)&w.valid_n.ge(np.ceil(.8*u))]
            w=w.merge(w.assign(window=w.window-1).rename(columns={'value':'next_value'})[['appearance_id','window','next_value']],on=['appearance_id','window'])
            uses=g[['appearance_id','usage_profile']].drop_duplicates('appearance_id')
            w=w.merge(uses,on='appearance_id',validate='many_to_one')
            w['year']=y;w['role']=role;pairs.append(w)
            # Channel consistency uses one last prefix per physical bucket, never overlapping prefixes.
            s=pd.read_parquet(OUT/f'prefix_states_{y}_{role}.parquet')
            s['bucket']=((s.bridge_prefix_pos-e-1)//u).astype(int)
            s=s.sort_values('bridge_prefix_pos').drop_duplicates(['appearance_id','bucket'],keep='last')
            for k in ['bridge_quality','bridge_physical','bridge_command']:
                v=s[['appearance_id','bucket',k]].dropna();v=v.merge(v.assign(bucket=v.bucket-1).rename(columns={k:'next_value'}),on=['appearance_id','bucket'])
                channels.append(dict(year=y,role=role,channel=k,pairs=len(v),pearson=float(v[k].corr(v.next_value)) if len(v)>2 else None))
        print(f'20.4 {y}: domain/known/unknown and disjoint-window reliability audited',flush=True)
    pair=pd.concat(pairs,ignore_index=True);pair.to_parquet(OUT/'reliability_pairs.parquet',index=False)
    gates=[]
    for role in ['SP','RP']:
        g=pair[pair.role.eq(role)&pair.year.le(2023)]
        if role=='RP':g=g[g.usage_profile.eq('short_profile')]
        rho=float(g.value.corr(g.next_value));support=len(g)>=500 and g.game_pk.nunique()>=50 and g.pitcher_id.nunique()>=30
        centered={}
        for label,keys in [('pitcher_year',['pitcher_id','year']),('appearance',['appearance_id'])]:
            means=g.groupby(keys)[['value','next_value']].transform('mean')
            centered[label]=float((g.value-means.value).corr(g.next_value-means.next_value))
        gates.append(dict(role=role,pairs=len(g),games=int(g.game_pk.nunique()),pitchers=int(g.pitcher_id.nunique()),pearson=rho,centered_diagnostics=centered,forecast_eligible=bool(support and rho>=.2)))
    save('measurement.json',dict(coverage=coverage,repeatability=gates,channel_repeatability=channels,
        uncertainty='Conditional approximate SE and heuristic reliability only, omits fitted curve/trait/early-baseline uncertainty; no calibrated biological percentage.',
        windows_selected_by_2024=False,shared_prior_difference_target=False))
    print('20.4 measurement gates saved; fixed finite forecast protocol frozen',flush=True)

def fit(year,role):
    assert read(OUT/'forecast_protocol.json')==forecast_protocol()
    if year==2024:
        for name,sha in read(OUT/'development_guard.json')['files'].items():assert digest(OUT/name)==sha
    gate=next(r for r in read(OUT/'measurement.json')['repeatability'] if r['role']==role)
    if not gate['forecast_eligible']:
        save(f'results_{year}_{role}.json',dict(year=year,role=role,forecast_eligible=False,reason='measurement_gate_failed'));return
    past=pd.concat([design(pd.read_parquet(OUT/f'features_{y}.parquet')) for y in range(2021,year)],ignore_index=True)
    past=past[past.role.eq(role)&past.game_closed_at.lt(cutoff(year))]
    fit_all,cal_all,flow=old.prev.old.q.temporal_partition(past)
    train=fit_all[domain(fit_all)&fit_all.bridge_target_observed&fit_all.game_closed_at.lt(flow['boundary'])].copy()
    cal=cal_all[domain(cal_all)&cal_all.bridge_target_observed].copy()
    if len(train)>60000:train=train.sample(60000,random_state=old.prev.old.SEED).sort_values(['anchor_at','decision_id'])
    valid=design(pd.read_parquet(OUT/f'features_{year}.parquet'));valid=valid[valid.role.eq(role)].reset_index(drop=True)
    assert len(train)>200 and len(cal)>100
    assert set(train.game_pk).isdisjoint(cal.game_pk)
    assert train.future_end.max()<cal.anchor_at.min() and cal.future_end.max()<valid.anchor_at.min()
    records=[]
    with threadpool_limits(limits=2):
        for v in VARIANTS:
            print(f'20.5 {year}/{role}/{v}: fit{len(train)}/cal{len(cal)} fixed HGB',flush=True)
            tr=ColumnTransformer([('num','passthrough',fields(v)),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),old.prev.old.f.FULLCAT)],sparse_threshold=0.)
            model=make_pipeline(tr,HistGradientBoostingRegressor(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,max_bins=63,early_stopping=False,random_state=old.prev.old.SEED))
            model.fit(train,train.bridge_target)
            cp=model.predict(cal);shift=float(np.mean(cal.bridge_target-cp)*len(cal)/(len(cal)+2000))
            valid['prediction_'+v]=model.predict(valid)+shift
            joblib.dump(dict(model=model,intercept=shift,variant=v,numeric=fields(v),target='future_level'),OUT/f'model_{year}_{role}_{v}.joblib')
            records.append(dict(variant=v,intercept=shift,fit_n=len(train),cal_n=len(cal),numeric=len(fields(v))))
    split=pd.concat([train[['decision_id','game_pk','anchor_at','future_end']].assign(partition='fit'),cal[['decision_id','game_pk','anchor_at','future_end']].assign(partition='calibration')])
    split.to_parquet(OUT/f'split_{year}_{role}.parquet',index=False)
    valid.to_parquet(OUT/f'scored_{year}_{role}.parquet',index=False,compression='zstd')
    save(f'fit_{year}_{role}.json',dict(year=year,role=role,flow=flow,models=records,fit_last_label=float(train.future_end.max()),cal_first_anchor=float(cal.anchor_at.min()),cal_last_label=float(cal.future_end.max()),evaluation_first_anchor=float(valid.anchor_at.min())))
    evaluate(year,role)

def metrics(y,p):
    y=np.asarray(y,float);p=np.asarray(p,float);mse=float(np.mean((y-p)**2));var=float(np.var(p))
    return dict(n=len(y),rmse=float(np.sqrt(mse)),mae=float(np.mean(np.abs(y-p))),bias=float(np.mean(p-y)),
                calibration_slope=float(np.mean((p-p.mean())*(y-y.mean()))/var) if var>1e-10 else None,
                r2=float(1-mse/np.var(y)) if np.var(y)>0 else None)

def paired(f,new,base,confidence):
    y=f.bridge_target.to_numpy();a=(f['prediction_'+new].to_numpy()-y)**2;b=(f['prediction_'+base].to_numpy()-y)**2
    _,gi=np.unique(f.game_pk,return_inverse=True);_,pi=np.unique(f.outgoing_pitcher_id,return_inverse=True)
    rng=np.random.default_rng(SEED);draws=[]
    for _ in range(REPS):
        w=rng.poisson(1,gi.max()+1)[gi]*rng.poisson(1,pi.max()+1)[pi]
        if w.sum():draws.append(float(np.average(a-b,weights=w)/np.average(b,weights=w)))
    alpha=(1-confidence)/2
    return dict(new=new,base=base,relative_mse_delta=float(a.mean()/b.mean()-1),relative_rmse_delta=float(np.sqrt(a.mean()/b.mean())-1),interval=np.quantile(draws,[alpha,1-alpha]).tolist(),confidence=confidence,fixed_models=True)

def evaluate(year,role):
    f=pd.read_parquet(OUT/f'scored_{year}_{role}.parquet');eligible=domain(f);g=f[eligible&f.bridge_target_observed&primary(f,role)]
    supported=len(g)>=500 and g.game_pk.nunique()>=50 and g.outgoing_pitcher_id.nunique()>=30
    values={v:metrics(g.bridge_target,g['prediction_'+v]) for v in VARIANTS}
    references=dict(current_level=metrics(g.bridge_target,g.bridge_observed.fillna(0)),historical_level=metrics(g.bridge_target,np.zeros(len(g))))
    contrasts=[paired(g,n,b,1-.05/6 if (n,b) in [('S2','S0'),('S2P','S2'),('S2C','S2')] else .95) for n,b in [('S1','S0'),('S2','S0'),('S2P','S2'),('S2C','S2'),('S2PC','S2')]]
    sub=[]
    for label,mask in [('full_role',pd.Series(True,index=f.index)),('extended_profile',f.usage_profile.eq('extended_profile')),('within_inning',f.phase.eq('within_inning')),
                       ('quality_known',f.bridge_quality_known.eq(1)),('physical_known',f.bridge_physical_known.eq(1)),('command_known',f.bridge_command_known.eq(1))]:
        h=f[eligible&f.bridge_target_observed&mask]
        sub.append(dict(population=label,n=len(h),metrics={v:metrics(h.bridge_target,h['prediction_'+v]) for v in VARIANTS} if len(h) else None))
    save(f'results_{year}_{role}.json',dict(year=year,role=role,forecast_eligible=True,primary='all SP' if role=='SP' else 'short_profile RP all phases',
        monitors=int((eligible&primary(f,role)).sum()),observed=len(g),unknown=int((eligible&primary(f,role)&~f.bridge_target_observed).sum()),games=int(g.game_pk.nunique()),pitchers=int(g.outgoing_pitcher_id.nunique()),supported=bool(supported),metrics=values,references=references,contrasts=contrasts,diagnostics=sub))
    print(f'20.5 {year}/{role}: common-case errors and paired intervals saved',flush=True)

def development():
    assert not list(OUT.glob('scored_2024*'))
    decisions=[]
    for role in ['SP','RP']:
        reports=[read(OUT/f'results_{y}_{role}.json') for y in [2022,2023]]
        gates={}
        for n,b in [('S2','S0'),('S2P','S2'),('S2C','S2')]:
            passed=[]
            for r in reports:
                if not r['forecast_eligible']:passed.append(False);continue
                x=next(x for x in r['contrasts'] if x['new']==n and x['base']==b);s=r['metrics'][n]['calibration_slope']
                passed.append(r['supported'] and x['relative_rmse_delta']<=-.01 and x['interval'][1]<0 and s is not None and .8<=s<=1.2)
            gates[n+'_vs_'+b]=bool(all(passed))
        decisions.append(dict(role=role,development_gates=gates,adoption_decision='pending20.7',selection_uses_2024=False))
    save('development_selection.json',dict(decisions=decisions,parameters_changed=False))
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name.startswith(('model_2022','model_2023','results_2022','results_2023','fit_2022','fit_2023','split_2022','split_2023'))]
    paths += [OUT/'forecast_protocol.json',OUT/'measurement.json',OUT/'development_selection.json']
    save('development_guard.json',dict(files={p.name:digest(p) for p in paths},before2024=True))
    print('20.5 development comparison frozen before2024 diagnostic',flush=True)

def finish():
    checks=[]
    frozen=read(OUT/'frozen_inputs.json')
    for i,(name,sha) in enumerate(frozen.items()):
        assert digest(ROOT/name)==sha,name
        if i%40==0:print(f'20 audit: unchanged old/source artifacts {i+1}/{len(frozen)}',flush=True)
    checks.append(dict(name='old_studies_and_production_unchanged',files=len(frozen),passed=True))
    for y in YEARS:
        f=pd.read_parquet(OUT/f'features_{y}.parquet');prior=pd.read_parquet(old.prev.OUT/f'features_{y}.parquet')
        assert f.decision_id.is_unique and f.decision_id.equals(prior.decision_id)
        for col in ['y_run','target_observed']:pd.testing.assert_series_equal(f[col],prior[col])
        d=domain(f);observed=f[d&f.bridge_target_observed]
        assert observed.future_start.gt(observed.anchor_at).all() and observed.future_end.le(observed.game_closed_at).all()
        assert observed.future_end.le(observed.anchor_at+8*3600).all()
        assert f.loc[f.available_at_bridge.notna(),'available_at_bridge'].lt(f.loc[f.available_at_bridge.notna(),'anchor_at']).all()
        for role in ['SP','RP']:
            ref=pd.read_parquet(OUT/f'reference_{y}.parquet')
            assert ref.observed_at.max()<cutoff(y) and ref.game_completed_at.max()<cutoff(y) and ref.closed_at.max()<cutoff(y)
            cur=pd.read_parquet(OUT/f'current_{y}.parquet')
            lookup=ref[ref.role.eq(role)].groupby(['pitcher_id','pitch_type']).research_stuff_plus.agg(['mean','count'])
            candidates=observed[observed.role.eq(role)].sort_values('decision_id').head(12)
            for row in candidates.itertuples():
                window=cur[cur.appearance_id.eq(row.appearance_id)&cur.pos.between(row.load_prefix_pitches+1,row.load_prefix_pitches+core.UNIT[role])]
                values=[]
                for pitch in window.itertuples():
                    key=(pitch.pitcher_id,pitch.pitch_type)
                    if key in lookup.index and lookup.loc[key,'count']>=20 and np.isfinite(pitch.research_stuff_plus):values.append(pitch.research_stuff_plus-lookup.loc[key,'mean'])
                assert len(window)==core.UNIT[role] and len(values)>=np.ceil(.8*core.UNIT[role])
                assert abs(float(np.mean(values))-row.bridge_target)<1e-8
            states=pd.read_parquet(OUT/f'prefix_states_{y}_{role}.parquet')
            assert states.loc[states.bridge_quality_known.eq(0),'bridge_quality'].isna().all()
            assert states.loc[states.bridge_physical_known.eq(0),'bridge_physical'].isna().all()
            assert states.loc[states.bridge_command_known.eq(0),'bridge_command'].isna().all()
        checks.append(dict(name=f'ordered_original_ids_targets_strict_clocks_unknown_and_independent_future_reconstruction_{y}',n=len(f),reconstructed=min(24,len(observed)),passed=True))
        print(f'20 audit: {y} identities, clocks, unknown channels and independent target reconstruction passed',flush=True)
    for y in [2022,2023,2024]:
        for role in ['SP','RP']:
            report=read(OUT/f'results_{y}_{role}.json')
            if not report['forecast_eligible']:continue
            split=pd.read_parquet(OUT/f'split_{y}_{role}.parquet');a=split[split.partition.eq('fit')];b=split[split.partition.eq('calibration')]
            assert set(a.game_pk).isdisjoint(b.game_pk) and a.future_end.max()<b.anchor_at.min()
            for v in VARIANTS:
                bundle=joblib.load(OUT/f'model_{y}_{role}_{v}.joblib')
                assert bundle['numeric']==fields(v)
                assert not any(k.startswith(('future','y_','prediction_')) or k=='bridge_target' for k in fields(v))
    for name,sha in read(OUT/'development_guard.json')['files'].items():assert digest(OUT/name)==sha
    checks.append(dict(name='same_cases_past_only_fit_cal_and_frozen_development',passed=True))
    sample=dict(version=OUT.name,date='2026-11-23',completed_slices=[f'20.{i}' for i in range(1,6)],
        source_audit=read(OUT/'source_audit.json'),reference_metadata=[r for y in YEARS for r in read(OUT/f'reference_metadata_{y}.json')],
        measurement=read(OUT/'measurement.json'),folds=[read(OUT/f'results_{y}_{r}.json') for y in [2022,2023,2024] for r in ['SP','RP']],
        development=read(OUT/'development_selection.json'),model_fits=len(list(OUT.glob('model_*.joblib'))),
        task='Future observed quality level, not run risk, xWPA/xRE24, physiology or optimal substitution.',
        protocol=forecast_protocol(),old19_retained='R0',adoption_pending='20.7',warning_evaluation_pending='20.6',
        formal_stamina_replaced=False,physiological_calibration_passed=False,causal_efficacy_passed=False,recommendation_allowed=False,test2025_outcomes_examined=False,ui_acceptance='pending_user')
    old.prev.battery.old.save(SAMPLE,sample)
    save('audit.json',dict(passed=True,checks=checks,forecast_fits=sample['model_fits'],browser_used=False,test2025_outcomes_examined=False))
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json']+[SAMPLE,Path(__file__),Path(core.__file__)]
    save('manifest.json',dict(files={p.relative_to(ROOT).as_posix():digest(p) for p in paths},old_frozen_input_count=len(frozen),version=OUT.name))
    print('20.1-20.5 audit/sample/manifest complete;20.6+ not executed;2025 sealed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['audit_sources','rescore','references','prefix','measure','fit','development','finish']);p.add_argument('--year',type=int,choices=YEARS);p.add_argument('--role',choices=['SP','RP']);a=p.parse_args()
    if a.stage in ['audit_sources','measure','development','finish']:globals()[a.stage]()
    elif a.stage=='fit':fit(a.year,a.role)
    else:globals()[a.stage](a.year)
