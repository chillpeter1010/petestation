"""Build portable read-only snapshots from an abs2025/data export. No network."""
import argparse
import csv
import gzip
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "app/data/catcher_abs"
SOURCES = {
    2025: [
        ("2025_milb_batter_c_c.csv", "batter", "upheld"),
        ("2025_milb_batter_c_o.csv", "batter", "overturned"),
        ("catcher_c_c.csv", "catcher", "upheld"),
        ("catcher_c_o.csv", "catcher", "overturned"),
    ],
    # Excludes batter_challenged, which duplicates the defensive challenges.
    2026: [("abs/2026_abs_all_challenges_labeled.csv", None, None)],
}


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source)


def date_of(row):
    return datetime.strptime(row["game_date"].replace("/", "-"), "%Y-%m-%d").date().isoformat()


def event(row, role, result):
    role = role or row["challenger"]
    result = result or row["challenge_result"]
    if result not in ("overturned", "upheld") or row["inning_topbot"] not in ("Top", "Bot"):
        raise ValueError("Unexpected ABS label or half inning")
    won = result == "overturned"
    if row["description"] != ("ball" if (role == "batter") == won else "called_strike"):
        raise ValueError("Final call conflicts with ABS label")
    top = row["inning_topbot"] == "Top"
    home = (role == "batter") != top
    name = " ".join(s.strip() for s in reversed(row["player_name"].split(",", 1)))
    delta = row["delta_home_win_exp"]
    return dict(
        date=date_of(row), game=int(row["game_pk"]), pa=int(row["at_bat_number"]), pitch=int(row["pitch_number"]),
        team=row["home_team" if home else "away_team"], role=role, name=name,
        id=int(row[{"catcher": "fielder_2", "pitcher": "pitcher", "batter": "batter"}[role]]),
        won=won, inning=int(row["inning"]), half="上" if top else "下", outs=int(row["outs_when_up"]),
        count=f"{row['balls']}-{row['strikes']}", stand=row["stand"], type=row["pitch_name"] or None,
        bases=sum(1 << i for i in range(3) if float(row[f"on_{i+1}b"] or 0) > 0),
        wpa=(1 if home else -1) * float(delta) if delta else None,
        **{key: round(float(row[field]), 5) if row[field] else None
           for key, field in (("x", "plate_x"), ("z", "plate_z"), ("top", "sz_top"),
                              ("bottom", "sz_bot"), ("mph", "release_speed"))},
    )


def build(folder, year):
    rows = [event(row, role, result) for name, role, result in SOURCES[year]
            for row in records(folder / name)]
    keys = {(r["game"], r["pa"], r["pitch"]) for r in rows}
    if not rows or len(keys) != len(rows) or any(not r["date"].startswith(str(year)) for r in rows):
        raise ValueError("Missing events, duplicate pitches or unexpected year")
    rows.sort(key=lambda r: (r["date"], r["game"], r["pa"], r["pitch"]))
    if year == 2025:
        sample = [(date_of(r), r["pitch_name"]) for r in records(folder / "2025_milb_pitcher_all.csv")]
    else:
        sample = [(r["date"], r["type"]) for r in rows]
    counts = Counter(pitch for _, pitch in sample if pitch)
    return dict(year=year, start=rows[0]["date"], end=rows[-1]["date"], rows=rows,
                reference=dict(start=min(sample)[0], end=max(sample)[0], n=sum(counts.values()), counts=dict(counts)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="abs2025/data folder")
    args = parser.parse_args()
    snapshots = {year: build(args.folder, year) for year in SOURCES}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for year, data in snapshots.items():
        raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
        path = OUTPUT / f"{year}.json.gz"
        path.write_bytes(gzip.compress(raw, compresslevel=7, mtime=0))
        print(year, data["start"], data["end"], len(data["rows"]), sum(r["won"] for r in data["rows"]),
              Counter(r["role"] for r in data["rows"]), data["reference"]["n"], path.stat().st_size)
