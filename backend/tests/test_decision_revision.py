"""Scientific contracts for fixed-panel entropy calibration and own actors."""
import numpy as np
import pandas as pd
from scripts import build_decision_revision as r


def test_entropy_weights_share_target_without_outcomes():
    x = np.linspace(-2, 2, 1001)[:, None]
    weights, converged = r.entropy_tilt(x, np.ones(len(x)), np.array([.4]), .001)
    assert converged and np.all(weights > 0)
    assert abs(weights.sum() - len(x)) < 1e-8
    assert abs(np.average(x[:, 0], weights=weights) - .4) < .002


def test_benchmark_keeps_forecast_missingness_and_interactions():
    frame = pd.DataFrame({key: [0., 1., 2., 3., 4., 5.] for key in r.m.NUM})
    for key in r.m.CAT:
        frame[key] = ['a', 'a', 'b', 'b', 'c', 'c']
    frame['pitch_band'] = ['low', 'low', 'mid', 'mid', 'high', 'high']
    frame['changed'] = [0, 1, 0, 1, 0, 1]
    frame['forecast1_nonout'] = [np.nan, .3, .4, .5, .6, .7]
    x, scale = r.benchmark(frame)
    assert 'forecast1_nonout:value' in x
    assert 'forecast1_nonout:missing' in x
    assert any(k.startswith('base_statexouts=') for k in x)
    assert 'pool_age_x_pitches:value' in x
    assert np.isfinite(x.to_numpy()).all() and (scale > 0).all()


def test_actor_extras_use_requested_pitcher_and_keep_missing():
    frame = pd.DataFrame({key: [0., 0.] for key in r.m.NUM})
    for key in r.m.CAT:
        frame[key] = 'unknown'
    frame['decision_id'] = ['a', 'b']
    actors = pd.DataFrame({'decision_id': ['a', 'a'], 'pitcher_id': [10, 20]})
    for key in r.QUALITY + r.MATCH_NUM:
        actors[key] = [1., 2.]
    for key in r.MATCH_CAT:
        actors[key] = ['L', 'R']
    result = r.extras(frame, actors, pd.Series([20, 99]))
    assert result.own_recent_stuff.iloc[0] == 2.
    assert result.own_hand.iloc[0] == 'R'
    assert np.isnan(result.own_recent_stuff.iloc[1])
    assert result.own_hand.iloc[1] == 'unknown'
