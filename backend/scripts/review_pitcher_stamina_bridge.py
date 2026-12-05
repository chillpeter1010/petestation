"""20.6-20.7 bounded replay/adoption review; never overwrite frozen20.1-5."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path
import json
import numpy as np
import pandas as pd
import duckdb
import joblib
from sklearn.metrics import average_precision_score,roc_auc_score
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_pitcher_stamina_bridge as b
from app.services import pitcher_stamina_review as core

ROOT=b.ROOT
OUT=ROOT/'data/research/pitcher_stamina_bridge_review_v1'
SAMPLE=ROOT/'data/sample/petehub_pitcher_stamina_bridge_review_v1.json'
VARIANTS=b.VARIANTS+['O','Q','P','C']
STATE={'O':('bridge_observed',None),'Q':('bridge_quality','bridge_quality_known'),'P':('bridge_physical','bridge_physical_known'),'C':('bridge_command','bridge_command_known')}
SEED=2062026
REPS=500
def read(p):return b.read(p)
def save(name,value):b.old.prev.battery.old.save(OUT/name,value)
def protocol():
    return dict(version=OUT.name,slices=['20.6','20.7'],date='2026-11-23',
        frozen='All20.1-5 artifacts/models/targets/choices remain immutable. No new model fits.2025 sealed.2024 already exposed in prior task; this new warning analysis is exploratory retrospective, never an independent holdout.',
        target='Low future research quality level <=-5 points, the same SP20/RP5 physical future window and >=80% validity/strict clocks as20.5. Reconstruct all-PA labels only for emitted-alert PPV; primary recall/AP use original disjoint monitors and fixed domain. No change-vs-prior label.',
        population='SP all, RP short_profile all phases primary. Replay entire role stream before primary/subgroup masks; full/extended RP, early<=3 innings, short<=20 completed pitches and between/within inning descriptive. Exits/short windows unknown, not negatives. Keep source identities and anchors.',
        thresholds='Per frozen year/role model, bottom10% of ALL label-free eligible PA predictions in its original past whole-game late calibration partition, including missing future outcomes. O/Q/P/C only known eligible scores, denominators disclosed; diagnostics cannot claim same all-PA budget as model variants. Quantile ties can exceed10%. Thresholds frozen before each evaluation, not tuned to low-event labels.',
        state='Two adjacent same-half/same-appearance PA high to activate; two consecutive observed non-high to release. Unknown/domain/identity/half gap resets without implying recovery. At most one emission per appearance, team cooldown>2PA, no early-inning removal. Active status may persist one non-high PA; event capture evaluated at that monitor anchor, not matched to a different future endpoint.',
        clean='For early-value comparisons, current observed entry-reference quality is known and >-5. Early captured additionally requires activation was clean; compare same future endpoint at the same clean monitor. This excludes already-observed low quality, not early innings.',
        lead='For clean captured positive windows report activation-to-FIRST future pitch and monitor-to-first-pitch separately from completion latency. Window begins are proxy intervals, not actual biological onset. Seconds alone never satisfy lead-value gate.',
        comparisons='S2 vs S0 primary, two roles x AP/early-capture metrics =4 family;98.75% two-sided fixed-model game x pitcher Poisson intervals500. Others and Q/P/C only diagnostic. S2-S1 incremental Quality/remaining channel20.5 evidence assessed separately; no best variant rescue.',
        early_gate='Both2022/23: clean monitored n>=500,50games,30pitchers,>=30 positives; relative AP gain>=5% with interval lower>0; early active capture gain>=.02 with lower>0; observed emitted alerts>=30, emitted PPV no worse thanS0-.02; alerts/100 appearances <=1.10*S0+.5, unknown-alert fraction <=S0+.05.2024 direction check only; not rescue.',
        adoption='SP retains prespecifiedS2 as limited future-quality research candidate only if original20.5 gate and2024 direction hold; RP defaultsS0 if development failed. Trait/curve qualified as bundle, individual trait causal/incremental contribution not isolated. Quality needs independent S2-vs-S1>=1% RMSE bothdev and paired upper<0 for predictive adoption; otherwise observed monitoring only. Physical/Command follow their original independent gates plus measurement support, no forced composite. Alert deployment requires early gate; product/causal/physiology/heldout gates separate andfalse.',
        selection='Protocol set after known20.5 model outputs but before new warning metrics. Do not claim untouched development or post-hoc independent confirmation. No parameter/model/window search.',
        test2025_outcomes_examined=False,recommendation_allowed=False,stop='20.7;21+ not executed')

def verify(files):
    for i,(name,sha) in enumerate(files.items()):
        assert b.digest(ROOT/name)==sha,name
        if i%60==0:print(f'20.6 frozen inputs {i+1}/{len(files)} intact',flush=True)

def freeze():
    OUT.mkdir(parents=True,exist_ok=True)
    assert not (OUT/'manifest.json').exists(),'Review already frozen; use a new version'
    p=protocol()
    if (OUT/'protocol.json').exists():assert read(OUT/'protocol.json')==p
    else:
        inputs=read(b.OUT/'manifest.json')['files'].copy();inputs.update(read(b.OUT/'frozen_inputs.json'))
        verify(inputs);save('frozen_inputs.json',inputs);save('protocol.json',p)
        save('code_at_freeze.json',{p.relative_to(ROOT).as_posix():b.digest(p) for p in [Path(__file__),Path(core.__file__),ROOT/'backend/tests/test_pitcher_stamina_review.py']})
        save('project_at_start.json',next(x for x in read(ROOT/'docs/PROJECT_TRACKER.json')['projects'] if x['id']=='pitcher-decision-support'))
    print('20.6-7 finite warning/adoption protocol frozen; no fits or2025 reads',flush=True)

def domain(f):
    e=f.role.map(b.core.EARLY);u=f.role.map(b.core.UNIT);mx=f.role.map(b.core.MAX)
    return (f.load_prefix_pitches.ge(e+f.role.map(b.core.LATE))&f.load_prefix_pitches.le(mx-u)&(f.anchor_at-f.entry_at).between(0,8*3600)&f.bridge_reference_at.lt(f.anchor_at)).fillna(False)

def clean(f):return f.bridge_observed.notna()&f.bridge_observed.gt(-5)

def labelled(year,role):
    f=pd.read_parquet(b.OUT/f'scored_{year}_{role}.parquet')
    with duckdb.connect(config={'threads':2,'memory_limit':'1GB'}) as c:
        unit=b.core.UNIT[role]
        c.execute('''create temp table w as select appearance_id,pos,count(*) over w pn,count(level) over w vn,
            avg(level) over w future_mean,min(observed_at) over w starts,max(observed_at) over w ends
            from read_parquet(?) window w as(partition by appearance_id order by pos rows between '''+str(unit-1)+''' preceding and current row)''',[str(b.OUT/f'prepared_{year}_{role}.parquet')])
        c.register('queries',f)
        labels=c.execute('''select q.decision_id,w.pn,w.vn,w.future_mean,w.starts,w.ends from queries q left join w on q.appearance_id=w.appearance_id and q.load_prefix_pitches+?=w.pos''',[unit]).fetchdf()
    f=f.merge(labels,on='decision_id',validate='one_to_one')
    f['future_known']=(f.pn.eq(unit)&f.vn.ge(np.ceil(.8*unit))&f.starts.gt(f.anchor_at)&f.ends.le(f.game_closed_at)&f.ends.le(f.anchor_at+8*3600)&f.bridge_reference_at.lt(f.anchor_at)).fillna(False)
    f['future_level']=f.future_mean.where(f.future_known)
    f['future_low']=f.future_level.le(-5).where(f.future_known).astype('boolean')
    assert f.future_known[f.bridge_target_observed].all()
    np.testing.assert_allclose(f.loc[f.bridge_target_observed,'future_level'],f.loc[f.bridge_target_observed,'bridge_target'],atol=1e-8,rtol=0)
    f['in_domain']=domain(f);f['clean']=clean(f);f['primary']=b.primary(f,role)
    f['monitor']=b.domain(f)
    return f

def scores(frame,variant):
    return frame['prediction_'+variant] if variant in b.VARIANTS else frame[STATE[variant][0]]

def valid(frame,variant):
    ok=domain(frame)&scores(frame,variant).notna()
    if variant in STATE and STATE[variant][1]:ok &= frame[STATE[variant][1]].eq(1)
    return ok

def thresholds(year,role):
    past=pd.concat([b.design(pd.read_parquet(b.OUT/f'features_{y}.parquet')) for y in range(2021,year)],ignore_index=True)
    past=past[past.role.eq(role)&past.game_closed_at.lt(b.cutoff(year))]
    _,cal,flow=b.old.prev.old.q.temporal_partition(past)
    previous=read(b.OUT/f'fit_{year}_{role}.json');assert flow==previous['flow']
    with threadpool_limits(limits=2):
        for v in b.VARIANTS:
            bundle=joblib.load(b.OUT/f'model_{year}_{role}_{v}.joblib')
            cal['prediction_'+v]=bundle['model'].predict(cal)+bundle['intercept']
    rows=[]
    for v in VARIANTS:
        mask=valid(cal,v);values=scores(cal,v)[mask];threshold=float(values.quantile(.1)) if len(values) else None
        rows.append(dict(variant=v,threshold=threshold,eligible_n=int(mask.sum()),all_calibration_pa=len(cal),
            actual_high_share=float(values.le(threshold).mean()) if len(values) else None))
    cal[['decision_id','game_pk','anchor_at']+['prediction_'+v for v in b.VARIANTS]].to_parquet(OUT/f'calibration_{year}_{role}.parquet',index=False)
    save(f'thresholds_{year}_{role}.json',dict(year=year,role=role,flow=flow,rows=rows,last_cal_closed=float(cal.game_closed_at.max()),frozen_before_evaluation=True))
    print(f'20.6 {year}/{role}: past label-free thresholds frozen',flush=True)

def fraction(a,n):return float(a/n) if n else None
def quantiles(values):
    v=np.asarray(values,float);v=v[np.isfinite(v)]
    return dict(n=len(v),median=float(np.median(v)) if len(v) else None,p10=float(np.quantile(v,.1)) if len(v) else None,p90=float(np.quantile(v,.9)) if len(v) else None)

def summary(f,ledger,mask):
    q=f[mask].copy();l=ledger.set_index('decision_id').loc[q.decision_id].reset_index(drop=True);q=q.reset_index(drop=True)
    emitted=l.emitted;known=emitted&q.future_known;unknown=emitted&~q.future_known
    monitors=q.monitor;events=monitors&q.future_known&q.future_low.fillna(False)
    early=monitors&q.future_known&q.clean;early_events=early&q.future_low.fillna(False)
    capture=l.active&events;early_capture=l.active&l.activation_clean&early_events
    clean_alerts=emitted&q.clean;confirmed=early_capture
    return dict(pa=len(q),appearances=int(q.appearance_id.nunique()),eligible_pa=int(l.eligible.sum()),high_pa=int(l.high.sum()),
        alerts=int(emitted.sum()),alerts_per100=100*int(emitted.sum())/max(1,q.appearance_id.nunique()),
        observed_alerts=int(known.sum()),unknown_alerts=int(unknown.sum()),unknown_alert_fraction=fraction(int(unknown.sum()),int(emitted.sum())),
        true_alerts=int((known&q.future_low.fillna(False)).sum()),false_observed_alerts=int((known&~q.future_low.fillna(False)).sum()),
        ppv=fraction(int((known&q.future_low.fillna(False)).sum()),int(known.sum())),clean_alerts=int(clean_alerts.sum()),
        monitors=int(monitors.sum()),observed_monitors=int((monitors&q.future_known).sum()),unknown_monitors=int((monitors&~q.future_known).sum()),
        low_events=int(events.sum()),captured_events=int(capture.sum()),event_recall=fraction(int(capture.sum()),int(events.sum())),
        clean_monitors=int(early.sum()),clean_low_events=int(early_events.sum()),early_captured=int(early_capture.sum()),early_recall=fraction(int(early_capture.sum()),int(early_events.sum())),
        releases=int(l.released.sum()),structural_resets=int(l.structural_reset.sum()),unknown_resets=int(l.unknown_reset.sum()),
        activation_to_window_start_seconds=quantiles(q.loc[confirmed,'starts'].to_numpy()-l.loc[confirmed,'activation_at'].to_numpy()),
        monitor_to_window_start_seconds=quantiles(q.loc[confirmed,'starts']-q.loc[confirmed,'anchor_at']),
        measurement_completion_latency_seconds=quantiles(q.loc[confirmed,'ends']-q.loc[confirmed,'anchor_at']))

def paired_early(f,base,new):
    g=f[f.monitor&f.primary&f.future_known&f.clean].copy()
    y=g.future_low.to_numpy(dtype=int);a=-g.prediction_S2.to_numpy();z=-g.prediction_S0.to_numpy()
    al=new.set_index('decision_id').loc[g.decision_id];bl=base.set_index('decision_id').loc[g.decision_id]
    ca=(al.active&al.activation_clean).to_numpy(float);cb=(bl.active&bl.activation_clean).to_numpy(float)
    apnew=float(average_precision_score(y,a)) if y.sum() else None;apbase=float(average_precision_score(y,z)) if y.sum() else None
    support=len(g)>=500 and g.game_pk.nunique()>=50 and g.outgoing_pitcher_id.nunique()>=30 and y.sum()>=30
    _,gi=np.unique(g.game_pk,return_inverse=True);_,pi=np.unique(g.outgoing_pitcher_id,return_inverse=True)
    rng=np.random.default_rng(SEED);ap=[];capture=[]
    if len(g) and y.sum():
        for _ in range(REPS):
            w=rng.poisson(1,gi.max()+1)[gi]*rng.poisson(1,pi.max()+1)[pi]
            if not (w*y).sum():continue
            oldap=average_precision_score(y,z,sample_weight=w)
            ap.append(float(average_precision_score(y,a,sample_weight=w)/oldap-1))
            capture.append(float(np.sum(w*y*(ca-cb))/np.sum(w*y)))
    alpha=.05/4/2
    return dict(n=len(g),games=int(g.game_pk.nunique()),pitchers=int(g.outgoing_pitcher_id.nunique()),positive=int(y.sum()),supported=bool(support),
        ap_S0=apbase,ap_S2=apnew,relative_ap_gain=float(apnew/apbase-1) if apbase else None,
        ap_gain_interval=np.quantile(ap,[alpha,1-alpha]).tolist() if ap else None,
        early_capture_difference=float(np.sum(y*(ca-cb))/y.sum()) if y.sum() else None,
        capture_difference_interval=np.quantile(capture,[alpha,1-alpha]).tolist() if capture else None,
        confidence=.9875,reps=REPS,fixed_models=True)

def run(year,role):
    assert read(OUT/'protocol.json')==protocol()
    thresholds(year,role)
    f=labelled(year,role);f.to_parquet(OUT/f'labels_{year}_{role}.parquet',index=False,compression='zstd')
    t=read(OUT/f'thresholds_{year}_{role}.json');assert t['last_cal_closed']<f.anchor_at.min()
    summaries=[];ledgers={};diagnostics=[]
    for row in t['rows']:
        v=row['variant'];ledger=core.replay(f,scores(f,v),valid(f,v),row['threshold'],f.clean)
        ledger.to_parquet(OUT/f'replay_{year}_{role}_{v}.parquet',index=False,compression='zstd');ledgers[v]=ledger
        summaries.append(dict(variant=v,**summary(f,ledger,f.primary)))
        for dim,mask in [('full_role',pd.Series(True,index=f.index)),('innings1_3',f.inning.le(3)),('short_prefix_le20',f.load_prefix_pitches.le(20)),
                         ('extended_profile',f.usage_profile.eq('extended_profile')),('within_inning',f.phase.eq('within_inning')),('between_innings',f.phase.eq('between_innings'))]:
            diagnostics.append(dict(variant=v,population=dim,**summary(f,ledger,mask)))
        print(f'20.6 {year}/{role}/{v}: full-role replay then primary/diagnostic summary',flush=True)
    contrast=paired_early(f,ledgers['S0'],ledgers['S2'])
    q=f[f.monitor&f.primary&f.future_known].copy();q['bridge_target']=q.future_level
    q_increment=b.paired(q,'S2','S1',.975)
    save(f'results_{year}_{role}.json',dict(year=year,role=role,primary=summaries,diagnostics=diagnostics,early_comparison=contrast,quality_increment=q_increment,
        independent_test=False,test2025_outcomes_examined=False))
    print(f'20.6 {year}/{role}: paired early skill/capture and burden saved',flush=True)

def decisions():
    rows=[];channels=[]
    for role in ['SP','RP']:
        reports=[read(OUT/f'results_{y}_{role}.json') for y in [2022,2023]]
        gates=[]
        for r in reports:
            c=r['early_comparison'];a=next(x for x in r['primary'] if x['variant']=='S2');z=next(x for x in r['primary'] if x['variant']=='S0')
            gate=dict(support=c['supported'],ap=c['relative_ap_gain'] is not None and c['relative_ap_gain']>=.05 and c['ap_gain_interval'][0]>0,
                capture=c['early_capture_difference'] is not None and c['early_capture_difference']>=.02 and c['capture_difference_interval'][0]>0,
                ppv=a['observed_alerts']>=30 and z['ppv'] is not None and a['ppv'] is not None and a['ppv']>=z['ppv']-.02,
                burden=a['alerts_per100']<=1.10*z['alerts_per100']+.5,
                unknown=a['unknown_alert_fraction'] is not None and z['unknown_alert_fraction'] is not None and a['unknown_alert_fraction']<=z['unknown_alert_fraction']+.05)
            gates.append(dict(year=r['year'],checks=gate,passed=bool(all(gate.values()))))
        passed=all(g['passed'] for g in gates)
        old=next(x for x in read(b.OUT/'development_selection.json')['decisions'] if x['role']==role)
        diag=read(b.OUT/f'results_2024_{role}.json');delta=next(x for x in diag['contrasts'] if x['new']=='S2' and x['base']=='S0')
        predictive=old['development_gates']['S2_vs_S0'] and delta['relative_rmse_delta']<0
        quality=all(r['quality_increment']['relative_rmse_delta']<=-.01 and r['quality_increment']['interval'][1]<0 for r in reports)
        rows.append(dict(role=role,research_predictor='S2' if predictive else 'S0',predictive_bundle_qualified=bool(predictive),
            early_warning_supported=bool(passed),development_warning_gates=gates,alert_product_enabled=False,
            early_value_status='exploratory_supported_needs_holdout' if passed else 'not_demonstrated',independent_holdout_passed=False))
        for name,predict,monitor in [('trait_expected_bundle',predictive,True),('Quality',quality,True),('Physical',old['development_gates']['S2P_vs_S2'],True),('Command',old['development_gates']['S2C_vs_S2'],False)]:
            channels.append(dict(role=role,channel=name,predictive_increment_qualified=bool(predict),
                use='limited_research_predictive_bundle' if predict else 'observed_monitoring_only' if monitor else 'experimental_gray_by_default',
                independent_trait_contribution_proven=False,unknown_policy='gray; never100',production_enabled=False))
    save('adoption.json',dict(roles=rows,channels=channels,old19_run_predictor='R0',formal_stamina_replaced=False,recommendation_allowed=False,
        physiological_calibration_passed=False,causal_efficacy_passed=False,test2025_outcomes_examined=False,
        handoff21='Versioned research display only; preserve all past identity/source/unknown flags and keep experimental warnings off.',
        handoff22='Predictive quality gain is not a treatment effect or evidence of replacement availability/overlap. Reassess causal support before any utility experiment; no automatic start.',
        stop='20.7'))
    print('20.7 per-channel research adoption/gray/monitoring decisions recorded; no product promotion',flush=True)

def finish():
    verify(read(OUT/'frozen_inputs.json'))
    audit=[]
    for y in [2022,2023,2024]:
        for role in ['SP','RP']:
            f=pd.read_parquet(OUT/f'labels_{y}_{role}.parquet');prior=pd.read_parquet(b.OUT/f'scored_{y}_{role}.parquet')
            assert f.decision_id.equals(prior.decision_id)
            assert f.monitor.equals(b.domain(prior).rename('monitor'))
            assert f.loc[f.future_known,'starts'].gt(f.loc[f.future_known,'anchor_at']).all()
            assert f.loc[f.future_known,'ends'].le(f.loc[f.future_known,'game_closed_at']).all()
            for v in VARIANTS:
                l=pd.read_parquet(OUT/f'replay_{y}_{role}_{v}.parquet')
                assert l.decision_id.equals(f.decision_id)
                assert not l.loc[~valid(f,v),'emitted'].any()
                assert l[l.emitted].merge(f[['decision_id','appearance_id']],on='decision_id').appearance_id.is_unique
                assert l.loc[l.active,'activation_at'].le(f.loc[l.active,'anchor_at']).all()
            audit.append(dict(year=y,role=role,pa=len(f),ids_clocks_future_and_replay_passed=True))
    adoption=read(OUT/'adoption.json')
    sample=dict(version=OUT.name,date='2026-11-23',completed_slices=['20.6','20.7'],protocol=protocol(),
        folds=[read(OUT/f'results_{y}_{r}.json') for y in [2022,2023,2024] for r in ['SP','RP']],adoption=adoption,
        model_fits=0,old_study_unchanged=True,ui_acceptance='pending_user',recommendation_allowed=False,test2025_outcomes_examined=False)
    b.old.prev.battery.old.save(SAMPLE,sample)
    save('audit.json',dict(passed=True,checks=audit,old_files_unchanged=len(read(OUT/'frozen_inputs.json')),model_fits=0,browser_used=False))
    paths=[p for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json']+[SAMPLE,Path(__file__),Path(core.__file__)]
    save('manifest.json',dict(version=OUT.name,files={p.relative_to(ROOT).as_posix():b.digest(p) for p in paths}))
    print('20.6-7 source audit/sample/manifest complete;21+ not executed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['freeze','run','decisions','finish']);p.add_argument('--year',type=int,choices=[2022,2023,2024]);p.add_argument('--role',choices=['SP','RP']);a=p.parse_args()
    assert not (OUT/'manifest.json').exists(),'Frozen completed review: do not mutate; create a new version'
    if a.stage=='run':run(a.year,a.role)
    else:globals()[a.stage]()
