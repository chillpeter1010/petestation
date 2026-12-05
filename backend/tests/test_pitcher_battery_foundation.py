"""18.1–5 contracts: no future data, role transfer, fixed units and bounded dynamics."""
from copy import deepcopy

import pytest

from app.services.pitcher_battery_foundation import RULES, RecoveryState, profile_at, long_start


DAY = 86400.
AT = 1000 * DAY


def outing(i, role='SP', pitches=90, outs=18, bf=23, days=30, inning=1):
    return {'appearance_id': str(i), 'role': role, 'pitches': pitches, 'outs': outs, 'bf': bf,
            'available_at': AT - (days + i) * DAY, 'entry_inning': inning}


def test_future_and_equal_time_closures_cannot_change_profile():
    history = [outing(i) for i in range(10)]
    expected = profile_at(history, AT, 'RP')
    future = outing(999, pitches=160)
    future['available_at'] = AT
    assert profile_at(history + [future], AT, 'RP') == expected
    future['available_at'] = AT + DAY
    assert profile_at(history + [future], AT, 'RP') == expected


def test_older_year_release_clock_does_not_make_old_exposure_recent():
    history = [outing(i, pitches=100) for i in range(10)]
    for row in history:
        row['occurred_at'] = AT - 900 * DAY
    p = profile_at(history, AT, 'RP')
    assert p['sustained_SP_observed'] and p['long_SP_n_recent'] == 0
    assert p['capacity_units'] == RULES['capacity_prior']['RP']
    assert p['last_long_SP_days'] == 900


def test_short_RP_use_is_not_treated_as_low_maximum_capacity():
    short = [outing(i, role='RP', pitches=10, outs=3, bf=3, inning=9) for i in range(10)]
    p = profile_at(short, AT, 'RP')
    assert p['capacity_units'] == RULES['capacity_prior']['RP']
    assert p['usage_proxy'] == 'late_ninth_proxy'
    assert p['capacity_source'] == 'role_prior'


def test_missing_historical_entry_innings_are_not_late_role_zeroes():
    history = [outing(i, role='RP', pitches=12, outs=3, bf=3, inning=None) for i in range(10)]
    p = profile_at(history, AT, 'RP')
    assert p['late_ninth_share'] is None and p['setup_share'] is None
    assert p['prior_RP_inning_known_n'] == 0
    assert p['usage_proxy'] not in ['late_ninth_proxy', 'setup_proxy']


def test_sustained_SP_transfers_capacity_but_does_not_last_forever():
    history = [outing(i, pitches=100) for i in range(20)]
    p = profile_at(history, AT, 'RP')
    assert p['sustained_SP_observed'] and p['capacity_units'] > RULES['capacity_prior']['RP']
    older = profile_at(history, AT + 800 * DAY, 'RP')
    assert older['sustained_SP_observed'] and older['capacity_units'] == RULES['capacity_prior']['RP']
    assert older['long_SP_n_recent'] == 0


def test_one_long_start_is_not_sustained_evidence_and_missing_history_is_not_never():
    p = profile_at([outing(0)], AT, 'RP')
    assert not p['sustained_SP_observed'] and p['capacity_source'] == 'role_prior'
    assert profile_at([], AT, 'RP')['career_evidence_status'] == 'not_established_not_never'


def test_opener_proxy_and_a_bad_early_exit_do_not_erase_long_history():
    short = [outing(i, pitches=25, outs=3, bf=5) for i in range(5)]
    assert profile_at(short, AT, 'SP')['opener_like']
    long = [outing(i + 20) for i in range(5)]
    p = profile_at(short + long, AT, 'SP')
    assert p['sustained_SP_observed'] and not p['opener_like']
    assert p['capacity_units'] >= RULES['capacity_prior']['SP']


def test_long_start_requires_length_and_load_not_only_GS():
    assert long_start(outing(0))
    assert not long_start(outing(0, pitches=90, outs=3, bf=9))
    bad = outing(0)
    bad['bf'] = None
    assert not long_start(bad)


def test_bulk_RP_capacity_uses_repeated_evidence_with_shrinkage():
    history = [outing(i, role='RP', pitches=50, outs=9, bf=12) for i in range(10)]
    p = profile_at(history, AT, 'RP')
    assert 35 < p['capacity_units'] < 62.5
    assert p['capacity_source'] == 'multi_inning_RP_evidence'


def test_role_change_and_zero_pitch_entry_cannot_reset_debt_or_prior_dose():
    s = RecoveryState(at=0)
    s.consume('SP', 100, 110, 'old')
    before = deepcopy(s)
    s.consume('RP', 0, 50, 'new')
    assert s == before
    s.consume('RP', 1, 50, 'new')
    assert s.fast_units == 101 and s.last_dose == 1


def test_capacity_scale_is_separate_from_pitch_units_and_percent():
    a, b = RecoveryState(), RecoveryState()
    a.consume('RP', 25, 35, 'x')
    b.consume('RP', 25, 60, 'x')
    assert a.fast_units == b.fast_units == 25
    assert b.snapshot(60)['battery'] > a.snapshot(35)['battery']
    assert a.snapshot(35, known=False)['battery'] is None


def test_regular_every_other_day_load_has_finite_fixed_point_not_unbounded_drift():
    s = RecoveryState(at=0)
    for k in range(100):
        s.advance(k * 48 * 3600, 28)
        s.consume('RP', 15, 35, str(k))
    assert 15 < s.fast_units < 20
    assert 0 <= s.snapshot(35)['battery'] <= s.snapshot(35)['ceiling'] <= 100


def test_big_dose_debt_is_not_discarded_at_display_floor():
    s = RecoveryState(at=0)
    s.consume('RP', 150, 35, 'x')
    assert s.fast_units == 150 and s.snapshot(35)['battery'] == 0
    s.advance(18 * 3600, 28)
    assert s.fast_units > 35 and s.snapshot(35)['battery'] == 0


def test_large_known_outing_can_slow_recovery_even_with_more_capacity():
    short = RecoveryState(at=0)
    long = RecoveryState(at=0)
    short.consume('RP', 15, 35, 'x')
    long.consume('RP', 60, 70, 'x')
    assert long.fast_half_life(28) > short.fast_half_life(28)


def test_age_only_changes_rates_and_long_break_has_no_forced_reset():
    young = RecoveryState(fast_units=20, chronic_units=1000, at=0)
    old = deepcopy(young)
    assert young.snapshot(35) == old.snapshot(35)
    young.advance(48 * 3600, 24)
    old.advance(48 * 3600, 40)
    assert young.snapshot(35)['battery'] > old.snapshot(35)['battery']
    assert old.fast_units > 0 and old.chronic_units > 0


def test_continuous_clock_is_partition_invariant_with_constant_known_conditions():
    a = RecoveryState(fast_units=20, chronic_units=900, at=0)
    b = deepcopy(a)
    a.advance(72 * 3600, 28)
    b.advance(24 * 3600, 28)
    b.advance(72 * 3600, 28)
    assert a.snapshot(35)['battery'] == pytest.approx(b.snapshot(35)['battery'])
    with pytest.raises(ValueError):
        a.advance(1, 28)


def test_recovery_sensitivity_has_declared_direction_without_changing_capacity():
    fast = RecoveryState(fast_units=20, chronic_units=100, at=0, fast_time_scale=.8)
    slow = RecoveryState(fast_units=20, chronic_units=100, at=0, fast_time_scale=1.25)
    fast.advance(24 * 3600, 28)
    slow.advance(24 * 3600, 28)
    assert fast.snapshot(35)['battery'] > slow.snapshot(35)['battery']
    assert fast.chronic_units == pytest.approx(slow.chronic_units)
