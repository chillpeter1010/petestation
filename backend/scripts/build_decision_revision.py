"""16.8.1-4: fixed-panel balance and own-actor Q ablations; no promotion.

Keeps the completed formal v1 intact. Retrospective calibration weights are
diagnostics, not new behavior probabilities or replacements for the v1 OPE.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_formal_evaluation as m

ROOT = m.ROOT
OUT = ROOT / 'data/research/decision_revision_v1'
MATCH = ROOT / 'data/research/decision_batter_matchup_v1'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_decision_revision_v1.json'
QUALITY = ['own_recent_stuff', 'own_recent_location', 'own_recent_velocity',
           'own_recent_n', 'own_recent_age_hours']
MATCH_NUM = ['own_fastball_share', 'own_breaking_share', 'own_offspeed_share',
             'own_fast_velocity', 'own_arsenal_n', 'own_arsenal_age_hours',
             'match_nonout', 'match_extra_base', 'match_k', 'match_bb',
             'match_type_n', 'match_pair_n', 'match_batter_n']
MATCH_CAT = ['own_hand', 'own_arsenal_type']
VARIANTS = ['base', 'quality', 'matchup']
SEED = 1682026


def save(name, value):
    m.old.b.save_json(OUT / name, value)


def digest(path):
    return m.old.b.digest(path)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    sources = [Path(m.__file__), Path(__file__), m.OUT / 'protocol.json']
    sources += [m.OUT / f'{stem}_{year}.{ext}' for year in range(2021, 2025)
                for stem, ext in [('boundaries', 'parquet'), ('candidates', 'parquet')]]
    sources += [m.OUT / f'evaluation_ledger_{year}.parquet' for year in [2022, 2023, 2024]]
    sources += [MATCH / f'{stem}_history.parquet' for stem in ['arsenal', 'type', 'pair']]
    sources += [m.old.f.q.n.r.OUT / 'recent_history.parquet', m.old.b.PREP / 'ability_history.parquet']
    protocol = {
        'version': OUT.name, 'slices': ['16.8.1', '16.8.2', '16.8.3', '16.8.4'],
        'sources': {p.relative_to(ROOT).as_posix(): digest(p) for p in sources},
        'panel': 'Exact ordered v1 evaluation-ledger decision IDs for each2022/23/24 fold; no new filtering by model results, labels or calibration success. This is the previously learned-selected nominal-support panel, not all legal boundaries.',
        'benchmark': 'All v1 NUM/CAT values and missing indicators, plus numeric measurement-known indicators and predeclared base_state x outs, state_support x pitch_band, load x block-age and pool-age x pitch-count interactions; no deletion of failing fields.',
        'actors': 'Every nominal candidate and incumbent plus observed outside-pool actor. Extras belong to that actor, same-role rolling3 closed-appearance relative Stuff/Location/velocity within Plus model. Strict available_at < anchor. No candidate current-game measurements or inferred readiness.',
        'matchup': 'First forecast lineup slot only, identity from previously completed slots, never actual next batter. Past pitcher hand/3-appearance arsenal; batter-hand All fallback, type strength50 then pair strength20. Unknown identity stays unknown, own N/age retained. Broad descriptive arsenal is not validated optimal matchup.',
        'ablation': 'Same v1 fit game IDs and fixed natural100000 sample, same outcome labels, shallow HGB60/7leaves/minleaf200/L2=10/lr.05. base vs own recent quality vs quality+hand/repertoire/batter matchup. Every fitted preprocessing only past fit. Development2022/23 equal-fold mean WPA-MSE selects lowest; no2024 selection. RE24 companion, no hyperparameter search.',
        'balance': 'Compare original IPW, overlap and entropy-tilted overlap on identical IDs/full benchmark. Each arm targets the SAME normalized overlap-pooled feature mean. Ridge [.1,.01,.001] chosen on2022/23 worst SMD subject ESS>=500/arm and normalized maximum weight<=20. Evaluation calibration uses current-year historical A/X only, no Y: retrospective/transductive balance diagnostic, NOT deployable propensity or new OPE weights. Target is an overlap-weighted measured-covariate population; higher moments/full distributions not guaranteed.',
        'interactions': 'One-hot base_state x outs and state_support x pitch_band; load_relative x block_age_minutes/60 and pool_snapshot_age_minutes/60 x current_pitches. Include value missingness. No outcome-dependent interactions.',
        'uncertainty': '200 paired game x outgoing-pitcher fixed-model bootstrap for MSE differences. No full refit uncertainty, multiplicity or hidden-confounding guarantee. Case values are conditional Q contrasts, no individual intervals or recommendation.',
        'shadow': 'Historical shadow ledger includes prediction version, anchor, support, own-history coverage, candidate readiness=unknown, research Q contrast and risk alert separately. Retrospective labels in separate columns; append-only actual prospective capture deferred to21.',
        'stop': '16.8.4; no17/2025 outcomes; preserve original OPE/estimates; no recommendations',
        'test2025_outcomes_examined': False, 'recommendation_allowed': False,
    }
    path = OUT / 'protocol.json'
    if path.exists():
        original = m.read(path)
        comparable = dict(protocol)
        comparable['sources'] = dict(protocol['sources'])
        script_key = Path(__file__).relative_to(ROOT).as_posix()
        comparable['sources'][script_key] = original['sources'][script_key]
        assert original == comparable, 'Frozen study inputs/design changed; use a new version'
        if original['sources'][script_key] != digest(Path(__file__)):
            assert digest(OUT / 'attempt0_unsegmented/build_decision_revision.py') == original['sources'][script_key]
            manifest = m.read(OUT / 'manifest.json')
            assert manifest['files'][script_key] == digest(Path(__file__)), 'Current implementation has no audited manifest'
        print('Existing frozen protocol/panels preserved; final implementation verified', flush=True)
        return
    save('protocol.json', protocol)
    for year in [2022, 2023, 2024]:
        frame = pd.read_parquet(m.OUT / f'evaluation_ledger_{year}.parquet')
        frame[['decision_id', 'game_pk', 'role', 'phase']].to_parquet(OUT / f'panel_{year}.parquet', index=False)
    print('16.8 protocol and ordered common panels frozen', flush=True)


def prepare(year):
    print(f'{year}: own-actor histories and forecast-only matchups', flush=True)
    frame = pd.read_parquet(m.OUT / f'boundaries_{year}.parquet')
    print(f'{year}: boundaries loaded', flush=True)
    candidates = pd.read_parquet(m.OUT / f'candidates_{year}.parquet', columns=['decision_id', 'pitcher_id'])
    print(f'{year}: candidates loaded', flush=True)
    current = frame[['decision_id', 'outgoing_pitcher_id', 'role']].rename(columns={'outgoing_pitcher_id': 'pitcher_id', 'role': 'own_role'})
    pool = candidates.assign(own_role='RP')
    actual = frame.loc[frame.changed.eq(1), ['decision_id', 'actual_actor']].rename(columns={'actual_actor': 'pitcher_id'}).assign(own_role='RP')
    requests = pd.concat([current, pool, actual]).drop_duplicates(['decision_id', 'pitcher_id'])
    print(f'{year}: unique requests built', flush=True)
    requests = requests.merge(frame[['decision_id', 'anchor_at', 'forecast1_id', 'forecast1_nonout', 'forecast1_extra_base', 'forecast1_k', 'forecast1_bb']], on='decision_id', validate='many_to_one')
    requests['request_id'] = np.arange(len(requests))
    # SQL window avoids per-group Python callbacks and preserves same-model scope.
    import duckdb
    recent = duckdb.sql(f"""SELECT *,avg(relative_stuff) OVER w recent_stuff,
        avg(relative_location) OVER w recent_location,avg(velocity) OVER w recent_velocity,
        least(count(*) OVER w,3) recent_n FROM read_parquet('{(m.old.f.q.n.r.OUT / 'recent_history.parquet').as_posix()}')
        WHERE year<=2024 WINDOW w AS(PARTITION BY pitcher_id,role,model_id ORDER BY available_at ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)""").df()
    print(f'{year}: {len(requests):,} requests ready', flush=True)
    with m.old.b.connection() as c:
        c.register('q', requests)
        c.register('recent', recent)
        c.read_parquet(str(MATCH / 'arsenal_history.parquet')).filter('available_at < 1735689600').create_view('arsenal')
        c.execute('''CREATE TEMP TABLE own AS SELECT q.*,
            r.available_at recent_at,r.model_id recent_model,
            r.recent_stuff own_recent_stuff,r.recent_location own_recent_location,
            r.recent_velocity own_recent_velocity,r.recent_n own_recent_n,
            (q.anchor_at-r.available_at)/3600 own_recent_age_hours,
            a.available_at arsenal_at,a.hand own_hand,a.arsenal_type own_arsenal_type,
            a.pitches own_arsenal_n,a.fastball_share own_fastball_share,
            a.breaking_share own_breaking_share,a.offspeed_share own_offspeed_share,
            a.fast_velocity own_fast_velocity,(q.anchor_at-a.available_at)/3600 own_arsenal_age_hours
            FROM q ASOF LEFT JOIN recent r ON q.pitcher_id=r.pitcher_id AND q.own_role=r.role AND q.anchor_at>r.available_at
            ASOF LEFT JOIN arsenal a ON q.pitcher_id=a.pitcher_id AND q.own_role=a.role AND q.anchor_at>a.available_at''')
        print(f'{year}: recent and arsenal joined', flush=True)
        c.read_parquet(str(m.old.b.PREP / 'ability_history.parquet')).filter("actor='batter' AND role='BAT' AND available_at < 1735689600").create_view('batter')
        c.execute('''CREATE TEMP TABLE bat AS SELECT o.*, b.available_at batter_at,b.pa_n match_batter_n,
            (b.pa_n-b.k_n-b.other_out_n)/nullif(b.pa_n,0) bat_nonout,
            (b.hr_n+b.double_n+b.triple_n)/nullif(b.pa_n,0) bat_extra_base,
            b.k_n/nullif(b.pa_n,0) bat_k,b.bb_n/nullif(b.pa_n,0) bat_bb
            FROM own o ASOF LEFT JOIN batter b ON o.forecast1_id=b.player_id
              AND coalesce(o.own_hand,'unknown')=b.split AND o.anchor_at>b.available_at''')
        print(f'{year}: batter-hand history joined', flush=True)
        for kind in ['type', 'pair']:
            c.read_parquet(str(MATCH / f'{kind}_history.parquet')).filter('available_at < 1735689600').create_view(kind)
        extra = c.execute('''SELECT b.*,t.available_at type_at,t.pa_n match_type_n,
            p.available_at pair_at,p.pa_n match_pair_n,
            t.pa_n-t.k_n-t.other_out_n type_nonout,t.hr_n+t.double_n+t.triple_n type_extra_base,
            t.k_n type_k,t.bb_n type_bb,
            p.pa_n-p.k_n-p.other_out_n pair_nonout,p.hr_n+p.double_n+p.triple_n pair_extra_base,
            p.k_n pair_k,p.bb_n pair_bb
            FROM bat b ASOF LEFT JOIN type t ON b.forecast1_id=t.batter_id
              AND b.own_arsenal_type=t.arsenal_type AND b.anchor_at>t.available_at
            ASOF LEFT JOIN pair p ON b.forecast1_id=p.batter_id AND b.pitcher_id=p.pitcher_id AND b.anchor_at>p.available_at''').fetchdf()
        print(f'{year}: type and pair histories joined', flush=True)
    for key in ['recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at']:
        assert (extra[key].isna() | extra[key].lt(extra.anchor_at)).all(), key
    for key in ['nonout', 'extra_base', 'k', 'bb']:
        prior = extra['bat_' + key].fillna(extra['forecast1_' + key])
        typed = (extra['type_' + key].fillna(0) + 50 * prior) / (extra.match_type_n.fillna(0) + 50)
        extra['match_' + key] = (extra['pair_' + key].fillna(0) + 20 * typed) / (extra.match_pair_n.fillna(0) + 20)
        extra.loc[extra.forecast1_id.isna(), 'match_' + key] = np.nan
    for key in ['match_type_n', 'match_pair_n']:
        extra[key] = extra[key].fillna(0).where(extra.forecast1_id.notna())
    keep = ['decision_id', 'pitcher_id', 'own_role', 'anchor_at', 'forecast1_id', 'recent_model',
            'recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at'] + QUALITY + MATCH_NUM + MATCH_CAT
    extra = extra[keep]
    assert not extra.duplicated(['decision_id', 'pitcher_id']).any()
    extra.to_parquet(OUT / f'actors_{year}.parquet', index=False, compression='zstd')
    nominal = candidates.merge(extra, on=['decision_id', 'pitcher_id'], validate='one_to_one')
    coverage = {'year': year, 'nominal_rows': len(nominal), 'actor_rows': len(extra), 'clock_violations': 0,
                'fields': {key: int(nominal[key].notna().sum()) for key in QUALITY + MATCH_NUM},
                'known_hand': int(nominal.own_hand.isin(['L', 'R']).sum()),
                'known_type': int(nominal.own_arsenal_type.notna().mul(nominal.own_arsenal_type.ne('unknown')).sum()),
                'own_type_history': int(nominal.match_type_n.gt(0).sum()),
                'own_pair_history': int(nominal.match_pair_n.gt(0).sum()),
                'candidate_live_borrowed': 0, 'readiness': 'unknown'}
    save(f'coverage_{year}.json', coverage)
    print(f'{year}: {len(extra):,} actors, {len(nominal):,} nominal rows; clocks passed', flush=True)


def extras(frame, actors, ids):
    keys = frame[['decision_id']].copy()
    keys['pitcher_id'] = ids.to_numpy()
    add = keys.merge(actors[['decision_id', 'pitcher_id'] + QUALITY + MATCH_NUM + MATCH_CAT],
                     on=['decision_id', 'pitcher_id'], how='left', validate='many_to_one')
    result = m.design(frame)
    for key in QUALITY + MATCH_NUM:
        result[key] = pd.to_numeric(add[key], errors='coerce').to_numpy(float)
    for key in MATCH_CAT:
        result[key] = add[key].astype('string').fillna('unknown').to_numpy(str)
    for key in ['match_type_n', 'match_pair_n', 'match_batter_n', 'own_arsenal_n']:
        result[key] = result[key].clip(upper=200) / 200
    return result


def predict(model, frame):
    # Avoid a dense multi-million-row one-hot prediction allocation.
    return np.concatenate([model.predict(frame.iloc[i:i + 20000]) for i in range(0, len(frame), 20000)])


def train(year):
    print(f'{year}: fixed v1 training sample, Q ablations', flush=True)
    past = pd.concat([pd.read_parquet(m.OUT / f'boundaries_{y}.parquet') for y in range(2021, year)], ignore_index=True)
    past = past[past.anchor_at.ge(pd.Timestamp('2021-07-01', tz='UTC').timestamp())]
    fit, cal = m.partition(past)
    valid = pd.read_parquet(m.OUT / f'boundaries_{year}.parquet')
    assert cal.game_closed_at.max() < valid.anchor_at.min()
    # Only chosen candidates are required for observed training actions.
    pc = pd.concat([pd.read_parquet(m.OUT / f'candidates_{y}.parquet').query('chosen == 1') for y in range(2021, year)], ignore_index=True)
    actors = pd.concat([pd.read_parquet(OUT / f'actors_{y}.parquet') for y in range(2021, year)], ignore_index=True)
    va = pd.read_parquet(OUT / f'actors_{year}.parquet')
    choices = pd.read_parquet(m.OUT / f'choices_{year}.parquet')
    observed = m.observed_actors(past, pc)
    ft = observed[observed.decision_id.isin(fit.decision_id) & observed.endpoint_observed.eq(1)].copy()
    if len(ft) > 100000:
        ft = ft.sample(100000, random_state=m.SEED)
    # Exactly the old training sample, baseline seed/architecture and design.
    ft = extras(ft, actors, ft.actual_actor)
    actual = extras(m.observed_actors(valid, choices), va, valid.actual_actor)
    current = m.actor_frame(valid).assign(action_kind='continue')
    current = extras(current, va, valid.outgoing_pitcher_id)
    panel = pd.read_parquet(OUT / f'panel_{year}.parquet')
    pool_choices = choices[choices.decision_id.isin(panel.decision_id)].copy()
    pool = m.actor_frame(valid, pool_choices).assign(action_kind='pool')
    pool = extras(pool, va, pool.pitcher_id)
    predictions = valid[['decision_id', 'game_pk', 'outgoing_pitcher_id', 'changed', 'pool_member', 'endpoint_observed', 'y_wpa', 'y_re24']].copy()
    report = []
    with threadpool_limits(limits=2):
        for variant in VARIANTS:
            nums = m.NUM + m.ACTOR + (QUALITY if variant != 'base' else []) + (MATCH_NUM if variant == 'matchup' else [])
            cats = m.CAT + ['action_kind'] + (MATCH_CAT if variant == 'matchup' else [])
            for metric in ['wpa', 're24']:
                print(f'{year}/{variant}/{metric}: fit and predict', flush=True)
                if variant == 'base':
                    model = joblib.load(m.OUT / f'outcome_{year}_bounded_{metric}.joblib')
                else:
                    transform = ColumnTransformer([('num', 'passthrough', nums), ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cats)], sparse_threshold=0.)
                    model = make_pipeline(transform, HistGradientBoostingRegressor(max_iter=60, max_leaf_nodes=7, min_samples_leaf=200, l2_regularization=10., learning_rate=.05, early_stopping=False, random_state=m.SEED))
                    model.fit(ft, ft['y_' + metric])
                    joblib.dump(model, OUT / f'Q_{year}_{variant}_{metric}.joblib')
                pa = predict(model, actual)
                predictions[f'{variant}_actual_{metric}'] = pa
                pcurr = predict(model, current)
                predictions[f'{variant}_continue_{metric}'] = pcurr
                pp = predict(model, pool)
                averages = pd.Series(pp * pool_choices.q.to_numpy(), index=pool_choices.decision_id).groupby(level=0).sum()
                predictions[f'{variant}_pool_{metric}'] = valid.decision_id.map(averages)
                known = valid.endpoint_observed.eq(1).to_numpy()
                for scope, mask in [('all_known', known), ('observed_nominal_change', known & valid.changed.eq(1).to_numpy() & valid.pool_member.eq(1).to_numpy()), ('fixed_panel_known', known & valid.decision_id.isin(panel.decision_id).to_numpy())]:
                    report.append({'year': year, 'variant': variant, 'metric': metric, 'scope': scope,
                                   'n': int(mask.sum()), 'mse': float(np.mean((pa[mask] - valid.loc[mask, 'y_' + metric].to_numpy()) ** 2))})
                if variant == 'base':
                    old = pd.read_parquet(m.OUT / f'scored_{year}.parquet', columns=['mu_actual_' + metric])
                    assert np.allclose(pa, old['mu_actual_' + metric], atol=1e-12), 'Baseline reproduction failed'
    predictions.to_parquet(OUT / f'Q_predictions_{year}.parquet', index=False, compression='zstd')
    save(f'Q_fit_{year}.json', {'year': year, 'fit_n': len(ft), 'fit_ids_sha256': __import__('hashlib').sha256('\n'.join(ft.decision_id.astype(str)).encode()).hexdigest(), 'cal_n': len(cal),
                              'last_fit_label': float(fit.game_closed_at.max()), 'first_cal_anchor': float(cal.anchor_at.min()),
                              'last_cal_label': float(cal.game_closed_at.max()), 'first_valid_anchor': float(valid.anchor_at.min()), 'scores': report})
    print(f'{year}: ablations saved; frozen baseline predictions reproduced', flush=True)


def benchmark(frame):
    """Full raw-scale value + missingness benchmark with declared interactions."""
    values = {key: pd.to_numeric(frame[key], errors='coerce').to_numpy(float) for key in m.NUM}
    for key in m.CAT:
        text = frame[key].astype('string').fillna('unknown')
        for level in sorted(text.unique()):
            values[key + '=' + str(level)] = text.eq(level).to_numpy(float)
    for keys in [('base_state', 'outs'), ('state_support', 'pitch_band')]:
        text = frame[list(keys)].astype('string').fillna('unknown').agg('|'.join, axis=1)
        for level in sorted(text.unique()):
            values['x'.join(keys) + '=' + str(level)] = text.eq(level).to_numpy(float)
    values['load_x_block_age'] = frame.load_relative.to_numpy(float) * frame.block_age_minutes.to_numpy(float) / 60
    values['pool_age_x_pitches'] = frame.pool_snapshot_age_minutes.to_numpy(float) * frame.current_pitches.to_numpy(float) / 60
    columns = {}
    for key, val in values.items():
        val = np.where(np.isfinite(val), val, np.nan)
        finite = np.isfinite(val)
        # Impute only for moment calibration, never hide the original missing flag.
        columns[key + ':value'] = np.where(finite, val, np.nanmedian(val) if finite.any() else 0.)
        columns[key + ':missing'] = (~finite).astype(float)
    x = pd.DataFrame(columns)
    action = frame.changed.to_numpy(bool)
    scale = np.sqrt((x.loc[action].var(ddof=0) + x.loc[~action].var(ddof=0)) / 2).to_numpy()
    difference = abs(x.loc[action].mean() - x.loc[~action].mean()).to_numpy()
    keep = (scale > 1e-9) | (difference > 1e-9)
    scale = np.where(scale > 1e-9, scale, 1e-8)
    return x.loc[:, keep], scale[keep]


def entropy_tilt(x, base, target, ridge):
    # Normalized entropy dual. Identical target/scale for both arms.
    logbase = np.log(np.maximum(base, 1e-300))
    def objective(beta):
        logits = logbase + x @ beta
        logz = logsumexp(logits)
        weights = np.exp(logits - logz)
        return logz - target @ beta + ridge * (beta @ beta) / 2, x.T @ weights - target + ridge * beta
    result = minimize(objective, np.zeros(x.shape[1]), jac=True, method='L-BFGS-B', options={'maxiter': 500, 'ftol': 1e-12, 'gtol': 1e-7})
    logits = logbase + x @ result.x
    return np.exp(logits - logsumexp(logits)) * len(x), bool(result.success)


def balance(year, ridge):
    frame = pd.read_parquet(m.OUT / f'evaluation_ledger_{year}.parquet')
    panel = pd.read_parquet(OUT / f'panel_{year}.parquet')
    assert frame.decision_id.tolist() == panel.decision_id.tolist()
    results, ledgers = [], []
    cached_path = OUT / f'weights_{year}_{ridge}.parquet'
    cached = pd.read_parquet(cached_path).set_index('decision_id').calibrated_weight if cached_path.exists() else None
    with threadpool_limits(limits=2):
        for (role, phase), group in frame.groupby(['role', 'phase']):
            a = group.changed.to_numpy(bool)
            data, scale = benchmark(group)
            raw = data.to_numpy(float)
            x = (raw - raw.mean(axis=0)) / scale
            p = group.propensity.to_numpy(float)
            overlap = np.where(a, 1 - p, p)
            target = (np.average(x[a], axis=0, weights=overlap[a]) + np.average(x[~a], axis=0, weights=overlap[~a])) / 2
            calibrated = np.zeros(len(group))
            convergence = []
            if cached is not None:
                calibrated = cached.loc[group.decision_id].to_numpy()
                previous = m.read(OUT / f'balance_{year}_{ridge}.json')
                convergence = [next(z['converged'] for z in previous if z['role'] == role and z['phase'] == phase and z['scheme'] == 'calibrated_overlap')]
            else:
                for mask in [a, ~a]:
                    calibrated[mask], converged = entropy_tilt(x[mask], overlap[mask], target, ridge)
                    convergence.append(converged)
            for scheme, weights in [('ipw', np.where(a, 1 / p, 1 / (1 - p))), ('overlap', overlap), ('calibrated_overlap', calibrated)]:
                delta = (np.average(raw[a], axis=0, weights=weights[a]) - np.average(raw[~a], axis=0, weights=weights[~a])) / scale
                before = (raw[a].mean(axis=0) - raw[~a].mean(axis=0)) / scale
                fields = [{'field': key, 'before': float(v), 'after': float(d)} for key, v, d in zip(data.columns, before, delta)]
                # Also retain the original finite-only value estimands: median
                # imputation + a missing flag must not conceal conditional imbalance.
                observed_values = {key: pd.to_numeric(group[key], errors='coerce').to_numpy(float) for key in m.NUM}
                observed_values['load_x_block_age'] = group.load_relative.to_numpy(float) * group.block_age_minutes.to_numpy(float) / 60
                observed_values['pool_age_x_pitches'] = group.pool_snapshot_age_minutes.to_numpy(float) * group.current_pitches.to_numpy(float) / 60
                for key, value in observed_values.items():
                    finite = np.isfinite(value)
                    left, right = a & finite, ~a & finite
                    if min(left.sum(), right.sum()) < 2:
                        continue
                    sd = np.sqrt((value[left].var() + value[right].var()) / 2)
                    if sd <= 1e-9:
                        if abs(value[left].mean() - value[right].mean()) <= 1e-9:
                            continue
                        sd = 1e-8
                    fields.append({'field': key + ':observed_value',
                                   'before': float((value[left].mean() - value[right].mean()) / sd),
                                   'after': float((np.average(value[left], weights=weights[left]) - np.average(value[right], weights=weights[right])) / sd)})
                fields.sort(key=lambda z: -abs(z['after']))
                arm = []
                for mask in [a, ~a]:
                    w = weights[mask] / weights[mask].mean()
                    arm.append({'n': int(mask.sum()), 'ess': float(w.sum() ** 2 / (w @ w)), 'normalized_max': float(w.max())})
                maximum = abs(fields[0]['after'])
                passed = maximum <= .1 and all(v['ess'] >= 500 and v['normalized_max'] <= 20 for v in arm) and all(convergence)
                results.append({'year': year, 'role': role, 'phase': phase, 'scheme': scheme, 'ridge': ridge,
                                'n': len(group), 'benchmark_n': len(fields), 'max_smd': maximum, 'change': arm[0], 'continue': arm[1],
                                'converged': all(convergence) if scheme == 'calibrated_overlap' else True,
                                'measured_balance_passed': passed, 'top_fields': fields[:8]})
                detail = pd.DataFrame(fields).assign(year=year, role=role, phase=phase, scheme=scheme)
                detail.to_parquet(OUT / f'balance_fields_{year}_{role}_{phase}_{scheme}_{ridge}.parquet', index=False)
            ledgers.append(group[['decision_id']].assign(calibrated_weight=calibrated))
    pd.concat(ledgers).to_parquet(OUT / f'weights_{year}_{ridge}.parquet', index=False)
    save(f'balance_{year}_{ridge}.json', results)
    print(f'{year}/ridge{ridge}: full benchmark balance saved', flush=True)
    return results


def select():
    development = []
    for ridge in [.1, .01, .001]:
        rows = []
        for year in [2022, 2023]:
            rows += balance(year, ridge)
        selected = [r for r in rows if r['scheme'] == 'calibrated_overlap']
        feasible = all(r['converged'] and all(r[a]['ess'] >= 500 and r[a]['normalized_max'] <= 20 for a in ['change', 'continue']) for r in selected)
        development.append({'ridge': ridge, 'feasible': feasible, 'worst_smd': max(r['max_smd'] for r in selected)})
    feasible = [r for r in development if r['feasible']]
    chosen = min(feasible, key=lambda r: r['worst_smd'])['ridge'] if feasible else .1
    scores = [m.read(OUT / f'Q_fit_{year}.json')['scores'] for year in [2022, 2023]]
    means = {v: float(np.mean([next(r['mse'] for r in rows if r['variant'] == v and r['metric'] == 'wpa' and r['scope'] == 'all_known') for rows in scores])) for v in VARIANTS}
    selected = min(means, key=means.get)
    save('selection.json', {'development_years': [2022, 2023], 'ridge_trials': development, 'selected_ridge': chosen,
                          'feasible_weight_candidate': bool(feasible), 'q_development_wpa_mse': means, 'selected_q': selected,
                          'selection2024': False})
    print(f'Development frozen: ridge={chosen}, Q={selected}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'prepare', 'train', 'select', 'balance'])
    parser.add_argument('--year', type=int, choices=range(2021, 2025))
    args = parser.parse_args()
    if args.stage in ['prepare', 'train']:
        globals()[args.stage](args.year)
    elif args.stage == 'balance':
        balance(args.year, m.read(OUT / 'selection.json')['selected_ridge'])
    else:
        globals()[args.stage]()
