"""Sample ceiling, replay and reward-column exclusion for16.11.1."""
import numpy as np
import pandas as pd
import pytest
from scripts import audit_decision_feasibility as a


def test_kish_ceiling_cannot_be_fixed_by_weight_scale_or_duplicate_options():
    weights = np.array([.1, .5, 2., 8.])
    result = a.effective_size(weights)
    assert result['ess'] <= result['n'] == 4
    assert np.isclose(result['ess'], a.effective_size(25 * weights)['ess'])
    assert a.effective_size(np.ones(27))['ess'] == 27
    assert a.effective_size(np.ones(35))['ess'] == 35
    assert a.effective_size([0., 0.])['equal_weight_ceiling'] == 0


@pytest.mark.parametrize('weights', [[-1., 2.], [np.nan], [np.inf]])
def test_invalid_weights_are_not_silently_counted(weights):
    with pytest.raises(AssertionError):
        a.effective_size(weights)


def test_replay_reason_counts_preserve_frozen_D_including_gaps_switches_cooldown():
    f = pd.DataFrame({'decision_id': list('abcdefghijk'), 'game_pk': 1, 'team_id': 2,
                      'appearance_id': [3]*5 + [4]*6, 'inning': [5]*9 + [6]*2,
                      'half': 'top', 'anchor_at': np.arange(11),
                      'seen_pa_count': [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12],
                      'D_proposed': [1, 1, 1, -1, -1, 1, 1, 1, 1, -1, -1]})
    result = a.replay_diagnostics(f)
    assert np.array_equal(result.direction, a.d.replay_d(f, f.D_proposed))
    assert set(result.reason) >= {'emitted', 'appearance_already_intervened', 'awaiting_same_direction_persistence'}
    assert result.iloc[7].run_length == 1
    # A new appearance can still be in team cooldown, even with persistence.
    f.loc[0:1, 'D_proposed'] = 0
    f.loc[2:3, 'D_proposed'] = 1
    f.loc[4:5, 'appearance_id'] = 4
    f.loc[4:5, 'D_proposed'] = 1
    result = a.replay_diagnostics(f)
    assert result.iloc[5].reason == 'team_cooldown'
    assert np.array_equal(result.direction, a.d.replay_d(f, f.D_proposed))


def test_column_allowlist_excludes_rewards_and_unobserved_future_labels():
    columns = a.FCOLS + a.CCOLS
    assert not any(name.startswith(('y_', 'future_')) for name in columns)
    assert {'B_wpa', 'B_training_cutoff', 'anchor_at'} <= set(columns)
    # Logged matches are diagnostics, not predecision eligibility features.
    assert {'changed', 'endpoint_observed', 'chosen'} <= set(columns)
