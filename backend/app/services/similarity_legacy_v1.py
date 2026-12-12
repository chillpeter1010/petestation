"""Frozen legacy v1 numerical functions for migration evidence only.

Extracted without modification from the user-owned Streamlit 27 page and
pitch_movement_shared. No UI, download, training or loader code is imported.
Do not use this known-missingness-biased algorithm for v2 product ranking.
Source identities and preserved files are in the A1 legacy manifest.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

PITCH_NAME_ALIASES = {
    "4-Seam Fastball": "Four-Seam",
    "Fastball": "Four-Seam",
    "Split-Finger": "Splitter",
}

PITCH_DISPLAY_NAMES = {"Four-Seam": "4-Seam"}

def normalize_pitch_name(value: object) -> str:
    text = str(value or "").strip()
    return PITCH_NAME_ALIASES.get(text, text)

def display_pitch_name(value: object) -> str:
    text = str(value or "").strip()
    return PITCH_DISPLAY_NAMES.get(text, text)

MISSING_PITCH_PENALTY = 2.75

POSE_DISTANCE_WEIGHT = 0.35

VELO_DISTANCE_WEIGHT = 0.15

SPIN_RATE_DISTANCE_WEIGHT = 0.35

SPIN_DIRECTION_DISTANCE_WEIGHT = 0.50

ACTIVE_SPIN_DISTANCE_WEIGHT = 0.50

SPIN_DEVIATION_DISTANCE_WEIGHT = 0.10

SPIN_DIRECTION_SCALE_DEG = 30.0

SHAPE_ASSIGNMENT_MIN_PITCHES = 4

def build_pitch_lookup(pitch_df: pd.DataFrame) -> dict[int, pd.DataFrame]:
    lookup: dict[int, pd.DataFrame] = {}
    for player_id, group in pitch_df.groupby("player_id", dropna=False):
        lookup[int(player_id)] = group.set_index("pitch_name").copy()
    return lookup

def build_query_from_player(player_id: int, pitch_lookup: dict[int, pd.DataFrame]) -> pd.DataFrame:
    query_df = pitch_lookup.get(int(player_id), pd.DataFrame()).reset_index().copy()
    if query_df.empty:
        return query_df
    query_df["query_usage_weight"] = query_df["usage_pct"] / query_df["usage_pct"].sum()
    return query_df

def build_query_from_manual(manual_rows: list[dict[str, float | str]]) -> pd.DataFrame:
    query_df = pd.DataFrame(manual_rows)
    if query_df.empty:
        return query_df
    for column in [
        "release_speed",
        "release_spin_rate",
        "spin_based_direction",
        "ml_active_spin_pct",
        "direction_deviation",
    ]:
        if column not in query_df.columns:
            query_df[column] = np.nan
    query_df["pitch_count"] = np.nan
    query_df["tracked_pitches"] = np.nan
    query_df["usage_pct"] = 100.0 / len(query_df)
    query_df["query_usage_weight"] = 1.0 / len(query_df)
    query_df["Pitch"] = query_df["pitch_name"].map(display_pitch_name)
    query_df["shape_subtype"] = ""
    query_df["shape_modifier"] = ""
    query_df["manual_input"] = True
    return query_df

def build_query_pose_from_player(player_id: int, pitcher_summary: pd.DataFrame) -> dict[str, float | str] | None:
    player_rows = pitcher_summary[pitcher_summary["player_id"] == int(player_id)]
    if player_rows.empty:
        return None
    row = player_rows.iloc[0]
    return {
        "p_throws": str(row.get("p_throws", "") or ""),
        "arm_angle": pd.to_numeric(row.get("arm_angle"), errors="coerce"),
        "release_extension": pd.to_numeric(row.get("release_extension"), errors="coerce"),
    }

def compute_pose_similarity(
    query_pose: dict[str, float | str] | None,
    candidate_row: pd.Series | object,
) -> tuple[float | None, float | None, float | None, bool]:
    if not query_pose:
        return None, None, None, False

    query_hand = str(query_pose.get("p_throws", "") or "")
    candidate_hand = str(getattr(candidate_row, "p_throws", "") or "")
    same_hand = bool(query_hand and candidate_hand and query_hand == candidate_hand)

    query_arm = pd.to_numeric(query_pose.get("arm_angle"), errors="coerce")
    query_ext = pd.to_numeric(query_pose.get("release_extension"), errors="coerce")
    candidate_arm = pd.to_numeric(getattr(candidate_row, "arm_angle", np.nan), errors="coerce")
    candidate_ext = pd.to_numeric(getattr(candidate_row, "release_extension", np.nan), errors="coerce")

    if not same_hand or pd.isna(query_arm) or pd.isna(query_ext) or pd.isna(candidate_arm) or pd.isna(candidate_ext):
        return None, None, None, same_hand

    arm_gap = float(candidate_arm - query_arm)
    extension_gap = float(candidate_ext - query_ext)
    pose_distance = float(np.sqrt((arm_gap / 8.0) ** 2 + (extension_gap / 0.45) ** 2))
    return pose_distance, arm_gap, extension_gap, same_hand

def circular_gap_degrees(first: object, second: object) -> float:
    first_value = pd.to_numeric(first, errors="coerce")
    second_value = pd.to_numeric(second, errors="coerce")
    if pd.isna(first_value) or pd.isna(second_value):
        return np.nan
    return float(abs((float(first_value) - float(second_value) + 180.0) % 360.0 - 180.0))

def calculate_pitch_feature_distance(
    query_row: pd.Series,
    candidate_row: pd.Series,
    scale_lookup: dict[str, dict[str, float]],
    feature_mode: str,
    normalize_handedness: bool = False,
) -> tuple[float, float]:
    query_pitch_name = str(query_row.get("pitch_name", ""))
    scale = scale_lookup.get(
        query_pitch_name,
        {
            "hb_std": 1.5,
            "ivb_std": 1.5,
            "velo_std": 1.0,
            "spin_rate_std": 150.0,
            "active_spin_std": 10.0,
            "deviation_std": 10.0,
        },
    )
    hb_scale = float(scale.get("hb_std", 1.5) or 1.5)
    ivb_scale = float(scale.get("ivb_std", 1.5) or 1.5)
    velo_scale = float(scale.get("velo_std", 1.0) or 1.0)
    query_hb_column = (
        "arm_side_hb"
        if normalize_handedness and pd.notna(query_row.get("arm_side_hb"))
        else "hb_in"
    )
    candidate_hb_column = (
        "arm_side_hb"
        if normalize_handedness and pd.notna(candidate_row.get("arm_side_hb"))
        else "hb_in"
    )
    hb_gap = float(
        pd.to_numeric(candidate_row.get(candidate_hb_column), errors="coerce")
        - pd.to_numeric(query_row.get(query_hb_column), errors="coerce")
    )
    ivb_gap = float(
        pd.to_numeric(candidate_row.get("ivb_in"), errors="coerce")
        - pd.to_numeric(query_row.get("ivb_in"), errors="coerce")
    )
    query_velo = pd.to_numeric(query_row.get("release_speed"), errors="coerce")
    candidate_velo = pd.to_numeric(candidate_row.get("release_speed"), errors="coerce")
    velo_term = 0.0
    if pd.notna(query_velo) and pd.notna(candidate_velo):
        velo_term = (
            (float(candidate_velo - query_velo) / velo_scale) ** 2
            * VELO_DISTANCE_WEIGHT
        )
    movement_squared = (
        (hb_gap / hb_scale) ** 2
        + (ivb_gap / ivb_scale) ** 2
        + velo_term
    )

    spin_term = 0.0
    if feature_mode == "movement_spin":
        query_spin_rate = pd.to_numeric(
            query_row.get("release_spin_rate"),
            errors="coerce",
        )
        candidate_spin_rate = pd.to_numeric(
            candidate_row.get("release_spin_rate"),
            errors="coerce",
        )
        if pd.notna(query_spin_rate) and pd.notna(candidate_spin_rate):
            spin_rate_scale = float(scale.get("spin_rate_std", 150.0) or 150.0)
            spin_term += (
                (float(candidate_spin_rate - query_spin_rate) / spin_rate_scale) ** 2
                * SPIN_RATE_DISTANCE_WEIGHT
            )

        query_spin_direction = pd.to_numeric(
            query_row.get("spin_based_direction"),
            errors="coerce",
        )
        candidate_spin_direction = pd.to_numeric(
            candidate_row.get("spin_based_direction"),
            errors="coerce",
        )
        if normalize_handedness:
            if str(query_row.get("p_throws", "")).upper() == "L":
                query_spin_direction = (-query_spin_direction) % 360.0
            if str(candidate_row.get("p_throws", "")).upper() == "L":
                candidate_spin_direction = (-candidate_spin_direction) % 360.0
        spin_direction_gap = circular_gap_degrees(
            candidate_spin_direction,
            query_spin_direction,
        )
        if pd.notna(spin_direction_gap):
            spin_term += (
                (spin_direction_gap / SPIN_DIRECTION_SCALE_DEG) ** 2
                * SPIN_DIRECTION_DISTANCE_WEIGHT
            )

        query_active_spin = pd.to_numeric(
            query_row.get("ml_active_spin_pct"),
            errors="coerce",
        )
        candidate_active_spin = pd.to_numeric(
            candidate_row.get("ml_active_spin_pct"),
            errors="coerce",
        )
        if pd.notna(query_active_spin) and pd.notna(candidate_active_spin):
            active_spin_scale = float(scale.get("active_spin_std", 10.0) or 10.0)
            spin_term += (
                (float(candidate_active_spin - query_active_spin) / active_spin_scale)
                ** 2
                * ACTIVE_SPIN_DISTANCE_WEIGHT
            )

        query_deviation = pd.to_numeric(
            query_row.get("direction_deviation"),
            errors="coerce",
        )
        candidate_deviation = pd.to_numeric(
            candidate_row.get("direction_deviation"),
            errors="coerce",
        )
        if pd.notna(query_deviation) and pd.notna(candidate_deviation):
            deviation_scale = float(scale.get("deviation_std", 10.0) or 10.0)
            spin_term += (
                (float(candidate_deviation - query_deviation) / deviation_scale) ** 2
                * SPIN_DEVIATION_DISTANCE_WEIGHT
            )

    return float(np.sqrt(movement_squared + spin_term)), float(np.sqrt(spin_term))

def compute_shape_assignment(
    query_df: pd.DataFrame,
    candidate_df: pd.DataFrame,
    scale_lookup: dict[str, dict[str, float]],
    feature_mode: str,
) -> tuple[list[tuple[int, int, float, float]], float, float]:
    query_rows = query_df.reset_index(drop=True)
    candidate_rows = candidate_df.reset_index(drop=True)
    if query_rows.empty or candidate_rows.empty:
        return [], np.inf, np.inf

    cost_matrix = np.zeros((len(query_rows), len(candidate_rows)), dtype=float)
    for query_index, query_row in query_rows.iterrows():
        query_weight = float(
            pd.to_numeric(query_row.get("query_usage_weight"), errors="coerce")
            or 0.0
        )
        assignment_weight = max(query_weight, 0.02)
        for candidate_index, candidate_row in candidate_rows.iterrows():
            distance, spin_distance = calculate_pitch_feature_distance(
                query_row,
                candidate_row,
                scale_lookup,
                feature_mode,
                normalize_handedness=True,
            )
            cost_matrix[query_index, candidate_index] = distance * assignment_weight

    query_indices, candidate_indices = linear_sum_assignment(cost_matrix)
    pairs: list[tuple[int, int, float, float]] = []
    weighted_distance = 0.0
    weighted_spin_distance = 0.0
    matched_weight = 0.0
    for query_index, candidate_index in zip(query_indices, candidate_indices):
        query_row = query_rows.iloc[int(query_index)]
        weight = float(
            pd.to_numeric(query_row.get("query_usage_weight"), errors="coerce")
            or 0.0
        )
        distance, spin_distance = calculate_pitch_feature_distance(
            query_row,
            candidate_rows.iloc[int(candidate_index)],
            scale_lookup,
            feature_mode,
            normalize_handedness=True,
        )
        pairs.append(
            (
                int(query_index),
                int(candidate_index),
                distance,
                spin_distance,
            )
        )
        weighted_distance += weight * distance
        weighted_spin_distance += weight * spin_distance
        matched_weight += weight

    if matched_weight <= 0:
        return pairs, np.inf, np.inf
    return (
        pairs,
        float(weighted_distance / matched_weight),
        float(weighted_spin_distance / matched_weight),
    )

def compute_similarity_table(
    query_df: pd.DataFrame,
    pitcher_summary: pd.DataFrame,
    pitch_lookup: dict[int, pd.DataFrame],
    scale_lookup: dict[str, dict[str, float]],
    exclude_player_id: int | None = None,
    query_pose: dict[str, float | str] | None = None,
    ranking_mode: str = "coverage_first",
    feature_mode: str = "movement",
) -> pd.DataFrame:
    if query_df.empty:
        return pd.DataFrame()

    records: list[dict[str, object]] = []
    is_manual_query = bool(query_df.get("manual_input", pd.Series(dtype=bool)).fillna(False).any())
    use_shape_assignment = (
        is_manual_query
        or query_df["pitch_name"].nunique() >= SHAPE_ASSIGNMENT_MIN_PITCHES
    )
    query_pitch_set = set(query_df["pitch_name"].dropna().astype(str).tolist())
    prefer_exact_arsenal = len(query_pitch_set) <= 3
    total_query_weight = float(pd.to_numeric(query_df["query_usage_weight"], errors="coerce").fillna(0).sum())
    if total_query_weight <= 0:
        return pd.DataFrame()

    for row in pitcher_summary.itertuples(index=False):
        player_id = int(row.player_id)
        if exclude_player_id is not None and player_id == int(exclude_player_id):
            continue
        if (
            use_shape_assignment
            and not is_manual_query
            and int(getattr(row, "pitch_types", 0) or 0)
            < SHAPE_ASSIGNMENT_MIN_PITCHES
        ):
            continue
        candidate = pitch_lookup.get(player_id)
        if candidate is None or candidate.empty:
            continue
        candidate_pitch_set = set(candidate.index.astype(str).tolist())
        exact_arsenal_match = candidate_pitch_set == query_pitch_set

        distance_terms: list[float] = []
        shared_pitches = 0
        shared_weight = 0.0
        shared_pitch_labels: list[str] = []
        spin_distance_terms: list[float] = []

        if use_shape_assignment:
            candidate_rows = candidate.reset_index().copy()
            assignment_pairs, movement_distance, spin_distance = compute_shape_assignment(
                query_df,
                candidate_rows,
                scale_lookup,
                feature_mode,
            )
            shared_pitches = len(query_pitch_set & candidate_pitch_set)
            shared_weight = float(
                query_df.loc[
                    query_df["pitch_name"].isin(candidate_pitch_set),
                    "query_usage_weight",
                ].sum()
            )
            shared_pitch_labels = [
                display_pitch_name(pitch_name)
                for pitch_name in sorted(query_pitch_set & candidate_pitch_set)
            ]
            matched_pair_labels = [
                (
                    f"{display_pitch_name(query_df.reset_index(drop=True).iloc[query_index]['pitch_name'])}"
                    f" -> {display_pitch_name(candidate_rows.iloc[candidate_index]['pitch_name'])}"
                )
                for query_index, candidate_index, _, _ in assignment_pairs
            ]
        else:
            matched_pair_labels = []
            for _, query_row in query_df.iterrows():
                pitch_name = str(query_row["pitch_name"])
                weight = float(pd.to_numeric(query_row.get("query_usage_weight"), errors="coerce") or 0.0)
                if weight <= 0:
                    continue
                if pitch_name not in candidate.index:
                    distance_terms.append(weight * MISSING_PITCH_PENALTY)
                    continue

                shared_pitches += 1
                shared_weight += weight
                shared_pitch_labels.append(display_pitch_name(pitch_name))

                candidate_row = candidate.loc[pitch_name]
                if isinstance(candidate_row, pd.DataFrame):
                    candidate_row = candidate_row.iloc[0]
                pitch_distance, pitch_spin_distance = calculate_pitch_feature_distance(
                    query_row,
                    candidate_row,
                    scale_lookup,
                    feature_mode,
                )
                if feature_mode == "movement_spin":
                    spin_distance_terms.append(weight * pitch_spin_distance)
                distance_terms.append(weight * pitch_distance)

        if use_shape_assignment:
            if not np.isfinite(movement_distance):
                continue
        elif not distance_terms:
            continue

        if not use_shape_assignment:
            movement_distance = float(np.sum(distance_terms) / total_query_weight)
            spin_distance = (
                float(np.sum(spin_distance_terms) / total_query_weight)
                if spin_distance_terms
                else 0.0
            )

        arsenal_size_gap = abs(len(candidate_pitch_set) - len(query_pitch_set))
        pose_distance, arm_gap, extension_gap, same_hand = compute_pose_similarity(query_pose, row)
        pose_component = float(pose_distance * POSE_DISTANCE_WEIGHT) if pose_distance is not None else 0.0
        distance = movement_distance + pose_component
        similarity_score = float(np.exp(-0.6 * distance) * 100.0)
        records.append(
            {
                "player_id": player_id,
                "Pitcher": row.display_name,
                "Team": row.team,
                "Throws": row.p_throws,
                "Exact Arsenal Match": "Yes" if exact_arsenal_match else "No",
                "Algorithm": (
                    "Shape Assignment"
                    if use_shape_assignment
                    else "Pitch-Type Match"
                ),
                "Similarity": similarity_score,
                "Distance": distance,
                "Movement Distance": movement_distance,
                "Spin Distance": spin_distance,
                "Pose Distance": pose_distance,
                "Same Hand": "Yes" if same_hand else "No",
                "Arm Angle": getattr(row, "arm_angle", np.nan),
                "Extension": getattr(row, "release_extension", np.nan),
                "Arm Angle Gap": arm_gap,
                "Extension Gap": extension_gap,
                "Shared Pitches": shared_pitches,
                "Coverage %": shared_weight * 100.0,
                "Pitch Types": row.pitch_types,
                "Arsenal Size Gap": arsenal_size_gap,
                "Tracked Pitches": row.tracked_pitches,
                "Shared Arsenal": ", ".join(shared_pitch_labels),
                "Matched Shapes": ", ".join(matched_pair_labels),
            }
        )

    result = pd.DataFrame(records)
    if result.empty:
        return result
    if prefer_exact_arsenal:
        return result.sort_values(
            ["Exact Arsenal Match", "Similarity", "Coverage %", "Tracked Pitches"],
            ascending=[False, False, False, False],
        ).reset_index(drop=True)
    if use_shape_assignment:
        return result.sort_values(
            ["Similarity", "Tracked Pitches"],
            ascending=[False, False],
        ).reset_index(drop=True)
    if ranking_mode == "original":
        return result.sort_values(
            ["Similarity", "Coverage %", "Shared Pitches"],
            ascending=[False, False, False],
        ).reset_index(drop=True)
    return result.sort_values(
        ["Exact Arsenal Match", "Similarity", "Coverage %", "Shared Pitches"],
        ascending=[False, False, False, False],
    ).reset_index(drop=True)

