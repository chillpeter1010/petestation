"""16.9: forward nominal-pool DR advantage study, preserving A/2025.

The generalized DR contrast accounts for candidate selection and endpoint
observation. Historical entropy weights are never treated as propensities.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
import hashlib

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_revision as r
from scripts import evaluate_decision_formal as ev

m = r.m
ROOT = r.ROOT
OUT = ROOT / 'data/research/decision_advantage_v1'
SEED = 1692026
POOL = ['pool_recent_stuff', 'pool_recent_location', 'pool_recent_velocity',
        'pool_quality_fraction', 'pool_match_nonout', 'pool_match_extra_base',
        'pool_match_fraction', 'pool_same_hand_fraction', 'pool_history_n']
NUM = m.NUM + POOL
CAT = m.CAT
CNUM = m.CHOICE + r.QUALITY + r.MATCH_NUM
CCAT = r.MATCH_CAT
MIN_GAIN = .005


def save(name, value):
    m.old.b.save_json(OUT / name, value)


def write(name, frame):
    frame.to_parquet(OUT / name, index=False, compression='zstd')


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    frozen = {}
    for folder in [m.OUT, r.OUT]:
        manifest = m.read(folder / 'manifest.json')
        for name, sha in manifest['files'].items():
            path = folder / name if folder == m.OUT else ROOT / name
            assert r.digest(path) == sha, path
            frozen[path.relative_to(ROOT).as_posix()] = sha
    for year in [2022, 2023, 2024]:
        for role in ['SP', 'RP']:
            for name in [f'scored_{year}_{role}.parquet', f'model_{year}_{role}_run_hgb_full.joblib']:
                path = m.old.pe.OUT / name
                frozen[path.relative_to(ROOT).as_posix()] = r.digest(path)
    protocol = {
        'version': OUT.name, 'slices': [f'16.9.{i}' for i in range(1, 9)],
        'A': 'Frozen15.5 risk,16.4-7 bounded Q, clocks/splits and16.8 own-actor data; unchanged. A_common replays the same risk under the common support restriction; original all-boundary A alerts retained separately.',
        'estimand': 'At each legal shared index, continue or draw uniformly from the ORIGINAL forward-supported nominal pool(q), then natural historical management to the same half endpoint. Target is original fixed v1 panel, weighted by FORWARD h=e_new*(1-e_new). Single-index trials, not a rewritten full game or long-term bullpen optimum.',
        'population': 'Exact original2022/23/24 ordered support IDs; SP all and RP within-inning short-profile. No deletion by new outcomes/weights. q is frozen v1 uniform supported pool; changed behavior may select outside q. New positivity failures reported, not silently re-filtered.',
        'outcome': 'Existing official all-play half labels including runner/IBB, defense-positive WPA probability and RE24 runs; third-out bases zero. R=endpoint observed, g=P(R|X). No positive-outcome correct-decision label. Unknown stays unknown.',
        'nuisance': 'Forward21H2->22,21H2-22->23,21H2-23->24. Whole-game80/20 fit/cal, spanning games excluded. e four role/phase HGB, m nominal membership, g endpoint observation, each uses original X plus preanchor nominal pool summaries. Fixed HGB60/7leaves/minleaf200/L2=10, past-cal Platt. Enriched conditional candidate softmax uses own histories/hand/matchup, L2=.01,max300, past-cal temperature[.5,3]. Frozen A bounded Q reused, selected before this study.',
        'ratio': 'p0=1-e; pj=e*m*cj; outside=e*(1-m), sum1. w0=I(continue)/(p0*g); w1=I(chosen pool)*qj/(pj*g). phi=mu_q-mu_0+R*(w1-w0)*(Y-mu_actual). Generalized joint-action/observation DR score; requires exchangeability, consistency, positivity and MAR. h used ONCE as target density in fitting/evaluation.16.8 entropy weights only descriptive, never plugged into these probabilities.',
        'B': 'One fixed linear Ridge(alpha=1000) DR-learner per WPA/RE target, original raw predecision X+pool summaries, no A predictions/features from future outcomes. Past-fit median+missing/standardization/one-hot. Weighted by forward h; no primary target clipping. Late-cal intercept shift shrunk n/(n+2000). First B2023 trains on forward2022 pseudo labels; B2024 trains2022/23.2022 is warmup for B, not falsely reported as held-out B evaluation.',
        'C': 'Predeclared single-direction rule fusion, no extra learned stacking/feedback: A_high AND B_tau_wpa>.005. B_only uses B_tau_wpa>.005. A_common/B/C share eligible-point reset, two-adjacent-PA persistence, one/appearance and team2PA cooldown. Pitch/LI same replay. Continuous B is retained alongside rules; no in-sample B score fed back into A.',
        'selection': 'No architecture/hyperparameter search.2023 is development,2024 reused diagnostic,2025 sealed. A/B/C compare matched IDs, endpoint, q,h and replay; Q-delta raw-feature proxy comparator. Pseudo-MSE is NOT individual treatment-effect accuracy. Gate learned score/rule gain vs A separately from predictor fit.',
        'balance': 'Full original NUM/CAT,missing and16.8 interactions plus pool summaries. Inspect forward overlap action balance AND observed continuation correction vs h-target AND observed candidate correction vs h*q target (own histories/hand/matchup). Means/finite-only SMD and flags; ESS>=500, maxSMD<=.1, normalized maximum<=20, e ECE<=.03. Failure keeps diagnostic outputs, does not force entropy calibration until pass.',
        'uncertainty': '200 game x outgoing-pitcher paired multinomial bootstrap, fixed nuisance and B; no full refit uncertainty or individual causal CI. Rare-group n<200 or<30 games suppressed. Predeclared role/phase,innings<=3/load<=1.5/maturity/pool quality, fixed B prediction bins; exploratory marginal intervals, no posthoc subgroup selection.',
        'sensitivity': 'ratio caps10/20/50; replacement-value shifts+-.005/.01 times weighted policy change share, not formal hidden-confounding bounds; nominal stricter rest24h/load72<=40 changed-pool outcome support description only, NOT confirmed readiness.',
        'promotion': {'per_change_signal_min_wpa': MIN_GAIN, 'population_mean_min_wpa': .0005,
                      'requires_positive_DR_interval_both_years': True, 'requires_full_joint_balance': True,
                      'actual_readiness_available': False, 'recommendation_allowed': False},
        'scope': '2021-24 only; B evaluation2023/24. Stop16.9.8, no17/2025. Research work can complete with negative/inconclusive results.',
        'sources': {'DRLearner': 'https://www.pywhy.org/EconML/_autosummary/econml.dr.DRLearner.html', 'OPE': 'https://arxiv.org/abs/1103.4601'},
        'test2025_outcomes_examined': False,
    }
    if (OUT / 'protocol.json').exists():
        assert m.read(OUT / 'protocol.json') == protocol
        assert m.read(OUT / 'frozen_A_manifest.json') == frozen
    else:
        save('protocol.json', protocol)
        save('frozen_A_manifest.json', frozen)
        (OUT / 'initial_builder.py').write_bytes(Path(__file__).read_bytes())
    print(f'16.9 protocol frozen; {len(frozen)} A/source artifacts preserved', flush=True)
    if not (OUT / 'feature_ablation_addendum.json').exists():
        save('feature_ablation_addendum.json', feature_ablation_addendum())


def design(frame):
    x = m.design(frame)
    for key in POOL:
        x[key] = pd.to_numeric(x[key], errors='coerce').astype(float)
    return x


def prepare(year):
    print(f'{year}: shared predecision panel and own-candidate summaries', flush=True)
    f = pd.read_parquet(m.OUT / f'boundaries_{year}.parquet')
    c = pd.read_parquet(m.OUT / f'candidates_{year}.parquet')
    actors = pd.read_parquet(r.OUT / f'actors_{year}.parquet')
    keys = ['decision_id', 'pitcher_id']
    c = c.merge(actors[keys + r.QUALITY + r.MATCH_NUM + r.MATCH_CAT + ['recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at']], on=keys, validate='one_to_one')
    for key in ['recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at']:
        assert (c[key].isna() | c[key].lt(c.anchor_at)).all(), key
    hand = f.set_index('decision_id').pitcher_hand
    c['quality_known'] = c.own_recent_stuff.notna() & c.own_recent_location.notna()
    c['match_known'] = c.match_nonout.notna()
    c['same_hand'] = c.own_hand.eq(c.decision_id.map(hand)).where(c.own_hand.isin(['L', 'R']))
    summary = c.groupby('decision_id').agg(
        pool_recent_stuff=('own_recent_stuff', 'mean'), pool_recent_location=('own_recent_location', 'mean'),
        pool_recent_velocity=('own_recent_velocity', 'mean'), pool_quality_fraction=('quality_known', 'mean'),
        pool_match_nonout=('match_nonout', 'mean'), pool_match_extra_base=('match_extra_base', 'mean'),
        pool_match_fraction=('match_known', 'mean'), pool_same_hand_fraction=('same_hand', 'mean'),
        pool_history_n=('candidate_n', 'mean'))
    f = f.join(summary, on='decision_id')
    # Counts saturate by fixed cap, not a validation-year observed maximum.
    f['pool_history_n'] = f.pool_history_n.clip(upper=200) / 200
    write(f'features_{year}.parquet', f)
    write(f'candidates_{year}.parquet', c)
    save(f'prepare_{year}.json', {'year': year, 'boundaries': len(f), 'candidates': len(c),
                                 'clock_violations': 0, 'candidate_live_borrowed': 0,
                                 'pool_feature_known': {key: int(f[key].notna().sum()) for key in POOL}})
    print(f'{year}: {len(f):,} boundaries, {len(c):,} own options saved', flush=True)


def fit_binary(fit, cal, label):
    if fit[label].nunique() < 2 or cal[label].nunique() < 2:
        return {'constant': float((fit[label].sum() + 1) / (len(fit) + 2))}
    transform = ColumnTransformer([('num', 'passthrough', NUM), ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)])
    model = make_pipeline(transform, HistGradientBoostingClassifier(max_iter=60, max_leaf_nodes=7, min_samples_leaf=200,
                          l2_regularization=10, learning_rate=.05, early_stopping=False, random_state=SEED))
    model.fit(design(fit), fit[label])
    p = np.clip(model.predict_proba(design(cal))[:, 1], 1e-6, 1 - 1e-6)
    platt = LogisticRegression(C=1, max_iter=200).fit(np.log(p / (1 - p))[:, None], cal[label])
    return {'model': model, 'platt': platt}


def predict_binary(bundle, frame):
    if 'constant' in bundle:
        return np.full(len(frame), bundle['constant'])
    p = np.clip(bundle['model'].predict_proba(design(frame))[:, 1], 1e-6, 1 - 1e-6)
    return bundle['platt'].predict_proba(np.log(p / (1 - p))[:, None])[:, 1]


def choice_design(frame):
    x = frame[CNUM + CCAT].copy()
    for key in CNUM:
        x[key] = pd.to_numeric(x[key], errors='coerce').astype(float)
    for key in ['candidate_n', 'match_type_n', 'match_pair_n', 'match_batter_n', 'own_arsenal_n']:
        x[key] = x[key].clip(upper=200) / 200
    for key in CCAT:
        x[key] = x[key].astype('string').fillna('unknown').astype(str)
    return x


def fit_choice(fit, cal):
    transform = ColumnTransformer([
        ('num', make_pipeline(SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True), StandardScaler()), CNUM),
        ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CCAT)])
    x = transform.fit_transform(choice_design(fit))
    y = fit.chosen.to_numpy(float)
    ids = fit.decision_id.to_numpy()
    n = fit.decision_id.nunique()
    def objective(beta):
        p = m.choice_probabilities(x @ beta, ids)
        return -np.log(np.maximum(p[y == 1], 1e-12)).mean() + .005 * (beta @ beta), x.T @ (p - y) / n + .01 * beta
    opt = minimize(objective, np.zeros(x.shape[1]), jac=True, method='L-BFGS-B', options={'maxiter': 300, 'ftol': 1e-9})
    if not opt.success:
        raise RuntimeError(opt.message)
    cx = transform.transform(choice_design(cal))
    cy = cal.chosen.to_numpy(bool)
    temp = minimize_scalar(lambda t: -np.log(np.maximum(m.choice_probabilities(cx @ opt.x / t, cal.decision_id)[cy], 1e-12)).mean(), bounds=(.5, 3), method='bounded')
    return {'transform': transform, 'coef': opt.x, 'temperature': float(temp.x), 'converged': True}


def score_choice(bundle, frame):
    utilities = []
    for start in range(0, len(frame), 20000):
        x = bundle['transform'].transform(choice_design(frame.iloc[start:start + 20000]))
        utilities.append(x @ bundle['coef'] / bundle['temperature'])
    return m.choice_probabilities(np.concatenate(utilities), frame.decision_id)


def nuisance(year):
    print(f'{year}: forward nuisance models', flush=True)
    past = pd.concat([pd.read_parquet(OUT / f'features_{y}.parquet') for y in range(2021, year)], ignore_index=True)
    past = past[past.anchor_at.ge(pd.Timestamp('2021-07-01', tz='UTC').timestamp())]
    fit, cal = m.partition(past)
    valid = pd.read_parquet(OUT / f'features_{year}.parquet')
    assert fit.game_closed_at.max() < cal.anchor_at.min() and cal.game_closed_at.max() < valid.anchor_at.min()
    write(f'nuisance_split_{year}.parquet', pd.concat([x[['decision_id', 'game_pk', 'anchor_at', 'game_closed_at']].assign(partition=name) for name, x in [('fit', fit), ('cal', cal)]]))
    with threadpool_limits(limits=2):
        for role in ['SP', 'RP']:
            for phase in ['within_inning', 'between_innings']:
                print(f'{year}: e {role}/{phase}', flush=True)
                ft = fit[fit.role.eq(role) & fit.phase.eq(phase)]
                ca = cal[cal.role.eq(role) & cal.phase.eq(phase)]
                mask = valid.role.eq(role) & valid.phase.eq(phase)
                bundle = fit_binary(ft, ca, 'changed')
                joblib.dump(bundle, OUT / f'e_{year}_{role}_{phase}.joblib')
                valid.loc[mask, 'e_new'] = predict_binary(bundle, valid[mask])
        for label, output in [('pool_member', 'm_new'), ('endpoint_observed', 'g_new')]:
            print(f'{year}: {label}', flush=True)
            ft = fit[fit.changed.eq(1)] if label == 'pool_member' else fit
            ca = cal[cal.changed.eq(1)] if label == 'pool_member' else cal
            bundle = fit_binary(ft, ca, label)
            joblib.dump(bundle, OUT / f'{output}_{year}.joblib')
            valid[output] = predict_binary(bundle, valid)
        chosen_ids = past.loc[past.changed.eq(1) & past.pool_member.eq(1), 'decision_id']
        parts = []
        for y in range(2021, year):
            part = pd.read_parquet(OUT / f'candidates_{y}.parquet')
            parts.append(part[part.decision_id.isin(chosen_ids)])
        pc = pd.concat(parts, ignore_index=True)
        fc = pc[pc.decision_id.isin(fit.decision_id)]
        cc = pc[pc.decision_id.isin(cal.decision_id)]
        print(f'{year}: enriched conditional choice ({fc.decision_id.nunique():,} fit groups)', flush=True)
        bundle = fit_choice(fc, cc)
        joblib.dump(bundle, OUT / f'choice_{year}.joblib')
        vc = pd.read_parquet(OUT / f'candidates_{year}.parquet')
        vc['c_new'] = score_choice(bundle, vc)
        old = pd.read_parquet(m.OUT / f'choices_{year}.parquet', columns=['decision_id', 'pitcher_id', 'q', 'supported', 'mu_wpa', 'mu_re24'])
        vc = vc.merge(old, on=['decision_id', 'pitcher_id'], validate='one_to_one')
        vc = vc.merge(valid[['decision_id', 'e_new', 'm_new']], on='decision_id', validate='many_to_one')
        counts = vc.groupby('decision_id').size()
        valid.loc[valid.decision_id.map(counts).fillna(0).eq(0), 'm_new'] = 0.
        vc['p_new'] = vc.e_new * vc.m_new * vc.c_new
        sums = vc.groupby('decision_id').c_new.sum()
        assert np.allclose(sums, 1)
        mass = 1 - valid.e_new + valid.e_new * (1 - valid.m_new) + valid.decision_id.map(vc.groupby('decision_id').p_new.sum()).fillna(0)
        assert np.allclose(mass, 1)
    write(f'nuisance_{year}.parquet', valid)
    write(f'choice_scores_{year}.parquet', vc)
    save(f'nuisance_{year}.json', {'year': year, 'fit_n': len(fit), 'cal_n': len(cal),
                                  'fit_last_label': float(fit.game_closed_at.max()), 'cal_first_anchor': float(cal.anchor_at.min()),
                                  'cal_last_label': float(cal.game_closed_at.max()), 'validation_first_anchor': float(valid.anchor_at.min()),
                                  'choice_fit_groups': int(fc.decision_id.nunique()), 'joint_mass_max_error': float(abs(mass - 1).max()), 'fits': 7})
    print(f'{year}: seven nuisance fits and joint mass saved', flush=True)


def dr_score(truth, actual_mu, pool_mu, continue_mu, w1, w0, observed):
    residual = np.where(observed, np.nan_to_num(truth) - actual_mu, 0.)
    return pool_mu - continue_mu + (w1 - w0) * residual


def build_scores(year):
    print(f'{year}: generalized joint/observation DR labels', flush=True)
    f = pd.read_parquet(OUT / f'nuisance_{year}.parquet')
    vc = pd.read_parquet(OUT / f'choice_scores_{year}.parquet')
    original = pd.read_parquet(m.OUT / f'scored_{year}.parquet')
    mu_keys = [f'mu_{kind}_{metric}' for kind in ['actual', 'continue', 'pool'] for metric in ['wpa', 're24']]
    f = f.merge(original[['decision_id'] + mu_keys], on='decision_id', validate='one_to_one')
    chosen = vc[vc.chosen.eq(1)].set_index('decision_id')
    qchosen = f.decision_id.map(chosen.q).fillna(0).to_numpy()
    pchosen = f.decision_id.map(chosen.p_new).to_numpy()
    f['actual_joint_new'] = np.where(f.changed.eq(0), 1 - f.e_new,
                                    np.where(f.pool_member.eq(1), pchosen, f.e_new * (1 - f.m_new)))
    assert np.isfinite(f.actual_joint_new).all() and f.actual_joint_new.gt(0).all()
    f['w0'] = np.where(f.changed.eq(0), 1 / np.maximum(1 - f.e_new, 1e-12), 0.) / np.maximum(f.g_new, 1e-12)
    f['w1'] = np.where(f.changed.eq(1), qchosen / np.maximum(f.actual_joint_new, 1e-12), 0.) / np.maximum(f.g_new, 1e-12)
    f['h'] = f.e_new * (1 - f.e_new)
    f['label_available_at'] = f.game_closed_at
    # Explicit outside mean permits a compatible modeled historical-policy comparator.
    with threadpool_limits(limits=2):
        outside = f.copy()
        outside[m.ACTOR] = np.nan
        outside['action_kind'] = 'outside'
        for metric in ['wpa', 're24']:
            bundle = joblib.load(m.OUT / f'outcome_{year}_bounded_{metric}.joblib')
            outside_mu = r.predict(bundle, m.design(outside))
            expected_pool = pd.Series((vc.c_new * vc['mu_' + metric]).to_numpy(), index=vc.decision_id).groupby(level=0).sum()
            f['mu_behavior_' + metric] = (1 - f.e_new) * f['mu_continue_' + metric] + f.e_new * (
                f.m_new * f.decision_id.map(expected_pool).fillna(0) + (1 - f.m_new) * outside_mu)
            f['phi_' + metric] = dr_score(f['y_' + metric].to_numpy(), f['mu_actual_' + metric].to_numpy(),
                f['mu_pool_' + metric].to_numpy(), f['mu_continue_' + metric].to_numpy(),
                f.w1.to_numpy(), f.w0.to_numpy(), f.endpoint_observed.eq(1).to_numpy())
    # Copy original risk predictions; their outcomes are never features of B.
    parts = []
    for role in ['SP', 'RP']:
        part = pd.read_parquet(m.old.pe.OUT / f'scored_{year}_{role}.parquet', columns=['decision_id', 'hgb_full_run'])
        bundle = joblib.load(m.old.pe.OUT / f'model_{year}_{role}_run_hgb_full.joblib')
        part['risk_threshold'] = bundle['warning_threshold']
        parts.append(part)
    f = f.merge(pd.concat(parts), on='decision_id', validate='one_to_one')
    panel_ids = pd.read_parquet(r.OUT / f'panel_{year}.parquet').decision_id
    f['study_support'] = f.decision_id.isin(panel_ids)
    original_alerts = pd.read_parquet(m.OUT / f'policy_ledger_{year}.parquet', columns=['decision_id', 'alert_risk'])
    f = f.merge(original_alerts.rename(columns={'alert_risk': 'A_original_alert'}), on='decision_id', validate='one_to_one')
    write(f'dr_all_{year}.parquet', f)
    panel = f.set_index('decision_id').loc[panel_ids].reset_index()
    assert panel.decision_id.tolist() == panel_ids.tolist()
    assert np.isfinite(panel[['h', 'phi_wpa', 'phi_re24']]).all().all()
    write(f'dr_panel_{year}.parquet', panel)
    save(f'dr_{year}.json', {'year': year, 'n': len(panel), 'observed': int(panel.endpoint_observed.sum()),
                           'target_h_sum': float(panel.h.sum()), 'unknown_retained': int(panel.endpoint_observed.eq(0).sum()),
                           'phi_range_wpa': [float(panel.phi_wpa.min()), float(panel.phi_wpa.max())],
                           'candidate_q_min_joint': float(vc.loc[vc.q.gt(0), 'p_new'].min()),
                           'label_last_available': float(panel.label_available_at.max())})
    print(f'{year}: {len(panel):,} fixed-panel DR rows, unknowns retained', flush=True)


def weighted_interval(frame, values, weights, reps=200):
    values, weights = np.asarray(values, float), np.asarray(weights, float)
    rng = np.random.default_rng(SEED)
    gi, games = pd.factorize(frame.game_pk)
    pi, pitchers = pd.factorize(frame.outgoing_pitcher_id)
    samples = []
    for _ in range(reps):
        w = weights * rng.multinomial(len(games), np.full(len(games), 1 / len(games)))[gi] * rng.multinomial(len(pitchers), np.full(len(pitchers), 1 / len(pitchers)))[pi]
        if w.sum() > 0:
            samples.append(float(np.average(values, weights=w)))
    return {'mean': float(np.average(values, weights=weights)),
            'interval95': np.quantile(samples, [.025, .975]).tolist(), 'n': len(frame),
            'games': len(games), 'pitchers': len(pitchers)}


def fit_B(year):
    assert year in [2023, 2024]
    print(f'{year}: Ridge DR-learner B using earlier forward scores', flush=True)
    past = pd.concat([pd.read_parquet(OUT / f'dr_panel_{y}.parquet') for y in range(2022, year)], ignore_index=True)
    fit, cal = m.partition(past)
    valid = pd.read_parquet(OUT / f'dr_all_{year}.parquet')
    assert fit.label_available_at.max() < cal.anchor_at.min()
    assert cal.label_available_at.max() < valid.anchor_at.min()
    write(f'B_split_{year}.parquet', pd.concat([g[['decision_id', 'game_pk', 'anchor_at', 'label_available_at']].assign(partition=name) for name, g in [('fit', fit), ('cal', cal)]]))
    reports = []
    with threadpool_limits(limits=2):
        for metric in ['wpa', 're24']:
            transform = ColumnTransformer([
                ('num', make_pipeline(SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True), StandardScaler()), NUM),
                ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)])
            model = make_pipeline(transform, Ridge(alpha=1000))
            # Normalize h to mean1 so fixed alpha has stable interpretation.
            model.fit(design(fit), fit['phi_' + metric], ridge__sample_weight=fit.h.to_numpy() / fit.h.mean())
            cpred = model.predict(design(cal))
            shift = float(np.average(cal['phi_' + metric] - cpred, weights=cal.h)) * len(cal) / (len(cal) + 2000)
            valid['B_' + metric] = model.predict(design(valid)) + shift
            joblib.dump({'model': model, 'shift': shift, 'training_cutoff': float(cal.label_available_at.max())}, OUT / f'B_{year}_{metric}.joblib')
            names = model[0].get_feature_names_out()
            coef = model[1].coef_
            top = np.argsort(-abs(coef))[:10]
            reports.append({'metric': metric, 'calibration_shift': shift,
                            'coefficients': [{'feature': str(names[i]), 'coefficient': float(coef[i])} for i in top]})
    valid['B_training_cutoff'] = float(cal.label_available_at.max())
    valid['B_version'] = OUT.name
    write(f'B_scored_{year}.parquet', valid)
    save(f'B_fit_{year}.json', {'year': year, 'fit_n': len(fit), 'cal_n': len(cal), 'fit_last_label': float(fit.label_available_at.max()),
                             'cal_first_anchor': float(cal.anchor_at.min()), 'cal_last_label': float(cal.label_available_at.max()),
                             'validation_first_anchor': float(valid.anchor_at.min()), 'feature_columns': NUM + CAT,
                             'forbidden_A_predictions_in_features': False, 'models': reports, 'fits': 2})
    print(f'{year}: B WPA/RE24 saved; cutoff strictly before evaluation', flush=True)


def feature_ablation_addendum():
    return {
        'reason': '16.9.6 explicitly planned original-feature ablation. Q-only differs in objective and cannot isolate feature gain; add same DR/split/Ridge/h core companion. No new selection, threshold, hyperparameter or2024 tuning.',
        'core_numeric': m.NUM, 'full_numeric': NUM, 'categorical': CAT,
        'primary_B_changed': False, 'alpha': 1000, 'test2025_outcomes_examined': False}


def fit_core(year):
    """Planned16.9.6 feature-only ablation, same splits/DR labels/alpha as B."""
    print(f'{year}: same-target original-feature B ablation', flush=True)
    assert m.read(OUT / 'feature_ablation_addendum.json') == feature_ablation_addendum()
    past = pd.concat([pd.read_parquet(OUT / f'dr_panel_{y}.parquet') for y in range(2022, year)], ignore_index=True)
    fit, cal = m.partition(past)
    valid = pd.read_parquet(OUT / f'B_scored_{year}.parquet')
    records = []
    with threadpool_limits(limits=2):
        for metric in ['wpa', 're24']:
            transform = ColumnTransformer([
                ('num', make_pipeline(SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True), StandardScaler()), m.NUM),
                ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)])
            model = make_pipeline(transform, Ridge(alpha=1000))
            model.fit(design(fit), fit['phi_' + metric], ridge__sample_weight=fit.h.to_numpy() / fit.h.mean())
            shift = float(np.average(cal['phi_' + metric] - model.predict(design(cal)), weights=cal.h)) * len(cal) / (len(cal) + 2000)
            valid['B_core_' + metric] = model.predict(design(valid)) + shift
            joblib.dump({'model': model, 'shift': shift, 'training_cutoff': float(cal.label_available_at.max())}, OUT / f'B_core_{year}_{metric}.joblib')
            records.append({'metric': metric, 'calibration_shift': shift})
    write(f'B_scored_{year}.parquet', valid)
    save(f'B_core_fit_{year}.json', {'year': year, 'fit_n': len(fit), 'cal_n': len(cal), 'features': m.NUM + CAT,
                                   'training_cutoff': float(cal.label_available_at.max()), 'fits': 2, 'models': records})
    print(f'{year}: core ablation saved; original B columns unchanged', flush=True)


def replay_scores(frame, score, threshold):
    thin = frame[['decision_id', 'game_pk', 'team_id', 'appearance_id', 'role', 'inning', 'half', 'anchor_at', 'seen_pa_count']].copy()
    thin['risk'] = np.where(frame.study_support, score, np.nan)
    thin['threshold'] = threshold
    replay = m.old.replay_frame(thin).set_index('decision_id')
    return frame.decision_id.map(replay.emitted).to_numpy(bool)


def policy_replay(year):
    frame = pd.read_parquet(OUT / f'B_scored_{year}.parquet')
    pool_counts = pd.read_parquet(m.OUT / f'scored_{year}.parquet', columns=['decision_id', 'supported_pool_n'])
    frame = frame.merge(pool_counts, on='decision_id', validate='one_to_one')
    print(f'{year}: common-support A/B/C and comparator replay', flush=True)
    high_A = frame.hgb_full_run.ge(frame.risk_threshold).to_numpy()
    high_B = frame.B_wpa.gt(MIN_GAIN).to_numpy()
    frame['A'] = replay_scores(frame, frame.hgb_full_run, frame.risk_threshold)
    frame['B'] = replay_scores(frame, high_B.astype(float), .5)
    frame['B_core'] = replay_scores(frame, frame.B_core_wpa.gt(MIN_GAIN).astype(float), .5)
    frame['C'] = replay_scores(frame, (high_A & high_B).astype(float), .5)
    # Raw-feature/Q baseline: detects whether a novel DR learner helps vs old Q.
    frame['Q_only'] = replay_scores(frame, (frame.mu_pool_wpa - frame.mu_continue_wpa).gt(MIN_GAIN).astype(float), .5)
    limits = {row['role']: row for row in m.read(m.OUT / f'thresholds_{year}.json')}
    for policy, score in [('pitch', frame.current_pitches), ('li', frame.li_proxy)]:
        threshold = frame.role.map({role: limit[policy] for role, limit in limits.items()})
        frame[policy] = replay_scores(frame, score, threshold)
    # Actual readiness remains unknown even if a hypothetical advantage is positive.
    frame['research_value_state'] = np.where(~frame.study_support, 'unsupported', np.where(high_B, 'model_advantage_above_threshold', 'no_model_advantage_above_threshold'))
    frame['decision_state'] = 'unknown_readiness_or_unvalidated_benefit'
    frame['recommendation_allowed'] = False
    write(f'shadow_all_{year}.parquet', frame)
    ids = pd.read_parquet(r.OUT / f'panel_{year}.parquet').decision_id
    write(f'shadow_panel_{year}.parquet', frame.set_index('decision_id').loc[ids].reset_index())
    print(f'{year}: A={int(frame.A.sum())}, B={int(frame.B.sum())}, C={int(frame.C.sum())}; operational recommendations=0', flush=True)


def weight_summary(weights):
    w = np.asarray(weights, float)
    w = w[w > 0]
    if not len(w):
        return {'n': 0, 'ess': 0., 'normalized_max': None}
    return {'n': len(w), 'ess': float(w.sum() ** 2 / (w @ w)), 'normalized_max': float(w.max() / w.mean())}


def compare_balance(observed, target, ow, tw, nums, cats):
    """Observed weighted arm vs explicitly named target; retain missing/finite values."""
    fields = []
    pairs = []
    for key in nums:
        left = pd.to_numeric(observed[key], errors='coerce').to_numpy(float)
        right = pd.to_numeric(target[key], errors='coerce').to_numpy(float)
        pairs += [(key + ':observed_value', left, right),
                  (key + ':missing', (~np.isfinite(left)).astype(float), (~np.isfinite(right)).astype(float))]
    for key in cats:
        left = observed[key].astype('string').fillna('unknown')
        right = target[key].astype('string').fillna('unknown')
        for level in sorted(set(left) | set(right)):
            pairs.append((key + '=' + str(level), left.eq(level).to_numpy(float), right.eq(level).to_numpy(float)))
    ow, tw = np.asarray(ow, float), np.asarray(tw, float)
    uncheckable = []
    for key, left, right in pairs:
        lm, rm = np.isfinite(left) & (ow > 0), np.isfinite(right) & (tw > 0)
        if min(lm.sum(), rm.sum()) < 2:
            uncheckable.append(key)
            continue
        # Raw within-distribution scale, not a favorable weight-dependent denominator.
        sd = np.sqrt((left[lm].var() + right[rm].var()) / 2)
        before = left[lm].mean() - np.average(right[rm], weights=tw[rm])
        after = np.average(left[lm], weights=ow[lm]) - np.average(right[rm], weights=tw[rm])
        if sd <= 1e-9:
            if max(abs(before), abs(after)) <= 1e-9:
                continue
            sd = 1e-8
        fields.append({'field': key, 'before': float(before / sd), 'after': float(after / sd)})
    fields.sort(key=lambda z: -abs(z['after']))
    maximum = abs(fields[0]['after']) if fields else None
    ws = weight_summary(ow)
    return {'max_smd': maximum, 'observed': ws, 'target_weighted_rows': weight_summary(tw),
            'fields_n': len(fields), 'uncheckable': uncheckable,
            'passed': bool(maximum is not None and maximum <= .1 and ws['ess'] >= 500 and ws['normalized_max'] <= 20),
            'top_fields': fields[:8]}, fields


def balance_review(year, group, choices):
    group = group.copy()
    group['load_x_block_age'] = group.load_relative * group.block_age_minutes / 60
    group['pool_age_x_pitches'] = group.pool_snapshot_age_minutes * group.current_pitches / 60
    group['bases_x_outs'] = group.base_state.astype(str) + '|' + group.outs.astype(str)
    group['maturity_x_pitchband'] = group.state_support.astype(str) + '|' + group.pitch_band.astype(str)
    nums = NUM + ['load_x_block_age', 'pool_age_x_pitches']
    cats = CAT + ['bases_x_outs', 'maturity_x_pitchband']
    results = []
    for (role, phase), g in group.groupby(['role', 'phase']):
        a = g.changed.eq(1)
        report, fields = compare_balance(g[a], g[~a], 1 - g.loc[a, 'e_new'], g.loc[~a, 'e_new'], nums, cats)
        report['target_arm_ess_passed'] = report['target_weighted_rows']['ess'] >= 500
        report['passed'] = report['passed'] and report['target_arm_ess_passed'] and report['target_weighted_rows']['normalized_max'] <= 20
        report.update(kind='action_overlap', role=role, phase=phase)
        results.append(report)
        write(f'balance_fields_{year}_{role}_{phase}_action.parquet', pd.DataFrame(fields))
        control = g[g.changed.eq(0) & g.endpoint_observed.eq(1)]
        report, fields = compare_balance(control, g, control.h * control.w0, g.h, nums, cats)
        report.update(kind='observed_continue_vs_target_h', role=role, phase=phase)
        results.append(report)
        write(f'balance_fields_{year}_{role}_{phase}_continue.parquet', pd.DataFrame(fields))
        raw = choices[choices.decision_id.isin(g.decision_id)]
        columns = ['decision_id', 'pitcher_id', 'chosen', 'q'] + CNUM + CCAT
        pool = raw[columns].merge(g[['decision_id'] + nums + cats + ['h', 'w1', 'endpoint_observed']], on='decision_id', validate='many_to_one')
        target = pool[pool.q.gt(0)]
        observed = pool[pool.chosen.eq(1) & pool.endpoint_observed.eq(1) & pool.q.gt(0)]
        report, fields = compare_balance(observed, target, observed.h * observed.w1, target.h * target.q,
                                         list(dict.fromkeys(nums + CNUM)), cats + CCAT)
        report.update(kind='observed_candidate_vs_target_hq', role=role, phase=phase)
        results.append(report)
        write(f'balance_fields_{year}_{role}_{phase}_candidate.parquet', pd.DataFrame(fields))
    return results


def estimate_interval(frame, arrays):
    rng = np.random.default_rng(SEED)
    gi, games = pd.factorize(frame.game_pk)
    pi, pitchers = pd.factorize(frame.outgoing_pitcher_id)
    samples = {key: [] for key in ['direct', 'SNIPS', 'DR']}
    for _ in range(200):
        w = frame.h.to_numpy() * rng.multinomial(len(games), np.full(len(games), 1 / len(games)))[gi] * rng.multinomial(len(pitchers), np.full(len(pitchers), 1 / len(pitchers)))[pi]
        if w.sum() == 0:
            continue
        for key, value in ev.estimators(*arrays, weights=w).items():
            if value is not None:
                samples[key].append(value)
    return {key: np.quantile(values, [.025, .975]).tolist() if values else None for key, values in samples.items()}


def policy_arrays(group, pi, metric, behavior=False, mu_pool=None, w1=None):
    current = group['mu_continue_' + metric].to_numpy()
    if behavior:
        mu = group['mu_behavior_' + metric].to_numpy()
        ratio = 1 / group.g_new.to_numpy()
    else:
        pool = group['mu_pool_' + metric].to_numpy() if mu_pool is None else np.asarray(mu_pool)
        treated = group.w1.to_numpy() if w1 is None else np.asarray(w1)
        mu = current + pi * (pool - current)
        ratio = (1 - pi) * group.w0.to_numpy() + pi * treated
    return (group['y_' + metric].to_numpy(), group['mu_actual_' + metric].to_numpy(), mu, current,
            ratio, group.w0.to_numpy(), group.endpoint_observed.eq(1).to_numpy())


def evaluate(year):
    print(f'{year}: common-target balance and policy evaluation', flush=True)
    g = pd.read_parquet(OUT / f'shadow_panel_{year}.parquet')
    vc = pd.read_parquet(OUT / f'choice_scores_{year}.parquet')
    balances = balance_review(year, g, vc)
    ece = m.balance.old.binary_metrics(g.changed.to_numpy(int), g.e_new.to_numpy(), float(g.changed.mean()))['ece']
    print(f'{year}: full action/observation/candidate balance complete', flush=True)
    values, contrasts = [], []
    for policy in ['A', 'B', 'C', 'B_core', 'Q_only', 'pitch', 'li', 'historical_behavior']:
        print(f'{year}: {policy} Direct/SNIPS/DR', flush=True)
        behavior = policy == 'historical_behavior'
        pi = None if behavior else g[policy].to_numpy(float)
        for metric in ['wpa', 're24']:
            arrays = policy_arrays(g, pi, metric, behavior=behavior)
            point = ev.estimators(*arrays, weights=g.h)
            values.append({'policy': policy, 'metric': metric, 'n': len(g), 'change_points': None if behavior else int(pi.sum()),
                           'weighted_change_fraction': None if behavior else float(np.average(pi, weights=g.h)),
                           'estimates': point, 'intervals95': estimate_interval(g, arrays),
                           'policy_weights': weight_summary(g.h.to_numpy() * arrays[4] * arrays[6]),
                           'continue_weights': weight_summary(g.h.to_numpy() * arrays[5] * arrays[6]),
                           'caps': [{'cap': cap, **ev.estimators(*arrays, cap=cap, weights=g.h)} for cap in [10, 20, 50]],
                           'replacement_value_shifts': [] if behavior or metric != 'wpa' else [
                               {'shift': shift, 'DR': point['DR'] + shift * float(np.average(pi, weights=g.h))} for shift in [-.01, -.005, .005, .01]]})
    for policy in ['B', 'C']:
        for metric in ['wpa', 're24']:
            arr = list(policy_arrays(g, g[policy].to_numpy(float), metric))
            baseline = policy_arrays(g, g.A.to_numpy(float), metric)
            arr[3], arr[5] = baseline[2], baseline[4]
            contrasts.append({'comparison': policy + '_minus_A', 'metric': metric,
                              'estimates': ev.estimators(*arr, weights=g.h), 'intervals95': estimate_interval(g, arr)})
    for metric in ['wpa', 're24']:
        arr = list(policy_arrays(g, g.B.to_numpy(float), metric))
        baseline = policy_arrays(g, g.B_core.to_numpy(float), metric)
        arr[3], arr[5] = baseline[2], baseline[4]
        contrasts.append({'comparison': 'B_minus_B_core', 'metric': metric,
                          'estimates': ev.estimators(*arr, weights=g.h), 'intervals95': estimate_interval(g, arr)})
    for policy in ['A', 'B', 'C']:
        for metric in ['wpa', 're24']:
            arr = list(policy_arrays(g, g[policy].to_numpy(float), metric))
            baseline = policy_arrays(g, None, metric, behavior=True)
            arr[3], arr[5] = baseline[2], baseline[4]
            contrasts.append({'comparison': policy + '_minus_historical_behavior', 'metric': metric,
                              'estimates': ev.estimators(*arr, weights=g.h), 'intervals95': estimate_interval(g, arr)})
    predictions = []
    for metric in ['wpa', 're24']:
        phi = g['phi_' + metric].to_numpy()
        base = g['mu_pool_' + metric].to_numpy() - g['mu_continue_' + metric].to_numpy()
        pred = g['B_' + metric].to_numpy()
        delta = (phi - pred) ** 2 - (phi - base) ** 2
        core = g['B_core_' + metric].to_numpy()
        predictions.append({'metric': metric, 'B_pseudo_mse': float(np.average((phi - pred) ** 2, weights=g.h)),
                            'Q_pseudo_mse': float(np.average((phi - base) ** 2, weights=g.h)),
                            'B_core_pseudo_mse': float(np.average((phi - core) ** 2, weights=g.h)),
                            'feature_only_delta': weighted_interval(g, (phi - pred) ** 2 - (phi - core) ** 2, g.h),
                            'paired_delta': weighted_interval(g, delta, g.h),
                            'interpretation': 'noisy forward DR-score loss, not individual effect accuracy'})
    groups = []
    strata = {
        'role_phase': g.role.astype(str) + '/' + g.phase.astype(str),
        'early': np.where(g.inning.le(3), 'innings1_3', 'innings4_plus'),
        'load': np.where(g.load_relative.isna(), 'unknown', np.where(g.load_relative.le(1.5), 'relative_load_le1.5', 'relative_load_gt1.5')),
        'maturity': g.state_support,
        'pool_quality': np.where(g.pool_quality_fraction.ge(.8), 'quality_coverage_ge80pct', 'quality_coverage_lt80pct_or_unknown'),
        'prediction_bin': np.where(g.B_wpa.lt(0), 'B_negative', np.where(g.B_wpa.gt(MIN_GAIN), 'B_above.005', 'B_0_to.005'))}
    for name, levels in strata.items():
        for level in sorted(set(levels)):
            mask = np.asarray(levels) == level
            part = g[mask]
            supported = len(part) >= 200 and part.game_pk.nunique() >= 30
            groups.append({'stratum': name, 'level': str(level), 'n': len(part), 'supported': supported,
                           'predicted_wpa': float(np.average(part.B_wpa, weights=part.h)),
                           'DR_score_wpa': weighted_interval(part, part.phi_wpa, part.h) if supported else None})
    strict = vc[vc.decision_id.isin(g.decision_id) & vc.q.gt(0) & vc.candidate_rest.ge(24) & vc.candidate_load3.le(40)].copy()
    count = strict.groupby('decision_id').size()
    strict['qs'] = 1 / strict.decision_id.map(count)
    chosen_q = strict[strict.chosen.eq(1)].set_index('decision_id').qs
    w1 = g.decision_id.map(chosen_q).fillna(0).to_numpy() / np.maximum(g.actual_joint_new, 1e-12) / np.maximum(g.g_new, 1e-12)
    strict_values = []
    for policy in ['A', 'B', 'C']:
        pi = g[policy].to_numpy(float) * g.decision_id.map(count).fillna(0).ge(2).to_numpy()
        for metric in ['wpa', 're24']:
            mus = pd.Series((strict.qs * strict['mu_' + metric]).to_numpy(), index=strict.decision_id).groupby(level=0).sum()
            mu = g.decision_id.map(mus).fillna(g['mu_continue_' + metric]).to_numpy()
            arrays = policy_arrays(g, pi, metric, mu_pool=mu, w1=w1)
            strict_values.append({'policy': policy, 'metric': metric, 'change_points': int(pi.sum()),
                                  'estimates': ev.estimators(*arrays, weights=g.h)})
    summary = {'year': year, 'n': len(g), 'games': int(g.game_pk.nunique()), 'observed': int(g.endpoint_observed.sum()),
               'balance': balances, 'action_ece': ece, 'full_joint_balance_passed': all(x['passed'] for x in balances) and ece <= .03,
               'values': values, 'contrasts': contrasts, 'prediction_comparison': predictions, 'groups': groups,
               'strict_rest_load': {'supported_cases': int(g.decision_id.map(count).fillna(0).ge(2).sum()), 'values': strict_values,
                                    'note': 'rest>=24h/load72<=40, >=2 original q options; same h/predictions, modified target q, fallback continue; no confirmed readiness'},
               'readiness_unknown': len(g), 'recommendations': 0, 'nuisance_refit_in_bootstrap': False,
               'test2025_outcomes_examined': False}
    save(f'evaluation_{year}.json', summary)
    print(f'{year}: complete, full joint balance={summary["full_joint_balance_passed"]}', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'prepare', 'nuisance', 'build_scores', 'fit_B', 'fit_core', 'policy_replay', 'evaluate'])
    parser.add_argument('--year', type=int, choices=range(2021, 2025))
    args = parser.parse_args()
    if args.stage == 'freeze':
        freeze()
    else:
        assert (OUT / 'protocol.json').exists()
        globals()[args.stage](args.year)


if __name__ == '__main__':
    main()
