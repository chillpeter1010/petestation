"""16.10 factual-baseline and no-future-policy contracts."""
import numpy as np
import pandas as pd
from scripts import build_decision_baseline_improvement as d


def frame():
    return pd.DataFrame({'game_pk': [1, 1, 2, 2], 'outgoing_pitcher_id': [10, 10, 20, 20],
                         'h': [.1, .2, .2, .1], 'g_new': [.8, .8, 1., 1.],
                         'endpoint_observed': [1, 0, 1, 1], 'y_wpa': [.05, np.nan, -.02, .03],
                         'mu_actual_wpa': [.01, .01, .01, .01], 'mu_behavior_wpa': [.02, .02, .02, .02]})


def test_zero_override_has_exact_zero_even_when_reference_bridge_nonzero():
    f = frame()
    arrays = d.paired_arrays(f, 'D0', 'wpa')
    result = d.a.ev.estimators(*arrays, weights=f.h)
    assert all(value == 0 for value in result.values())
    baseline, bridge = d.baseline_review(f, 'wpa')
    assert abs(baseline['bridge']['mean']) > .001
    assert np.isclose(baseline['reference_model_augmented']['mean'] - baseline['observation_HT']['mean'], np.average(bridge, weights=f.h))


def test_D_mixture_keeps_mass_and_baseline_on_no_override():
    p0, pj, outside = .6, np.array([.1, .2]), .1
    q = np.array([1 / 3, 2 / 3])
    for direction in [0, 1, -1]:
        fraction = .25 if direction else 0.
        cont = (1 - fraction) * p0 + fraction * (direction == -1)
        pool = (1 - fraction) * pj + fraction * q * (direction == 1)
        other = (1 - fraction) * outside
        assert np.isclose(cont + pool.sum() + other, 1)
        if not direction:
            assert np.array_equal(pool, pj) and cont == p0 and other == outside


def test_c_matching_candidate_target_removes_inverse_individual_c_tail():
    e, m, mass = .2, .9, .6
    c = np.array([.001, .599])
    q = c / mass
    assert np.allclose(q / (e * m * c), 1 / (e * m * mass))


def test_direction_cannot_read_current_action_or_future_result():
    f = pd.DataFrame({'population': [True, True], 'past_support': True, 'e_new': .3, 'm_new': .9,
                      'g_new': .99, 'lookback_complete': True, 'B_training_cutoff': 10., 'anchor_at': 20.,
                      'B_wpa': [.02, -.02], 'D_pool_n': 3, 'D_pool_mass': .8,
                      'changed': [0, 1], 'y_wpa': [-.5, .5]})
    first = d.predecision_direction(f)
    f['changed'] = [1, 0]
    f['y_wpa'] = [.9, -.9]
    assert np.array_equal(first, d.predecision_direction(f))
    assert first.tolist() == [1, -1]


def test_direction_switch_resets_persistence_and_one_per_appearance():
    f = pd.DataFrame({'decision_id': list('abcde'), 'game_pk': 1, 'team_id': 2, 'appearance_id': 3,
                      'inning': 5, 'half': 'top', 'anchor_at': np.arange(5), 'seen_pa_count': np.arange(5)})
    emitted = d.replay_d(f, [1, -1, -1, 1, 1])
    assert emitted.tolist() == [0, 0, -1, 0, 0]


def test_observation_normalized_baseline_does_not_zero_fill_unknown_denominator():
    f = frame()
    baseline, _ = d.baseline_review(f, 'wpa')
    known = f.endpoint_observed.eq(1)
    expected = np.average(f.loc[known, 'y_wpa'], weights=(f.h / f.g_new)[known])
    assert np.isclose(baseline['observation_normalized']['mean'], expected)
    assert baseline['unknown'] == 1
