from hashlib import sha256
import json

import duckdb

from app.services.pitch_choice_v2_service import _feature_sql, _previous, _sequence_sql, _windows_sql, schedule_rows


def test_same_date_history_and_unclassified_predecessor(tmp_path):
    events = """
        VALUES (DATE '2026-05-01', 1, 1, 'FF', 'Fastball', 'ball'),
               (DATE '2026-05-02', 2, 1, 'SI', 'Fastball', 'called_strike'),
               (DATE '2026-05-02', 3, 1, 'SL', 'Breaking', 'called_strike'),
               (DATE '2026-05-02', 3, 2, NULL, NULL, 'automatic_ball'),
               (DATE '2026-05-02', 3, 3, 'FC', 'Fastball', 'called_strike')
    """
    with duckdb.connect() as conn:
        conn.execute(f"""CREATE TEMP TABLE raw_pitches AS
            SELECT *, concat(game_pk, ':', pitch_number) AS decision_id, 1 AS at_bat_number,
                   805299 AS pitcher_id, 44 AS batter_id, 55 AS catcher_id, 'Example' AS pitcher_name,
                   'RP' AS role, 'L' AS pitcher_hand, 'R' AS batter_side, 0 AS balls, 0 AS strikes,
                   0 AS outs, '000' AS base_state, 10 AS inning, 'Top' AS inning_half, 0 AS score_margin,
                   NULL::VARCHAR AS excluded, 90.0 AS velo, false AS swing, false AS whiff,
                   false AS outside, false AS bbe, NULL::DOUBLE AS exit_velo
            FROM ({events}) AS events(game_date, game_pk, pitch_number, pitch_type, family, description)""")
        conn.execute('CREATE TEMP TABLE sequenced AS ' + _sequence_sql())
        conn.execute('CREATE TEMP TABLE histories AS ' + _windows_sql())
        _previous(conn, 2021, tmp_path, tmp_path / 'unused.json')
        fields = "prior_pitch_number, prior_pitch_type, prior_pitch_result, prior_pitcher_mix, prior_game_mix, candidate_pitch_types"
        row = conn.execute(f"SELECT {fields} FROM ({_feature_sql(2026)}) WHERE decision_id='3:3'").fetchone()
        assert row == (2, None, 'automatic_ball', {'FF': 1}, {'SL': 1}, [])
        assert conn.execute(f"SELECT prior_pitch_number FROM ({_feature_sql(2026)}) WHERE decision_id='3:1'").fetchone() == (None,)


def test_schedule_gate_keeps_original_resumption_flag_across_duplicate_entries(tmp_path):
    venue = tmp_path / 'venues'
    venue.mkdir()
    final = {'abstractGameState': 'Final'}
    game = dict(gamePk=1, gameType='R', officialDate='2026-05-01', status=final)
    regular = dict(game, gamePk=2)
    raw = json.dumps({'dates': [
        {'date': '2026-05-01', 'games': [dict(game, resumeDate='2026-05-02T17:00:00Z'), regular]},
        {'date': '2026-05-02', 'games': [game]},
    ]}).encode()
    (venue / 'schedule.json').write_bytes(raw)
    path = venue / 'manifest.json'
    path.write_text(json.dumps({'years': {'2026': {'venue_conflicts': [], 'sources': {
        'schedule': {'path': 'schedule.json', 'sha256': sha256(raw).hexdigest()}}}}}), encoding='utf-8')
    schedule, _ = schedule_rows(tmp_path, 2026, path)
    reasons = schedule.set_index('game_pk')['schedule_reason']
    assert reasons.dropna().to_dict() == {1: 'resumed_or_conflicting_game'}
    assert reasons.isna().loc[2]
