import pandas as pd

from scripts.build_catcher_pitch_choice_leaderboard import summarize


def test_pair_gain_uses_same_full_sample_and_keeps_unsupported_gain_missing():
    rows = []
    for catcher in (1, 2):
        for i in range(1000):
            supported = catcher == 1 and i < 400
            rows.append(dict(catcher_id=catcher, game_pk=i // 50, pitcher_id=i % 5, exact_loss=1.,
                             baseline_loss=1.02 if supported else 1., pair_gain=.02 if supported else 0.,
                             pair_supported=supported, hit=i % 2 == 0))
    first, second = summarize(pd.DataFrame(rows), {})
    assert first['pair_gain_per_1000'] == 8.
    assert first['pair_interval90'] == [8., 8.]
    assert first['exact_top1_pct'] == 50.
    assert second['qualified'] and not second['pair_qualified']
    assert second['pair_gain_per_1000'] is None and second['pair_interval90'] is None
