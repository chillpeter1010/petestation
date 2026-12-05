"""Official whole-season expected stats; offline refresh, never request-time downloads."""
from __future__ import annotations

import hashlib
import io
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from app.core.config import settings
from app.services.pipeline_reliability_service import utc_now, write_json_atomic
from app.services.pitch_refresh_service import mlb_source_date

SOURCE_URL = "https://baseballsavant.mlb.com/leaderboard/expected_statistics"
METRICS = {"est_ba": "xba", "est_slg": "xslg", "est_woba": "xwoba"}


def snapshot_path(year: int, data_dir: Path | None = None) -> Path:
    return Path(data_dir or settings.data_dir) / "Batter/expected_stats" / f"{int(year)}.json"


def parse_expected_csv(content: bytes, year: int) -> list[dict]:
    frame = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")
    required = {"player_id", "year", "pa", "bip", *METRICS}
    if not required.issubset(frame.columns) or frame.empty:
        raise ValueError("Official expected-stat export has missing columns or no rows")
    for key in required:
        frame[key] = pd.to_numeric(frame[key], errors="coerce")
    if (frame["year"].ne(year).any() or frame["player_id"].isna().any()
            or frame["player_id"].duplicated().any() or frame["player_id"].le(0).any()
            or frame[["player_id", "pa", "bip"]].isna().any().any()
            or (frame[["player_id", "pa", "bip"]] % 1).ne(0).any().any()
            or frame[["pa", "bip"]].lt(0).any().any()):
        raise ValueError("Invalid year/player identity or support in official expected stats")
    rows = []
    for row in frame.to_dict("records"):
        result = dict(player_id=int(row["player_id"]), pa=int(row["pa"]), bbe=int(row["bip"]))
        for raw, key in METRICS.items():
            value = row[raw]
            result[key] = float(value) if pd.notna(value) and np.isfinite(value) and value >= 0 else None
        rows.append(result)
    if not any(row["xba"] is not None for row in rows):
        raise ValueError("Official expected-stat export has no valid xBA values")
    return rows


def refresh_batter_expected_stats(year: int, data_dir: Path | None = None) -> dict:
    if not 2015 <= int(year) <= mlb_source_date().year:
        raise ValueError("Expected-stat season is outside the public Statcast date cap")
    params = {"type": "batter", "year": int(year), "position": "", "team": "", "min": 1, "csv": "true"}
    response = requests.get(SOURCE_URL, params=params, headers={"User-Agent": "Petehub/1.0"}, timeout=(5, 25))
    response.raise_for_status()
    rows = parse_expected_csv(response.content, int(year))  # Validate before replacing anything.
    digest = hashlib.sha256(response.content).hexdigest()
    path = snapshot_path(year, data_dir)
    raw_path = path.parent / f"{year}_{digest}.csv"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    if not raw_path.exists():
        temporary = raw_path.with_suffix(".csv.tmp")
        temporary.write_bytes(response.content)
        temporary.replace(raw_path)
    payload = dict(schema_version=1, year=int(year), role="batter", game_type="R", grain="player_season",
        source_url=response.url, parameters=params, fetched_at=utc_now(), source_through=None,
        source_date_cap=mlb_source_date().isoformat(), snapshot_id=digest, raw_path=str(raw_path),
        rows=rows, note="Official season summary. Fetch time is not source-through. Revisions may differ from local PA/BBE.")
    write_json_atomic(path, payload)
    return dict(status="current", fetched_at=payload["fetched_at"], source_through=None,
                snapshot_id=digest, rows=len(rows), outputs=[str(path), str(raw_path)])


@lru_cache(maxsize=8)
def _read_snapshot(path: str, modified_at: int, size: int) -> dict:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return payload


def attach_official_expected_stats(stats: pd.DataFrame, year: int, data_dir: Path | None = None) -> pd.DataFrame:
    """Whole-season consumers only. Callers must not use this for arbitrary windows/splits."""
    path = snapshot_path(year, data_dir)
    if stats.empty or not path.exists():
        return stats
    stat = path.stat()
    try:
        snapshot = _read_snapshot(str(path.resolve()), stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError):
        return stats
    if (snapshot.get("year") != int(year) or snapshot.get("role") != "batter"
            or snapshot.get("grain") != "player_season" or snapshot.get("game_type") != "R"):
        return stats
    by_player = {row["player_id"]: row for row in snapshot["rows"]}
    result = stats.copy()
    result["expected_stats_source"] = pd.Series([None] * len(result), index=result.index, dtype=object)
    for index, local in result.iterrows():
        official = by_player.get(int(local["player_id"]))
        if not official:
            continue
        fields = [key for key in METRICS.values() if official.get(key) is not None]
        for key in fields:
            result.at[index, key] = official[key]
        if fields:
            local_pa = int(local["plate_appearances"]) if pd.notna(local.get("plate_appearances")) else None
            result.at[index, "expected_stats_source"] = dict(kind="official_season_summary", fields=fields,
                year=year, source_url=snapshot["source_url"], snapshot_id=snapshot["snapshot_id"],
                fetched_at=snapshot["fetched_at"], source_through=snapshot["source_through"],
                official_pa=official["pa"], official_bbe=official["bbe"], local_pa=local_pa,
                pa_difference=official["pa"]-local_pa if local_pa is not None else None)
    return result
