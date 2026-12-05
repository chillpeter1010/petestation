"""Execute18.1–18.5 only: contracts, past profiles, fixed rules and scenarios.

No fitting, full actual v1 battery replay, frontend chart change or holdout access.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import duckdb
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_battery_foundation import RULES, RecoveryState, profile_at
from scripts import build_pitcher_battery_prototype as v0

ROOT = v0.ROOT
OUT = ROOT / 'data/research/pitcher_battery_foundation_v1'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_battery_foundation_v1.json'
DATE = '2026-11-23'
FIELDS = ['previous_pitches', 'recent3_pitches', 'pitches_3d', 'pitches_5d', 'rest_hours',
          'prior_consecutive_days', 'season_pitches_before', 'season_appearances_before', 'age']
INPUT_FIELDS = ['appearance_id', 'pitcher_id', 'game_pk', 'year', 'game_type', 'role', 'date', 'entry_at'] + FIELDS


def protocol():
    return {
        'version': OUT.name, 'date': DATE, 'slices': [f'18.{i}' for i in range(1, 6)], 'rules': RULES,
        'scope': '2021–24 recorded regular/All-Star opening contexts. Older MLB2017–20 workload summaries select at most24 pitchers using only pre2021 GS for at most2 older game-log seasons each; no2025/26 requests, WPA/RE outcomes or named-player tuning.',
        'time': 'Profile at entry uses only appearances whose complete-load available_at is strictly earlier. Older game logs get conservative availability Jan1 of following year; this is historical workload reconstruction, not proven contemporaneous publication metadata. Failed/missing source is unknown, never career-never-SP.',
        'scale': 'One recorded pitch=one fixed workload unit. Capacity C is a rule-scale exposure buffer, not observed maximum endurance. Fraction=clip(1-fast_units/C,0,1); battery=100*(1-slow_fraction)*fraction. Capacity, cost and recovery are not freely jointly estimated.',
        'capacity': 'Role priorsSP110/RP35, plus one-sided shrunk evidence from repeated substantial SP or multi-inning RP. No usual short-outing median as maximum.730-day window,365-day recency weighting; SP-to-RP retains60% of observed upper workload as a candidate, shrunk to role prior. All coefficients assumed, no human name bonus.',
        'roles': 'Continuous prior-last10 bulk/late/setup/short-opening shares with support, proxy labels only. Substantial SP>=60 pitches AND12 outs AND15BF, repeated>=5. Opener-like>=5 prior starts,60% short(<=6outs AND40p),<3 long in recent10 and<5 sustained in observed history; early bad start alone does not relabel role.',
        'fast': 'Nonnegative workload debt decays exponentially using last-known role and known dose fraction; base half-lifeSP24h/RP18h, longer after large known dose, age affects rate only. Role change/zero-pitch entry cannot erase dose or debt; no automatic refill.',
        'slow': 'Same physical pitch stream feeds a separate45-day chronic-memory state; slow_fraction=min(.25,.00006*chronic_units). No extra duplicate deduction from season/3game/3day/5day summaries, no calendar-month penalty; age modifies rates once, never capacity+multiple extra penalties.',
        'holidays': 'Elapsed time, not All-Star date, controls recovery; official four-year All-Star workloads from frozen17 feed remain explicit. Winter/spring/minor/postseason/warmup/training/health unknown. Never infer complete rest or measured physiological state from absent recorded games.',
        'identification': {'fixed': ['pitch-unit cost1', 'v1 capacity rule', 'v1 scenario rates'],
            'not_identified': ['physiological capacity', 'true remaining endurance percent', 'independent capacity/cost/recovery latent parameters from pitch usage alone'],
            'later18_6': 'Only limited identifiable parameters may be calibrated on predefined observable quality/control goals in2021–23 whole-game temporal folds; otherwise retain prior/scenario ranges.2024 exposed diagnostic,2025 sealed.'},
        'source_plan': {'summary_seasons': [2017, 2018, 2019, 2020], 'max_pitchers': 24, 'max_game_log_seasons_each': 2,
            'selection': 'Some2017–20 seasonGS>=5; deterministic pitcher-ID MD5 among ALL such older pitchers, latest two qualifying older seasons. No post2020 participation/role/outcome eligibility. Retired/noncurrent selected pitchers remain in the source audit.'},
        'scenarios': 'Synthetic known-initial-state checks only: routine RP48h, consecutive24h, long RP72h, SP120h, capacity35/60, age24/38, long break with/without exhibition dose. No actual v1 opening/exit replay or floor-rate optimization;18.7 owns that.',
        'model_fits': 0, 'test2025_outcomes_examined': False, 'calibrated': False,
        'predictive_validation_passed': False, 'recommendation_allowed': False,
        'stop': '18.5;18.6–18.8/19 not started; old v0 files and UI unchanged',
    }


def save(name, value):
    v0.save(OUT / name, value)


def cconnect():
    return duckdb.connect(config={'threads': 2, 'memory_limit': '1GB'})


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    p = protocol()
    if (OUT / 'protocol.json').exists():
        assert v0.read(OUT / 'protocol.json') == p, 'Frozen rules require a new version'
    else:
        save('protocol.json', p)
        save('frozen_v0_files.json', v0.read(v0.OUT / 'manifest.json')['files'])
        save('initial_rules.json', RULES)
        (OUT / 'initial_rule_engine.py').write_text((ROOT / 'backend/app/services/pitcher_battery_foundation.py').read_text('utf-8'), 'utf-8')
    coverage = []
    for year in [2021, 2022, 2023, 2024]:
        f = pd.read_parquet(v0.OUT / f'appearances_{year}.parquet')
        for role, g in f[f.game_type.eq('R')].groupby('role'):
            coverage.append({'year': year, 'role': role, 'n': len(g), **{field: int(g[field].notna().sum()) for field in FIELDS}})
    save('field_audit.json', {'fields': FIELDS, 'opening_read_allowlist': INPUT_FIELDS,
        'forbidden_entry_inputs': ['pitches', 'exit', 'exit_status', 'expected_pitches', 'future_role', 'full_season_statistics'],
        'coverage': coverage, 'historical15_5_16_9_direct_input_gap': ['previous_pitches', 'season_pitches_before', 'season_appearance_number', 'consecutive_days'],
        'target_contract': 'No physiologic label. Later calibration may use strictly future observed quality/control, with removed pitchers unknown; not coach removal or v0 floor. Prediction/incremental benefit belongs19.'})
    old_columns = v0.read(ROOT / 'data/research/decision_advantage_v1/B_fit_2024.json')['feature_columns']
    save('field_lineage.json', {'context_source': 'Frozen17 opening-prefix context, not its battery/exit predictions',
        'foundation_direct_fields': INPUT_FIELDS,
        'saved16_9_B_direct_inputs': {name: name in old_columns for name in ['previous_pitches', 'season_pitches_before', 'season_appearance_number', 'consecutive_days', 'prior_games_pitches_3d', 'prior_games_pitches_5d', 'entry_rest_hours']},
        'aliases': {'season_appearance_number': 'season_appearances_before+1', 'consecutive_days': 'prior_consecutive_days'},
        'lineage': {'previous_pitches': 'previous closed regular appearance', 'recent3_pitches': 'last3 closed regular appearances',
                    'pitches_3d/pitches_5d': 'all strictly earlier recorded pitches including All-Star',
                    'season_pitches_before/season_appearances_before': 'regular-season history excluding current entry',
                    'age': 'official DOB converted on historical entry date'}})
    save('calibration_target_contract.json', {
        'phase': '18.1 contract only; labels/fits not generated',
        'primary': 'At appearance entry, predict future first10 actual pitches mean research Stuff+ deviation from entry-frozen same-exact-type personal reference.',
        'support': 'At least8/10 valid quality values; same temporal measurement-model version and at least20 prior valid same-type pitches before entry. Otherwise unknown, not normal. Short outings lacking a complete future10 stay censored.',
        'secondary_diagnostics_only': ['same-window research Location+ deviation', 'raw type-adjusted release-speed deviation'],
        'time': 'Features strictly pre-entry; target availability after future window, whole-game fit/cal date separation;2021–23 temporal internal selection only,2024 exposed diagnostics,2025 sealed.',
        'interpretation': 'Observed pitch-quality/control proxies, not fatigue truth, medical state or causal substitution benefit. Informative removal and missingness remain; primary target cannot be switched after seeing results.',
        'scope_gate': 'If support, nuisance-model chronology or capacity/recovery identifiability cannot be established in18.6, retain assumed rules and sensitivities; no forced fit.'})
    print('18.1 frozen: unit/scale, older-source budget, field coverage and v0 files', flush=True)


def fetch(url, path):
    if path.exists():
        return v0.read(path)
    response = requests.get(url, timeout=(3, 10))
    response.raise_for_status()
    value = response.json()
    v0.save(path, value)
    return value


def older_sources():
    candidates, failures = defaultdict(set), []
    for year in protocol()['source_plan']['summary_seasons']:
        url = f'https://statsapi.mlb.com/api/v1/stats?stats=season&group=pitching&season={year}&sportIds=1&playerPool=ALL&limit=2000'
        try:
            response = fetch(url, OUT / f'raw/older_summary_{year}.json')
            splits = response['stats'][0].get('splits', [])
            for split in splits:
                pid = int(split['player']['id'])
                if int(split.get('stat', {}).get('gamesStarted', 0)) >= 5:
                    candidates[pid].add(year)
            print(f'18.1 older workload{year}: {len(splits)} records', flush=True)
        except (requests.RequestException, ValueError, KeyError) as error:
            failures.append({'year': year, 'kind': 'summary', 'reason': str(error)[:160]})
    selected = sorted(candidates, key=lambda pid: hashlib.md5(str(pid).encode()).hexdigest())[:24]
    records, requests_audit = [], []
    for index, pid in enumerate(selected):
        for year in sorted(candidates[pid], reverse=True)[:2]:
            url = f'https://statsapi.mlb.com/api/v1/people/{pid}/stats?stats=gameLog&group=pitching&season={year}&gameType=R'
            try:
                response = fetch(url, OUT / f'raw/game_log_{pid}_{year}.json')
                splits = response.get('stats', [{}])[0].get('splits', [])
                for split in splits:
                    if split.get('game', {}).get('gameType', 'R') != 'R':
                        continue
                    stat = split.get('stat', {})
                    gs = stat.get('gamesStarted')
                    ip = str(stat.get('inningsPitched', ''))
                    parts = ip.split('.')
                    outs = int(parts[0]) * 3 + (int(parts[1]) if len(parts) == 2 else 0) if parts[0].isdigit() and (len(parts) == 1 or parts[1] in ['0', '1', '2']) else None
                    npitches = stat.get('numberOfPitches', stat.get('pitchesThrown'))
                    records.append({'pitcher_id': pid, 'appearance_id': f'older:{pid}:{split.get("game", {}).get("gamePk", split["date"])}',
                        'role': 'SP' if gs == 1 else 'RP' if gs == 0 else 'unknown',
                        'available_at': pd.Timestamp(f'{year + 1}-01-01', tz='UTC').timestamp(),
                        'pitches': float(npitches) if npitches is not None else None,
                        'outs': outs, 'bf': stat.get('battersFaced'), 'entry_inning': None,
                        'source_year': year, 'source': 'older_official_game_log', 'date': split['date']})
                requests_audit.append({'pitcher_id': pid, 'year': year, 'status': 'retrieved', 'rows': len(splits), 'url': url})
            except (requests.RequestException, KeyError, ValueError, IndexError) as error:
                requests_audit.append({'pitcher_id': pid, 'year': year, 'status': 'unavailable', 'reason': str(error)[:160], 'url': url})
        print(f'18.1 bounded older history{index + 1}/{len(selected)} pitchers', flush=True)
    known = [r for r in records if r['role'] != 'unknown' and r['pitches'] is not None]
    save('older_history.json', {'records': records, 'selected': selected, 'requests': requests_audit, 'failures': failures,
        'usable_role_and_pitch_records': len(known), 'complete_career': False,
        'unselected_status': 'not_backfilled_not_never_SP', 'selection_uses_2024_scores': False})
    print(f'18.1 older source bounded:{len(records)} rows,{len(known)} role/pitch known; not full career', flush=True)


def amend_selection():
    """Correct source-selection clock before any capacity feature/model output."""
    assert not list(OUT.glob('capacity_features_*.parquet')), 'Do not silently amend after model output'
    previous = v0.read(OUT / 'protocol.json')
    if previous == protocol():
        return
    assert 'Observed>=20RP' in previous['source_plan']['selection']
    archive = OUT / 'attempt0_source_selection'
    archive.mkdir(exist_ok=True)
    v0.save(archive / 'protocol.json', previous)
    if (OUT / 'older_history.json').exists():
        v0.save(archive / 'older_history.json', v0.read(OUT / 'older_history.json'))
    save('source_selection_amendment.json', {'date': DATE,
        'reason': 'Pre-feature clock audit removed2021–23RP participation eligibility from pre2021 backfill selection. Source acquisition now uses only2017–20 facts/ID hash.',
        'capacity_outputs_before_amendment': 0, 'rule_parameters_changed': False,
        'prior_source_attempt_retained': True, 'max_game_log_requests_including_two_attempts': 96})
    save('protocol.json', protocol())
    print('18.1 source-selection clock corrected before capacity features; parameters unchanged', flush=True)


def features():
    assert v0.read(OUT / 'protocol.json') == protocol()
    c = cconnect()
    history = c.execute('''SELECT pitcher_id,appearance_id,role,available_at,entry_at occurred_at,actual_pitches pitches,outs,bf,entry_inning,
        year source_year FROM read_parquet(?) WHERE year>=2021 AND year<=2024 AND available_at IS NOT NULL
        AND actual_pitches IS NOT NULL AND coalesce(bad_timing,0)=0''', [str(v0.SOURCE / 'appearance_history.parquet')]).fetchdf()
    old = v0.read(OUT / 'older_history.json')
    for row in old['records']:
        row['occurred_at'] = pd.Timestamp(row['date'], tz='UTC').timestamp()
    history['source'] = 'recorded_2021plus'
    history = pd.concat([history, pd.DataFrame(old['records'])], ignore_index=True)
    history = history.drop_duplicates(['pitcher_id', 'appearance_id'])
    by_pid = {int(pid): g.sort_values(['available_at', 'appearance_id']).astype(object).where(g.sort_values(['available_at', 'appearance_id']).notna(), None).to_dict('records') for pid, g in history.groupby('pitcher_id')}
    contexts = pd.concat([pd.read_parquet(v0.OUT / f'appearances_{year}.parquet', columns=INPUT_FIELDS) for year in [2021, 2022, 2023, 2024]], ignore_index=True)
    all_rows = []
    for index, (pid, group) in enumerate(contexts.groupby('pitcher_id', sort=True)):
        hist = by_pid.get(int(pid), [])
        for row in group.sort_values(['entry_at', 'appearance_id']).itertuples(index=False):
            profile = profile_at(hist, row.entry_at, row.role)
            latest = profile['history_latest_available_at']
            assert latest is None or latest < row.entry_at
            record = row._asdict()
            record.update(profile)
            record['older_backfill_status'] = 'bounded_two_seasons_or_less' if int(pid) in old['selected'] else 'observed_2021plus_only'
            all_rows.append(record)
        if index % 100 == 0:
            print(f'18.2–3 past profiles:{index + 1} pitchers,{len(all_rows)} entry rows', flush=True)
    result = pd.DataFrame(all_rows)
    for year in [2021, 2022, 2023, 2024]:
        result[result.year.eq(year)].to_parquet(OUT / f'capacity_features_{year}.parquet', index=False, compression='zstd')
    summary = []
    current = result[result.year.eq(2024) & result.game_type.eq('R')]
    for (role, sustained), g in current.groupby(['role', 'sustained_SP_observed']):
        summary.append({'role': role, 'sustained_SP_observed': bool(sustained), 'n': len(g),
                        'capacity_median': float(g.capacity_units.median()), 'capacity_min': float(g.capacity_units.min()),
                        'capacity_max': float(g.capacity_units.max()), 'above_prior_n': int(g.capacity_units.gt(g.capacity_prior_units).sum()),
                        'role_prior_only_n': int(g.role_prior_only.sum()), 'opener_like_n': int(g.opener_like.sum())})
    sources = current.groupby(['role', 'capacity_source']).size().reset_index(name='n').to_dict('records')
    save('capacity_summary.json', {'groups': summary, 'sources': sources, 'rows': len(result), 'year2024_rows': len(current),
        'opener_like_2024': int(current.opener_like.sum()), 'older_selected_pitchers': len(old['selected']),
        'no_real_battery_replay': True, 'interpretation': 'Capacity is a fixed-rule buffer scale, not measured maximal pitch count;2024 report not used to select parameters.'})
    save('history_clock_revision.json', {'availability': 'strict complete-load cutoff, older logs conservatively next Jan1',
        'recency_and_order': 'actual appearance-entry/exposure date, not acquisition/availability date',
        'initial_attempt_retained': 'attempt0_history_clock', 'parameters_changed': False})
    print('18.2–3 all capacity features saved; no actual v1 battery replay', flush=True)


def scenarios():
    cases = []
    for role, capacity, dose, gap, repeats in [('RP', 35., 15, 48, 30), ('RP', 35., 15, 24, 5),
                                            ('RP', 60., 40, 72, 12), ('SP', 110., 100, 120, 30)]:
        for age in [24., 38.]:
            state = RecoveryState(at=0.)
            series = []
            for k in range(repeats):
                state.advance(k * gap * 3600, age)
                opening = state.snapshot(capacity)
                state.consume(role, dose, capacity, str(k))
                ending = state.snapshot(capacity)
                series.append({'index': k + 1, 'opening': opening['battery'], 'exit': ending['battery'],
                               'ceiling': ending['ceiling'], 'fast_units': ending['fast_units']})
            cases.append({'role': role, 'capacity': capacity, 'dose': dose, 'gap_hours': gap, 'age': age, 'series': series})
    breaks = []
    for extra in [0, 20]:
        state = RecoveryState(fast_units=30, chronic_units=1000, at=0, last_role='RP', last_capacity=60, last_dose=30)
        before = state.snapshot(60)
        state.advance(48 * 3600, 28)
        state.consume('RP', extra, 60, 'exhibition')
        state.advance(120 * 3600, 28)
        breaks.append({'known_exhibition_pitches': extra, 'before': before, 'after_5days': state.snapshot(60)})
    assert cases[0]['series'][-1]['fast_units'] < 30, 'Routine RP pattern cannot accumulate unbounded fast debt under this rule'
    assert breaks[1]['after_5days']['battery'] < breaks[0]['after_5days']['battery']
    sensitivity = []
    for scale in [.8, 1., 1.25]:
        state = RecoveryState(at=0., fast_time_scale=scale)
        for k in range(30):
            state.advance(k * 48 * 3600, 28)
            state.consume('RP', 15, 35, str(k))
        sensitivity.append({'fast_time_scale': scale, 'role': 'RP', 'dose': 15, 'gap_hours': 48,
                            'after30': state.snapshot(35), 'selected': scale == 1.,
                            'selection_reason': 'base fixed rule, not selected from measured outcomes' if scale == 1. else 'sensitivity only'})
    save('candidate_catalog.json', {'stage': 'predeclared for18.6, no fits executed',
        'max_rule_candidates': 3, 'fast_time_scales': [.8, 1., 1.25], 'primary_fixed_scale': 1.,
        'locked': ['one physical pitch=one unit', 'capacity rules', 'chronic coefficient', 'age coefficient'],
        'selection': 'Only predefined observed target in2021–23 temporal folds; otherwise retain1 and report sensitivity. No2024 outcome/floor-rate selection.'})
    save('scenario_review.json', {'kind': 'synthetic_assumed_initial_states_not_actual_replay', 'cases': cases, 'long_break': breaks, 'sensitivity': sensitivity,
                                'selection': 'predeclared examples, no parameter selection, no true-fatigue labels'})
    print('18.4–5 fixed synthetic recovery/age/break scenarios saved; not calibration', flush=True)


def publish():
    for name, sha in v0.read(OUT / 'frozen_v0_files.json').items():
        assert v0.digest(ROOT / name) == sha, name
    summary = v0.read(OUT / 'capacity_summary.json')
    for year in [2021, 2022, 2023, 2024]:
        f = pd.read_parquet(OUT / f'capacity_features_{year}.parquet')
        original = pd.read_parquet(v0.OUT / f'appearances_{year}.parquet', columns=['appearance_id'])
        assert f.appearance_id.is_unique and set(f.appearance_id) == set(original.appearance_id)
        assert (f.history_latest_available_at.dropna() < f.loc[f.history_latest_available_at.notna(), 'entry_at']).all()
        assert f.capacity_units.between(30, 150).all()
        assert not any(k.startswith('exit') or k in ['opening', 'pitches'] for k in f.columns)
    old = v0.read(OUT / 'older_history.json')
    report = {'version': OUT.name, 'date': DATE, 'completed_slices': [f'18.{i}' for i in range(1, 6)],
              'stop': '18.5', 'protocol': protocol(), 'field_audit': v0.read(OUT / 'field_audit.json'),
              'older_history': {'selected_pitchers': len(old['selected']), 'requests': len(old['requests']),
                  'retrieved_requests': sum(x['status'] == 'retrieved' for x in old['requests']), 'rows': len(old['records']),
                  'usable_role_and_pitch_records': old['usable_role_and_pitch_records'], 'complete_career': False, 'failures': old['failures']},
              'capacity': summary, 'scenarios': v0.read(OUT / 'scenario_review.json'),
              'calibration_target_contract': v0.read(OUT / 'calibration_target_contract.json'),
              'candidate_catalog': v0.read(OUT / 'candidate_catalog.json'),
              'model_fits': 0, 'calibrated': False, 'full_v1_battery_replay': False,
              'test2025_outcomes_examined': False, 'recommendation_allowed': False, 'ui_changed': False,
              'methodNotes': ['18.1–18.5只交付資料／尺度、過去用法與容量特徵、固定恢復規則及合成情境；18.6校準、18.7完整重播、18.8畫面均未開始。',
                  '容量為假設負荷單位緩衝，不是真實最大球數；每球成本固定1，不能同時自由fit容量／耗損／恢復。',
                  '重複長先發與多局RP證據經時效、部分池化及上限限制，不用一局中位數當耐力、不按姓名加成；資料不足保留先驗與unknown履歷。',
                  '短期債務改用有限半衰期恢復，例行排班情境不再無界累債；真實觸底率是否改善須18.7，預測增益須19。',
                  '年齡只修恢復速率，賽季累積來自同一投球流慢性記憶，摘要不重複扣球；明星賽按實際投球及時距處理，季外負荷未知。',
                  '2024容量分布只作已暴露診斷，未看結果挑參數；官方較早履歷補取有界，缺漏不代表生涯從未先發，2025／26未讀。']}
    v0.save(SAMPLE, report)
    save('audit.json', {'passed': True, 'capacity_rows': summary['rows'], 'past_clock_violations': 0,
                       'v0_files_unchanged': len(v0.read(OUT / 'frozen_v0_files.json')), 'model_fits': 0,
                       'calibration_executed': False, 'actual_v1_replay_executed': False, 'stop': '18.5'})
    files = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'manifest.json']
    files += [Path(__file__), ROOT / 'backend/app/services/pitcher_battery_foundation.py', SAMPLE,
              ROOT / 'backend/scripts/export_pitcher_battery_foundation.py', ROOT / 'backend/tests/test_pitcher_battery_foundation.py']
    save('manifest.json', {'files': {p.relative_to(ROOT).as_posix(): v0.digest(p) for p in files}})
    print('18.1–18.5 published/audited; v0 unchanged,18.6 not started', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'amend_selection', 'older_sources', 'features', 'scenarios', 'publish'])
    globals()[parser.parse_args().stage]()
