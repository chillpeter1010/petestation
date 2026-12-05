"""D1: explicit, resumable official-source collection; never called by GET.

Keep content-addressed raw inputs and publish a complete manifest atomically.
Only PNC's current source outline is enabled for the D2 2026 pilot.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import settings

ROOT = settings.data_dir / 'venues'
PROBES = settings.data_dir / 'research/ballpark_sources'
HOST = 'https://baseballsavant.mlb.com'


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def acquire(key, url, suffix, probe=None, refresh=False):
    pointer = ROOT / 'sources' / f'{key}.json'
    if pointer.exists() and not refresh:
        prior = json.loads(pointer.read_text(encoding='utf-8'))
        raw = ROOT / prior['path']
        if raw.exists() and sha256(raw.read_bytes()).hexdigest() == prior['sha256']:
            return prior, raw.read_bytes()
    if probe and probe.exists() and not refresh:
        data = probe.read_bytes()
    else:
        headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json,text/html',
                   'Referer': HOST + '/savant-player/henry-davis-680779',
                   'X-Requested-With': 'XMLHttpRequest'}
        with urlopen(Request(url, headers=headers), timeout=18) as response:
            data = response.read()
    digest = sha256(data).hexdigest()
    raw = ROOT / 'raw' / f'{digest}.{suffix}'
    raw.parent.mkdir(parents=True, exist_ok=True)
    if not raw.exists():
        raw.write_bytes(data)
    meta = dict(url=url, path=raw.relative_to(ROOT).as_posix(), sha256=digest,
                fetched_at=datetime.now(timezone.utc).isoformat())
    atomic_json(pointer, meta)
    return meta, data


def year_sources(year, refresh):
    dimensions_url = f'{HOST}/leaderboard/statcast-park-factors?type=dimensions&year={year}'
    dm, html = acquire(f'dimensions_{year}', dimensions_url, 'html',
                       PROBES / 'dimensions.html' if year == 2026 else None, refresh)
    match = re.search(r'var data\s*=\s*', html.decode('utf-8'))
    if not match:
        raise ValueError(f'No dimensions data for {year}')
    dimensions = json.JSONDecoder().raw_decode(html.decode('utf-8')[match.end():])[0]
    if not dimensions or any(int(row['season_id']) != year for row in dimensions):
        raise ValueError(f'Dimensions year mismatch for {year}')
    schedule_url = f'https://statsapi.mlb.com/api/v1/schedule?sportId=1&season={year}&gameTypes=R&hydrate=venue'
    sm, raw = acquire(f'schedule_{year}', schedule_url, 'json',
                      PROBES / 'schedule_probe.json' if year == 2026 else None, refresh)
    games, conflicts = {}, []
    for day in json.loads(raw)['dates']:
        for game in day['games']:
            if game['gameType'] != 'R':
                continue
            venue = game.get('venue', {})
            row = dict(game_pk=game['gamePk'], official_date=game.get('officialDate', day['date']),
                       venue_id=venue.get('id'), venue_name=venue.get('name'),
                       home_team_id=game['teams']['home']['team']['id'],
                       away_team_id=game['teams']['away']['team']['id'],
                       status=game['status']['abstractGameState'],
                       resumption_flags={key: game[key] for key in ['resumeDate', 'resumedFrom', 'rescheduleDate', 'rescheduledFrom'] if key in game})
            key = str(row['game_pk'])
            if key in games and games[key]['venue_id'] != row['venue_id']:
                conflicts.append(dict(game_pk=row['game_pk'], venues=[games[key]['venue_id'], row['venue_id']]))
            games[key] = row
    for conflict in conflicts:
        games[str(conflict['game_pk'])]['venue_id'] = None
    homes = {}
    for game in games.values():
        if game['venue_id'] and game['status'] == 'Final':
            venues = homes.setdefault(game['home_team_id'], {})
            venues[game['venue_id']] = venues.get(game['venue_id'], 0) + 1
    dimensions_ids = {row['venue_id'] for row in dimensions}
    coverage = []
    for team, venues in sorted(homes.items()):
        primary = max(venues, key=venues.get)
        coverage.append(dict(team_id=team, primary_venue_id=primary, primary_home_games=venues[primary],
                             dimensions_available=primary in dimensions_ids,
                             other_actual_venues=[dict(venue_id=v, games=n, dimensions_available=v in dimensions_ids)
                                                  for v, n in venues.items() if v != primary]))
    return str(year), dict(year=year, dimensions=dimensions, games=games, team_home_coverage=coverage,
                           unmapped_dimension_venues=sorted({g['venue_id'] for g in games.values() if g['venue_id']} - dimensions_ids),
                           venue_conflicts=conflicts, sources=dict(dimensions=dm, schedule=sm))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--years', nargs='+', type=int, default=list(range(2021, 2027)))
    parser.add_argument('--players', nargs='+', type=int, default=[680779])
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    years = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for year, data in pool.map(lambda year: year_sources(year, args.refresh), args.years):
            years[year] = data
            print(f'{year}: dimensions={len(data["dimensions"])} games={len(data["games"])} teams={len(data["team_home_coverage"])}', flush=True)
    # Capture the versioned asset URL from the official page, not a guessed CDN path.
    player_url = HOST + '/savant-player/henry-davis-680779?stats=statcast-r-hitting-mlb'
    page_meta, html = acquire('pilot_player_page', player_url, 'html', PROBES / 'player.html', args.refresh)
    js_url = re.findall(r'<script[^>]*src=["\x27]([^"\x27]+)', html.decode('utf-8'))[-1]
    asset_meta, raw = acquire('pilot_player_asset', js_url, 'js', PROBES / 'player.js', args.refresh)
    script = raw.decode('utf-8')
    match = re.search(r'e===31\?`([^`]+)`', script)
    if not match or not re.fullmatch(r'[MLCZmlcz0-9., \-]+', match[1]):
        raise ValueError('PNC outline parser no longer matches; do not execute upstream JavaScript')
    outlines = sorted(set(int(value) for value in re.findall(r'e===(\d+)\?`M', script)))
    outline = dict(venue_id=31, name='PNC Park', valid_years=[2026], units='feet',
                   coordinate_frame='home=(0,0), x toward right field, y toward center field',
                   path=match[1], source=asset_meta, acquired_from=page_meta['url'],
                   historical_geometry='unverified; not enabled for prior years',
                   license_note='Official source geometry with attribution; no blanket redistribution license inferred')
    for season in years.values():
        for team in season['team_home_coverage']:
            primary=team['primary_venue_id']
            dimension=next((row for row in season['dimensions'] if row['venue_id']==primary),None)
            team['venue_name']=dimension['venue_name_short'] if dimension else next((g['venue_name'] for g in season['games'].values() if g['venue_id']==primary),None)
            team['current_outline_source_available']=primary in outlines
            team['pilot_geometry_enabled']=primary==31 and season['year']==2026
            team['geometry_state']='pilot_pending_user_alignment' if team['pilot_geometry_enabled'] else 'historical_or_other_geometry_not_enabled'
    players = {}
    for player in args.players:
        url = f'{HOST}/player/full_spray?playerId={player}&playerType=2'
        meta, data = acquire(f'full_spray_{player}', url, 'json', PROBES / f'full_spray_{player}.json', args.refresh)
        rows = json.loads(data)
        if not isinstance(rows, list) or any(not {'play_id', 'year', 'hc_x_ft', 'hc_y_ft', 'hc_x', 'hc_y'}.issubset(row) for row in rows):
            raise ValueError(f'Unexpected official spray schema for {player}')
        identities = [(row['year'], row['play_id']) for row in rows]
        if len(set(identities)) != len(identities):
            raise ValueError(f'Duplicate official spray identities for {player}')
        players[str(player)] = dict(source=meta, rows=rows)
    prior_pointer = json.loads((ROOT/'current.json').read_text(encoding='utf-8')) if (ROOT/'current.json').exists() else None
    prior = json.loads((ROOT/prior_pointer['snapshot_path']).read_text(encoding='utf-8')) if prior_pointer else {}
    manifest = dict(schema='ballpark_sources_v1', years={**prior.get('years',{}),**years}, pilot_outline=outline,
                    outline_inventory=outlines, official_spray={**prior.get('official_spray',{}),**players},
                    warnings=['Only PNC 2026 geometry is enabled. Other/historical outlines await D3.',
                              'Schedule actual venue is joined by game_pk; never inferred from team.',
                              'Legacy hc_x/hc_y are not assumed to be affine-equivalent to official feet coordinates.'])
    if prior.get('geometries'):
        from app.services.ballpark_refresh_service import geometry_catalog
        manifest['geometries']=geometry_catalog(manifest,script,asset_meta,2026)
    content = json.dumps(manifest, ensure_ascii=False, sort_keys=True).encode('utf-8')
    version = sha256(content).hexdigest()
    manifest['version'] = version
    snapshot = ROOT / 'snapshots' / f'{version}.json'
    if not snapshot.exists():
        atomic_json(snapshot, manifest)
    atomic_json(ROOT / 'current.json', dict(schema=manifest['schema'], version=version,
                                           snapshot_path=snapshot.relative_to(ROOT).as_posix()))
    print(f'Published {version}; PNC outline and {len(players)} official spray player snapshot(s)', flush=True)


if __name__ == '__main__':
    main()
