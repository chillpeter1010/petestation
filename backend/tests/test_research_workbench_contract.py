"""A1 join/identity/unit boundary examples, not a regression/model evaluation."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.api.schemas.research_workbench import ResearchDataset

EXAMPLES = json.loads(
    (Path(__file__).resolve().parents[2] / "data/sample/petehub_research_workbench_contract_v1.json")
    .read_text(encoding="utf-8")
)


def test_two_batters_and_two_pitchers_preserve_identity_null_and_units():
    batters, pitchers = [ResearchDataset.model_validate(example) for example in EXAMPLES]
    assert len(batters.rows) == len(pitchers.rows) == 2
    assert batters.rows[0].values["swing_pct"].value == 0  # Genuine zero survives.
    assert batters.rows[1].values["xwoba"].value is None
    assert batters.rows[1].teams == ["AAA", "BBB"]  # One traded player, one row.
    assert batters.metrics[0].scale == "percent_100"
    assert pitchers.rows[0].values["innings_pitched"].value == pytest.approx(19 / 3)
    assert pitchers.rows[0].values["innings_pitched"].value != 6.1
    assert pitchers.metrics[1].denominator == "all BBE faced"


def test_whole_season_summary_cannot_join_date_window_but_explicit_null_can():
    data = deepcopy(EXAMPLES[0])
    data["scope"].update(grain="player_window", start_date="2026-06-01", end_date="2026-06-30")
    data["scope_id"] = "synthetic_batter_june_v1"
    with pytest.raises(ValidationError, match="incompatible source/grain/filter"):
        ResearchDataset.model_validate(data)
    for row in data["rows"]:
        for cell in row["values"].values():
            cell.update(value=None, status="incompatible_scope", supported_n=None,
                        reason="Whole-season source cannot answer this window.")
    assert ResearchDataset.model_validate(data).rows[0].values["xwoba"].value is None


@pytest.mark.parametrize("case", ["alias", "traded_duplicate", "role", "unknown_key", "support", "filter"])
def test_reject_ambiguous_identity_and_unsupported_joins(case):
    data = deepcopy(EXAMPLES[0])
    if case == "alias":
        data["metrics"][1]["aliases"] = ["swing_pct"]
    elif case == "traded_duplicate":
        row = deepcopy(data["rows"][0])
        row["observation_id"] = "another-team-row"
        data["rows"].append(row)
    elif case == "role":
        data["metrics"][0]["role"] = "pitcher"
    elif case == "unknown_key":
        data["rows"][0]["values"]["swing"] = data["rows"][0]["values"].pop("swing_pct")
    elif case == "support":
        data["rows"][0]["values"]["swing_pct"]["supported_n"] = 0
    else:
        # Even a matching source scope cannot bypass metric filter capability.
        data["scope"]["filters"] = {"opponent_hand": "R"}
        data["sources"]["example"]["scope"]["filters"] = {"opponent_hand": "R"}
    with pytest.raises(ValidationError):
        ResearchDataset.model_validate(data)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1, 101, None])
def test_invalid_percentage_or_missing_value_cannot_claim_available(value):
    data = deepcopy(EXAMPLES[0])
    data["rows"][0]["values"]["swing_pct"]["value"] = value
    with pytest.raises(ValidationError):
        ResearchDataset.model_validate(data)


def test_native_xwoba_is_not_clamped_to_probability_and_empty_dataset_is_valid():
    data = deepcopy(EXAMPLES[0])
    data["rows"][0]["values"]["xwoba"]["value"] = 1.2
    ResearchDataset.model_validate(data)
    data["rows"] = []
    assert ResearchDataset.model_validate(data).rows == []


def test_fixtures_cannot_claim_production():
    data = deepcopy(EXAMPLES[1])
    data["purpose"] = "production"
    with pytest.raises(ValidationError, match="fixtures cannot be published"):
        ResearchDataset.model_validate(data)


def test_pitch_type_mode_needs_real_pitch_type_sources_and_distinct_row_keys():
    data = deepcopy(EXAMPLES[1])
    data["scope"]["grain"] = "player_pitch_type"
    data["scope_id"] = "synthetic_pitcher_by_type_v1"
    with pytest.raises(ValidationError, match="pitch_type must occur"):
        ResearchDataset.model_validate(data)
    for row in data["rows"]:
        row["pitch_type"] = "FF"
    with pytest.raises(ValidationError, match="incompatible source/grain/filter"):
        ResearchDataset.model_validate(data)
    # Simulate a genuinely compatible builder, never broadcast season values.
    data["sources"]["example"]["scope"]["grain"] = "player_pitch_type"
    for metric in data["metrics"]:
        metric["grains"] = ["player_pitch_type"]
    ResearchDataset.model_validate(data)


def test_limited_and_stale_retain_reference_values_with_explicit_reasons():
    data = deepcopy(EXAMPLES[1])
    cell = data["rows"][0]["values"]["pull_air_pct_allowed"]
    cell.update(status="limited", supported_n=0, reason="Insufficient supported BBE.")
    ResearchDataset.model_validate(data)
    cell.update(status="stale", supported_n=100, reason="Latest refresh failed; previous snapshot.")
    ResearchDataset.model_validate(data)
    cell["reason"] = None
    with pytest.raises(ValidationError, match="require a reason"):
        ResearchDataset.model_validate(data)
