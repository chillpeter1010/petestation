"""A3 inventory definitions. Not a new data/API adapter or a regression registry release."""
from app.api.schemas.common import BatterLeaderboardRow
from app.services.batter_stuff_attack_service import AXIS_OPTIONS
from app.services.batter_swing_regression_service import TIMING_AXES
from app.services.batter_period_comparison_service import METRIC_SPECS

BASE = {
    "games": ("games", "distinct game_pk", "regular-season games", ["game_pk"]),
    "plate_appearances": ("PA", "count terminal non-truncated PA", "terminal PA", ["events"]),
    "pitches": ("pitches", "count unique pitches", "pitches", ["game_pk", "at_bat_number", "pitch_number"]),
    "at_bats": ("AB", "terminal PA excluding NON_AB events", "terminal PA", ["events"]),
    "hits": ("hits", "count 1B+2B+3B+HR", "AB", ["events"]),
    "home_runs": ("HR", "count home_run", "PA", ["events"]),
    "walks": ("BB", "count walk+intent_walk", "PA", ["events"]),
    "strikeouts": ("K", "count strikeout+strikeout_double_play", "PA", ["events"]),
    "avg": ("rate", "H/AB", "AB", ["events"]),
    "obp": ("rate", "(H+BB+HBP)/(AB+BB+HBP+SF)", "AB+BB+HBP+SF", ["events"]),
    "slg": ("rate", "total bases/AB", "AB", ["events"]),
    "ops": ("rate", "OBP+SLG", "OBP and SLG components", ["events"]),
    "woba": ("rate", "sum terminal woba_value/sum eligible woba_denom", "wOBA denominator", ["woba_value", "woba_denom"]),
    "xba": ("rate", "official season est_ba first; absent snapshot: sum expected hits/AB, incomplete inputs => null", "official season AB or compatible complete local AB", ["expected_stats.est_ba", "events", "estimated_ba_using_speedangle"]),
    "xslg": ("rate", "official season est_slg first; absent snapshot: expected total bases/AB, incomplete inputs => null", "official season AB or compatible complete local AB", ["expected_stats.est_slg", "events", "estimated_slg_using_speedangle"]),
    "xwoba": ("rate", "official season est_woba first; absent snapshot: expected BBE + known non-BBE contributions / wOBA denom, incomplete => null", "official season or compatible complete local wOBA denominator", ["expected_stats.est_woba", "estimated_woba_using_speedangle", "woba_value", "woba_denom"]),
    "avg_ev": ("mph", "mean launch_speed, non-bunt BBE", "BBE with EV excluding bunts", ["launch_speed", "description", "des", "events"]),
    "max_ev": ("mph", "max EV over BBE", "BBE with EV", ["launch_speed", "description"]),
    "avg_bat_speed": ("mph", "mean non-bunt competitive bat_speed; full-season player p10 or >=60mph+EV>=90", "competitive tracked non-bunt swings", ["bat_speed", "launch_speed", "description", "des", "events"]),
    "batting_run_value": ("runs", "sum delta_run_exp (local RE24; NOT official BRV)", "observed delta_run_exp pitches", ["delta_run_exp"]),
    "sweet_spot_rate": ("%", "count BBE LA 8..32 / BBE with LA; local tracked-only definition", "BBE with LA", ["launch_angle", "description"]),
    "chase_rate": ("%", "swings on Statcast zone outside 1..9 / pitches with known outside zone", "known outside-zone pitches", ["zone", "description"]),
    "hard_hit_rate": ("%", "count BBE EV>=95 / all BBE; no measured EV => null", "all BBE; tracked EV support separately", ["launch_speed", "description"]),
    "barrel_rate": ("%", "count BBE launch_speed_angle=6 / all BBE; no class source => null", "all BBE; classified support separately", ["launch_speed_angle", "description"]),
    "whiff_rate": ("%", "shared WHIFF_DESCRIPTIONS / SWING_DESCRIPTIONS, including bunt attempts", "all swings", ["description"]),
    "strikeout_rate": ("%", "K/terminal PA", "terminal PA", ["events"]),
    "walk_rate": ("%", "BB/terminal PA", "terminal PA", ["events"]),
}
AXIS_ALIASES = {"avg_exit_velocity": "avg_ev", "hard_hit_pct": "hard_hit_rate", "barrel_pct": "barrel_rate",
                "whiff_pct": "whiff_rate", "k_pct": "strikeout_rate", "bb_pct": "walk_rate"}
AXIS_FIELDS = {
    "swing_pct": ["description"], "adjusted_swing_pct": ["description", "pitch_type", "balls", "strikes", "stand", "p_throws", "plate_x", "plate_z"],
    "chase_pct": ["description", "plate_x", "plate_z", "sz_top", "sz_bot"],
    "contact_pct": ["description"], "adjusted_contact_pct": ["description", "pitch_type", "balls", "strikes", "stand", "p_throws", "plate_x", "plate_z"],
    "rv_per_100_swings": ["delta_run_exp", "description"],
    "adjusted_rv_per_100_swings": ["delta_run_exp", "description", "pitch_type", "balls", "strikes", "stand", "p_throws", "plate_x", "plate_z"],
    "fast_swing_pct": ["bat_speed", "launch_speed", "description", "des", "events"],
    "avg_swing_length": ["swing_length", "description", "des", "events"],
    "avg_attack_angle": ["attack_angle", "description", "des", "events"],
    "ideal_attack_angle_pct": ["attack_angle", "description", "des", "events"],
    "avg_swing_path_tilt": ["swing_path_tilt", "description", "des", "events"],
    "xwoba_contact": ["estimated_woba_using_speedangle", "description"],
    "avg_launch_angle": ["launch_angle", "description", "des", "events"],
    "avg_miss_distance": ["miss_distance", "description"],
}


def metric_catalog() -> list[dict]:
    metrics = {}

    def add(key, label, unit, formula, denominator, fields, family, binding=None, state="implemented"):
        entry = metrics.setdefault(key, dict(key=key, label=label, family=family, unit=unit,
            formula=formula, denominator=denominator, source_fields=fields, bindings=[],
            state=state, grain="player_season", aggregation="recompute_from_events_or_source_summary",
            missing_policy="preserve null, source-supported counts are not imputed",
            formula_version="batter_metrics_a4_v1", research_axis_admission="not released; B2 owns admission"))
        if binding:
            entry["bindings"].append(binding)

    def binding(surface, field, api, ui, service, scale="native", scope="regular season"):
        return dict(surface=surface, field=field, api=api, ui=ui, service=service, scale=scale, scope=scope,
                    grain="player_window" if surface == "period" else "player_season_or_pitch_type" if surface == "timing_summary" else "player_season")

    for key, (unit, formula, denominator, fields) in BASE.items():
        add(key, key.replace("_", " "), unit, formula, denominator, fields, "production_contact",
            binding("leaderboard", key, "/api/batters/leaderboard", "/batters/leaderboard + /batter-personal",
                    "batter_service._load_batter_duckdb_leaderboard", "fraction_1" if unit == "%" else "native"))
    assert set(BASE) == set(BatterLeaderboardRow.model_fields) - {"player_id", "name", "team", "expected_stats_source"}

    for axis in AXIS_OPTIONS:
        key = AXIS_ALIASES.get(axis["key"], axis["key"])
        fields = BASE[key][3] if key in BASE else AXIS_FIELDS[axis["key"]]
        formula = axis["description"]
        if axis["key"].startswith("adjusted_"):
            formula += " Observed minus mean contextual expectation plus league raw mean; descriptive in-sample adjustment."
        add(key, axis["label"], axis["unit"], formula, axis["population"], fields, "stuff_tracking",
            binding("local_axes", axis["key"], "/api/batters/lab/stuff-attack; /api/batters/lab/swing-timing?include_regression=true",
                    "/batters/lab/stuff-attack + /batters/lab/swing-timing", "batter_stuff_attack_service; batter_swing_regression_service",
                    "percent_100" if axis["unit"] == "%" else "native",
                    "Stuff: score-supported selected pitch/hand/bin; audit coverage: UNCONDITIONED full-season local axes"))
    timing_source = {
        "flawed_pct": "flawed_percent", "perfect_pct": "perfect_percent", "competitive_pct": "competitive_percent",
        "tied_up_pct": "tied_up_percent", "avg_tied_up_distance": "avg_x_tied_up", "centered_pct": "centered_percent",
        "flail_pct": "flailed_percent", "avg_flail_distance": "avg_x_flail", "late_pct": "late_percent",
        "avg_late_ms": "avg_y_late", "on_time_pct": "on_time_percent", "early_pct": "early_percent",
        "avg_early_ms": "avg_y_early", "over_pct": "over_percent", "avg_over_distance": "avg_z_over",
        "lined_up_pct": "lined_up_percent", "under_pct": "under_percent", "avg_under_distance": "avg_z_under",
    }
    for raw, label, unit in TIMING_AXES:
        key = AXIS_ALIASES.get(raw, raw)
        if key in metrics:
            continue  # Context PA/K/BB bindings added below; keep season PA distinct.
        fields = [timing_source[raw], "n_swings"] if raw in timing_source else ["events"] if raw in {"context_pa", "k_bb_pct"} else ["n_swings"] if raw == "n_swings" else ["age_bat"]
        source = "timing_summary" if raw in timing_source or raw == "n_swings" else "context"
        add(key, label, unit, "Official weighted summary; conditional distances weighted by swings * class rate" if source == "timing_summary" else
            "K%-BB%" if raw == "k_bb_pct" else "Filtered terminal PA count" if raw == "context_pa" else "Season player age",
            "official summary swings or corresponding class; NOT reconstructable from pitch CSV" if source == "timing_summary" else "filtered terminal PA" if raw in {"k_bb_pct", "context_pa"} else "player metadata",
            fields, source, binding(source, raw, "/api/batters/lab/swing-timing", "/batters/lab/swing-timing + /batter-personal",
                "batter_swing_timing_service; batter_swing_matchup_service", "percent_100" if unit == "%" else "native",
                "summary supports pitch/hand/side/team, no arbitrary dates/opponent; matchup mode gates 3D alignment"))
    # Official Timing whiff uses a different supported swing population; never alias to all-event Whiff.
    add("timing_summary_whiff_pct", "Official Timing Whiff%", "%", "weighted official whiff_rate *100", "official summary swings",
        ["whiff_rate", "n_swings"], "timing_summary", binding("timing_summary", "whiff_pct", "/api/batters/lab/swing-timing",
        "/batters/lab/swing-timing", "batter_swing_timing_service", "percent_100", "official summary population"))
    for raw in ("k_pct", "bb_pct", "context_pa", "k_bb_pct", "avg_bat_speed", "ideal_attack_angle_pct"):
        key = AXIS_ALIASES.get(raw, raw)
        if key in metrics:
            metrics[key]["bindings"].append(binding("context", raw, "/api/batters/lab/swing-timing", "/batters/lab/swing-timing",
                "batter_swing_matchup_service.filtered_batting_metrics", "percent_100" if raw.endswith("pct") else "native",
                "exact pitch/hand/side/batting-team/opposing-team; season cutoff for bat speed"))
    # Comparison exposes sample counts, deltas, and gated official candidates, not independent metrics.
    for raw, label, group, unit, _, denom in METRIC_SPECS:
        key = {"pa": "plate_appearances", "ab": "at_bats", "sweet_spot_pct": "sweet_spot_rate", **AXIS_ALIASES}.get(raw, raw)
        if key in metrics:
            metrics[key]["bindings"].append(binding("period", raw, "/api/batter-comparison/period/overview", "/batters/comparison/period",
                "batter_period_comparison_service", "percent_100" if unit == "pct" else "native", "explicit player date-window; no season-summary substitution"))
        else:
            add(key, label, unit, "Unavailable unless official compatible source exists", denom, [], group,
                state="not_collected")
    for key, formula, denom in (
        ("swings", "count SWING_DESCRIPTIONS", "all swings"),
        ("batted_balls", "count IN_PLAY_DESCRIPTIONS", "all BBE"),
        ("zone_swing_pct", "100 * swings in geometric zone / known geometric-zone pitches", "geometric-zone pitches"),
        ("rv_per_100_seen", "100 * mean observed delta_run_exp", "pitches with delta_run_exp"),
        ("adjusted_rv_per_100_seen", "observed pitch RV - contextual pitch RV + league pitch RV, times100", "pitches with RV/context"),
    ):
        add(key, key, "%" if key.endswith("pct") else "runs/100 pitches" if "rv_" in key else "count",
            formula, denom, ["description", "delta_run_exp"] if "rv_" in key else ["description"], "stuff_supplement",
            binding("stuff_payload", key, "/api/batters/lab/stuff-attack", "/batters/lab/stuff-attack",
                    "batter_stuff_attack_service", "percent_100" if key.endswith("pct") else "native", "Stuff score-supported selected context"))
    for key, field, unit in (("avg_attack_direction", "attack_direction", "deg"),
                             ("season_bat_speed", "bat_speed", "mph"), ("bat_speed_delta", "bat_speed", "mph")):
        add(key, key, unit, "mean event attack direction" if key == "avg_attack_direction" else
            "season competitive bat speed" if key == "season_bat_speed" else "filtered competitive bat speed minus season competitive bat speed",
            "non-bunt tracked swings with corresponding measurement", [field, "description", "events", "des"], "event_tracking",
            binding("event_detail", key, "/api/batters/lab/swing-timing/player", "/batters/lab/swing-timing + /batter-personal",
                    "batter_swing_matchup_service", scope="exact event mode, no invented 3D alignment"))
    for key, formula, fields in (
        ("iso", "SLG-AVG", ["events"]), ("babip", "(H-HR)/(AB-K-HR+SF)", ["events"]),
        ("ev50", "batter hardest50% EV mean; distinct from pitcher EV50", ["launch_speed", "description"]),
        ("avg_hyper_speed", "mean source hyper_speed; definition must be verified before release", ["hyper_speed"]),
        ("avg_intercept_x", "mean source batter-relative intercept X; not exact defensive positioning", ["intercept_ball_minus_batter_pos_x_inches"]),
        ("avg_intercept_y", "mean source batter-relative intercept Y; not time-in-ms without verified conversion", ["intercept_ball_minus_batter_pos_y_inches"]),
    ):
        add(key, key, "rate" if key in {"iso", "babip"} else "mph" if key in {"ev50", "avg_hyper_speed"} else "in",
            formula, "compatible source observations; formula-specific support", fields, "derived_candidate", state="computable_not_implemented")
    from app.services.batter_zone_rates_service import METRICS
    for raw, label, definition in METRICS:
        # Region-normalized definitions and benchmarks are distinct from season aggregates.
        add(f"zone_cell_{raw}", label, "rate" if raw in {"avg", "woba"} else "%", definition,
            "per spatial cell; see source numerator/denominator", ["plate_x", "plate_z", "sz_top", "sz_bot", "description", "events"],
            "spatial_cell", binding("spatial_cell", raw, "/api/batters/personal/zone-rates", "/batter-personal",
            "batter_zone_rates_service", "native" if raw in {"avg", "woba"} else "percent_100", "cell/hand/season; fixed peer benchmark; not one scalar player axis"))
    candidates = {
        "official_batting_run_value": ("runs", "official value, not local RE24"),
        "swords_pct": ("%", "official bat-tracking classification"),
        "sprint_speed": ("ft/s", "official competitive sprint definition"),
        "wrc_plus": ("index", "external league/park-adjusted model; pitch CSV alone insufficient"),
        "war": ("wins", "external versioned value model; not derivable from batting pitch CSV alone"),
    }
    for key, (unit, formula) in candidates.items():
        add(key, key, unit, formula, "official source-defined population", [], "official_candidate", state="not_collected")
    add('swords','Swords · official count','count','Official season Swords count; no guessed rate denominator',
        'one official player-season source record',['swords'],'official_candidate',state='source_required')
    for key in ("gb_pct", "air_pct", "fb_pct", "ld_pct", "pu_pct", "pull_pct", "straight_pct", "oppo_pct",
                "pull_gb_pct", "straight_gb_pct", "oppo_gb_pct", "pull_air_pct", "straight_air_pct", "oppo_air_pct"):
        add(key, key, "%", "100 * category BBE / ALL BBE; AIR=FB+LD+PU; batter-relative direction; C2 must validate bins",
            "all BBE (not AIR-only denominator)", ["bb_type", "hc_x", "hc_y", "stand"], "batted_ball_candidate",
            state="computable_not_implemented")
    for metric in metrics.values():
        metric["aliases"] = sorted({f"{b['surface']}:{b['field']}" for b in metric["bindings"]})
    metrics['season_bat_speed']['whole_season_alias_of']='avg_bat_speed'
    metrics['season_bat_speed']['whole_season_status']='alias_not_independent_axis'
    metrics['bat_speed_delta']['whole_season_status']='requires_filtered_scope'
    metrics['bat_speed_delta']['formula']='Filtered competitive bat speed minus full-season competitive baseline; whole season minus itself is zero'
    metrics['zone_swing_pct']['source_fields']=['description','plate_x','plate_z','sz_top','sz_bot']
    metrics['adjusted_rv_per_100_seen']['source_fields']=['delta_run_exp','pitch_type','p_throws','stand','balls','strikes','plate_x','plate_z','sz_top','sz_bot']
    return list(metrics.values())
