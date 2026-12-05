"""Scientific contracts for assumed battery states, not implementation-only UI tests."""
from copy import deepcopy
import math

import pytest

from app.services.pitcher_battery_prototype import BatteryState, pitch_budget, recovery_factor
from scripts.build_pitcher_battery_prototype import replay_player, age_at, protocol, allstar_actors


def test_role_dose_and_recovery_produce_nonresetting_battery():
    state = BatteryState(at=0., role='RP')
    state.consume('RP', 20, 20, first_pitch=True)
    exit_state = state.snapshot()
    assert exit_state['battery'] == pytest.approx(39.66)
    state.advance(86400., 28.)
    assert 63.66 < state.snapshot()['battery'] < 63.67
    assert state.snapshot()['battery'] < state.snapshot()['ceiling'] < 100


def test_recovery_retains_overdraft_and_never_auto_resets_on_next_appearance():
    state = BatteryState(at=0., role='RP')
    state.consume('RP', 80, 20)
    assert state.snapshot()['battery'] == 0 and state.fast == 240
    state.advance(86400., 28.)
    assert state.fast == 216 and state.snapshot()['battery'] == 0
    state.advance(30 * 86400., 28.)
    assert state.snapshot()['battery'] > 99


def test_age_changes_recovery_without_fixed_age_ceiling():
    young, old = BatteryState(fast=60, slow=8, at=0, role='SP'), BatteryState(fast=60, slow=8, at=0, role='SP')
    assert young.snapshot() == old.snapshot()
    young.advance(86400, 22)
    old.advance(86400, 40)
    assert young.snapshot()['battery'] > old.snapshot()['battery']
    assert recovery_factor(None) == 1 and .8 <= recovery_factor(50) <= 1.1
    assert age_at('1990-01-01', 1577836800) == pytest.approx(30, abs=.01)


def test_role_history_budget_shrinks_to_explicit_prior_and_is_bounded():
    assert pitch_budget('SP', [100]*4) == (90., 'role_prior')
    assert pitch_budget('SP', [150]*5) == (110., 'past_same_role_median')
    assert pitch_budget('RP', [1]*5)[0] == 12.


def fixture():
    apps, pitches = [], []
    start = 1704067200.
    for k, day in enumerate([0, 10, 20, 30]):
        at = start + day * 86400
        aid = str(k)
        apps.append({'appearance_id': aid, 'pitcher_id': 1, 'game_pk': k + 1, 'year': 2024, 'role': 'SP',
                     'game_type': 'R', 'official_date': '2024-01-01', 'entry_at': at,
                     'available_at': at + 10, 'actual_pitches': 2, 'pitches': 2, 'bad_timing': 0})
        pitches.extend([{'appearance_id': aid, 'available_at': at + x, 'time_reliable': True} for x in [1., 2.]])
    return apps, pitches


def test_entry_is_invariant_to_own_future_count_and_appended_future_games():
    apps, pitches = fixture()
    before = replay_player(apps, pitches, {'birth_date': '1990-01-01'}, set())
    assert before[0]['opening'] is None and before[3]['opening_status'] == 'prototype'
    altered = deepcopy(apps)
    altered[-1]['actual_pitches'] = altered[-1]['pitches'] = 50
    extra = [{'appearance_id': '3', 'available_at': apps[-1]['entry_at'] + 3 + k / 100, 'time_reliable': True} for k in range(48)]
    after = replay_player(altered, pitches + extra, {'birth_date': '1990-01-01'}, set())
    for field in ['opening', 'opening_ceiling', 'opening_fast_debt', 'budget', 'previous_pitches', 'season_pitches_before']:
        assert before[3][field] == after[3][field], field
    assert before[3]['exit'] > after[3]['exit']


def test_incomplete_future_outing_does_not_corrupt_its_earlier_entry():
    apps, pitches = fixture()
    before = replay_player(apps, pitches, {}, set())[-1]
    apps[-1]['actual_pitches'] = None
    apps[-1]['pitches'] = None
    after = replay_player(apps, pitches, {}, set())[-1]
    assert before['opening'] == after['opening']
    assert after['exit'] is None and after['exit_status'] == 'source_uncertain'


def test_equal_time_pitch_and_closure_do_not_enter_opening_context():
    apps, pitches = fixture()
    prior = apps[-2]
    at = apps[-1]['entry_at']
    prior['available_at'] = at
    pitches[-3]['available_at'] = at
    row = replay_player(apps, pitches, {}, set())[-1]
    assert row['season_pitches_before'] == 5
    assert row['prior_closed_regular_n'] == 2
    assert row['opening'] is None


def test_exhibition_load_is_counted_once_and_season_regular_counts_stay_separate():
    apps, pitches = fixture()
    base = replay_player(apps, pitches, {}, set())[-1]
    star = deepcopy(apps[-1])
    star.update(appearance_id='ASG', game_type='A', entry_at=star['entry_at'] - 86400,
                available_at=star['entry_at'] - 86400 + 100, actual_pitches=20, pitches=20, role='RP')
    star_pitches = [{'appearance_id': 'ASG', 'available_at': star['entry_at'] + k + 1, 'time_reliable': True} for k in range(20)]
    with_star = replay_player(apps + [star], pitches + star_pitches, {}, set())[-1]
    assert with_star['opening'] < base['opening']
    assert with_star['season_pitches_before'] == base['season_pitches_before']
    assert with_star['pitches_3d'] == 20


def test_role_switch_inherits_debt_and_zero_pitch_appearance_adds_no_dose():
    state = BatteryState(fast=30, slow=2, at=0, role='SP')
    state.consume('RP', 0, 20, first_pitch=True)
    assert state.fast == 30 and state.slow == 2
    state.consume('RP', 1, 20, first_pitch=True)
    assert state.fast == 33 and state.slow > 2


def test_protocol_does_not_claim_predictive_or_physiologic_validation():
    p = protocol()
    assert p['model_fits'] == 0 and not p['test2025_outcomes_examined'] and not p['recommendation_allowed']
    assert 'no fitted' in p['model'].lower() and 'Continuous' in p['recovery']
    with pytest.raises(ValueError):
        BatteryState(at=10).advance(9, 28)


def test_mid_pa_substitution_preserves_earlier_pitcher_identity():
    pitch = lambda t: {'isPitch': True, 'endTime': f'2023-07-11T20:00:{t:02}Z'}
    first = {'about': {'halfInning': 'top'}, 'matchup': {'pitcher': {'id': 10}}, 'playEvents': [pitch(1)]}
    second = {'about': {'halfInning': 'top'}, 'matchup': {'pitcher': {'id': 20}}, 'playEvents': [
        pitch(2), {'details': {'eventType': 'pitching_substitution'}, 'player': {'id': 20}}, pitch(3)]}
    actors, starters = allstar_actors({'liveData': {'plays': {'allPlays': [first, second]}}})
    assert {pid: len(times) for pid, times in actors.items()} == {10: 2, 20: 1}
    assert starters == {'top': 10}
