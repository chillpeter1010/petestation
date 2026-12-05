"""16.11.1: outcome-free sample ceilings and frozen-D filter attrition.

Counts support; does not fit a policy, estimate a new benefit or inspect 2025.
"""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_baseline_improvement as d

ROOT = d.ROOT
OUT = ROOT / 'data/research/decision_feasibility_v1'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_decision_feasibility_v1.json'
DATE = '2026-11-22'
FCOLS = ['decision_id', 'game_pk', 'team_id', 'appearance_id', 'outgoing_pitcher_id', 'role', 'phase',
         'inning', 'half', 'anchor_at', 'seen_pa_count', 'population', 'past_support', 'e_new', 'm_new',
         'g_new', 'h', 'lookback_complete', 'B_training_cutoff', 'B_wpa', 'D_pool_n', 'D_pool_mass',
         'D_proposed', 'D_direction', 'changed', 'endpoint_observed', 'actual_joint_new', 'pool_member']
CCOLS = ['decision_id', 'pitcher_id', 'chosen', 'q', 'q_D', 'own_hand', 'own_arsenal_type']


def save(name, value):
    d.a.m.old.b.save_json(OUT / name, value)


def effective_size(weights):
    w = np.asarray(weights, float)
    assert np.isfinite(w).all() and (w >= 0).all()
    w = w[w > 0]
    n = len(w)
    ess = float(w.sum() ** 2 / (w @ w)) if n else 0.
    assert ess <= n + 1e-8
    return {'n': n, 'ess': ess, 'equal_weight_ceiling': n,
            'weight_efficiency': ess / n if n else None}


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    frozen = d.a.m.read(d.OUT / 'manifest.json')['files']
    for name, sha in frozen.items():
        assert d.a.r.digest(ROOT / name) == sha, name
    value = {
        'version': OUT.name, 'date': DATE, 'slice': '16.11.1',
        'purpose': 'Falsifiable feasibility/stop audit; separate fixed-D design impossibility, broader available support, and unproven policy value.',
        'read_columns': {'frame': FCOLS, 'candidate': CCOLS},
        'outcomes': 'Do not read y_wpa/y_re24 or fit/estimate a new effect. changed/R/chosen are counted AFTER frozen predecision masks, never used to select a new policy.',
        'bound': 'For positive weights Kish ESS=(sum w)^2/sum(w^2)<=number positive observed weights<=intervention opportunities. Fixed year-specific D may thus be unable to satisfy previous ESS500 by construction.',
        'funnel': 'Same2023/24 frozen D thresholds and replay. Count all/panel/past-support/context/B-positive/candidate constraints/persistence/final emission, plus observed actual matches. Broader-context counts are diagnostic ceilings, not an alternative profitable policy.',
        'clusters': 'Report games, appearances, pitchers; repeated boundaries/options are not independent samples. No power calculation or effect significance claim in this slice.',
        'support_holes': 'Inspect own hand/arsenal category target h*q_D mass with zero observed chosen D-pool matches; compare broad frozen-context data. Finite-sample absence is not proof of structural population positivity violation.',
        'stop': 'Complete16.11.1 only.16.11.2 must assess power/practical targets before a single conditional16.11.3 repair;16.11.4 must choose continue/narrow/close. No infinite model search or automatic17.',
        'test2025_outcomes_examined': False, 'model_fits': 0, 'new_policy_selected': False}
    if (OUT / 'protocol.json').exists():
        assert d.a.m.read(OUT / 'protocol.json') == value
    else:
        save('protocol.json', value)
        save('frozen_D_manifest.json', frozen)
    print(f'16.11.1 frozen: {len(frozen)} prior files, outcome-value columns excluded', flush=True)


def replay_diagnostics(f):
    rows = []
    for _, group in f.sort_values(['game_pk', 'team_id', 'anchor_at', 'decision_id']).groupby(['game_pk', 'team_id'], sort=False):
        previous = None
        run = 0
        used = set()
        emitted_at = None
        for row in group.itertuples():
            proposal = int(row.D_proposed)
            adjacent = previous is not None and proposal != 0 and previous.D_proposed == proposal and previous.appearance_id == row.appearance_id and previous.inning == row.inning and previous.half == row.half and previous.seen_pa_count + 1 == row.seen_pa_count
            run = (run + 1 if adjacent else 1) if proposal else 0
            reason = 'no_proposal'
            direction = 0
            if proposal:
                if run < 2:
                    reason = 'awaiting_same_direction_persistence'
                elif row.appearance_id in used:
                    reason = 'appearance_already_intervened'
                elif emitted_at is not None and row.seen_pa_count - emitted_at <= 2:
                    reason = 'team_cooldown'
                else:
                    reason = 'emitted'
                    direction = proposal
                    used.add(row.appearance_id)
                    emitted_at = row.seen_pa_count
            rows.append({'decision_id': row.decision_id, 'run_length': run, 'reason': reason, 'direction': direction})
            previous = row
    return pd.DataFrame(rows)


def year_audit(year):
    print(f'{year}: counting frozen support funnel, no reward values', flush=True)
    f = pd.read_parquet(d.OUT / f'shadow_all_{year}.parquet', columns=FCOLS)
    vc = pd.read_parquet(d.OUT / f'candidate_policy_{year}.parquet', columns=CCOLS)
    chosen = vc[vc.chosen.eq(1)].set_index('decision_id')
    assert chosen.index.is_unique
    f['actual_original_q'] = f.decision_id.map(chosen.q).fillna(0.)
    f['actual_D_q'] = f.decision_id.map(chosen.q_D).fillna(0.)
    R = f.endpoint_observed.eq(1)
    f['pool_target_weight'] = f.h * R * f.changed.eq(1) * f.actual_D_q / f.actual_joint_new / f.g_new
    f['continue_target_weight'] = f.h * R * f.changed.eq(0) / (1 - f.e_new) / f.g_new
    replay = replay_diagnostics(f).set_index('decision_id')
    assert np.array_equal(f.decision_id.map(replay.direction), f.D_direction)
    f['run_length'] = f.decision_id.map(replay.run_length)
    f['reason'] = f.decision_id.map(replay.reason)
    population = f.population.astype(bool)
    context = population & f.past_support & f.e_new.between(.1, .9) & f.g_new.ge(.8) & f.lookback_complete.fillna(False) & f.B_training_cutoff.lt(f.anchor_at)
    broad_pool = context & f.D_pool_n.ge(2) & f.D_pool_mass.ge(.5) & (f.e_new * f.m_new * f.D_pool_mass).ge(.05)
    proposed = context & f.B_wpa.gt(d.MARGIN)
    stages = [('all_boundaries', pd.Series(True, index=f.index)), ('fixed_panel', population),
              ('past_supported_cells', population & f.past_support), ('context_clock_support', context),
              ('B_positive_signal', proposed), ('two_candidates', proposed & f.D_pool_n.ge(2)),
              ('candidate_probability_mass', proposed & f.D_pool_n.ge(2) & f.D_pool_mass.ge(.5)),
              ('bounded_joint_mass', proposed & f.D_pool_n.ge(2) & f.D_pool_mass.ge(.5) & (f.e_new * f.m_new * f.D_pool_mass).ge(.05)),
              ('same_direction_persistence_opportunities', f.D_proposed.eq(1) & f.run_length.ge(2)),
              ('frozen_pool_interventions', f.D_direction.eq(1)),
              ('broader_pool_context_without_B_or_replay', broad_pool),
              ('frozen_continue_interventions', f.D_direction.eq(-1))]
    rows = []
    for stage, mask in stages:
        part = f[mask]
        match = part.endpoint_observed.eq(1) & part.changed.eq(1) & part.actual_D_q.gt(0)
        rows.append({'stage': stage, 'n': len(part), 'games': int(part.game_pk.nunique()),
                     'appearances': int(part.appearance_id.nunique()), 'pitchers': int(part.outgoing_pitcher_id.nunique()),
                     'known': int(part.endpoint_observed.sum()), 'actual_changes': int(part.changed.sum()),
                     'actual_nominal_entries': int((part.changed.eq(1) & part.pool_member.eq(1) & part.endpoint_observed.eq(1)).sum()),
                     'actual_original_q_matches': int((part.changed.eq(1) & part.actual_original_q.gt(0) & part.endpoint_observed.eq(1)).sum()),
                     'actual_D_pool_matches': int(match.sum()),
                     'matched_appearances': int(part.loc[match, 'appearance_id'].nunique()),
                     'matched_games': int(part.loc[match, 'game_pk'].nunique()),
                     'pool_weights': effective_size(part.pool_target_weight)})
    assert rows[7]['n'] == int(f.D_proposed.eq(1).sum())
    ceilings = []
    for direction, label, weight in [(1, 'pool', 'pool_target_weight'), (-1, 'continue', 'continue_target_weight')]:
        part = f[f.D_direction.eq(direction)]
        summary = effective_size(part[weight])
        matched = part[part[weight].gt(0)]
        reference = d.a.m.read(d.OUT / f'evaluation_{year}.json')
        previous = next(x for x in reference['active_balance'] if x['kind'] == 'target_' + label)
        assert summary['n'] == previous['observed']['n'] and np.isclose(summary['ess'], previous['observed']['ess'])
        required = d.protocol()['entry17_gates']['minimum_active_arm_ESS']
        rate = summary['ess'] / len(part) if len(part) else 0.
        ceilings.append({'direction': label, 'interventions': len(part), **summary,
                         'matched_games': int(matched.game_pk.nunique()), 'matched_appearances': int(matched.appearance_id.nunique()),
                         'matched_pitchers': int(matched.outgoing_pitcher_id.nunique()),
                         'required_ESS': required, 'intervention_count_itself_below_gate': len(part) < required,
                         'fixed_observed_sample_cannot_pass_by_reweighting': summary['n'] < required,
                         'idealized_opportunities_for_ESS500': math.ceil(required / rate) if rate else None,
                         'scale_hint': 'linear current-yield extrapolation only; not a power calculation, no independence/drift guarantee'})
    final_ids = set(f.loc[f.D_direction.eq(1), 'decision_id'])
    broad_ids = set(f.loc[broad_pool, 'decision_id'])
    target = vc[vc.decision_id.isin(final_ids) & vc.q_D.gt(0)].copy()
    target['target_weight'] = target.decision_id.map(f.set_index('decision_id').h) * target.q_D
    observed_ids = set(f.loc[f.D_direction.eq(1) & R & f.changed.eq(1) & f.actual_D_q.gt(0), 'decision_id'])
    broad_observed_ids = set(f.loc[broad_pool & R & f.changed.eq(1) & f.actual_D_q.gt(0), 'decision_id'])
    observed = vc[vc.chosen.eq(1) & vc.decision_id.isin(observed_ids)]
    broad_observed = vc[vc.chosen.eq(1) & vc.decision_id.isin(broad_observed_ids)]
    holes = []
    for field in ['own_hand', 'own_arsenal_type']:
        levels = target[field].astype('string').fillna('unknown')
        observed_levels = observed[field].astype('string').fillna('unknown')
        broad_levels = broad_observed[field].astype('string').fillna('unknown')
        for level in sorted(levels.unique()):
            share = float(target.loc[levels.eq(level), 'target_weight'].sum() / target.target_weight.sum())
            count = int(observed_levels.eq(level).sum())
            if share > 0 and count == 0:
                holes.append({'field': field, 'level': str(level), 'target_weight_share': share,
                              'frozen_D_observed_n': count, 'broader_context_observed_n': int(broad_levels.eq(level).sum())})
    reasons = f[f.D_proposed.eq(1)].reason.value_counts().to_dict()
    broad = next(row for row in rows if row['stage'] == 'broader_pool_context_without_B_or_replay')
    report = {'year': year, 'funnel': rows, 'pool_replay_reasons': {str(k): int(v) for k, v in reasons.items()},
              'ceilings': ceilings, 'empirical_category_holes': holes,
              'broad_context_count_ceiling_ge500': broad['actual_D_pool_matches'] >= 500,
              'broad_context_kish_ESS_ge500': broad['pool_weights']['ess'] >= 500,
              'scope_warning': 'Broader-context counts do not establish balance, gain, independence or a deployable alternative policy.',
              'test2025_outcomes_examined': False}
    save(f'audit_{year}.json', report)
    f[['decision_id', 'D_proposed', 'D_direction', 'reason', 'run_length']].to_parquet(OUT / f'replay_reasons_{year}.parquet', index=False)
    print(f'{year}: fixed pool n={ceilings[0]["interventions"]}, matched={ceilings[0]["n"]}, ESS={ceilings[0]["ess"]:.2f}; broader matches={broad["actual_D_pool_matches"]}', flush=True)


def publish():
    folds = [d.a.m.read(OUT / f'audit_{year}.json') for year in [2023, 2024]]
    report = {'version': OUT.name, 'date': DATE, 'completed_slices': ['16.11.1'], 'stop': '16.11.1',
              'protocol': d.a.m.read(OUT / 'protocol.json'), 'folds': folds,
              'fixed_D_pool_gate_impossible_by_reweighting': all(f['ceilings'][0]['fixed_observed_sample_cannot_pass_by_reweighting'] for f in folds),
              'whole_project_dead_end_established': False, 'next': '16.11.2 power/practical-target/data-cost decision before any conditional repair',
              'slice17_entry_allowed': False, 'recommendation_allowed': False, 'test2025_outcomes_examined': False,
              'methodNotes': [
                  '固定D換人介入只有211／213點，原要求該臂ESS>=500與設計不相容；ESS不大於正權重觀測筆數，這個版本不能靠換權重或模型通過。前輪應先檢查這個上限。',
                  '已觀測對得上目標人選的27／35筆，比介入點更少；候補option列或同登板多個PA不等於更多獨立結果。回放reason與unique games／appearances分開保存。',
                  '完整funnel列出舊母體／過去格／時點支持／B訊號／候補門檻／持續性／去重／冷卻損失，不以當年WPA或RE24挑策略。',
                  '較寬的既有支持情境只作數量診斷，不能宣稱多介入就會有收益，不能把它當作已通過的新策略。所有規則修訂須另版前定義。',
                  '零觀測但目標mass>0的手別／球路格是有限樣本支持缺口；若較寬情境有資料，可見限制來自篩選，仍不證明可以因果外推。',
                  'idealized_opportunities_for_ESS500只按當前yield與權重效率線性外推，不是正式檢定力或未來資料保證；相關性及漂移可能增加需求。',
                  '本輪沒有讀y_wpa／y_re24值、沒有重估收益／訓練模型／調門檻／開封2025；先回答可行性，16.11.2才審效應量與成本。',
                  '可停止的是目前資料／策略設計下的收益識別路線；是否還有可行的受限問題待裁決，不能用已投入成本當繼續理由。16.11.3只有事先可行才允許一次修訂，否則進16.11.4縮限或結案。']}
    d.a.m.old.b.save_json(SAMPLE, report)
    frozen = d.a.m.read(OUT / 'frozen_D_manifest.json')
    for name, sha in frozen.items():
        assert d.a.r.digest(ROOT / name) == sha, name
    save('audit.json', {'passed': True, 'frozen_D_files_unchanged': len(frozen), 'new_model_fits': 0,
                        'reward_values_read': False, 'prior_D_replay_and_ESS_reproduced': True, 'test2025_outcomes_examined': False})
    files = [p for p in OUT.iterdir() if p.is_file() and p.name != 'manifest.json']
    files += [Path(__file__), SAMPLE, ROOT / 'backend/scripts/export_decision_feasibility.py',
              ROOT / 'backend/tests/test_decision_feasibility.py']
    save('manifest.json', {'files': {p.relative_to(ROOT).as_posix(): d.a.r.digest(p) for p in files}})
    print('16.11.1 published; fixed-D design ceiling confirmed, broader feasibility unresolved', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'year_audit', 'publish'])
    parser.add_argument('--year', type=int, choices=[2023, 2024])
    args = parser.parse_args()
    if args.stage == 'year_audit':
        year_audit(args.year)
    else:
        globals()[args.stage]()
