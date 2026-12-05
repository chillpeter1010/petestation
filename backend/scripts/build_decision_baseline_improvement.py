"""16.10: factual baseline reconciliation and limited D-policy deviations.

Uses frozen forward predictions only; no new2024 selection or2025 outcomes.
This is a bounded baseline-mixture research policy, not a SPIBB guarantee.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_advantage as a

ROOT = a.ROOT
OUT = ROOT / 'data/research/decision_baseline_improvement_v1'
MIX = .25
MARGIN = .005
CELL = ['role', 'phase', 'outs', 'base_state']


def save(name, value):
    a.m.old.b.save_json(OUT / name, value)


def write(name, frame):
    frame.to_parquet(OUT / name, index=False, compression='zstd')


def protocol():
    return {
        'version': OUT.name, 'slices': [f'16.10.{i}' for i in range(1, 5)],
        'objective': 'Primary: incremental defense WPA vs historical managerial behavior on SAME fixed panel/h/half horizon. RE24 companion. Actual plays valued by the SAME frozen research WE/RE, not externally supplied official WPA or season wins.',
        'population': 'Original ordered2023/24 panels, forward h=e*(1-e), reconstructed from predecision old past_cell/e/g/supported_pool and role rules; historical legal cohort still restricts applicability. No Y/R/action-based current-year filtering.',
        'baseline': 'Publish h-weighted observed-only factual mean, observation HT and normalized factual means, model-direct historical mean, model-augmented historical mean. Retain their bridge rather than calling all of them actual performance.',
        'paired_formula': 'Delta_DR=E_h[(mu_pi-mu_ref)+R*(ratio_pi/g-1/g)*(Y-mu_actual)]. Paired Direct model contrast and SNIPS to actual normalized observation-weighted Y. Anchored policy value=factual normalized baseline+Delta_DR, explicitly assumption-dependent. Full unanchored DR-minus-factual-HT=Delta_DR+bridge, bridge=E_h[mu_ref-R/g*mu_actual]. No-override MUST produce exact paired zero; bridge must be separately tested.',
        'D': 'One fixed bidirectional bounded baseline mixture. pi_D=(1-lambda*z)*estimated_forward_historical_policy+lambda*z*target, lambda=.25. z marks supported, persistent one/appearance intervention. Positive B>.005 targets supported candidate pool; negative B<-.005 targets continue. No intervention preserves estimated historical policy probabilities, not the actual future logged action. B only screens; it was trained on original uniform q and is NOT a forecast for this new q_D.',
        'candidate_support': 'Subset of original q>0 options, own PA n>=100, c>=.02, joint p>=.01, rest>=24h,load72<=40, known L/R hand,snapshot age<=86400s. q_D proportional to frozen c over subset, >=2 and c-mass>=.5 and e*m*c-mass>=.05. This bounds pool target/behavior ratio<=20 without treating a cap as a probability. Unknown actual warmup/medical remain unknown.',
        'context_support': 'Past forward panels2022..year-1 coarsened role/phase/outs/bases cells with>=30 EACH action; support learning uses no outcome. Current e in[.1,.9],g>=.8,lookback complete,B cutoff<anchor. Both directions require these; pool direction also candidate support. Two adjacent SAME-direction PA boundaries, same appearance/half, one intervention/appearance, team2PA cooldown, unsupported/gap resets.',
        'selection': 'No D hyperparameter/model search. Rule and all gates fixed before new D outcomes;2023 development,2024 previously exposed diagnostic,2025 sealed. A/B/C/Q/pitch/LI frozen comparisons on same panel; changes in q are part of policy, not population change.',
        'support_review': 'Evaluate ONLY active D-deviation distributions: observed reference vs h*z, observed continue target vs h*z, observed candidate target vs h*z*q_D. Same raw features/missingness plus own candidate covariates. No pretending baseline-fallback cases provide intervention ESS.',
        'uncertainty': '200 paired game x outgoing-pitcher multinomial bootstrap, fixed frozen nuisance/B; marginal95 and bridge90. No individual or full-refit guarantee. Ratio caps10/20/50 and adverse target value-.005/.01 times E_h[lambda*z]; nominal rest/load is proxy only. Lambda shrinkage alone cannot make an inconclusive interval significant.',
        'entry17_gates': {
            'scope': 'Only restricted nominal-pool research holdout; original confirmed-readiness product strategy is a separate gate.',
            'same_rule_no2025_tuning': True, 'zero_override_identity': True,
            'max_smd': .1, 'minimum_active_arm_ESS': 500, 'max_normalized_weight': 20,
            'bridge90_equivalence_margin_wpa': .0005,
            'mean_wpa_gain_vs_history_min': .0005,
            'DR95_lower_positive_both_years': True,
            'Direct_and_SNIPS_nonnegative_both_years': True,
            'caps_and_adverse005_nonnegative': True,
            'interpretation': 'Frozen screening gates, not statistical laws. Passing permits planning one nominal research2025 test, never means already won or permits recommendations. Unknown readiness forbids production, not all hypothetical research.'},
        'stop': '16.10.4; no17 execution, no2025 outcomes, no production promotion',
        'references': ['https://proceedings.mlr.press/v97/laroche19a.html', 'https://proceedings.mlr.press/v37/thomas15.html'],
        'test2025_outcomes_examined': False,
    }


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    frozen = a.m.read(a.OUT / 'manifest.json')['files']
    for name, sha in frozen.items():
        assert a.r.digest(ROOT / name) == sha, name
    if (OUT / 'protocol.json').exists():
        assert a.m.read(OUT / 'protocol.json') == protocol()
    else:
        save('protocol.json', protocol())
        save('frozen_16_9_manifest.json', frozen)
        (OUT / 'initial_builder.py').write_bytes(Path(__file__).read_bytes())
    print(f'16.10 protocol frozen, {len(frozen)} study artifacts preserved', flush=True)


def context_keys(frame):
    return frame[CELL].astype('string').fillna('unknown').agg('|'.join, axis=1)


def support_history(year):
    past = pd.concat([pd.read_parquet(a.OUT / f'dr_panel_{y}.parquet') for y in range(2022, year)], ignore_index=True)
    table = past.assign(support_key=context_keys(past)).groupby('support_key').changed.agg(['count', 'sum'])
    table['continue_n'] = table['count'] - table['sum']
    table['eligible'] = table['sum'].ge(30) & table.continue_n.ge(30)
    return table, float(past.game_closed_at.max())


def replay_d(frame, proposed):
    """No outcomes/actions are inspected; same-direction persistence required."""
    thin = frame[['decision_id', 'game_pk', 'team_id', 'appearance_id', 'inning', 'half', 'anchor_at', 'seen_pa_count']].copy()
    thin['proposed'] = np.asarray(proposed, int)
    directions = {}
    for _, group in thin.sort_values(['game_pk', 'team_id', 'anchor_at', 'decision_id']).groupby(['game_pk', 'team_id'], sort=False):
        last = None
        run = 0
        used = set()
        emitted_at = None
        for row in group.itertuples():
            adjacent = last is not None and last.proposed == row.proposed and row.proposed != 0 and last.appearance_id == row.appearance_id and last.inning == row.inning and last.half == row.half and last.seen_pa_count + 1 == row.seen_pa_count
            run = (run + 1 if adjacent else 1) if row.proposed else 0
            emit = row.proposed != 0 and run >= 2 and row.appearance_id not in used and (emitted_at is None or row.seen_pa_count - emitted_at > 2)
            directions[row.decision_id] = int(row.proposed) if emit else 0
            if emit:
                used.add(row.appearance_id)
                emitted_at = row.seen_pa_count
            last = row
    return frame.decision_id.map(directions).to_numpy(int)


def predecision_direction(frame):
    base = frame.population & frame.past_support & frame.e_new.between(.1, .9) & frame.g_new.ge(.8) & frame.lookback_complete.fillna(False) & frame.B_training_cutoff.lt(frame.anchor_at)
    pool = base & frame.B_wpa.gt(MARGIN) & frame.D_pool_n.ge(2) & frame.D_pool_mass.ge(.5) & (frame.e_new * frame.m_new * frame.D_pool_mass).ge(.05)
    cont = base & frame.B_wpa.lt(-MARGIN)
    return np.where(pool, 1, np.where(cont, -1, 0))


def prepare(year):
    print(f'{year}: reconstruct support and D from predecision fields', flush=True)
    f = pd.read_parquet(a.OUT / f'shadow_all_{year}.parquet')
    old = pd.read_parquet(a.m.OUT / f'scored_{year}.parquet', columns=['decision_id', 'past_cell_support', 'propensity', 'endpoint_observed_prob'])
    f = f.merge(old, on='decision_id', validate='one_to_one')
    primary = f.role.eq('SP') | (f.role.eq('RP') & f.phase.eq('within_inning') & f.usage_profile.eq('short_profile'))
    f['population'] = primary & f.past_cell_support & f.propensity.between(.05, .95) & f.endpoint_observed_prob.ge(.1) & f.supported_pool_n.ge(2)
    assert np.array_equal(f.population, f.study_support)
    history, available = support_history(year)
    assert available < f.anchor_at.min()
    f['past_support'] = context_keys(f).map(history.eligible).fillna(False).astype(bool)
    vc = pd.read_parquet(a.OUT / f'choice_scores_{year}.parquet')
    eligible = vc.q.gt(0) & vc.candidate_n.ge(100) & vc.c_new.ge(.02) & vc.p_new.ge(.01) & vc.candidate_rest.ge(24) & vc.candidate_load3.le(40) & vc.own_hand.isin(['L', 'R']) & vc.candidate_age.le(86400)
    vc['D_candidate_eligible'] = eligible
    sums = vc[eligible].groupby('decision_id').agg(mass=('c_new', 'sum'), n=('c_new', 'size'))
    vc['q_D'] = np.where(eligible, vc.c_new / vc.decision_id.map(sums.mass), 0.)
    vc['q_D'] = vc.q_D.fillna(0.)
    f['D_pool_mass'] = f.decision_id.map(sums.mass).fillna(0.)
    f['D_pool_n'] = f.decision_id.map(sums.n).fillna(0).astype(int)
    f['D_proposed'] = predecision_direction(f)
    f['D_direction'] = replay_d(f, f.D_proposed)
    f['D_fraction'] = MIX * f.D_direction.ne(0).astype(float)
    chosen = vc[vc.chosen.eq(1)].set_index('decision_id').q_D
    raw_pool_ratio = f.decision_id.map(chosen).fillna(0).to_numpy() / np.maximum(f.actual_joint_new, 1e-12)
    raw_continue_ratio = np.where(f.changed.eq(0), 1 / np.maximum(1 - f.e_new, 1e-12), 0.)
    f['D_target_raw_ratio'] = np.where(f.D_direction.gt(0), raw_pool_ratio, np.where(f.D_direction.lt(0), raw_continue_ratio, 1.))
    f['D_ratio'] = (1 + f.D_fraction * (f.D_target_raw_ratio - 1)) / f.g_new
    assert f.D_ratio.gt(0).all()
    for metric in ['wpa', 're24']:
        pool = pd.Series((vc.q_D * vc['mu_' + metric]).to_numpy(), index=vc.decision_id).groupby(level=0).sum()
        f['D_pool_mu_' + metric] = f.decision_id.map(pool)
        target_mu = np.where(f.D_direction.gt(0), f['D_pool_mu_' + metric], np.where(f.D_direction.lt(0), f['mu_continue_' + metric], f['mu_behavior_' + metric]))
        f['D_mu_' + metric] = f['mu_behavior_' + metric] + f.D_fraction * (target_mu - f['mu_behavior_' + metric])
    f['D_change_probability'] = (1 - f.D_fraction) * f.e_new + f.D_fraction * f.D_direction.gt(0)
    assert f.D_change_probability.between(0, 1).all()
    for key in ['ability_at', 'pitch_at', 'snapshot_at', 'recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at']:
        assert (vc[key].isna() | vc[key].lt(vc.anchor_at)).all(), key
    write(f'shadow_all_{year}.parquet', f)
    ids = pd.read_parquet(a.r.OUT / f'panel_{year}.parquet').decision_id
    panel = f.set_index('decision_id').loc[ids].reset_index()
    write(f'panel_{year}.parquet', panel)
    write(f'candidate_policy_{year}.parquet', vc)
    write(f'support_history_{year}.parquet', history.reset_index())
    save(f'flow_{year}.json', {'year': year, 'n': len(panel), 'history_available_at': available,
                             'first_anchor': float(f.anchor_at.min()), 'past_cells': len(history), 'eligible_cells': int(history.eligible.sum()),
                             'proposed_pool': int(panel.D_proposed.gt(0).sum()), 'proposed_continue': int(panel.D_proposed.lt(0).sum()),
                             'intervention_pool': int(panel.D_direction.gt(0).sum()), 'intervention_continue': int(panel.D_direction.lt(0).sum()),
                             'fallback': int(panel.D_direction.eq(0).sum()), 'mixing_fraction': MIX,
                             'expected_change_probability_delta': float(np.average(panel.D_change_probability - panel.e_new, weights=panel.h)),
                             'model_fits': 0, 'test2025_outcomes_examined': False})
    print(f'{year}: D pool={int(panel.D_direction.gt(0).sum())}, continue={int(panel.D_direction.lt(0).sum())}, fallback={int(panel.D_direction.eq(0).sum())}', flush=True)


def paired_arrays(frame, policy, metric):
    reference_mu = frame['mu_behavior_' + metric].to_numpy()
    if policy == 'D0':
        mu, ratio = reference_mu, 1 / frame.g_new.to_numpy()
    elif policy == 'D':
        mu, ratio = frame['D_mu_' + metric].to_numpy(), frame.D_ratio.to_numpy()
    else:
        pi = frame[policy].to_numpy(float)
        mu = (1 - pi) * frame['mu_continue_' + metric].to_numpy() + pi * frame['mu_pool_' + metric].to_numpy()
        ratio = (1 - pi) * frame.w0.to_numpy() + pi * frame.w1.to_numpy()
    return (frame['y_' + metric].to_numpy(), frame['mu_actual_' + metric].to_numpy(), np.asarray(mu), reference_mu,
            np.asarray(ratio), 1 / frame.g_new.to_numpy(), frame.endpoint_observed.eq(1).to_numpy())


def mean_statistics(frame, values, weights=None):
    values = np.asarray(values, float)
    weights = frame.h.to_numpy() if weights is None else np.asarray(weights, float)
    gi, games = pd.factorize(frame.game_pk)
    pi, pitchers = pd.factorize(frame.outgoing_pitcher_id)
    rng = np.random.default_rng(a.SEED)
    samples = []
    for _ in range(200):
        w = weights * rng.multinomial(len(games), np.full(len(games), 1 / len(games)))[gi] * rng.multinomial(len(pitchers), np.full(len(pitchers), 1 / len(pitchers)))[pi]
        if w.sum():
            samples.append(float(np.average(values, weights=w)))
    return {'mean': float(np.average(values, weights=weights)), 'interval95': np.quantile(samples, [.025, .975]).tolist(),
            'interval90': np.quantile(samples, [.05, .95]).tolist()}


def baseline_review(frame, metric):
    R = frame.endpoint_observed.eq(1).to_numpy()
    Y = np.nan_to_num(frame['y_' + metric].to_numpy())
    mu = frame['mu_actual_' + metric].to_numpy()
    ref = frame['mu_behavior_' + metric].to_numpy()
    inv_g = 1 / frame.g_new.to_numpy()
    bridge = ref - R * inv_g * mu
    result = {
        'metric': metric, 'known': int(R.sum()), 'unknown': int((~R).sum()),
        'observed_only': mean_statistics(frame, Y, frame.h.to_numpy() * R),
        'observation_HT': mean_statistics(frame, R * inv_g * Y),
        'observation_normalized': mean_statistics(frame, Y, frame.h.to_numpy() * R * inv_g),
        'reference_model_direct': mean_statistics(frame, ref),
        'reference_model_augmented': mean_statistics(frame, ref + R * inv_g * (Y - mu)),
        'bridge': mean_statistics(frame, bridge)}
    assert np.isclose(result['reference_model_augmented']['mean'] - result['observation_HT']['mean'], result['bridge']['mean'])
    return result, bridge


def active_balance(year, frame, vc):
    f = frame.copy()
    f['load_x_block_age'] = f.load_relative * f.block_age_minutes / 60
    f['pool_age_x_pitches'] = f.pool_snapshot_age_minutes * f.current_pitches / 60
    f['bases_x_outs'] = f.base_state.astype(str) + '|' + f.outs.astype(str)
    f['maturity_x_pitchband'] = f.state_support.astype(str) + '|' + f.pitch_band.astype(str)
    nums = a.NUM + ['load_x_block_age', 'pool_age_x_pitches']
    cats = a.CAT + ['bases_x_outs', 'maturity_x_pitchband']
    rows = []
    for direction, name in [(1, 'pool'), (-1, 'continue')]:
        target = f[f.D_direction.eq(direction)]
        if not len(target):
            continue
        observed = target[target.endpoint_observed.eq(1)]
        row, fields = a.compare_balance(observed, target, observed.h / observed.g_new, target.h, nums, cats)
        row.update(kind='reference_' + name, target_points=len(target))
        rows.append(row)
        write(f'balance_fields_{year}_reference_{name}.parquet', pd.DataFrame(fields))
        if direction < 0:
            observed = target[target.endpoint_observed.eq(1) & target.changed.eq(0)]
            row, fields = a.compare_balance(observed, target, observed.h * observed.D_target_raw_ratio / observed.g_new,
                                            target.h, nums, cats)
        else:
            fields_in = ['decision_id', 'pitcher_id', 'q_D', 'chosen'] + a.CNUM + a.CCAT
            pool = vc[vc.decision_id.isin(target.decision_id) & vc.q_D.gt(0)][fields_in].merge(
                target[['decision_id'] + nums + cats + ['h', 'D_target_raw_ratio', 'g_new', 'endpoint_observed']],
                on='decision_id', validate='many_to_one')
            observed = pool[pool.chosen.eq(1) & pool.endpoint_observed.eq(1)]
            row, fields = a.compare_balance(observed, pool, observed.h * observed.D_target_raw_ratio / observed.g_new,
                                            pool.h * pool.q_D, list(dict.fromkeys(nums + a.CNUM)), cats + a.CCAT)
        row.update(kind='target_' + name, target_points=len(target))
        rows.append(row)
        write(f'balance_fields_{year}_target_{name}.parquet', pd.DataFrame(fields))
    return rows


def evaluate(year):
    print(f'{year}: factual baselines, zero-override identity and D incremental value', flush=True)
    f = pd.read_parquet(OUT / f'panel_{year}.parquet')
    vc = pd.read_parquet(OUT / f'candidate_policy_{year}.parquet')
    baselines = []
    bridges = {}
    for metric in ['wpa', 're24']:
        row, bridges[metric] = baseline_review(f, metric)
        baselines.append(row)
    values = []
    for policy in ['D0', 'A', 'B', 'C', 'D', 'B_core', 'Q_only', 'pitch', 'li']:
        print(f'{year}: {policy} paired against historical reference', flush=True)
        for metric in ['wpa', 're24']:
            arrays = paired_arrays(f, policy, metric)
            point = a.ev.estimators(*arrays, weights=f.h)
            if policy == 'D0':
                assert all(abs(v) < 1e-12 for v in point.values())
            R = arrays[6]
            residual = np.where(R, np.nan_to_num(arrays[0]) - arrays[1], 0.)
            dr_values = arrays[2] - arrays[3] + (arrays[4] - arrays[5]) * residual
            baseline = next(x for x in baselines if x['metric'] == metric)
            values.append({'policy': policy, 'metric': metric, 'estimates': point,
                           'intervals95': a.estimate_interval(f, arrays),
                           'anchored_policy_value': baseline['observation_normalized']['mean'] + point['DR'],
                           'unanchored_DR_minus_actual_HT': mean_statistics(f, dr_values + bridges[metric]),
                           'caps': [{'cap': cap, **a.ev.estimators(*arrays, weights=f.h, cap=cap)} for cap in [10, 20, 50]],
                           'policy_weight_summary': a.weight_summary(f.h.to_numpy() * arrays[4] * R)})
    balances = active_balance(year, f, vc)
    print(f'{year}: intervention-only support review complete', flush=True)
    drow = next(x for x in values if x['policy'] == 'D' and x['metric'] == 'wpa')
    average_intervention_mass = float(np.average(f.D_fraction, weights=f.h))
    sensitivity = [{'adverse_target_value': shift, 'D_DR': drow['estimates']['DR'] - shift * average_intervention_mass,
                    'interpretation': 'target-vs-reference value error scenario, not formal unmeasured-confounding bound'} for shift in [.005, .01]]
    contributions = []
    for metric in ['wpa', 're24']:
        arrays = paired_arrays(f, 'D', metric)
        residual = np.where(arrays[6], np.nan_to_num(arrays[0]) - arrays[1], 0.)
        delta = arrays[2] - arrays[3] + (arrays[4] - arrays[5]) * residual
        for direction, label in [(1, 'pool'), (-1, 'continue')]:
            contributions.append({'metric': metric, 'direction': label,
                                  'points': int(f.D_direction.eq(direction).sum()),
                                  'contribution': mean_statistics(f, delta * f.D_direction.eq(direction).to_numpy())})
    controls = {'D0_exact_zero': all(all(abs(v) < 1e-12 for v in x['estimates'].values()) for x in values if x['policy'] == 'D0'),
                'bounded_target_ratio': bool(f.loc[f.D_direction.gt(0), 'D_target_raw_ratio'].le(20 + 1e-8).all()),
                'no_new_model_fits': True}
    bridge = next(x for x in baselines if x['metric'] == 'wpa')['bridge']
    gates = {
        'source_identity': all(controls.values()),
        'intervention_balance': bool(balances and all(row['passed'] for row in balances)),
        'baseline_bridge_equivalence': bridge['interval90'][0] > -.0005 and bridge['interval90'][1] < .0005,
        'meaningful_gain': drow['estimates']['DR'] >= .0005,
        'positive_interval': drow['intervals95']['DR'][0] > 0,
        'estimator_direction_agreement': drow['estimates']['direct'] >= 0 and drow['estimates']['SNIPS'] >= 0,
        'caps_stable': all(row['DR'] >= 0 for row in drow['caps']),
        'adverse005_nonnegative': sensitivity[0]['D_DR'] >= 0}
    summary = {'year': year, 'n': len(f), 'games': int(f.game_pk.nunique()), 'baselines': baselines, 'values': values,
               'active_balance': balances, 'contributions': contributions, 'sensitivity': sensitivity,
               'mean_intervention_fraction': average_intervention_mass, 'controls': controls, 'entry_gates': gates,
               'entry_screen_passed': all(gates.values()), 'test2025_outcomes_examined': False,
               'uncertainty': 'fixed nuisance/B, game*player paired bootstrap; bridge90 and marginal95'}
    save(f'evaluation_{year}.json', summary)
    print(f'{year}: D incremental DR={drow["estimates"]["DR"]:.8f}, entry screen={summary["entry_screen_passed"]}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'prepare', 'evaluate'])
    parser.add_argument('--year', type=int, choices=[2023, 2024])
    args = parser.parse_args()
    if args.stage == 'freeze':
        freeze()
    else:
        assert (OUT / 'protocol.json').exists()
        globals()[args.stage](args.year)
