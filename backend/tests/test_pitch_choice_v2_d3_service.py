import numpy as np
import pandas as pd

from app.services.pitch_choice_v2_d3_service import (
    Batch, FAMILY_NAMES, MAPS, PITCH_CODES, TYPE_INDEX, _options, _predict, _select, family_probabilities,
)


def test_exact_codes_keep_positive_support_and_family_masses_match():
    probability = np.full(len(PITCH_CODES), 1 / len(PITCH_CODES), dtype='float32')
    base = probability[None, :]
    counts = {name: np.zeros_like(base) for name in MAPS}
    counts['pitcher'][0, TYPE_INDEX['SI']] = 12
    batch = Batch(pd.DataFrame(), np.array([TYPE_INDEX['KC']]), np.array([1]), base, base, counts,
                  np.array([False]), np.array([True]), np.array([False]))
    result = _predict(batch, probability, 'pitcher_context', (), {'pitcher_strength': 30., 'context': 0.})
    family = family_probabilities(result)
    np.testing.assert_allclose(result.sum(axis=1), [1.], atol=1e-6)
    np.testing.assert_allclose(family.sum(axis=1), [1.], atol=1e-6)
    assert result[0, TYPE_INDEX['SI']] > result[0, TYPE_INDEX['KC']] > 0
    assert family.argmax() == FAMILY_NAMES.index('Fastball')


def test_selection_adds_supported_pair_and_rejects_exact_loss_regression():
    variants = _options()
    counts = np.full(12, 100)
    scores = {name: (.89, 1.68) for name in variants}
    scores['pitcher_only'] = (.92, 1.70)
    scores['pitcher_context'] = (.90, 1.68)
    scores['pitcher_context+pair'] = (.88, 1.67)
    scores['pitcher_context+catcher'] = (.85, 1.69)
    records = {name: ({}, {'family': family * counts, 'exact': exact * counts}) for name, (family, exact) in scores.items()}
    selected, trace = _select(records, counts, variants)
    assert selected == 'pitcher_context+pair'
    assert not next(row for row in trace if row['to'] == 'pitcher_context+catcher')['passes']
