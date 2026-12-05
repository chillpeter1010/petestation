"""18.6-18.8: bounded calibration, paired replay, versioned presentation data."""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import duckdb
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_battery_foundation import RecoveryState, RULES
from scripts import build_pitcher_battery_prototype as old

ROOT = old.ROOT
FOUND = ROOT / 'data/research/pitcher_battery_foundation_v1'
OUT = ROOT / 'data/research/pitcher_battery_revision_v1'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_battery_revision_v1.json'
SCALES = [.8, 1., 1.25]
FIELDS = ['age', 'rest_hours', 'previous_pitches', 'recent3_pitches', 'pitches_3d', 'pitches_5d',
          'prior_consecutive_days', 'season_pitches_before', 'season_appearances_before', 'capacity_units']

def save(name, value):
    old.save(OUT / name, value)

def freeze():
    protocol = dict(version=OUT.name, years=[2021, 2022, 2023, 2024], scales=SCALES,
        target=old.read(FOUND / 'calibration_target_contract.json'),
        fitting='Separate SP/RP ridge alpha10, training-only median/missing-indicator/standardization. Baseline raw opening workload; candidate adds fast/chronic/readiness. No player ID, future mix or current outing count as inputs.',
        folds='2021->2022,2021-22->2023 development. Whole-game availability strictly before Jan1; 2021-23->2024 exposed diagnostic only. No 2025.',
        selection='Equal role/year relative MSE vs scale1. Minimum200 observed labels/50 pitchers per role/fold. Alternatives require >=0.5% gain, paired game x pitcher Poisson bootstrap500 simultaneous Bonferroni97.5% upper bound<0 and no role/fold relative harm>0.5%; else scale1. Fixed fitted projections; no physiological identification claim.',
        missing='Complete physical first10, >=8 valid residuals; each same exact pitch type/model prior reference>=20 pitches strictly before entry; measurement training cutoff<entry. Missing stays unknown. Common v0 opening/exit coverage.',
        rule_cost=1, selected_using_2024=False, test2025_outcomes_examined=False,
        physiological_calibration=False, stop='18.8;19 not executed')
    if (OUT / 'protocol.json').exists():
        assert old.read(OUT / 'protocol.json') == protocol
    else:
        save('protocol.json', protocol)
        frozen = {}
        for base in [old.OUT, FOUND]:
            frozen.update(old.read(base / 'manifest.json')['files'])
        save('frozen_files.json', frozen)
    print('18.6 evaluation protocol frozen before target/metric generation', flush=True)

def replay_events(rows, physical, scales=SCALES):
    """Same source clocks and unknown mask as v0; no terminal count at entry."""
    byid = {r['appearance_id']: r for r in rows}
    events = [(r['entry_at'], 0, r['appearance_id']) for r in rows]
    events += [(max(p['available_at'], byid[p['appearance_id']]['entry_at']), 1, p['appearance_id']) for p in physical if p['appearance_id'] in byid]
    events += [(r['exit_at'], 2, r['appearance_id']) for r in rows if r['exit_at'] is not None]
    states = {s: RecoveryState(fast_time_scale=s) for s in scales}
    result = {s: {} for s in scales}
    for at, kind, aid in sorted(events):
        row = byid[aid]
        for scale, state in states.items():
            recovered = state.advance(at, row['age'])
            if kind == 1:
                state.consume(row['role'], 1, row['capacity_units'], aid)
                continue
            if kind == 0:
                out = dict(row)
                out['previous_exit'] = None  # Never retain a v0 numeric state in v1.
                out['budget'], out['budget_source'] = row['capacity_units'], row['capacity_source']
                out['gap_recovered_fast'], out['gap_recovered_slow'] = recovered
                result[scale][aid] = out
            out = result[scale][aid]
            prefix = 'opening' if kind == 0 else 'exit'
            snap = state.snapshot(row['capacity_units'], known=row[prefix] is not None)
            out[prefix] = snap['battery']
            out[prefix + '_ceiling'] = snap['ceiling']
            out[prefix + '_fast_debt'] = snap['fast_units']
            out[prefix + '_slow_debt'] = snap['chronic_units']
            out[prefix + '_readiness'] = snap['readiness_fraction']
    return {s: list(r.values()) for s, r in result.items()}

def replay():
    frames = []
    for year in old.YEARS:
        a = pd.read_parquet(old.OUT / f'appearances_{year}.parquet')
        f = pd.read_parquet(FOUND / f'capacity_features_{year}.parquet')
        extra = ['appearance_id'] + [k for k in f if k not in a]
        frames.append(a.merge(f[extra], on='appearance_id', validate='one_to_one'))
    frame = pd.concat(frames, ignore_index=True)
    c = duckdb.connect(config={'threads': 2, 'memory_limit': '1GB'})
    p = c.execute('select pitcher_id,appearance_id,available_at from read_parquet(?) where year between 2021 and 2024 order by pitcher_id,available_at', [str(old.SOURCE / 'physical_history.parquet')]).fetchdf()
    p = pd.concat([p, pd.DataFrame(old.read(old.OUT / 'allstar.json')['pitches'])], ignore_index=True)
    groups = {pid: g[['appearance_id', 'available_at']].to_dict('records') for pid, g in p.groupby('pitcher_id')}
    results = {s: [] for s in SCALES}
    for i, (pid, g) in enumerate(frame.groupby('pitcher_id')):
        records = g.astype(object).where(g.notna(), None).to_dict('records')
        replayed = replay_events(records, groups.get(pid, []))
        for s in SCALES:
            results[s].extend(replayed[s])
        if i % 100 == 0:
            print(f'18.7 shared chronological replay {i+1} pitchers', flush=True)
    for s in SCALES:
        f = pd.DataFrame(results[s])
        assert len(f) == len(frame) and f.appearance_id.is_unique
        for year in old.YEARS:
            f[f.year.eq(year)].to_parquet(OUT / f'replay_{s}_{year}.parquet', index=False)
    print('18.7 all three sensitivities saved; no selection from floor rates', flush=True)

def labels():
    c = duckdb.connect(config={'threads': 2, 'memory_limit': '1GB'})
    for year in old.YEARS:
        path = str(old.SOURCE / f'pitch_observations_{year}.parquet')
        c.execute('create or replace temp table pitches as select * from read_parquet(?)', [path])
        c.execute('create or replace temp table entries as select appearance_id,entry_at from read_parquet(?)', [str(old.OUT / f'appearances_{year}.parquet')])
        # Aggregate equal timestamps before ASOF: strict inequality excludes entry/future pitches.
        c.execute('''create or replace temp table refs as
          select pitcher_id,plus_model_id,pitch_type,available_at,
          sum(n) over w as n,sum(s) over w as s
          from (select pitcher_id,plus_model_id,pitch_type,available_at,count(*) n,sum(research_stuff_plus) s
          from pitches where time_reliable and isfinite(research_stuff_plus) and plus_train_cutoff<prior_at
          group by all) window w as(partition by pitcher_id,plus_model_id,pitch_type order by available_at rows unbounded preceding)''')
        q = c.execute('''with first10 as (
          select p.*,e.entry_at,row_number() over(partition by p.appearance_id order by available_at,event_id) rn
          from pitches p join entries e using(appearance_id)), residuals as(
          select p.*,case when r.n>=20 and p.time_reliable and p.plus_train_cutoff<p.entry_at
            and isfinite(p.research_stuff_plus) then p.research_stuff_plus-r.s/r.n end residual
          from (select * from first10 where rn<=10) p asof left join refs r
          on p.pitcher_id=r.pitcher_id and p.plus_model_id=r.plus_model_id and p.pitch_type=r.pitch_type and p.entry_at>r.available_at)
          select appearance_id,count(*) physical10,count(residual) valid10,
          case when count(*)=10 and count(residual)>=8 then avg(residual) end as "target",
          max(available_at) label_available_at from residuals group by appearance_id''').fetchdf()
        ends = c.execute('select game_pk,max(available_at) game_closed_at from pitches group by game_pk').fetchdf()
        a = pd.read_parquet(old.OUT / f'appearances_{year}.parquet')[['appearance_id', 'game_pk']]
        q = a.merge(q, on='appearance_id', how='left').merge(ends, on='game_pk', how='left')
        q.to_parquet(OUT / f'labels_{year}.parquet', index=False)
        print(f'18.6 {year}: {q.target.notna().sum()}/{len(q)} supported first10 labels', flush=True)

def projection(train, test, fields):
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    model = make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), Ridge(alpha=10))
    model.fit(train[fields], train.target)
    return model.predict(test[fields])

def calibrate():
    datasets = {}
    coverage = []
    for s in SCALES:
        frames = []
        for year in old.YEARS:
            f = pd.read_parquet(OUT / f'replay_{s}_{year}.parquet').merge(pd.read_parquet(OUT / f'labels_{year}.parquet').drop(columns='game_pk'), on='appearance_id', validate='one_to_one')
            frames.append(f[f.game_type.eq('R')])
        datasets[s] = pd.concat(frames, ignore_index=True)
    for (year, role), g in datasets[1.].groupby(['year', 'role']):
        coverage.append(dict(year=int(year), role=role, n=len(g), observed_target=int(g.target.notna().sum()),
                             opening_numeric=int(g.opening.notna().sum()), common_supported=int((g.target.notna() & g.opening.notna()).sum())))
    metrics, predictions, fits = [], [], 0
    batteryfields = ['opening_fast_debt', 'opening_slow_debt', 'opening_readiness']
    for year in [2022, 2023, 2024]:
        cutoff = pd.Timestamp(f'{year}-01-01', tz='UTC').timestamp()
        for role in ['SP', 'RP']:
            for variant in ['raw', *SCALES]:
                s = 1. if variant == 'raw' else variant
                f = datasets[s]
                eligible = f.role.eq(role) & f.target.notna() & f.opening.notna()
                train = f[eligible & f.year.lt(year) & f.game_closed_at.lt(cutoff) & f.label_available_at.lt(cutoff)]
                test = f[eligible & f.year.eq(year)]
                if len(train)<200 or len(test)<200 or train.pitcher_id.nunique()<50 or test.pitcher_id.nunique()<50:
                    metrics.append(dict(year=year, role=role, variant=str(variant), status='insufficient_support', train_n=len(train), n=len(test)))
                    continue
                pred = projection(train, test, FIELDS + ([] if variant == 'raw' else batteryfields))
                fits += 1
                err = (pred-test.target.to_numpy())**2
                metrics.append(dict(year=year, role=role, variant=str(variant), status='fitted', train_n=len(train), n=len(test), mse=float(err.mean()), rmse=float(np.sqrt(err.mean()))))
                out = test[['appearance_id', 'year', 'role', 'game_pk', 'pitcher_id', 'target']].copy()
                out['prediction'], out['sq_error'], out['variant'] = pred, err, str(variant)
                predictions.append(out)
            print(f'18.6 temporal projections {year}/{role} complete', flush=True)
    pred = pd.concat(predictions, ignore_index=True)
    pred.to_parquet(OUT / 'predictions.parquet', index=False)
    dev = pred[pred.year.lt(2024)]
    reference = dev[dev.variant.eq('1.0')]
    rng = np.random.default_rng(1806)
    choices = []
    for s in [.8, 1.25]:
        pair = dev[dev.variant.eq(str(s))].merge(reference, on=['appearance_id', 'year', 'role', 'game_pk', 'pitcher_id'], suffixes=('_new', '_base'), validate='one_to_one')
        groups = list(pair.groupby(['year', 'role']))
        gains = [(g.sq_error_new.mean()/g.sq_error_base.mean()-1) for _,g in groups]
        games, gi = np.unique(pair.game_pk, return_inverse=True)
        players, pi = np.unique(pair.pitcher_id, return_inverse=True)
        blocks = [(g.index.to_numpy(), g.sq_error_base.mean()) for _,g in groups]
        delta = pair.sq_error_new.to_numpy()-pair.sq_error_base.to_numpy()
        draws = []
        for _ in range(500):
            w = rng.poisson(1, len(games))[gi]*rng.poisson(1, len(players))[pi]
            if all(w[ix].sum() for ix,_ in blocks):
                draws.append(np.mean([np.average(delta[ix],weights=w[ix])/den for ix,den in blocks]))
        interval = np.quantile(draws, [.0125, .9875]).tolist()
        mean = float(np.mean(gains))
        qualifies = len(groups)==4 and mean<=-.005 and interval[1]<0 and max(gains)<=.005
        choices.append(dict(scale=s, relative_mse_delta=mean, role_year_deltas=[float(x) for x in gains], simultaneous_ci=interval, qualifies=bool(qualifies)))
    qualified = [r for r in choices if r['qualifies']]
    selected = min(qualified, key=lambda r:r['relative_mse_delta'])['scale'] if qualified else 1.
    incremental = []
    for (year, role), g in pred.groupby(['year','role']):
        pair = g[g.variant.eq(str(selected))].merge(g[g.variant.eq('raw')], on=['appearance_id','game_pk','pitcher_id'],suffixes=('_state','_raw'),validate='one_to_one')
        games,gi = np.unique(pair.game_pk,return_inverse=True)
        pitchers,pi = np.unique(pair.pitcher_id,return_inverse=True)
        delta = (pair.sq_error_state-pair.sq_error_raw).to_numpy()
        den = pair.sq_error_raw.mean()
        draws=[]
        for _ in range(500):
            w=rng.poisson(1,len(games))[gi]*rng.poisson(1,len(pitchers))[pi]
            if w.sum():draws.append(float(np.average(delta,weights=w)/den))
        incremental.append(dict(year=int(year),role=role,n=len(pair),relative_mse_delta=float(delta.mean()/den),ci95=np.quantile(draws,[.025,.975]).tolist(),scope='postselection descriptive; fixed fits, not formal19 gate'))
    save('calibration.json', dict(selected_scale=selected, rate_changed=bool(qualified), model_fits=fits, coverage=coverage, metrics=metrics, candidates=choices,
         incremental_diagnostics=incremental,
         calibrated=False, decision='development evidence selects sensitivity only' if qualified else 'retain fixed scale1; alternatives fail preregistered evidence gate',
         limitation='Conditional on surviving a complete first10. Annual frozen measurement versions differ. Ridge projections and fixed-model bootstrap do not identify physiological recovery, causal fatigue or substitution benefit; formal incremental evaluation belongs19.',
         test2025_outcomes_examined=False))
    print(f'18.6 selected scale{selected}; physiological calibration remains false', flush=True)

def summary(g):
    return dict(n=len(g), numeric_opening=int(g.opening.notna().sum()), numeric_exit=int(g.exit.notna().sum()), age_known=int(g.age.notna().sum()),
        opening_floor_count=int(g.opening.eq(0).sum()), exit_floor_count=int(g.exit.eq(0).sum()),
        opening_median=float(g.opening.median()) if g.opening.notna().any() else None,
        exit_median=float(g.exit.median()) if g.exit.notna().any() else None)

def publish():
    cal = old.read(OUT / 'calibration.json')
    selected = cal['selected_scale']
    diagnostics = []
    for year in old.YEARS:
        v0 = pd.read_parquet(old.OUT / f'appearances_{year}.parquet')
        for scale in SCALES:
            f = pd.read_parquet(OUT / f'replay_{scale}_{year}.parquet')
            assert set(f.appearance_id)==set(v0.appearance_id)
            common = f.set_index('appearance_id').sort_index()
            base = v0.set_index('appearance_id').sort_index()
            assert common.opening.isna().equals(base.opening.isna()) and common.exit.isna().equals(base.exit.isna())
            f['month'] = f.date.str[:7]
            f['age_band'] = pd.cut(f.age, [0, 27, 34, 100], labels=['<=27','28-34','35+']).astype(str)
            f['rest_band'] = pd.cut(f.rest_hours, [-1,36,72,144,np.inf], labels=['<=36h','36-72h','72-144h','>144h']).astype(str)
            f['streak_band'] = f.prior_consecutive_days.clip(upper=3).astype(str)
            for dimension in ['role','month','usage_proxy','sustained_SP_observed','age_band','rest_band','streak_band','capacity_source']:
                for (role, key), g in f[f.game_type.eq('R')].groupby(['role',dimension] if dimension!='role' else ['role','game_type']):
                    oldg = v0[v0.appearance_id.isin(g.appearance_id)]
                    diagnostics.append(dict(year=year, scale=scale, role=role, dimension=dimension, group=str(key), v0=summary(oldg), v1=summary(g)))
        print(f'18.7 {year} paired strata diagnostics saved in memory', flush=True)
    save('diagnostics.json', diagnostics)
    frame = pd.read_parquet(OUT / f'replay_{selected}_2024.parquet')
    legacy = old.read(old.SAMPLE)
    players, examples, assets = [], [], {}
    fixed = {p['pitcher_id'] for p in legacy['examples']}
    for pid, group in frame.groupby('pitcher_id', sort=True):
        group = group.sort_values(['entry_at','appearance_id'])
        record = dict(version=OUT.name, year=2024, pitcher_id=int(pid), name=group.iloc[0]['name'], rows=old.clean_rows(group))
        path = ROOT / f'frontend/public/research/pitcher-battery-v2/2024/{pid}.json'
        old.save(path, record)
        assets[path.relative_to(ROOT).as_posix()] = old.digest(path)
        players.append(dict(id=int(pid),name=record['name'],SP=int((group.game_type.eq('R') & group.role.eq('SP')).sum()),RP=int((group.game_type.eq('R') & group.role.eq('RP')).sum()),numeric=int(group.opening.notna().sum()),url=f'/research/pitcher-battery-v2/2024/{pid}.json'))
        if pid in fixed:
            examples.append(record)
        if len(players) % 100 == 0:
            print(f'18.8 versioned player shards {len(players)}', flush=True)
    order = {p['pitcher_id']:i for i,p in enumerate(legacy['examples'])}
    examples.sort(key=lambda p:order[p['pitcher_id']])
    summaries = [dict(game_type=gt,role=role,**summary(g)) for (gt,role),g in frame.groupby(['game_type','role'])]
    sample = dict(version=OUT.name,date=old.DATE,year=2024,players=players,examples=examples,summary=summaries,allstar=legacy['allstar'],
        protocol=old.read(OUT/'protocol.json'),rules=RULES,calibration=cal,
        comparison=[d for d in diagnostics if d['year']==2024 and d['scale']==selected and d['dimension']=='role'],
        completed_slices=['18.6','18.7','18.8'], ui_acceptance='pending_user',predictive_validation_passed=False,
        strategy_efficacy_passed=False,recommendation_allowed=False,test2025_outcomes_examined=False,
        methodNotes=['v1：一球一負荷單位；容量依登板前長先發／多局後援證據收縮，不把例行短登板中位球數當耐力上限。',
          '恢復採指數衰減，跨角色承接負荷；年齡只影響恢復速度。容量與慢性扣分仍是規則假設，非量測生理百分比。',
          '三個恢復速度只由2021–23前十球研究球質偏離作有限比較；2024只展示，2025封存。未知覆蓋與v0完全一致。',
          '觸底減少只證明刻度改善；不能據此宣稱預測成功、換投正確或擊敗歷史表現。正式增益驗證留待19。'])
    old.save(SAMPLE,sample)
    save('public_manifest.json',assets)
    save('slice19_handoff.json',dict(status='planned_not_executed',candidate=OUT.name,selected_scale=selected,
        entry_feature_allowlist=FIELDS+['opening_fast_debt','opening_slow_debt','opening_readiness'],
        forbidden=['exit','exit_ceiling','exit_fast_debt','exit_slow_debt','current_final_pitches','future_target','future_pitch_mix'],
        proposed_comparisons=['minimal prior pitch/rest baseline','complete opening raw workload, age, capacity and missingness','same raw fields plus state','capacity-only and recovery/chronic ablations'],
        caveat='Battery is deterministic compression of recorded history; apparent gain may only be functional form. Compare equal-capacity nonlinear raw model, not ridge alone; freeze finite candidates before outcomes.',
        task='Opening first10 conditional proxy is the existing18 task. In-game PA deterioration or xWPA/xRE24 requires a separately frozen target/anchor and per-PA prefix replay, never an exit-state join.',
        time='2021-23 development with whole-game purging, 2024 exposed diagnostic not new holdout;2025 sealed for22. No optimistic refit after seeing2024.',
        required=['same identity/missingness/targets','training-only transforms','game x pitcher dependence','calibration and subgroup support','informative removal/censoring sensitivity','prior same-version measurement reference','retain simple model if no stable gain'],
        unchanged_gates=['physiology not measured','causal substitution benefit not established','21 efficacy/22 heldout independent','UI acceptance pending_user']))
    print(f'18.8 saved {len(players)} players/{len(examples)} fixed common examples; user UI acceptance pending',flush=True)

def audit():
    for name,sha in old.read(OUT/'frozen_files.json').items():
        assert old.digest(ROOT/name)==sha, name
    for name,sha in old.read(OUT/'public_manifest.json').items():
        assert old.digest(ROOT/name)==sha, name
    c=duckdb.connect(config={'threads':2,'memory_limit':'1GB'})
    order_audit=[]
    total=0
    for year in old.YEARS:
        a=pd.read_parquet(old.OUT/f'appearances_{year}.parquet').set_index('appearance_id').sort_index()
        total+=len(a)
        for s in SCALES:
            f=pd.read_parquet(OUT/f'replay_{s}_{year}.parquet').set_index('appearance_id').sort_index()
            assert f.index.equals(a.index)
            assert f.opening.isna().equals(a.opening.isna()) and f.exit.isna().equals(a.exit.isna())
            for key in ['opening','exit','opening_ceiling','exit_ceiling']:
                assert f[key].dropna().between(0,100).all()
            assert (f.loc[f.opening.notna(),'history_latest_available_at']<f.loc[f.opening.notna(),'entry_at']).all()
        mismatches=c.execute('''select count(*) from (select appearance_pitch_position,row_number() over(partition by appearance_id order by available_at,event_id) rn from read_parquet(?)) where (rn<=10)!=(appearance_pitch_position<=10)''',[str(old.SOURCE/f'pitch_observations_{year}.parquet')]).fetchone()[0]
        assert mismatches==0
        order_audit.append(dict(year=year,first10_source_order_mismatches=mismatches))
    files = [SAMPLE, Path(__file__), ROOT/'backend/tests/test_pitcher_battery_revision.py',ROOT/'backend/scripts/export_pitcher_battery_revision.py'] + [p for p in OUT.iterdir() if p.is_file() and p.name not in ['manifest.json','audit.json']]
    save('audit.json',dict(passed=True,frozen_v0_foundation_unchanged=True,common_coverage=True,common_appearances=total,source_first10_order=order_audit,ui_acceptance='pending_user',test2025_outcomes_examined=False,
        implementation_correction='Initial replay source query omitted year predicate, loaded unscoped physical workload columns, then failed on unmatched appearance identity before any output. Added explicit2021-24 predicate and prefix identity guard; no2025 outcome/quality/label was accessed and no unscoped result persisted. Initial SQL reserved target alias parser error corrected before labels. Parameters/selection protocol unchanged.'))
    files.append(OUT/'audit.json')
    save('manifest.json',dict(files={p.relative_to(ROOT).as_posix():old.digest(p) for p in files}))
    print('Frozen evidence, common cases and versioned assets audit passed',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['freeze','replay','labels','calibrate','publish','audit'])
    globals()[parser.parse_args().stage]()
