"""Fetch a season reference for fielders plus the Angels positioning example.
Run manually from the project root. No changes to the pitch database.
"""
import argparse
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests


ENDPOINT = "https://baseballsavant.mlb.com/visuals/position_data"
POSITIONS = {"3": "1B", "4": "2B", "5": "3B", "6": "SS", "7": "LF", "8": "CF", "9": "RF"}


def check_players(payload, season):
    seen, counts = set(), Counter()
    for row in payload["positionData"] + payload["leagueAvg"]:
        if row["season"] != season or POSITIONS[row["pos_id"]] != row["pos"]:
            raise ValueError("Position or year mismatch")
        for axis in ("x", "y"):
            if not math.isfinite(float(row[f"avg_norm_start_pos_{axis}"])):
                raise ValueError("Missing normalized starting coordinate")
    for row in payload["positionData"]:
        key = (row["fielder_id"], row["fld_team_id"], row["pos"])
        if key in seen or min(key[0], key[1], int(row["n"])) <= 0:
            raise ValueError(f"Duplicate or invalid player/team/position {key}")
        seen.add(key)
        counts[row["pos"]] += int(row["n"])
    totals = {row["pos"]: int(row["n"]) for row in payload["leagueAvg"]}
    if set(totals) != set(POSITIONS.values()) or counts != totals:
        raise ValueError("Player samples do not reconcile to league counts")
    print(len(seen), "player/team/position rows,", len({k[0] for k in seen}), "players,", counts)


def main(season):
    output = Path(__file__).resolve().parents[2] / "data/fielding/positioning"
    samples = {}
    queries = {
        "players": dict(type="player", teamId="", season=season, position="", attempts=1),
        "angels_home": dict(type="fld_team_id", teamId=108, venue="home", firstBase=0,
                            shift=1, batSide="", season=season),
    }
    for name, params in queries.items():
        response = requests.get(ENDPOINT, params=params, timeout=12)
        response.raise_for_status()
        data = response.json()
        if name == "players":
            check_players(data, season)
        else:
            rows = data["positionData"]
            if not rows or any(r["year"] != season or r["name"] != "Angels" or
                               r["pos_id"] not in POSITIONS or
                               not all(math.isfinite(float(r["start_pos_" + a])) for a in "xy")
                               for r in rows):
                raise ValueError("Invalid Angels reference")
            print(len(rows), "team samples without pitch IDs")
        samples[name] = dict(url=response.url, retrieved_utc=datetime.now(timezone.utc).isoformat(),
                             payload=data)
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"savant_{season}.json"
    text = json.dumps(samples, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    with target.with_suffix(".tmp").open("x", encoding="utf-8") as stream:
        stream.write(text)
    target.with_suffix(".tmp").replace(target)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--season", type=int, default=2026)
    main(parser.parse_args().season)
