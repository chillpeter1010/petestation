from datetime import date

import pandas as pd

from app.services.pitcher_scout_service import _context, _pr
from scripts.evaluate_pitcher_scout import _walk_forward


def test_forecast_never_uses_same_day_or_other_role_as_history():
    rows = []
    for day, game, role in ((1, 1, 'SP'), (2, 2, 'SP'), (2, 3, 'SP'), (3, 4, 'RP'), (4, 5, 'SP')):
        rows.append(dict(day=date(2026, 6, day), pitcher=7, game_pk=game, role=role, pitch_type='FF',
                         pitches=12, velo_sum=1080., velo_n=12))
    result = _walk_forward(pd.DataFrame(rows))
    assert result['SP']['without_history'] == 3
    assert result['RP']['without_history'] == 1
    assert len(result['SP']['mix']) == len(result['SP']['velocity']) == 1
    assert result['SP']['velocity'][0].tolist() == [0., 0., 0.]


def test_context_uses_split_denominators_and_actual_event_keys():
    rows = []
    for i in range(100):
        rows.append(dict(day=pd.Timestamp('2026-06-01'), game_pk=1, pitcher=7, at_bat_number=i + 1, pitch_number=1,
                         stand='L' if i < 50 else 'R', balls=0, strikes=0, pitch_type='SL' if i < 50 else 'FF'))
    tags = _context(pd.DataFrame(rows))
    tag = next(tag for tag in tags if tag['label'] == '面對左打增加變化球系')
    assert (tag['n'], tag['baseline_n'], tag['value'], tag['reference']) == (50, 50, 100., 0.)
    assert [row['at_bat_number'] for row in tag['evidence']] == [50, 49, 48]
    assert not _context(pd.DataFrame(rows[:51]))


def test_pr_requires_supported_reference_and_reverses_hard_hit():
    frame = pd.DataFrame([dict(pitches=100, hard_n=100, hard_sum=100 * index) for index in range(20)])
    assert _pr(frame, frame.iloc[0], 'hard', direction='lower')['pr'] == 100
    assert _pr(frame.iloc[:19], frame.iloc[0], 'hard')['pr'] is None
