"""Optional local replay context, never an input to pre-pitch research."""
import gzip
import json
import math
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=4)
def _positions(path: Path, year: int, mtime_ns: int):
    rows = json.loads(path.read_text(encoding="utf-8"))["players"]["payload"]["positionData"]
    result = {}
    for row in rows:
        try:
            if int(row["season"]) != year or int(row["n"]) < 1:
                continue
            x, y = float(row["avg_norm_start_pos_x"]), float(row["avg_norm_start_pos_y"])
            if math.isfinite(x) and math.isfinite(y) and abs(x) < 320 and 0 < y < 425:
                key = (int(row["fld_team_id"]), int(row["fielder_id"]), int(row["pos_id"]))
                result[key] = [round(x, 2), round(y, 2)]
        except (TypeError, ValueError, KeyError, OverflowError):
            continue
    return result


def _movement(play, last):
    """Keep only the current pitch. Earlier steals in this PA are already on base."""
    if last.get("index") is None:
        return []
    bases = {"1B": 1, "2B": 2, "3B": 3, "score": 4, "home": 4}
    moves = []
    for runner in play.get("runners") or []:
        detail = runner.get("details") or {}
        if detail.get("playIndex") != last["index"]:
            continue
        movement = runner.get("movement") or {}
        origin = movement.get("start") or movement.get("originBase")
        start = bases.get(origin) if origin else 0
        out = bool(movement.get("isOut"))
        end = bases.get(movement.get("outBase") if out else movement.get("end"))
        if start is None or start > 3 or end is None:
            continue
        credits = []
        for item in runner.get("credits") or []:
            code = str((item.get("position") or {}).get("code", ""))
            if code in tuple("123456789") and item.get("credit") in ("f_assist", "f_fielded_ball", "f_putout"):
                credits.append({"position": int(code), "type": item["credit"]})
        moves.append(dict(start=start, end=end, out=out, order=movement.get("outNumber"), credits=credits))
    return moves


@lru_cache(maxsize=12)
def _game(path: Path, game: int, mtime_ns: int):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        feed = json.load(stream)
    if feed.get("gamePk") != game:
        return {}, {}
    teams = {key: value["id"] for key, value in feed["gameData"]["teams"].items()}
    finals = {}
    for play in feed["liveData"]["plays"]["allPlays"]:
        events = play.get("playEvents") or []
        about = play.get("about") or {}
        if not events or not about.get("isComplete"):
            continue
        last = events[-1]
        uid = last.get("playId")
        if not uid:
            continue
        matchup = play["matchup"]
        result = play["result"]
        outs = play["count"]["outs"]
        if outs not in (0, 1, 2, 3):
            continue
        key = (uid, about["atBatIndex"] + 1, matchup["batter"]["id"], matchup["pitcher"]["id"],
               result.get("eventType"), about["inning"], about["halfInning"][:3].lower())
        bases = [outs < 3 and bool((matchup.get("postOn"+base) or {}).get("id"))
                 for base in ("First", "Second", "Third")]
        finals[key] = None if key in finals else dict(
            home=result.get("homeScore"), away=result.get("awayScore"), outs=outs, bases=bases,
            description=result.get("description"), rbi=result.get("rbi"), source="game_feed",
            movements=_movement(play, last))
    return teams, finals


def attach_replay_context(rows, year, game, data_dir):
    from app.services.catcher_descriptive_ledger_service import snapshot_path

    feed = snapshot_path(year, game, data_dir)
    positions = Path(data_dir) / "fielding" / "positioning" / f"savant_{year}.json"
    try:
        teams, finals = _game(feed, game, feed.stat().st_mtime_ns)
    except (OSError, EOFError, KeyError, ValueError, TypeError, AttributeError):
        teams, finals = {}, {}
    try:
        averages = _positions(positions, year, positions.stat().st_mtime_ns)
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        averages = {}

    for row in rows:
        half = str(row.get("inning_topbot", "")).lower()[:3]
        team = teams.get({"top": "home", "bot": "away"}.get(half))
        row["defense_ft"] = {
            str(pos): averages[key] for pos in range(3, 10)
            if (key := (team, row.get(f"fielder_{pos}"), pos)) in averages
        }
        if all(f"on_{base}b" in row for base in range(1, 4)):
            row["bases_before"] = [bool(row.pop(f"on_{base}b")) for base in range(1, 4)]
        home = row.pop("post_home_score", None)
        away = row.pop("post_away_score", None)
        if not row.get("events"):
            continue
        key = (row.get("play_id"), row.get("at_bat_number"), row.get("batter"), row.get("pitcher"),
               row["events"], row.get("inning"), half)
        # Never infer base state from the next pitch in a filtered pitcher list.
        row["play_result"] = finals.get(key) or dict(
            home=home, away=away, bases=None, outs=None, source="pitch")
