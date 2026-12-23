"""Offline 2026 pitching lab. Only the admin API and the CLI own these files."""
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
STORE = ROOT / 'output/ballpark/pitch-lab-v1'
PLAYERS = {805299: 'Brandyn Garcia', 666661: 'Juan Morillo', 647336: 'Michael Soroka'}
SIZES = (10, 25, 50, 100, 0)  # zero = per-pitch-type 15% budget


def folder(pid):
    if pid not in PLAYERS:
        raise ValueError('Unknown pilot pitcher')
    return STORE / str(pid)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.' + uuid4().hex + '.part')
    temp.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    temp.replace(path)


def load(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else default


@contextmanager
def worker_lock(pid):
    # OS releases the transaction even if a worker crashes.
    base = folder(pid)
    base.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(base / 'worker.sqlite', timeout=0)
    try:
        db.execute('begin immediate')
        yield
    finally:
        db.close()


def inventory(pid):
    import duckdb
    with duckdb.connect(str(ROOT/'data/MLB2026/mlb_2026.duckdb'), read_only=True) as db:
        query = db.execute("""
          select p.game_pk as game, cast(p.game_date as varchar) as date,
            p.at_bat_number as pa, p.pitch_number as pitch, p.pitch_type as kind,
            p.p_throws as hand, p.home_team as venue,
            coalesce(p.on_1b,p.on_2b,p.on_3b) is not null as occupied,
            p.arm_angle as slot, p.release_extension as extension,
            p.release_pos_x as x, p.release_pos_y as y, p.release_pos_z as z,
            v.play_id as id, v.video_url as url
          from pitches p join pitch_play_lookup v
            using(game_pk,at_bat_number,pitch_number,pitcher,batter)
          where p.pitcher=? and p.game_type='R' and p.pitch_type not in ('PO','IN')
            and p.p_throws in ('L','R') and v.video_url is not null
            and v.play_id is not null
          qualify count(*) over(partition by v.play_id)=1
            and count(*) over(partition by p.game_pk,p.at_bat_number,p.pitch_number)=1
        """, [pid])
        return [dict(zip([col[0] for col in query.description], row)) for row in query.fetchall()]


def sample(rows):
    # Keep a nested prefix across budgets. Reserve whole September games
    # before selection. Prefer unseen dates, parks and runner contexts.
    counts = Counter(r['kind'] for r in rows)
    caps = {k: math.ceil(n*.15) for k, n in counts.items()}
    used, kinds, games, parks, contexts = set(), Counter(), Counter(), Counter(), Counter()
    chosen = []
    for i in range(sum(caps.values())):
        test = i % 5 == 4
        candidates = [r for r in rows if r['id'] not in used and kinds[r['kind']] < caps[r['kind']]]
        if not candidates:
            break

        def rank(r):
            k = r['kind']
            return ((r['date'] >= '2026-09-01') != test,
                    test and not kinds[k], kinds[k] / caps[k], games[r['game']], parks[r['venue']],
                    contexts[k, r['occupied']], -counts[k],
                    hashlib.sha256(r['id'].encode()).hexdigest())

        pick = min(candidates, key=rank)
        used.add(pick['id'])
        kinds[pick['kind']] += 1
        games[pick['game']] += 1
        parks[pick['venue']] += 1
        contexts[pick['kind'], pick['occupied']] += 1
        chosen.append(dict(pick, split='check' if pick['date'] >= '2026-09-01' else 'fit'))
    return chosen


def plan(pid):
    path = folder(pid)/'selection.json'
    if not path.is_file():
        rows = inventory(pid)
        selected = sample(rows)
        if len(selected) < 10:
            raise ValueError('Insufficient matched pitches')
        save(path, dict(player=pid, year=2026, counts=Counter(r['kind'] for r in rows), rows=selected))
    return load(path)
