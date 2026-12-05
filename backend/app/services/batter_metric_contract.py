"""Shared batter event, bunt and competitive-swing definitions (A4)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from app.services.discipline_service import IN_PLAY_EVENTS, SWING_EVENTS, WHIFF_EVENTS
from app.services.discipline_service import add_discipline_flags, build_discipline_panel_groups

IN_PLAY_DESCRIPTIONS = set(IN_PLAY_EVENTS)
BUNT_DESCRIPTIONS = {"foul_bunt", "missed_bunt", "bunt_foul_tip"}
SWING_DESCRIPTIONS = set(SWING_EVENTS) | {"bunt_foul_tip", "swinging_pitchout"}
WHIFF_DESCRIPTIONS = set(WHIFF_EVENTS) | {"bunt_foul_tip", "swinging_pitchout"}
TRACKING_DESCRIPTIONS = SWING_DESCRIPTIONS - BUNT_DESCRIPTIONS
FORMULA_VERSION = "batter_metrics_a4_v1"


def add_batter_discipline_flags(data: pd.DataFrame) -> pd.DataFrame:
    result = add_discipline_flags(data)
    description = result["_description_norm"]
    result["_is_swing"] = description.isin(SWING_DESCRIPTIONS)
    result["_is_whiff"] = description.isin(WHIFF_DESCRIPTIONS)
    # Contact is complementary to this site's Savant-compatible Whiff taxonomy.
    result["_is_contact"] = result["_is_swing"] & ~result["_is_whiff"]
    result["_is_strike"] |= result["_is_whiff"]
    result["_is_swstr"] = description.isin(WHIFF_DESCRIPTIONS - {"foul_tip", "bunt_foul_tip"})
    return result


def build_batter_discipline_panels(data, location_builder):
    return build_discipline_panel_groups(data, location_builder, flag_builder=add_batter_discipline_flags)


def sql_values(values: set[str]) -> str:
    return ", ".join(f"'{value}'" for value in sorted(values))


def bunt_sql(columns: set[str], alias: str = "") -> str:
    prefix = f"{alias}." if alias else ""
    terms = []
    for column in ("description", "events", "des"):
        if column in columns:
            expr = f"lower(trim(coalesce(CAST({prefix}{column} AS VARCHAR), '')))"
            terms.append(f"{expr} LIKE '%bunt%'" if column == "des" else
                         f"{expr} IN ({sql_values(BUNT_DESCRIPTIONS)})" if column == "description" else
                         f"{expr} IN ('sac_bunt', 'sac_bunt_double_play')")
    return "(" + " OR ".join(terms or ["FALSE"]) + ")"


def bunt_mask(data: pd.DataFrame) -> pd.Series:
    def text(key):
        return data.get(key, pd.Series("", index=data.index)).astype("string").fillna("").str.strip().str.lower()
    return (text("description").isin(BUNT_DESCRIPTIONS)
            | text("events").isin({"sac_bunt", "sac_bunt_double_play"})
            | text("des").str.contains("bunt", regex=False))


def add_competitive_swing_flag(data: pd.DataFrame) -> pd.DataFrame:
    """Call on full regular-season data BEFORE pitch/hand/Stuff filters."""
    result = data.copy()
    description = result["description"].fillna("").astype(str).str.strip().str.lower()
    speed = pd.to_numeric(result.get("bat_speed", pd.Series(np.nan, index=result.index)), errors="coerce")
    ev = pd.to_numeric(result.get("launch_speed", pd.Series(np.nan, index=result.index)), errors="coerce")
    eligible = description.isin(TRACKING_DESCRIPTIONS) & ~bunt_mask(result) & np.isfinite(speed)
    threshold = speed.where(eligible).groupby(result["batter"]).transform("quantile", q=0.1)
    result["_competitive_swing"] = eligible & (speed.ge(threshold) | (speed.ge(60) & ev.ge(90)))
    return result
