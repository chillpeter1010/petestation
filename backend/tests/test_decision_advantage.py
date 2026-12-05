"""Joint-action DR identity, target weighting and temporal replay contracts."""
import numpy as np
import pandas as pd
from scripts import build_decision_advantage as a


def test_joint_dr_integrates_candidate_and_observation_probability():
    # Exact finite expectation, including outside-pool and missing outcomes.
    p = np.array([.6, .12, .08, .2])
    q = np.array([0., .25, .75, 0.])
    truth = np.array([.01, .03, .05, -.2])
    actual_mu = np.array([-.01, .07, .02, .0])  # deliberately wrong nuisance Q
    current_mu, pool_mu = -.01, .25 * .07 + .75 * .02
    terms, frequencies = [], []
    for action in range(4):
        for observed, chance in [(True, .8), (False, .2)]:
            w0 = (1 / p[0] / .8) if action == 0 else 0.
            w1 = q[action] / p[action] / .8
            score = a.dr_score(np.array([truth[action] if observed else np.nan]), np.array([actual_mu[action]]),
                               np.array([pool_mu]), np.array([current_mu]), np.array([w1]), np.array([w0]), np.array([observed]))[0]
            terms.append(score)
            frequencies.append(p[action] * chance)
    assert np.isclose(np.dot(terms, frequencies), .25 * .03 + .75 * .05 - .01)


def test_unknown_score_retains_model_part_without_imputing_observed_outcome():
    value = a.dr_score(np.array([np.nan]), np.array([.4]), np.array([.3]), np.array([.1]),
                       np.array([5.]), np.array([2.]), np.array([False]))
    assert np.isclose(value[0], .2)


def test_B_feature_whitelist_excludes_predictions_actions_and_future_labels():
    forbidden = {'changed', 'actual_actor', 'actual_target_batter_id', 'y_wpa', 'y_re24', 'phi_wpa',
                 'phi_re24', 'hgb_full_run', 'mu_pool_wpa', 'endpoint_observed', 'endpoint_at', 'B_wpa'}
    assert not forbidden.intersection(a.NUM + a.CAT)


def test_support_gaps_reset_persistence_and_do_not_remove_clock_rows():
    frame = pd.DataFrame({'decision_id': list('abcde'), 'game_pk': 1, 'team_id': 2, 'appearance_id': 3,
                          'role': 'SP', 'inning': 5, 'half': 'top', 'anchor_at': np.arange(5),
                          'seen_pa_count': np.arange(5), 'study_support': [True, False, True, True, True]})
    emitted = a.replay_scores(frame, np.ones(5), .5)
    assert emitted.tolist() == [False, False, False, True, False]


def test_balance_flags_missingness_even_when_observed_values_match():
    observed = pd.DataFrame({'x': [1., 1., np.nan, np.nan]})
    target = pd.DataFrame({'x': [1., 1., 1., np.nan]})
    report, fields = a.compare_balance(observed, target, np.ones(4), np.ones(4), ['x'], [])
    assert any(f['field'] == 'x:missing' and abs(f['after']) > .1 for f in fields)
    assert report['passed'] is False


def test_target_density_is_applied_once_in_policy_estimate():
    truth = np.array([1., 3.])
    zeros = np.zeros(2)
    value = a.ev.estimators(truth, zeros, zeros, zeros, np.ones(2), zeros,
                            np.ones(2, bool), weights=np.array([1., 3.]))
    assert np.isclose(value['DR'], 2.5)
