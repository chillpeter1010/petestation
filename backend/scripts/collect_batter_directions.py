"""Resumable explicit-year official direction export, with durable per-partition provenance."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import time
from datetime import timedelta

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
import pandas as pd
import requests
import duckdb
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_direction_service import DIRECTIONS, EVENT_KEYS, direction_path
from app.services.pipeline_reliability_service import utc_now, write_json_atomic
from app.services.pitch_refresh_service import mlb_source_date


def collect_partition(year, direction, start, end):
    folder = direction_path(year).parent
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f'{direction}-{start}.csv.gz'
    meta_path = folder / f'{direction}-{start}.meta.json'
    if target.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding='utf-8'))
        if meta.get('start')==start and meta.get('end')==end and hashlib.sha256(target.read_bytes()).hexdigest() == meta['normalized_sha256']:
            print(f'{year} {direction}: resume {meta["rows"]}', flush=True)
            return meta
    params = dict(hfSea=f'{year}|', hfGT='R|', hfPull=DIRECTIONS[direction] + '|',
                  game_date_gt=start, game_date_lt=end,
                  type='details', all='true')
    print(f'{year} {direction} {start}: downloading', flush=True)
    started = time.monotonic()
    with requests.get('https://baseballsavant.mlb.com/statcast_search/csv', params=params,
                      timeout=(10, 25), stream=True) as response:
        response.raise_for_status()
        chunks = []
        for chunk in response.iter_content(1024 * 1024):
            if time.monotonic() - started > 55:
                raise TimeoutError(f'{year} {direction}: exceeded 55 second partition budget')
            chunks.append(chunk)
        content = b''.join(chunks)
        source_url = response.url
    frame = pd.read_csv(io.BytesIO(content), usecols=[*EVENT_KEYS, 'game_date', 'game_type', 'description'])
    if not frame.game_type.eq('R').all() or not frame.description.eq('hit_into_play').all():
        raise ValueError(f'{year} {direction}: invalid BBE scope')
    dates = pd.to_datetime(frame.game_date)
    if not dates.dt.year.eq(year).all() or not dates.between(start, end).all():
        raise ValueError('Direction export year/date range mismatch')
    for key in EVENT_KEYS:
        if frame[key].isna().any() or frame[key].le(0).any() or frame[key].mod(1).ne(0).any():
            raise ValueError('Invalid event identity')
        frame[key] = frame[key].astype('int64')
    if frame.duplicated(EVENT_KEYS).any():
        raise ValueError('Duplicate direction event identity')
    frame = frame[EVENT_KEYS].assign(direction=direction)
    raw_hash = hashlib.sha256(content).hexdigest()
    raw_path = folder / f'{direction}-{start}-{raw_hash}.raw.csv.gz'
    raw_path.write_bytes(gzip.compress(content, mtime=0))
    normalized = gzip.compress(frame.to_csv(index=False).encode('utf-8'), mtime=0)
    target.with_suffix('.tmp').write_bytes(normalized)
    target.with_suffix('.tmp').replace(target)
    meta = dict(year=year, direction=direction, start=start, end=end, normalized_path=str(target),
                rows=len(frame), source_url=source_url, parameters=params,
                fetched_at=utc_now(), source_through=None, source_date_cap=mlb_source_date().isoformat(),
                raw_sha256=raw_hash, normalized_sha256=hashlib.sha256(normalized).hexdigest(),
                raw_path=str(raw_path), event_keys=EVENT_KEYS,
                label_evidence='Membership in official hfPull filtered export; no coordinate inference')
    write_json_atomic(meta_path, meta)
    print(f'{year} {direction} {start}: complete {len(frame)} ({time.monotonic()-started:.1f}s)', flush=True)
    return meta


def collect(year):
    if not 2021 <= year <= min(2026, mlb_source_date().year):
        raise ValueError('Season outside requested scope/source date cap')
    with duckdb.connect(str(get_season_duckdb_path(year, settings.data_dir)), read_only=True) as conn:
        table = resolve_pitch_table({row[0] for row in conn.execute('SHOW TABLES').fetchall()})
        first, last = conn.execute(f"SELECT min(game_date), max(game_date) FROM {table} WHERE game_type='R'").fetchone()
    first, last = first.date(), min(last.date(), mlb_source_date())
    windows = []
    while first <= last:
        end = min(first + timedelta(days=6), last)
        windows.append((first.isoformat(), end.isoformat()))
        first = end + timedelta(days=1)
    results, errors = [], []
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(collect_partition, year, direction, start, end)
                   for start, end in windows for direction in DIRECTIONS]
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                errors.append(str(error))
                print(f'Partition failed: {error}', flush=True)
    if errors:
        write_json_atomic(direction_path(year).parent / 'last_attempt.json',
                          dict(year=year, status='failed', errors=errors, fetched_at=utc_now()))
        raise RuntimeError(f'{len(errors)} partitions failed; completed partitions retained for resume')
    frames = [pd.read_csv(result['normalized_path']) for result in results]
    combined = pd.concat(frames, ignore_index=True)
    if combined.duplicated(EVENT_KEYS).any():
        raise ValueError('Official direction partitions overlap; refusing publication')
    target = direction_path(year)
    content = gzip.compress(combined.to_csv(index=False).encode('utf-8'), mtime=0)
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(content)
    temporary.replace(target)
    write_json_atomic(target.parent / 'manifest.json', dict(year=year, status='available', rows=len(combined),
        sha256=hashlib.sha256(content).hexdigest(), fetched_at=utc_now(), source_through=None, sources=results))
    record_published_success(year)
    print(f'{year}: published {len(combined)} event labels', flush=True)


def record_published_success(year):
    """Verify an already published snapshot and reconcile state without downloading."""
    target = direction_path(year)
    manifest = json.loads((target.parent / 'manifest.json').read_text(encoding='utf-8'))
    content = target.read_bytes()
    if manifest.get('year') != year or manifest.get('status') != 'available' or hashlib.sha256(content).hexdigest() != manifest['sha256']:
        raise ValueError('Published direction snapshot failed manifest verification')
    frame = pd.read_csv(io.BytesIO(content), compression='gzip')
    if len(frame) != manifest['rows'] or frame.duplicated(EVENT_KEYS).any() or not frame.direction.isin(DIRECTIONS).all():
        raise ValueError('Published direction row count/identity/label mismatch')
    result = dict(year=year, status='available', rows=len(frame), sha256=manifest['sha256'],
        source_fetched_at=manifest['fetched_at'], completed_at=utc_now(), source_through=manifest.get('source_through'),
        operation='verify_published_snapshot', manifest_path=str(target.parent / 'manifest.json'))
    write_json_atomic(target.parent / 'last_attempt.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--year', type=int, required=True)
    parser.add_argument('--repair-state', action='store_true', help='Verify/reconcile an existing publication; no network')
    args = parser.parse_args()
    print(record_published_success(args.year)) if args.repair_state else collect(args.year)
