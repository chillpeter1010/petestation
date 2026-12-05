"""Offline, identity-verified ESPN fallback manifest for MLBAM headshots."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import duckdb
import requests
from app.core.config import settings
from app.repositories.pitch_repository import available_db_years, get_season_duckdb_path
from app.services.pipeline_reliability_service import utc_now, write_json_atomic


def normalized_name(value):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower())


def get_json(url):
    response = requests.get(url, timeout=(5, 12))
    response.raise_for_status()
    return response.json()


def build_identity_map(people, athletes):
    candidates = {}
    for athlete in athletes:
        birthday = str(athlete.get("dateOfBirth", ""))[:10]
        url = athlete.get("headshot", {}).get("href", "")
        if not birthday or not re.fullmatch(r"https://a\.espncdn\.com/i/headshots/mlb/players/full/\d+\.png", url):
            continue
        for key in ("fullName", "displayName"):
            identity = (normalized_name(athlete.get(key, "")), birthday)
            candidates.setdefault(identity, {})[str(athlete["id"])] = athlete
    output = {}
    for person in people:
        birthday = person.get("birthDate")
        aliases = [person.get("fullName", ""), person.get("firstLastName", ""),
                   f"{person.get('useName', '')} {person.get('lastName', '')}"]
        matches = {}
        for name in aliases:
            matches.update(candidates.get((normalized_name(name), birthday), {}))
        if len(matches) == 1:
            athlete = next(iter(matches.values()))
            output[str(person["id"])] = dict(espn_id=str(athlete["id"]), url=athlete["headshot"]["href"],
                name=person["fullName"], birth_date=birthday)
    return output


if __name__ == "__main__":
    ids = set()
    for year in available_db_years(settings.data_dir):
        with duckdb.connect(str(get_season_duckdb_path(year, settings.data_dir)), read_only=True) as conn:
            ids.update(int(r[0]) for r in conn.execute("SELECT DISTINCT player_id FROM player_master").fetchall())
    ids = sorted(ids)
    teams_url = "https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/teams?limit=100"
    teams = get_json(teams_url)["sports"][0]["leagues"][0]["teams"]
    roster_urls = [f"https://site.api.espn.com/apis/site/v2/sports/baseball/mlb/teams/{t['team']['id']}/roster" for t in teams]
    people_urls = ["https://statsapi.mlb.com/api/v1/people?personIds=" + ",".join(map(str, ids[i:i+100])) for i in range(0, len(ids), 100)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        rosters = list(pool.map(get_json, roster_urls))
        player_batches = list(pool.map(get_json, people_urls))
    athletes = [a for r in rosters for g in r.get("athletes", []) for a in g.get("items", [])]
    people = [person for batch in player_batches for person in batch.get("people", [])]
    mapping = build_identity_map(people, athletes)
    # Diagnose the HTTP-200 shared placeholder without interpreting pixels or opening a browser.
    probes = {}
    for player in (670541, 665742):
        url = f"https://img.mlbstatic.com/mlb-photos/image/upload/w_160,q_auto:best,f_auto/v1/people/{player}/headshot/silo/current"
        response = requests.get(url, timeout=(5, 12))
        response.raise_for_status()
        probes[str(player)] = hashlib.sha256(response.content).hexdigest()
    payload = dict(version=1, fetched_at=utc_now(), mlb_shared_placeholder=len(set(probes.values())) == 1,
        mlb_probe_hashes=probes, identity_rule="MLBAM -> MLB people name+birthDate -> unique ESPN roster athlete",
        sources=[teams_url, *roster_urls, "https://statsapi.mlb.com/api/v1/people"], players=mapping)
    output = ROOT / "frontend/data/playerHeadshots.json"
    write_json_atomic(output, payload)
    print(json.dumps(dict(mapped_players=len(mapping), known_players=len(ids), shared_placeholder=payload["mlb_shared_placeholder"], output=str(output))))
