import duckdb
import pandas as pd
import pytest

from app.api.schemas.common import BatterLeaderboardRow
from app.services import batter_service, batter_swing_matchup_service as matchup
from app.services.batter_metric_contract import add_batter_discipline_flags
from app.services.batter_stuff_attack_service import (
    _add_competitive_swing_flag, _add_metric_flags, _axis_metrics, _metric_set,
)
from app.services.batter_swing_regression_service import _grouped_axes


def sample():
    descriptions = ["hit_into_play", "foul_tip", "swinging_strike", "swinging_pitchout",
                    "bunt_foul_tip", "hit_into_play", "hit_into_play", "called_strike"]
    rows = []
    for i, desc in enumerate(descriptions):
        bunt = i in {4, 5}
        rows.append(dict(batter=1, game_pk=1, at_bat_number=i+1, pitch_number=1,
            game_date="2026-05-01", game_type="R", description=desc,
            events="single" if desc == "hit_into_play" else "strikeout" if desc != "called_strike" else "walk",
            des="Singles on a BUNT ground ball" if i == 5 else "",
            stand="R" if i % 2 else "L", p_throws="R", batter_team="BOS", pitcher_team="NYY",
            pitch_type="FF" if i >= 2 else "SL", pitch_stuff_plus=120,
            balls=0, strikes=0, plate_x=0.1, plate_z=2.5, sz_bot=1.5, sz_top=3.5,
            bat_speed=10 if bunt else 70+i if i != 7 else None,
            launch_speed=20 if i == 5 else 100 if i == 0 else None,
            launch_speed_angle=1 if i == 5 else 6 if i == 0 else None,
            launch_angle=10 if i == 5 else 20 if i == 0 else None,
            estimated_ba_using_speedangle=None, estimated_slg_using_speedangle=None,
            estimated_woba_using_speedangle=.6 if i == 0 else None,
            woba_value=.9 if desc == "hit_into_play" else .7 if i == 7 else 0,
            woba_denom=1, swing_length=7, attack_angle=12, swing_path_tilt=30,
            delta_run_exp=.1, miss_distance=3, zone=5, offense_team="BOS"))
    return pd.DataFrame(rows)


def test_sql_personal_stuff_and_vector_axes_match_units_and_bunt_rules(tmp_path, monkeypatch):
    frame = sample()
    folder = tmp_path / "MLB2026"
    folder.mkdir()
    with duckdb.connect(str(folder / "mlb_2026.duckdb")) as conn:
        conn.register("frame", frame)
        conn.execute("CREATE TABLE pitches AS SELECT * FROM frame")
    monkeypatch.setattr(batter_service.settings, "data_dir", tmp_path)
    full = _add_metric_flags(_add_competitive_swing_flag(frame))
    actual = _axis_metrics(full, _metric_set(full))
    sql = batter_service.list_batter_leaderboard(2026)[0]
    for key, name, factor in (("avg_bat_speed", "avg_bat_speed", 1), ("avg_exit_velocity", "avg_ev", 1),
            ("whiff_pct", "whiff_rate", 100), ("hard_hit_pct", "hard_hit_rate", 100), ("barrel_pct", "barrel_rate", 100)):
        assert actual[key] == pytest.approx(sql[name] * factor, abs=.001)
    assert actual["avg_exit_velocity"] == 100
    assert actual["hard_hit_pct"] == pytest.approx(100/3, abs=.001)  # All 3 BBE, not only 2 measured.
    assert actual["whiff_pct"] == pytest.approx(400/7, abs=.001)
    # Filtering retains the original season cutoff instead of recalculating it per FF/hand/bin.
    filtered = full[full.pitch_type.eq("FF")]
    vector = _grouped_axes(filtered)[1][0]
    expected = _axis_metrics(filtered, _metric_set(filtered))
    for key in ("avg_bat_speed", "avg_exit_velocity", "contact_pct", "whiff_pct", "barrel_pct"):
        assert vector[key] == pytest.approx(expected[key])
    assert matchup.filtered_batting_metrics(2026, {"FF"}, data_dir=tmp_path)[1]["avg_bat_speed"] == pytest.approx(expected["avg_bat_speed"])


def test_missing_quality_source_is_null_but_a_measured_zero_is_valid():
    frame = sample()
    frame["launch_speed"] = None
    frame["launch_speed_angle"] = None
    prepared = _add_metric_flags(frame)
    assert _metric_set(prepared).hard_hit_pct is None
    assert _metric_set(prepared).barrel_pct is None
    assert _grouped_axes(prepared)[1][0]["hard_hit_pct"] is None
    frame.loc[0, "launch_speed"] = 50
    assert _metric_set(_add_metric_flags(frame)).hard_hit_pct == 0


def test_nullable_integer_barrel_source_keeps_all_bbe_denominator():
    frame = sample()
    frame["launch_speed_angle"] = frame["launch_speed_angle"].astype("Int64")
    prepared = _add_metric_flags(frame)
    assert _metric_set(prepared).barrel_pct == pytest.approx(100/3, abs=.001)
    assert _grouped_axes(prepared)[1][0]["barrel_pct"] == pytest.approx(100/3, abs=.001)


def test_contact_whiff_are_complementary_in_batter_panels_including_rare_events():
    flags = add_batter_discipline_flags(sample())
    assert flags._is_swing.sum() == 7
    assert flags._is_whiff.sum() == 4
    assert flags._is_contact.sum() == 3
    assert not (flags._is_contact & flags._is_whiff).any()


def test_missing_expected_bbe_is_not_zero_or_actual_outcome_and_api_keeps_supplements(tmp_path, monkeypatch):
    folder = tmp_path / "MLB2026"
    folder.mkdir()
    with duckdb.connect(str(folder / "mlb_2026.duckdb")) as conn:
        conn.register("source", sample())
        conn.execute("CREATE TABLE pitches AS SELECT * FROM source")
    monkeypatch.setattr(batter_service.settings, "data_dir", tmp_path)
    payload = batter_service.list_batter_leaderboard(2026)[0]
    assert payload["xba"] is None and payload["xslg"] is None and payload["xwoba"] is None
    wire = BatterLeaderboardRow.model_validate(payload).model_dump()
    for field in ("avg_bat_speed", "chase_rate", "sweet_spot_rate", "batting_run_value"):
        assert field in wire and wire[field] == payload[field]
