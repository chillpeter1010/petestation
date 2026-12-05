"""Slice17.1–5: frozen rule-based battery, official workload, historical DOB.

2021–24 workload only. No WPA/RE/2025 labels, training, or recommendations.
"""
from __future__ import annotations
import argparse
from collections import defaultdict, deque
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import duckdb
import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_battery_prototype import BatteryState, PARAMETERS, pitch_budget, recovery_factor

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'data/research/pitcher_battery_prototype_v1'
SOURCE = ROOT / 'data/research/decision_role_observation_v2'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_battery_prototype_v1.json'
PUBLIC = ROOT / 'frontend/public/research/pitcher-battery-v1/2024'
DATE = '2026-11-23'
YEARS = [2021, 2022, 2023, 2024]
NY = ZoneInfo('America/New_York')


def read(path):
    return json.loads(path.read_text('utf-8'))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n', 'utf-8')
    temporary.replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def epoch(value):
    try:
        return pd.Timestamp(value).timestamp() if value else None
    except (TypeError, ValueError):
        return None


def protocol():
    return {
        'version': OUT.name, 'date': DATE, 'slices': [f'17.{i}' for i in range(1, 6)],
        'model': 'Fixed dual-debt stock/flow prototype; no fitted coefficients or physiologic percentage truth.',
        'parameters': PARAMETERS,
        'scope': 'Official regular-season2021–24 pitch events plus explicit official All-Star pitch events;2021 warmup, primary display2024. No2025/26 events, outcome values or Plus models are read.',
        'scale': 'battery=clip(100-slow_debt-fast_debt,0,100); ceiling=clip(100-slow_debt,0,100). Debts retain excess beyond display floor. Percent is an assumed model scale, not remaining pitch count, measured health or probability of success.',
        'time': 'Chronological physical completed-pitch events; entry snapshot uses strictly earlier events. Exit snapshot follows completed current pitches. Earlier entry cannot see own final pitch count, later role or future personal median. Equal-time entries precede charges/closures.',
        'recovery': 'Fast debt decreases linearly by role daily rate times age factor; slow debt decays with45-day half-life adjusted by age. Continuous elapsed-clock recovery including small intragame credit is an explicit v0 assumption. Recovery over a gap uses the last observed role; no automatic All-Star reset.',
        'age': 'DOB from official People API descriptor snapshot; age computed on historical entry/event date, never currentAge. Recovery factor clip(1-.012*(age-28),.8,1.1), neutral1 if missing with visible flag; coefficient is assumed, not learned causal age effect.',
        'dose': 'Per-pitch cost=role normal outing cost / prior same-role median last10 positive closed counts(min5), clipped to role range; otherwise explicit SP90/RP20 prior. One .1 slow dose at first actual pitch per appearance, zero-pitch entries do not invent warmup load. Recent/season summaries are explanatory views of the same event stream, not additional duplicate deductions.',
        'initialization': 'Internal zero-debt boundary assumption at first observed entry; numeric entry/exit withheld until28 elapsed days and3 prior closed regular appearances. Warmup is conditional initialization, not proof of full history/health. Unreliable or unreconciled load propagates an uncertainty flag for28 days; unknown battery remains null.',
        'unobserved': 'Spring training, minor leagues, playoffs, bullpen/warmup, training, injury and sleep are unmeasured. Winter/other gaps model recovery under recorded-load-only assumption; no medical clearance. Missing All-Star feed explicitly flags the relevant gap.',
        'selection': 'Constants frozen before building scores, no output-driven tuning. UI lists all2024 pitchers, default fixed MD5 mature SP case; compact examples fixed MD5 three SP and three RP, no outcome/score selection. No optimal decision labels.',
        'validation': 'Contract/clock/bounds/accounting checks only; predictive calibration postponed18–19, historical strategy qualification remains false under legacy17/new22. UI acceptance pending user.',
        'model_fits': 0, 'test2025_outcomes_examined': False, 'recommendation_allowed': False,
    }


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    p = protocol()
    if (OUT / 'protocol.json').exists():
        assert read(OUT / 'protocol.json') == p, 'Version a changed protocol instead of overwriting'
    else:
        save(OUT / 'protocol.json', p)
        files = [SOURCE / 'appearance_history.parquet', SOURCE / 'physical_history.parquet']
        save(OUT / 'frozen_inputs.json', {str(x.relative_to(ROOT)).replace('\\', '/'): digest(x) for x in files})
        old = read(ROOT / 'data/research/decision_baseline_improvement_v1/manifest.json')['files']
        save(OUT / 'frozen_D_manifest.json', old)
    print('17.1 protocol and workload inputs frozen; no fitting or2025 access', flush=True)


def fetch_json(url, path):
    if path.exists():
        return read(path)
    response = requests.get(url, timeout=(3, 10))
    response.raise_for_status()
    value = response.json()
    save(path, value)
    return value


def allstar_actors(feed):
    """Track actual pitching substitutions within a PA, rather than final matchup."""
    active, first_side = {}, {}
    by_actor = defaultdict(list)
    for play in feed['liveData']['plays']['allPlays']:
        side = play['about']['halfInning']
        terminal = int(play['matchup']['pitcher']['id'])
        events = play.get('playEvents', [])
        substitutions = [e for e in events if e.get('details', {}).get('eventType') == 'pitching_substitution']
        pid = active.get(side, terminal) if substitutions else terminal
        for event in events:
            if event.get('details', {}).get('eventType') == 'pitching_substitution':
                pid = int(event['player']['id'])
            if not event.get('isPitch'):
                continue
            at = epoch(event.get('endTime') or event.get('startTime'))
            if at is None:
                raise ValueError('All-Star pitch lacks clock')
            first_side.setdefault(side, pid)
            by_actor[pid].append(at)
        active[side] = pid
    return by_actor, first_side


def sources():
    """Resumable bounded official DOB and exhibition-load snapshots."""
    c = duckdb.connect(config={'threads': 2, 'memory_limit': '1GB'})
    ids = c.execute('SELECT DISTINCT pitcher_id FROM read_parquet(?) WHERE year BETWEEN2021 AND2024 ORDER BY pitcher_id'.replace('BETWEEN2021', 'BETWEEN 2021').replace('AND2024', 'AND 2024'), [str(SOURCE / 'appearance_history.parquet')]).fetchdf().pitcher_id.astype(int).tolist()
    people = {}
    failures = []
    for start in range(0, len(ids), 50):
        batch = ids[start:start + 50]
        url = 'https://statsapi.mlb.com/api/v1/people?personIds=' + ','.join(map(str, batch))
        path = OUT / f'raw/people_{start // 50:03}.json'
        try:
            response = fetch_json(url, path)
            for person in response.get('people', []):
                people[int(person['id'])] = {'id': int(person['id']), 'name': person.get('fullName'),
                    'birth_date': person.get('birthDate'), 'source_url': url, 'descriptor_retrieved_date': DATE}
        except (requests.RequestException, ValueError) as error:
            failures.append({'source': url, 'reason': str(error)[:180]})
        print(f'17.1 DOB batch {start // 50 + 1}/{math.ceil(len(ids) / 50)}; known={len(people)}', flush=True)
    save(OUT / 'people.json', {'people': people, 'failures': failures})
    pitches, appearances, coverage = [], [], []
    for year in YEARS:
        url = f'https://statsapi.mlb.com/api/v1/schedule?sportId=1&season={year}&gameTypes=A'
        try:
            schedule = fetch_json(url, OUT / f'raw/allstar_schedule_{year}.json')
            games = [g for day in schedule.get('dates', []) for g in day.get('games', []) if g.get('gameType') == 'A']
            assert len(games) == 1, f'Expected one MLB All-Star game, got{len(games)}'
            game = games[0]
            pk = int(game['gamePk'])
            feed = fetch_json(f'https://statsapi.mlb.com/api/v1.1/game/{pk}/feed/live', OUT / f'raw/allstar_feed_{year}.json')
            by_actor, first_side = allstar_actors(feed)
            official = {}
            for side in ['home', 'away']:
                for actor in feed['liveData']['boxscore']['teams'][side]['players'].values():
                    count = actor.get('stats', {}).get('pitching', {}).get('numberOfPitches')
                    if count is not None:
                        official[int(actor['person']['id'])] = int(count)
            assert official == {pid: len(times) for pid, times in by_actor.items()}, 'All-Star pitch identity/count reconciliation failed'
            for pid, times in by_actor.items():
                aid = f'ASG:{pk}:{pid}'
                role = 'SP' if pid in first_side.values() else 'RP'
                appearances.append({'year': year, 'game_pk': pk, 'pitcher_id': pid, 'appearance_id': aid, 'role': role,
                    'entry_at': min(times) - .001, 'available_at': max(times) + .001,
                    'official_date': game.get('officialDate'), 'actual_pitches': len(times), 'pitches': len(times), 'bad_timing': 0, 'game_type': 'A'})
                for index, at in enumerate(sorted(times)):
                    pitches.append({'year': year, 'game_pk': pk, 'pitcher_id': pid, 'appearance_id': aid, 'role': role,
                        'available_at': at, 'event_id': f'{aid}:{index}', 'time_reliable': True})
            coverage.append({'year': year, 'status': 'official_pitch_events', 'date': game.get('officialDate'), 'game_pk': pk,
                'pitches': sum(len(x) for x in by_actor.values()), 'pitchers': len(by_actor), 'boxscore_reconciled': True, 'source_url': url})
        except (requests.RequestException, ValueError, KeyError, AssertionError) as error:
            coverage.append({'year': year, 'status': 'unknown_exhibition_load', 'reason': str(error)[:180], 'source_url': url})
        print(f'17.1 All-Star{year}: {coverage[-1]["status"]}', flush=True)
    save(OUT / 'allstar.json', {'coverage': coverage, 'appearances': appearances, 'pitches': pitches})
    c.close()


def age_at(birth_date, at):
    if not birth_date:
        return None
    try:
        dob = datetime.fromisoformat(birth_date).replace(tzinfo=timezone.utc)
        return (at - dob.timestamp()) / (365.2425 * 86400)
    except ValueError:
        return None


def public_score(snapshot, supported):
    return {key: round(value, 5) if supported else None for key, value in snapshot.items()}


def replay_player(apps, physical, person, unknown_allstar_years):
    """Only event prefixes affect entry scores; closure counts update AFTER exit."""
    apps = sorted(apps, key=lambda x: (x['entry_at'], x['appearance_id']))
    lookup = {a['appearance_id']: a for a in apps}
    events = []
    for a in apps:
        events.append((float(a['entry_at']), 0, a['appearance_id'], None))
        if a['available_at'] is not None and math.isfinite(float(a['available_at'])):
            events.append((max(float(a['entry_at']), float(a['available_at'])), 2, a['appearance_id'], None))
    for p in physical:
        if p['appearance_id'] not in lookup or p['available_at'] is None or not math.isfinite(float(p['available_at'])):
            continue
        # A source-clock inconsistency becomes uncertainty at closure, never a future entry feature.
        at = max(float(p['available_at']), float(lookup[p['appearance_id']]['entry_at']))
        events.append((at, 1, p['appearance_id'], bool(p['time_reliable'])))
    events.sort(key=lambda x: (x[0], x[1], x[2]))
    state = BatteryState()
    first_seen = apps[0]['entry_at']
    histories = {'SP': deque(maxlen=10), 'RP': deque(maxlen=10)}
    closed = []
    recent = deque()
    season_pitches = defaultdict(int)
    season_entries = defaultdict(int)
    season_games = defaultdict(set)
    prior_days = set()
    rows = {}
    counts = defaultdict(int)
    bad = defaultdict(int)
    latest_pitch = None
    uncertain_until = -math.inf
    prior_exit_at = None
    prior_exit_fast = 0.
    prior_exit_slow = 0.
    birth = person.get('birth_date')
    for at, kind, aid, reliable in events:
        a = lookup[aid]
        age = age_at(birth, at)
        state.advance(at, age)
        if kind == 0:
            role = a['role']
            prior = [x for x in closed if x['closed_at'] < at]
            regular = [x for x in prior if x['game_type'] == 'R']
            warm = at - first_seen >= PARAMETERS['warmup_days'] * 86400 and len(regular) >= PARAMETERS['warmup_closed_appearances']
            supported = warm and at >= uncertain_until
            budget, budget_source = pitch_budget(role, list(histories[role]))
            while recent and recent[0] < at - 5 * 86400:
                recent.popleft()
            local_day = datetime.fromtimestamp(at, NY).date()
            ordinal = local_day.toordinal()
            streak = 0
            while ordinal - streak - 1 in prior_days:
                streak += 1
            snapshot = public_score(state.snapshot(), supported)
            rows[aid] = {
                'appearance_id': aid, 'pitcher_id': int(a['pitcher_id']), 'game_pk': int(a['game_pk']), 'year': int(a['year']),
                'role': role, 'game_type': a['game_type'], 'date': str(a['official_date'])[:10], 'entry_at': at, 'exit_at': None,
                'name': person.get('name') or str(a['pitcher_id']), 'age': round(age, 3) if age is not None else None,
                'age_factor': round(recovery_factor(age), 5), 'age_status': 'historical_DOB' if age is not None else 'neutral_age_scenario',
                'opening': snapshot['battery'], 'opening_ceiling': snapshot['ceiling'],
                'opening_fast_debt': snapshot['fast_debt'], 'opening_slow_debt': snapshot['slow_debt'],
                'opening_status': 'prototype' if supported else ('warmup_unknown' if not warm else 'source_uncertain'),
                'exit': None, 'exit_ceiling': None, 'exit_fast_debt': None, 'exit_slow_debt': None, 'exit_status': 'unknown_exit',
                'budget': budget, 'budget_source': budget_source, 'prior_same_role_n': len(histories[role]),
                'previous_pitches': regular[-1]['pitches'] if regular else None,
                'previous_exit': regular[-1]['exit'] if regular else None,
                'rest_hours': round((at - latest_pitch) / 3600, 3) if latest_pitch is not None else None,
                'recent3_pitches': sum(x['pitches'] for x in regular[-3:]),
                'pitches_3d': sum(x >= at - 3 * 86400 for x in recent), 'pitches_5d': len(recent),
                'prior_consecutive_days': streak, 'season_pitches_before': season_pitches[a['year']],
                'season_appearances_before': season_entries[a['year']], 'season_games_before': len(season_games[a['year']]),
                'prior_closed_regular_n': len(regular),
                'gap_recovered_fast': round(max(0., prior_exit_fast - state.fast), 5) if prior_exit_at is not None else None,
                'gap_recovered_slow': round(max(0., prior_exit_slow - state.slow), 5) if prior_exit_at is not None else None,
                'allstar_load_status': 'unknown_exhibition_load' if a['year'] in unknown_allstar_years and local_day.month >= 7 else 'official_events_in_history',
                'history_scope': 'recorded_regular_and_allstar_only', 'pitches': None,
            }
            # Appearance count is known at entry; current outing remains excluded in opening context.
            if a['game_type'] == 'R':
                season_entries[a['year']] += 1
                season_games[a['year']].add(a['game_pk'])
            prior_days.add(ordinal)
            state.role = role
        elif kind == 1:
            if aid not in rows:
                raise AssertionError('A pitch precedes its entry')
            row = rows[aid]
            state.consume(a['role'], 1, row['budget'], first_pitch=counts[aid] == 0)
            counts[aid] += 1
            bad[aid] += int(not reliable)
            recent.append(at)
            if a['game_type'] == 'R':
                season_pitches[a['year']] += 1
            latest_pitch = at
        else:
            row = rows[aid]
            expected = a['actual_pitches']
            if expected is None or not math.isfinite(float(expected)):
                expected = 0 if a.get('pitches') == 0 else None
            valid = expected is not None and counts[aid] == int(expected) and not bad[aid]
            if not valid:
                uncertain_until = max(uncertain_until, at + 28 * 86400)
            supported = row['opening_status'] == 'prototype' and valid and at >= uncertain_until
            snap = public_score(state.snapshot(), supported)
            row.update({'exit_at': at, 'exit': snap['battery'], 'exit_ceiling': snap['ceiling'],
                        'exit_fast_debt': snap['fast_debt'], 'exit_slow_debt': snap['slow_debt'],
                        'exit_status': 'prototype' if supported else ('warmup_unknown' if row['opening_status'] == 'warmup_unknown' and valid else 'source_uncertain'),
                        'pitches': counts[aid], 'expected_pitches': int(expected) if expected is not None else None,
                        'load_reconciled': bool(valid), 'first_boundary_assumption': 'zero_internal_debt_at_first_observation'})
            if valid:
                histories[a['role']].append(counts[aid])
                closed.append({'closed_at': at, 'pitches': counts[aid], 'exit': row['exit'], 'game_type': a['game_type']})
            prior_exit_at, prior_exit_fast, prior_exit_slow = at, state.fast, state.slow
    return list(rows.values())


def build():
    assert read(OUT / 'protocol.json') == protocol()
    c = duckdb.connect(config={'threads': 2, 'memory_limit': '1GB'})
    apps = c.execute('''SELECT year,game_pk,pitcher_id,appearance_id,role,official_date,entry_at,available_at,
        actual_pitches,pitches,bad_timing FROM read_parquet(?) WHERE year>=2021 AND year<=2024 ORDER BY pitcher_id,entry_at''', [str(SOURCE / 'appearance_history.parquet')]).fetchdf()
    physical = c.execute('''SELECT year,game_pk,pitcher_id,appearance_id,role,available_at,event_id,time_reliable
        FROM read_parquet(?) WHERE year>=2021 AND year<=2024 ORDER BY pitcher_id,available_at,event_id''', [str(SOURCE / 'physical_history.parquet')]).fetchdf()
    apps['game_type'] = 'R'
    asg = read(OUT / 'allstar.json')
    apps = pd.concat([apps, pd.DataFrame(asg['appearances'])], ignore_index=True)
    physical = pd.concat([physical, pd.DataFrame(asg['pitches'])], ignore_index=True)
    assert apps.appearance_id.is_unique and physical.event_id.is_unique
    assert set(physical.appearance_id) <= set(apps.appearance_id)
    people = read(OUT / 'people.json')['people']
    missing_asg = {r['year'] for r in asg['coverage'] if r['status'] != 'official_pitch_events'}
    groups = {pid: frame.to_dict('records') for pid, frame in physical.groupby('pitcher_id', sort=False)}
    result = []
    for index, (pid, group) in enumerate(apps.groupby('pitcher_id', sort=True)):
        records = group.astype(object).where(group.notna(), None).to_dict('records')
        result.extend(replay_player(records, groups.get(pid, []), people.get(str(int(pid)), {}), missing_asg))
        if index % 100 == 0:
            print(f'17.2–4 replayed{index + 1} pitchers; {len(result)} entries', flush=True)
    frame = pd.DataFrame(result)
    for year in YEARS:
        part = frame[frame.year.eq(year)].copy()
        part.to_parquet(OUT / f'appearances_{year}.parquet', index=False, compression='zstd')
        print(f'{year}: {len(part)} opening/exit rows; primary numeric{part.opening.notna().sum()}', flush=True)
    c.close()


def clean_rows(frame):
    return json.loads(frame.to_json(orient='records', double_precision=5))


def publish():
    frame = pd.read_parquet(OUT / 'appearances_2024.parquet')
    rows = []
    players = []
    paths = []
    for pid, group in frame.groupby('pitcher_id', sort=True):
        group = group.sort_values(['entry_at', 'appearance_id'])
        record = {'version': OUT.name, 'year': 2024, 'pitcher_id': int(pid), 'name': group.iloc[0]['name'], 'rows': clean_rows(group)}
        path = PUBLIC / f'{int(pid)}.json'
        save(path, record)
        paths.append(path)
        players.append({'id': int(pid), 'name': record['name'], 'SP': int((group.role.eq('SP') & group.game_type.eq('R')).sum()),
                        'RP': int((group.role.eq('RP') & group.game_type.eq('R')).sum()), 'numeric': int(group.opening.notna().sum()),
                        'url': f'/research/pitcher-battery-v1/2024/{int(pid)}.json'})
    examples = []
    for role in ['SP', 'RP']:
        candidates = [x for x in players if x[role] >= 10 and x['numeric'] >= 10]
        candidates.sort(key=lambda x: hashlib.md5(str(x['id']).encode()).hexdigest())
        examples.extend([read(PUBLIC / f'{x["id"]}.json') for x in candidates[:3]])
    summary = []
    for (game_type, role), group in frame.groupby(['game_type', 'role']):
        known = group[group.opening.notna()]
        summary.append({'game_type': game_type, 'role': role, 'n': len(group), 'numeric_opening': len(known),
                        'numeric_exit': int(group.exit.notna().sum()), 'age_known': int(group.age.notna().sum()),
                        'opening_floor_count': int(group.opening.eq(0).sum()), 'exit_floor_count': int(group.exit.eq(0).sum()),
                        'warmup_unknown': int(group.opening_status.eq('warmup_unknown').sum()),
                        'source_uncertain': int(group.opening_status.eq('source_uncertain').sum()),
                        'opening_median': float(known.opening.median()) if len(known) else None,
                        'exit_median': float(group.exit.median()) if group.exit.notna().any() else None,
                        'opening_min': float(known.opening.min()) if len(known) else None,
                        'opening_max': float(known.opening.max()) if len(known) else None})
    sample = {'version': OUT.name, 'date': DATE, 'protocol': protocol(), 'completed_slices': [f'17.{i}' for i in range(1, 6)],
              'year': 2024, 'summary': summary, 'players': players, 'examples': examples,
              'allstar': read(OUT / 'allstar.json')['coverage'], 'ui_acceptance': 'pending_user',
              'predictive_validation_passed': False, 'strategy_efficacy_passed': False,
              'test2025_outcomes_examined': False, 'recommendation_allowed': False,
              'methodNotes': [
                  '百分比為固定參數prototype刻度，不是量測生理體力、可投球數或醫療／調度許可；本輪沒有模型fit或預測效益驗證。',
                  '短期負荷逐球扣除、依時鐘恢復，慢性負荷另決定恢復上限。年齡僅小幅影響恢復；95／85不是青年／老將硬編目標。',
                  '分數碰到0是固定消耗／恢復參數造成的模型下限，不代表觀測到體力耗盡。後援v0下限命中偏多，保留原參數與全部結果，18需校準，不能拿0作監督真值或自動換投門檻。',
                  '開場只讀嚴格過去投球與已閉合歷史；退場才使用本場已發生球數。個人正常用量只為模型尺度，並非真實最大耐力。',
                  '近三場、三／五日、連投、季內登板與用球均可追溯，同一批球不因摘要重疊重複扣除。角色切換承接同一疲勞狀態。',
                  '首次觀測採內部零債務邊界假設，但未滿28日／3次閉合登板不顯示體力；未知來源不補正常。DOB缺值採明示中性年齡情境。',
                  '只記錄例行賽與明列的明星賽投球；春訓、小聯盟、季後賽、熱身與訓練未知。長假恢復受此條件限制，明星賽沒有統一補滿。',
                  '採2021–24負荷回放，2024為展示年度；未讀2025／26負荷或結果，也未讀WPA／RE24。原A／B／C／D及失敗資格保留。',
                  '17只交付原型；18參數校準、19預測增益、20頁面整合、21效益裁決、22保留測試分流、23歷史部署、24前瞻、25其他決策。舊17資格現對應22。']}
    save(SAMPLE, sample)
    save(OUT / 'public_manifest.json', {p.relative_to(ROOT).as_posix(): digest(p) for p in paths})
    save(OUT / 'summary.json', summary)
    print(f'17.5 published{len(players)} pitcher chunks,{len(examples)} fixed examples; UI pending user', flush=True)


def audit():
    for filename in ['frozen_inputs.json', 'frozen_D_manifest.json']:
        for name, sha in read(OUT / filename).items():
            assert digest(ROOT / name) == sha, name
    counts = duckdb.connect().execute('SELECT year,count(*) n FROM read_parquet(?) WHERE year BETWEEN2021 AND2024 GROUP BY year'.replace('BETWEEN2021', 'BETWEEN 2021').replace('AND2024', 'AND 2024'), [str(SOURCE / 'physical_history.parquet')]).fetchdf().set_index('year').n.to_dict()
    for year in YEARS:
        f = pd.read_parquet(OUT / f'appearances_{year}.parquet')
        assert f.appearance_id.is_unique
        for name in ['opening', 'exit', 'opening_ceiling', 'exit_ceiling']:
            assert f[name].dropna().between(0, 100).all(), name
        assert (f.opening.dropna() <= f.loc[f.opening.notna(), 'opening_ceiling'] + 1e-4).all()
        assert f.loc[f.opening_status.ne('prototype'), 'opening'].isna().all()
        assert f.loc[f.exit_status.ne('prototype'), 'exit'].isna().all()
        assert (f.loc[f.exit_at.notna(), 'exit_at'] >= f.loc[f.exit_at.notna(), 'entry_at']).all()
        assert (f.prior_closed_regular_n >= 3).loc[f.opening.notna()].all()
        assert int(f.loc[f.game_type.eq('R'), 'pitches'].sum()) == counts[year], 'Physical pitches must be charged exactly once'
        print(f'17 audit{year}: clock/bounds/nulls verified for{len(f)} entries', flush=True)
    sample = read(SAMPLE)
    assert not sample['test2025_outcomes_examined'] and not sample['recommendation_allowed']
    for name, sha in read(OUT / 'public_manifest.json').items():
        assert digest(ROOT / name) == sha
    save(OUT / 'audit.json', {'passed': True, 'model_fits': 0, 'source_clock_and_bounds': True,
         'frozen_D_files_unchanged': len(read(OUT / 'frozen_D_manifest.json')), 'test2025_outcomes_examined': False,
         'predictive_validation': 'not_performed', 'ui_acceptance': 'pending_user'})
    files = [p for p in OUT.rglob('*') if p.is_file() and p.name != 'manifest.json']
    files += [Path(__file__), ROOT / 'backend/app/services/pitcher_battery_prototype.py', SAMPLE,
              ROOT / 'backend/scripts/export_pitcher_battery_prototype.py', ROOT / 'backend/tests/test_pitcher_battery_prototype.py']
    save(OUT / 'manifest.json', {'files': {p.relative_to(ROOT).as_posix(): digest(p) for p in files}})
    print('17.1–5 source audit passed; efficacy and UI remain unverified', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'sources', 'build', 'publish', 'audit'])
    globals()[parser.parse_args().stage]()
