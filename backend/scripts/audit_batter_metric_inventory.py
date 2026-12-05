"""Read-only source audit; writes only its own versioned A3/A4 evidence artifacts.

Run --catalog once, then --year 2021 ... 2026 separately (bounded checkpoints).
No download, model fit, or production cache refresh is performed.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import duckdb
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_metric_contract import FORMULA_VERSION, IN_PLAY_DESCRIPTIONS, bunt_sql, sql_values
from app.services.batter_metric_inventory import metric_catalog
from app.services.batter_service import list_batter_leaderboard
from app.services.batter_swing_regression_service import _cached_regression_axes
from app.services.batter_swing_timing_service import load_batter_timing_cache, timing_cache_path, _aggregate_batters, _read_meta

OUT = ROOT / "data/research/batter_metric_inventory_v1"


def write(name: str, value) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)
    print(f"{path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")


def schema_inventory() -> list[dict]:
    paths = [ROOT / "backend/app/api/schemas/common.py", *sorted((ROOT / "backend/app/api/schemas").glob("batter*.py"))]
    rows = []
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ClassDef):
                if path.name == "common.py" and not node.name.startswith("Batter"):
                    continue
                fields = {item.target.id: ast.unparse(item.annotation) for item in node.body
                          if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)}
                rows.append(dict(file=str(path.relative_to(ROOT)), model=node.name, fields=fields,
                                 note="Wire/schema fields including identity, counters and nested data; NOT a count of advanced metrics."))
    return rows


def value_coverage(rows: list[dict], key: str) -> dict:
    values = [r.get(key) for r in rows]
    valid = [v for v in values if isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)]
    return dict(players=len(rows), valid_players=len(valid), missing_players=len(rows)-len(valid),
                minimum=min(valid) if valid else None, maximum=max(valid) if valid else None)


def audit_year(year: int) -> dict:
    path = get_season_duckdb_path(year, settings.data_dir)
    result = dict(year=year, formula_version=FORMULA_VERSION, source_path=str(path),
                  scope="regular season; all pitches/hands/teams; no Stuff score/bin condition", metrics={})
    if not path.exists():
        return {**result, "status": "not_collected", "reason": "No local season database"}
    stat = path.stat()
    result["source_fingerprint"] = dict(size=stat.st_size, mtime_ns=stat.st_mtime_ns,
        note="Local read-only snapshot identity; not a content hash of the full database")
    with duckdb.connect(str(path), read_only=True) as conn:
        table = resolve_pitch_table({row[0] for row in conn.execute("SHOW TABLES").fetchall()})
        info = conn.execute(f"DESCRIBE {table}").fetchall()
        columns = {row[0] for row in info}
        result["table"] = table
        # One grouped source scan; null counts never imply successful metric computation.
        expressions = ["count(*)", "count(distinct batter)", "min(game_date)", "max(game_date)"]
        expressions += [f'count("{row[0]}")' for row in info]
        counts = conn.execute(f"SELECT {','.join(expressions)} FROM {table} WHERE game_type='R'").fetchone()
        result.update(pitch_rows=counts[0], players=counts[1], source_start=str(counts[2]), source_through=str(counts[3]))
        result["raw_fields"] = {row[0]: dict(type=row[1], non_null_rows=counts[4+i], missing_rows=counts[0]-counts[4+i]) for i, row in enumerate(info)}
        result["duplicate_pitch_keys"] = conn.execute(f"SELECT count(*)-count(distinct (game_pk,at_bat_number,pitch_number)) FROM {table} WHERE game_type='R'").fetchone()[0]
        # Real player cross-check, not a synthetic success fixture.
        selected = conn.execute(f"""SELECT batter, any_value(stand), count(*) AS pitches,
            count(*) FILTER(WHERE description IN ({sql_values(IN_PLAY_DESCRIPTIONS)})) AS bbe,
            count(*) FILTER(WHERE {bunt_sql(columns)}) AS bunt_pitches
            FROM {table} WHERE game_type='R' AND batter IN (680779,660271,663728)
            GROUP BY batter ORDER BY batter""").fetchall()
        result["example_source_counts"] = [dict(player_id=r[0], example_stand=r[1], pitches=r[2], bbe=r[3], bunt_pitches=r[4]) for r in selected]

    leaderboard = list_batter_leaderboard(year)
    wal = path.with_suffix(path.suffix + ".wal")
    axes = _cached_regression_axes(str(path.resolve()), stat.st_mtime_ns, stat.st_size,
        wal.stat().st_mtime_ns if wal.exists() else 0, (), "All", "All", "All", "All")
    axis_rows = [r[0] for r in axes.values()]
    timing_path = timing_cache_path(year, "All", settings.data_dir)
    timing = _aggregate_batters(load_batter_timing_cache(year, "All", settings.data_dir))
    timing_rows = [row.model_dump() for row in timing]
    result["timing_source"] = dict(path=str(timing_path), exists=timing_path.exists(),
        fingerprint=hashlib.sha256(timing_path.read_bytes()).hexdigest() if timing_path.exists() else None,
        meta=_read_meta(year, "All", settings.data_dir),
        source_through=None, note="Summary metadata generated_at is fetch time, not a verified source cutoff")
    for metric in metric_catalog():
        coverage = []
        for binding in metric["bindings"]:
            surface, key = binding["surface"], binding["field"]
            rows = leaderboard if surface == "leaderboard" else axis_rows if surface == "local_axes" else timing_rows if surface == "timing_summary" else None
            if rows is not None:
                coverage.append(dict(surface=surface, field=key, scale=binding["scale"], **value_coverage(rows, key)))
        measured = [c for c in coverage if c["valid_players"]]
        status = "partial" if any(c["missing_players"] for c in measured) else "available" if measured else "unavailable_in_snapshot" if coverage else metric["state"]
        result["metrics"][metric["key"]] = dict(state=metric["state"], snapshot_status=status, coverage=coverage,
            reason=None if coverage else "Not evaluated as a full-season population here; context/period/region/model bindings retain their own scope or future implementation.")
    result["examples"] = [{"player_id": r["player_id"], "name": r["name"], "leaderboard": r,
        "unconditioned_local_axes": axes.get(r["player_id"], ({}, {}))[0],
        "axis_support": axes.get(r["player_id"], ({}, {}))[1]}
        for r in leaderboard if r["player_id"] in {680779, 660271, 663728}]
    result["status"] = "audited"
    return result


def parity_report() -> dict:
    from app.services.batter_stuff_attack_service import _add_metric_flags, _axis_metrics, _metric_set
    from app.services.batter_metric_contract import add_competitive_swing_flag
    from app.services.batter_swing_matchup_service import filtered_batting_metrics
    evidence = json.loads((OUT / "2026.json").read_text(encoding="utf-8"))
    with duckdb.connect(evidence["source_path"], read_only=True) as conn:
        frame = conn.execute(f"SELECT * FROM {evidence['table']} WHERE game_type='R' AND batter IN (680779,660271,663728)").fetchdf()
    frame = add_competitive_swing_flag(frame)
    context = filtered_batting_metrics(2026)
    pairs = [("avg_bat_speed", "avg_bat_speed", 1), ("avg_ev", "avg_exit_velocity", 1),
             ("whiff_rate", "whiff_pct", 100), ("hard_hit_rate", "hard_hit_pct", 100), ("barrel_rate", "barrel_pct", 100)]
    cases = []
    for example in evidence["examples"]:
        player = example["player_id"]
        raw = frame[frame.batter.eq(player)]
        prepared = _add_metric_flags(raw)
        shared = _axis_metrics(prepared, _metric_set(prepared))
        comparisons = []
        for season_key, axis_key, multiplier in pairs:
            season = example["leaderboard"][season_key]
            season = season * multiplier if season is not None else None
            local = example["unconditioned_local_axes"].get(axis_key)
            values = [season, local, shared[axis_key]]
            valid = [v for v in values if v is not None]
            agree = len(valid) == len(values) and max(valid)-min(valid) <= .0011
            comparisons.append(dict(metric=season_key, unit_scale=multiplier, personal_leaderboard=season,
                timing_local_axis=local, shared_stuff_builder=shared[axis_key], agree=agree))
        tracking = context.get(player, {}).get("avg_bat_speed")
        cases.append(dict(player_id=player, name=example["name"], stands=sorted(raw.stand.dropna().unique().tolist()),
            pitches=len(raw), comparisons=comparisons, timing_context_bat_speed=tracking,
            timing_context_matches=tracking is not None and abs(tracking-shared["avg_bat_speed"]) <= .0011))
    return dict(version=FORMULA_VERSION, year=2026, source_through=evidence["source_through"],
        scope="Unconditioned regular-season common cases; NOT Stuff score-selected results or official Timing alignment summary",
        cases=cases, all_common_comparisons_pass=all(c["timing_context_matches"] and all(v["agree"] for v in c["comparisons"]) for c in cases),
        user_supplied_savant_reference=dict(player_id=680779, season=2026, source="User screenshots; official snapshot cutoff unspecified",
            bat_speed=74.2, avg_ev=90.3, whiff_pct=25.6, hard_hit_pct=40.9, barrel_pct=8.6,
            xba=.199, xslg=.342, xwoba=.290, sweet_spot_pct=27.8),
        unresolved=["Incomplete BBE xBA/xSLG inputs now return null; official missing-event estimates cannot be reconstructed from this local snapshot.",
            "Local xwOBA and tracked-LA SweetSpot retain definition/cutoff differences from the supplied screenshot; no formula tuned to force a match.",
            "Official Timing whiff/alignment summary uses its own supported swings and has no arbitrary date/opposing-team reconstruction.",
            "No official BRV source collected; local RE24 remains labeled separately."])


def export_summary() -> None:
    from collections import Counter
    catalog = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    years = [json.loads((OUT / f"{year}.json").read_text(encoding="utf-8")) for year in range(2021, 2027)]
    parity = json.loads((OUT / "parity_2026.json").read_text(encoding="utf-8"))
    assert parity["all_common_comparisons_pass"]
    assert all(len(y["metrics"]) == catalog["distinct_metrics"] for y in years)
    evidence = [OUT / name for name in ("catalog.json", *[f"{year}.json" for year in range(2021, 2027)], "parity_2026.json")]
    payload = dict(version="batter_metric_inventory_v1", formula_version=FORMULA_VERSION,
        canonical_concepts=catalog["distinct_metrics"],
        states=dict(Counter(m["state"] for m in catalog["metrics"])),
        families=dict(Counter(m["family"] for m in catalog["metrics"])),
        years=[dict(year=y["year"], players=y["players"], pitches=y["pitch_rows"], source_through=y["source_through"],
            bat_speed_non_null_rows=y["raw_fields"]["bat_speed"]["non_null_rows"],
            timing_summary_exists=y["timing_source"]["exists"], duplicate_pitch_keys=y["duplicate_pitch_keys"]) for y in years],
        parity=parity, notes=catalog["notes"],
        artifacts={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in evidence},
        code_hashes={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [Path(__file__), *[ROOT / "backend/app/services" / name for name in
                ("batter_metric_inventory.py", "batter_metric_contract.py", "batter_service.py", "batter_stuff_attack_service.py",
                 "batter_swing_regression_service.py", "batter_swing_matchup_service.py", "batter_period_comparison_service.py")]]})
    path = ROOT / "data/sample/petehub_batter_metric_inventory_v1.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)
    print(f"{path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--year", type=int, choices=range(2021, 2027))
    parser.add_argument("--parity", action="store_true")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if args.catalog:
        catalog = metric_catalog()
        write("catalog.json", dict(version="batter_metric_inventory_v1", generated_on="2026-12-02",
            metrics=catalog, distinct_metrics=len(catalog), schema_chain=schema_inventory(),
            notes=["Counts are canonical concepts, not distinct advanced metrics or released Regression axes.",
                   "Unconditioned local-axis coverage is NOT Stuff+ score-supported coverage.",
                   "A3 inventories existing and candidate fields. B2/C1/C2 admit, collect or implement them."]))
    if args.year:
        write(f"{args.year}.json", audit_year(args.year))
    if args.parity:
        write("parity_2026.json", parity_report())
    if args.summary:
        export_summary()
