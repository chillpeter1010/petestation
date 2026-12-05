"""16.4-7 versioned single-index nominal-pool policy diagnostics,2021-24."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_exploratory as old
from scripts import build_decision_balance_revision as balance

ROOT=old.ROOT
OUT=ROOT/'data/research/decision_formal_evaluation_v1'
NUM=list(dict.fromkeys(balance.CORE+balance.STATE+['forecast1_nonout','forecast1_extra_base','forecast1_log_n','forecast2_log_n','forecast3_log_n']))
CAT=list(dict.fromkeys(balance.FULLCAT+['half','role','phase','usage_profile']))
CHOICE=['candidate_load3','candidate_rest','prior_relief','candidate_k','candidate_bb','candidate_hr','candidate_n','candidate_age']
ACTOR=['actor_k','actor_bb','actor_hr','actor_n','actor_load3','actor_rest','actor_current_pitches']
SEED=1642026


def save(name,value):old.b.save_json(OUT/name,value)
def write(frame,name):frame.to_parquet(OUT/name,index=False,compression='zstd')
def read(path):return old.read(path)


def saturate_log_count(values,cap=200):
    return np.log1p(np.minimum(np.expm1(np.minimum(np.asarray(values,float),30)),cap))/np.log1p(cap)


def design(frame,bounded=True):
    result=frame.copy()
    for key in NUM+CHOICE+ACTOR:
        if key in result:result[key]=pd.to_numeric(result[key],errors='coerce').replace([np.inf,-np.inf],np.nan).astype(float)
    if bounded:
        for key in ['ability_log_n','forecast1_log_n','forecast2_log_n','forecast3_log_n']:
            result[key]=saturate_log_count(result[key])
        for key in ['actor_n','candidate_n']:
            if key in result:result[key]=np.minimum(result[key],200)/200
    for key in CAT:result[key]=result[key].astype('string').fillna('unknown').astype(str)
    return result


def protocol():
    sources=[Path(__file__),Path(balance.__file__),Path(old.__file__),old.OUT/'manifest.json']
    sources += [old.f.OUT/f'features_{y}.parquet' for y in range(2021,2025)]
    return {'version':OUT.name,'revision':3,'revision_reason':'Choice n cap enforced in revision2. Revision3 excludes2021 pre-July WE/RE reference-warmup anchors from all training; structural reference-unavailability must not enter endpoint-observation learner as ordinary missingness. Provisional2022/23 fits and source/protocol retained in attempt1_reference_warmup, initial2022 in attempt0_choice_count_scope; no2024 fits yet.', 'sources':{str(p.relative_to(ROOT)):old.b.digest(p) for p in sources},
        'scope':'2021-24 only;16.4-7;2024 reused diagnostic;2025 sealed',
        'trial':'single intervention at each inherited legal common-clock boundary; subsequent natural historical managerial behavior until half end; overlapping trials game/pitcher clustered. Different from16.3 hold-pitcher simulator and original15.4 fully confirmed-availability rule.',
        'population':'primary SP all and RP within_inning short_profile; phase summaries retained; no population rescue by2024 results',
        'endpoint':'all intervening official plays including IBB/runner events through actual same half end, frozen prior-year WE/RE; incomplete/missing clocks/negative runs remain unknown',
        'history_count':'fixed cap200 PA before log normalization, actor/candidate n capped200; raw companion outcome model; compare same validation labels; no2024 cap search or silent old-model replacement',
        'policies':['always_continue','frozen15.5 full auxiliary run-risk two-adjacent-point replay with team2PA cooldown','pitch-count comparator','state-derived LI comparator'],
        'comparators':'pitch-count and LI thresholds past-calibration90th quantile by role; same persistence/cooldown rule. LI from new common state using frozen prior-year context expected swing; no actual next batter. Risk calibration/early burden compared on same known incumbent labels.',
        'replacement':'uniform own RP ability>=30 and past-development chosen>=20 and joint probability>=.005 options, at least2; if inadequate continue. Nominal pool is strictly earlier snapshot minus entered actors. Warmup/medical unknown; causal interpretation needs unmeasured availability/selection assumptions.',
        'behavior':'e=P(change),m=P(in nominal pool|change),c=conditional softmax over pool. Continue1-e, pool e*m*c, outside e*(1-m); zero pool m=0. Own72h/rest rejoined atanchor; remaining snapshot covariates carry age.',
        'fit':'forward21->22,21-22->23,21-23->24; whole-game80/20 clock split excluding spanning games; no hyperparameter/model selection on2024. HGB7leaves60/minleaf200/L2=10/lr.05; Platt on late cal binary. Fixed conditional-choice L2=.01, max150 and late conditional temperature .5..3. Regressors same shallow HGB squared loss.',
        'observation':'all-boundary endpoint-observation model, prior Laplace constant if fit/cal one-class; known endpoints weighted by observation probability; MAR is an assumption, not proven',
        'support':'development cells>=10 both actions, e in[.05,.95], observation>=.1; balance original rich benchmark plus added forecasts/history flags. ESS>=500/arm,maxSMD<=.1,ECE<=.03. Candidate q support follows replacement law.',
        'estimates':'nominal single-index model direct, SNIPS, DR delta vs continue, shared target support; also all-case descriptive forecasts. Full ratio to observed joint action incl observation. Diagnostics can be calculated when balance fails but cannot promote efficacy.',
        'uncertainty':'200 paired game x outgoing-pitcher multinomial bootstrap, fixed fitted nuisance models; percentile95 marginal exploratory intervals. Ratio caps10/20/50 sensitivity, gamma residual shifts+-0.005,+-0.01 on changed-signal rows, not a formal hidden-bias bound.',
        'promotion':'original fully confirmed-availability four-light/value strategy unavailable. Nominal diagnostic no operational promotion. Report failed gates and unavailable estimates; no guarantee gains or SMD pass.',
        'recommendation_allowed':False,'test2025_outcomes_examined':False}


def freeze():
    OUT.mkdir(parents=True,exist_ok=True)
    value=protocol()
    if (OUT/'protocol.json').exists():assert read(OUT/'protocol.json')==value
    save('protocol.json',value)
    print('16.4-7 protocol frozen',flush=True)


def prepare(year):
    frame=pd.read_parquet(old.f.OUT/f'features_{year}.parquet')
    for key in ['inning','scheduled_innings','outs','base_state']:frame[key]=pd.to_numeric(frame[key])
    print(f'16.4 {year}: {len(frame):,} common anchors, half labels and nominal candidates',flush=True)
    with old.b.connection() as c:
        c.register('f',frame)
        for name in ['plays','decisions','bullpen_candidates']:c.read_parquet(str(old.FOUND/f'{name}_{year}.parquet')).create_view(name)
        c.read_parquet(str(old.f.q.n.r.OUT/'appearance_history.parquet')).create_view('apps')
        c.read_parquet(str(old.f.q.base.c.OUT/'pitcher_clock.parquet')).create_view('pc')
        c.read_parquet(str(old.b.PREP/'ability_history.parquet')).filter("actor='pitcher' AND role='RP' AND split='All'").create_view('ability')
        c.execute('''CREATE TEMP TABLE pool AS SELECT f.decision_id,f.game_pk,f.anchor_at,f.game_closed_at,f.role,f.phase,
            p.pitcher_id,p.prior_observed_relief prior_relief,p.cutoff_epoch snapshot_at,
            f.anchor_at-72*3600 cut3,f.anchor_at-p.cutoff_epoch candidate_age,
            cast(f.changed=1 AND f.actor_pitcher_id=p.pitcher_id AS INTEGER) chosen
            FROM f JOIN bullpen_candidates p ON p.decision_id=f.snapshot_id
            WHERE p.nominal_eligible AND p.previous_role='RP' AND p.prior_observed_relief>0 AND p.pitcher_id<>f.outgoing_pitcher_id
            AND NOT EXISTS(SELECT 1 FROM apps a WHERE a.game_pk=f.game_pk AND a.team_id=f.team_id AND a.pitcher_id=p.pitcher_id AND a.entry_at<f.anchor_at)''')
        candidates=c.execute('''SELECT q.*,h.available_at ability_at,h.pa_n candidate_n,
            h.k_n/h.pa_n candidate_k,h.bb_n/h.pa_n candidate_bb,h.hr_n/h.pa_n candidate_hr,
            p.available_at pitch_at,p.cumulative_pitches-coalesce(p3.cumulative_pitches,0) candidate_load3,
            (q.anchor_at-p.available_at)/3600 candidate_rest
            FROM pool q ASOF LEFT JOIN ability h ON q.pitcher_id=h.player_id AND q.anchor_at>h.available_at
            ASOF LEFT JOIN pc p ON q.pitcher_id=p.pitcher_id AND q.anchor_at>p.available_at
            ASOF LEFT JOIN pc p3 ON q.pitcher_id=p3.pitcher_id AND q.cut3>p3.available_at''').fetchdf()
        endpoint=c.execute('''WITH ends AS(
            SELECT game_pk,inning,half,arg_max(struct_pack(closed:=epoch(try_cast(end_time AS TIMESTAMPTZ)),
                outs:=outs_after,bases:=base_state_after,home:=home_score_after,away:=away_score_after,complete:=is_complete),at_bat_number) e
            FROM plays GROUP BY game_pk,inning,half), checks AS(
            SELECT f.decision_id,count(*) FILTER(WHERE NOT p.is_complete OR p.is_complete IS NULL OR p.end_time IS NULL
                OR epoch(try_cast(p.end_time AS TIMESTAMPTZ)) IS NULL OR epoch(try_cast(p.end_time AS TIMESTAMPTZ))<f.anchor_at) bad,
                count(*) FILTER(WHERE p.initial_pitcher_id<>d.incoming_pitcher_id OR p.terminal_pitcher_id<>d.incoming_pitcher_id
                    OR p.initial_pitcher_id IS NULL OR p.terminal_pitcher_id IS NULL) later_actor_changes,
                count(*) FILTER(WHERE NOT p.is_batter_faced OR p.zero_pitch) runner_or_zero_pitch_plays
            FROM f JOIN decisions d USING(decision_id) JOIN plays p ON p.game_pk=f.game_pk AND p.inning=f.inning AND p.half=f.half AND p.at_bat_number>=f.at_bat_number GROUP BY f.decision_id)
            SELECT f.decision_id,e.closed endpoint_at,e.outs end_outs,e.bases end_bases,e.home final_home,e.away final_away,
                e.complete endpoint_complete,k.* EXCLUDE(decision_id),d.incoming_pitcher_id actual_actor
            FROM f JOIN ends h ON h.game_pk=f.game_pk AND h.inning=f.inning AND h.half=f.half
            JOIN checks k USING(decision_id) JOIN decisions d ON d.decision_id=f.decision_id''').fetchdf()
    for key in ['ability_at','pitch_at','snapshot_at']:assert (candidates[key].isna()|candidates[key].lt(candidates.anchor_at)).all(),key
    assert not candidates.duplicated(['decision_id','pitcher_id']).any()
    membership=candidates.groupby('decision_id').chosen.sum()
    frame['pool_member']=frame.decision_id.map(membership).fillna(0).eq(1).astype(int)
    frame=frame.merge(endpoint,on='decision_id',validate='one_to_one')
    final_lead=np.where(frame.half.eq('top'),frame.final_home-frame.final_away,frame.final_away-frame.final_home)
    runs=frame.defense_lead.to_numpy()-final_lead
    terminal=frame.end_outs.ge(3)|(frame.half.eq('bottom')&frame.inning.ge(frame.scheduled_innings)&(final_lead<0))
    known=(terminal&frame.endpoint_complete&frame.bad.eq(0)&frame.endpoint_at.ge(frame.anchor_at)&frame.endpoint_at.le(frame.game_closed_at)&(runs>=0)&frame.end_outs.between(0,3)&frame.end_bases.between(0,7)).fillna(False)
    frame.loc[frame.end_outs.ge(3),'end_bases']=0
    frame['endpoint_observed']=known.astype(int)
    frame['y_wpa']=np.nan;frame['y_re24']=np.nan
    with threadpool_limits(limits=2):
        we=joblib.load(old.context(year) if year>2021 else old.b.TEMPORAL/'models/2021_h2/context.joblib')
        #2021_h2 reference is only available July1; exclude earlier anchors from outcome-model training.
        cutoff=pd.Timestamp('2021-07-01',tz='UTC').timestamp() if year==2021 else pd.Timestamp(f'{year}-01-01',tz='UTC').timestamp()
        known &= frame.anchor_at.ge(cutoff)
        frame['endpoint_observed']=known.astype(int)
        initial=old.value_state(frame[known].reset_index(drop=True),we)
        wpa,re24=old.event_values(initial,runs[known],frame.loc[known,'end_outs'].to_numpy(int),frame.loc[known,'end_bases'].to_numpy(int),we)
        frame.loc[known,'y_wpa']=wpa;frame.loc[known,'y_re24']=re24
        states=old.value_state(frame.reset_index(drop=True),we)
        if year==2021:states=states[states.anchor_at.ge(cutoff)].copy()
        #Expected swing computation is batched by unique state, avoiding repeated model calls per PA.
        keys=['inning','bottom','scheduled_innings','score_diff','outs','base_state','balls','strikes','extra']
        unique=states[keys].drop_duplicates().reset_index(drop=True)
        from scripts.build_decision_temporal_context import expected_swing
        swing,n,backoff=expected_swing(we,unique)
        unique['li_proxy']=swing/we['li_normalizer']
        frame=frame.merge(states[['decision_id']+keys].merge(unique,on=keys)[['decision_id','li_proxy']],on='decision_id',how='left',validate='one_to_one')
    write(frame,f'boundaries_{year}.parquet');write(candidates,f'candidates_{year}.parquet')
    save(f'coverage_{year}.json',{'year':year,'boundaries':len(frame),'known_endpoints':int(known.sum()),'candidates':len(candidates),
        'changed_in_pool':int((frame.changed.eq(1)&frame.pool_member.eq(1)).sum()),'later_changes':int((known&frame.later_actor_changes.gt(0)).sum()),
        'runner_or_zero_pitch_labels':int((known&frame.runner_or_zero_pitch_plays.gt(0)).sum()),'clock_violations':0})
    print(f'16.4 {year}: {int(known.sum()):,} known endpoints and {len(candidates):,} candidates saved',flush=True)


def partition(frame):
    games=frame.groupby('game_pk').agg(first=('anchor_at','min'),last=('game_closed_at','max')).sort_values(['last','game_pk'])
    late=games.iloc[int(.8*len(games)):];cut=late['first'].min()
    fit=frame[frame.game_pk.isin(games[games['last']<cut].index)].copy()
    cal=frame[frame.game_pk.isin(late.index)].copy()
    assert fit.game_closed_at.max()<cal.anchor_at.min()
    return fit,cal


def transformer(nums):
    return ColumnTransformer([('num','passthrough',nums),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),CAT)],sparse_threshold=0.)


def fit_binary(fit,cal,label):
    prior=float((fit[label].sum()+1)/(len(fit)+2))
    if fit[label].nunique()<2 or cal[label].nunique()<2:return {'constant':prior}
    model=make_pipeline(transformer(NUM),HistGradientBoostingClassifier(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,early_stopping=False,random_state=SEED))
    model.fit(design(fit),fit[label].astype(int))
    p=np.clip(model.predict_proba(design(cal))[:,1],1e-6,1-1e-6)
    platt=LogisticRegression(C=1,max_iter=200).fit(np.log(p/(1-p))[:,None],cal[label])
    return {'model':model,'platt':platt,'prior':prior}


def binary_predict(bundle,frame):
    if 'constant' in bundle:return np.full(len(frame),bundle['constant'])
    raw=np.clip(bundle['model'].predict_proba(design(frame))[:,1],1e-6,1-1e-6)
    return bundle['platt'].predict_proba(np.log(raw/(1-raw))[:,None])[:,1]


def choice_probabilities(utility,ids):
    groups=pd.factorize(ids)[0]
    maximum=np.full(groups.max()+1,-np.inf)
    np.maximum.at(maximum,groups,utility)
    e=np.exp(utility-maximum[groups])
    return e/np.bincount(groups,weights=e)[groups]


def choice_input(frame):
    result=frame[CHOICE].astype(float).copy()
    result['candidate_n']=result.candidate_n.clip(upper=200)/200
    return result


def fit_choice(fit,cal):
    trans=make_pipeline(SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True),StandardScaler())
    x=trans.fit_transform(choice_input(fit));y=fit.chosen.to_numpy(float);ids=fit.decision_id.to_numpy();groups=len(np.unique(ids))
    def objective(beta):
        p=choice_probabilities(x@beta,ids)
        return float(-np.log(np.clip(p[y==1],1e-12,1)).mean()+.005*(beta@beta)),x.T@(p-y)/groups+.01*beta
    opt=minimize(objective,np.zeros(x.shape[1]),jac=True,method='L-BFGS-B',options={'maxiter':150,'ftol':1e-9})
    if not opt.success:raise RuntimeError(opt.message)
    cx=trans.transform(choice_input(cal));cy=cal.chosen.to_numpy(bool)
    temp=minimize_scalar(lambda t:-np.log(np.clip(choice_probabilities(cx@opt.x/t,cal.decision_id)[cy],1e-12,1)).mean(),bounds=(.5,3),method='bounded')
    return {'transform':trans,'coef':opt.x,'temperature':float(temp.x),'converged':bool(opt.success)}


def actor_frame(boundaries,candidates=None):
    result=boundaries.copy() if candidates is None else candidates.merge(boundaries,on='decision_id',suffixes=('_candidate',''),validate='many_to_one')
    if candidates is None:
        for target,source in [('actor_k','pitcher_k_rate'),('actor_bb','pitcher_bb_rate'),('actor_hr','pitcher_hr_rate'),('actor_n','ability_n'),('actor_load3','prior_games_pitches_3d'),('actor_rest','pitch_rest_hours'),('actor_current_pitches','current_pitches')]:result[target]=result[source]
    else:
        for target,source in [('actor_k','candidate_k'),('actor_bb','candidate_bb'),('actor_hr','candidate_hr'),('actor_n','candidate_n'),('actor_load3','candidate_load3'),('actor_rest','candidate_rest')]:result[target]=result[source]
        result['actor_current_pitches']=0.
    return result


def observed_actors(boundaries,candidates):
    result=actor_frame(boundaries)
    chosen=candidates[candidates.chosen.eq(1)].set_index('decision_id')
    replace=result.changed.eq(1)&result.decision_id.isin(chosen.index)
    result.loc[result.changed.eq(1),ACTOR]=np.nan
    mapping={'actor_k':'candidate_k','actor_bb':'candidate_bb','actor_hr':'candidate_hr','actor_n':'candidate_n','actor_load3':'candidate_load3','actor_rest':'candidate_rest'}
    for key,source in mapping.items():result.loc[replace,key]=chosen.loc[result.loc[replace,'decision_id'],source].to_numpy()
    result.loc[replace,'actor_current_pitches']=0.
    result['action_kind']=np.where(result.changed.eq(0),'continue',np.where(replace,'pool','outside'))
    return result


def train(year):
    assert read(OUT/'protocol.json')==protocol()
    past=pd.concat([pd.read_parquet(OUT/f'boundaries_{y}.parquet') for y in range(2021,year)],ignore_index=True)
    past=past[past.anchor_at.ge(pd.Timestamp('2021-07-01',tz='UTC').timestamp())].copy()
    candidates=pd.concat([pd.read_parquet(OUT/f'candidates_{y}.parquet') for y in range(2021,year)],ignore_index=True)
    valid=pd.read_parquet(OUT/f'boundaries_{year}.parquet')
    vc=pd.read_parquet(OUT/f'candidates_{year}.parquet')
    fit,cal=partition(past)
    assert cal.game_closed_at.max()<valid.anchor_at.min()
    write(pd.concat([z[['decision_id','game_pk','anchor_at','game_closed_at']].assign(partition=label) for label,z in [('fit',fit),('cal',cal)]]),f'split_{year}.parquet')
    reports=[]
    with threadpool_limits(limits=2):
        for role in ['SP','RP']:
            for phase in ['within_inning','between_innings']:
                ft=fit[fit.role.eq(role)&fit.phase.eq(phase)];ca=cal[cal.role.eq(role)&cal.phase.eq(phase)];mask=valid.role.eq(role)&valid.phase.eq(phase)
                print(f'16.6 {year}/{role}/{phase}: action propensity',flush=True)
                bundle=fit_binary(ft,ca,'changed');joblib.dump(bundle,OUT/f'action_{year}_{role}_{phase}.joblib')
                valid.loc[mask,'propensity']=binary_predict(bundle,valid[mask])
        for label in ['pool_member','endpoint_observed']:
            ft=fit[fit.changed.eq(1)] if label=='pool_member' else fit
            ca=cal[cal.changed.eq(1)] if label=='pool_member' else cal
            print(f'16.6 {year}: {label}',flush=True)
            bundle=fit_binary(ft,ca,label);joblib.dump(bundle,OUT/f'{label}_{year}.joblib')
            valid[label+'_prob']=binary_predict(bundle,valid)
        pool_sizes=vc.groupby('decision_id').size()
        valid.loc[valid.decision_id.map(pool_sizes).fillna(0).eq(0),'pool_member_prob']=0.
        fc=candidates[candidates.decision_id.isin(fit.loc[fit.changed.eq(1)&fit.pool_member.eq(1),'decision_id'])].copy()
        cc=candidates[candidates.decision_id.isin(cal.loc[cal.changed.eq(1)&cal.pool_member.eq(1),'decision_id'])].copy()
        print(f'16.6 {year}: conditional choice {fc.decision_id.nunique():,} fit groups',flush=True)
        choice=fit_choice(fc,cc);joblib.dump(choice,OUT/f'choice_{year}.joblib')
        vc['choice_probability']=choice_probabilities(choice['transform'].transform(choice_input(vc))@choice['coef']/choice['temperature'],vc.decision_id)
        selected_counts=candidates[candidates.chosen.eq(1)].groupby('pitcher_id').size()
        vc['past_selected']=vc.pitcher_id.map(selected_counts).fillna(0)
        vc=vc.merge(valid[['decision_id','propensity','pool_member_prob']],on='decision_id',validate='many_to_one')
        vc['joint_probability']=vc.propensity*vc.pool_member_prob*vc.choice_probability
        vc['supported']=vc.candidate_n.ge(30)&vc.past_selected.ge(20)&vc.joint_probability.ge(.005)
        vc['q']=vc.supported.astype(float)/vc.groupby('decision_id').supported.transform('sum').replace(0,np.nan)
        vc['q']=vc.q.fillna(0.)
        candidates_counts=vc.groupby('decision_id').supported.sum()
        valid['supported_pool_n']=valid.decision_id.map(candidates_counts).fillna(0)
        observed=observed_actors(past,candidates)
        ft=observed[observed.decision_id.isin(fit.decision_id)&observed.endpoint_observed.eq(1)]
        if len(ft)>100000:ft=ft.sample(100000,random_state=SEED)
        va=observed_actors(valid,vc)
        #Action label is explicit, so outside-pool versions have their own category.
        for z in [ft,va]:z['action_kind']=z.action_kind.astype(str)
        qcats=CAT+['action_kind']
        current=actor_frame(valid);current['action_kind']='continue'
        pool=actor_frame(valid,vc);pool['action_kind']='pool'
        for bounded in [False,True]:
            variant='bounded' if bounded else 'raw'
            for metric in ['wpa','re24']:
                print(f'16.4/7 {year}/{variant}/{metric}: outcome regression',flush=True)
                trans=ColumnTransformer([('num','passthrough',NUM+ACTOR),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),qcats)],sparse_threshold=0.)
                model=make_pipeline(trans,HistGradientBoostingRegressor(max_iter=60,max_leaf_nodes=7,min_samples_leaf=200,l2_regularization=10.,learning_rate=.05,early_stopping=False,random_state=SEED))
                model.fit(design(ft,bounded),ft['y_'+metric])
                joblib.dump(model,OUT/f'outcome_{year}_{variant}_{metric}.joblib')
                pred=model.predict(design(va,bounded));truth=valid['y_'+metric].to_numpy();known=valid.endpoint_observed.eq(1).to_numpy()
                reports.append({'variant':variant,'metric':metric,'n':int(known.sum()),'mse':float(np.mean((pred[known]-truth[known])**2))})
                if bounded:
                    valid['mu_actual_'+metric]=pred
                    valid['mu_continue_'+metric]=model.predict(design(current,True))
                    pool_predictions=model.predict(design(pool,True));vc['mu_'+metric]=pool_predictions
                    averages=pd.Series(pool_predictions*vc.q.to_numpy(),index=vc.decision_id).groupby(level=0).sum()
                    valid['mu_pool_'+metric]=valid.decision_id.map(averages)
        #These cutoffs only use past late-calibration risk sets.
        thresholds=[]
        for role in ['SP','RP']:
            ca=cal[cal.role.eq(role)]
            thresholds.append({'role':role,'pitch':float(ca.current_pitches.quantile(.9)),'li':float(ca.li_proxy.dropna().quantile(.9))})
        save(f'thresholds_{year}.json',thresholds)
        support=past.groupby('cell').changed.agg(['sum','count'])
        support['supported']=support['sum'].ge(10)&(support['count']-support['sum']).ge(10)
        valid['past_cell_support']=valid.cell.map(support.supported).fillna(False).astype(bool)
    write(valid,f'scored_{year}.parquet');write(vc,f'choices_{year}.parquet')
    save(f'fit_{year}.json',{'year':year,'fit_n':len(fit),'cal_n':len(cal),'fit_last_label':float(fit.game_closed_at.max()),'cal_first_anchor':float(cal.anchor_at.min()),'cal_last_label':float(cal.game_closed_at.max()),'validation_first_anchor':float(valid.anchor_at.min()),'outcomes':reports})
    print(f'16.4-7 {year}: fitted and scored',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['freeze','prepare','train']);parser.add_argument('--year',type=int,choices=range(2021,2025));args=parser.parse_args()
    if args.stage=='freeze':freeze()
    else:
        assert read(OUT/'protocol.json')==protocol()
        globals()[args.stage](args.year)
