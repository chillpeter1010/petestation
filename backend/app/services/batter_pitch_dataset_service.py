"""One immutable player-season pitch dataset for independent client filters.

GET never downloads sources. All event flags and panel membership use the
existing batter contract; rows without coordinates remain in denominators.
"""
from functools import lru_cache
from hashlib import sha256
import json

import duckdb
import pandas as pd

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_service import _normalize_batter_pitch_rows
from app.services.batter_metric_contract import add_batter_discipline_flags, FORMULA_VERSION
from app.services.batter_direction_service import attach_directions, direction_path
from app.services import discipline_service as ds

DATASET_VERSION = 'batter-pitch-filter-v1'
EXTRA_COLUMNS = ['fielder_2', 'on_1b', 'on_2b', 'on_3b', 'zone', 'sz_top', 'sz_bot',
                 'launch_speed_angle', 'venue_id', 'venue_name']
FLAGS = ['_is_strike', '_is_swing', '_is_whiff', '_is_contact', '_in_zone', '_out_zone',
         '_is_called_strike', '_is_swstr', '_edge_zone', '_first_pitch', '_meatball_zone']
PANEL_BUILDERS = [
    ('result', 'pitch_result', ds.RESULT_PANEL_SPECS, ds.build_result_panel_frames),
    ('result', 'pa_result', ds.PA_RESULT_PANEL_SPECS, ds.build_pa_result_frames),
    ('result', 'batted_ball', ds.BBTYPE_PANEL_SPECS, ds.build_batted_ball_type_frames),
    ('discipline', 'count_situation', ds.COUNT_PANEL_SPECS, ds.build_count_situation_frames),
    ('discipline', 'count_swing', ds.COUNT_SWING_PANEL_SPECS, ds.build_count_swing_frames),
    ('situation', 'exact_count', ds.EXACT_COUNT_SPECS, ds.build_exact_count_frames),
]


def _signature(year):
    root = settings.data_dir
    paths = [get_season_duckdb_path(year, root), direction_path(year),
             root / 'derived/pitch_stuff_scores.sqlite3', root / 'derived/pitch_stuff_scores.sqlite3-wal',
             root / 'derived/location_plus_scores.duckdb', root / 'derived/location_plus_scores.duckdb.wal',
             root / 'models/stuff_plus/pete_stuff_metadata.json', root / 'venues/current.json']
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size)
                 if path.exists() else (str(path), 0, 0) for path in paths)


def get_batter_pitch_dataset(year: int, batter_id: int):
    # Cache stores JSON, so consumers cannot mutate a shared cached dictionary.
    return json.loads(_dataset_json(year, batter_id, _signature(year)))


@lru_cache(maxsize=16)
def _dataset_json(year, batter_id, signature):
    path = get_season_duckdb_path(year, settings.data_dir)
    if not path.exists():
        raise FileNotFoundError(f'No pitch source for {year}')
    with duckdb.connect(str(path), read_only=True) as conn:
        table = resolve_pitch_table({row[0] for row in conn.execute('SHOW TABLES').fetchall()})
        if not table:
            raise FileNotFoundError(f'No pitch table for {year}')
        raw = conn.execute(f"SELECT * FROM {table} WHERE game_type = 'R' AND batter = ?", [batter_id]).fetchdf()
    frame = _normalize_batter_pitch_rows(raw)
    for column in EXTRA_COLUMNS:
        frame[column] = raw[column].reset_index(drop=True) if column in raw else None
    if (settings.data_dir / 'venues/current.json').exists():
        from app.services.batter_spray_service import load_sources
        games=load_sources()['years'].get(str(year),{}).get('games',{})
        for column in ['venue_id','venue_name']:
            frame[column]=frame[column].fillna(frame['game_pk'].map(
                lambda key: games.get(str(int(key)),{}).get(column) if pd.notna(key) else None))
    # Null runner IDs mean empty bases only when all three source columns exist.
    frame['base_state'] = None
    if {'on_1b', 'on_2b', 'on_3b'}.issubset(raw.columns):
        frame['base_state'] = sum((frame[col].notna().astype(int) * (1 << i))
                                  for i, col in enumerate(['on_1b', 'on_2b', 'on_3b']))
    frame = add_batter_discipline_flags(attach_directions(frame, year))
    frame['selected_key'] = ['-'.join(str(int(row[col])) for col in ['game_pk', 'at_bat_number', 'pitch_number'])
                             for row in frame.to_dict('records')]
    memberships = [[] for _ in range(len(frame))]
    specs = []
    for group, section, definitions, builder in PANEL_BUILDERS:
        frames = builder(frame)
        for key, label in definitions:
            tag = f'{group}/{section}/{key}'
            specs.append(dict(group=group, section=section, key=key, label=label, tag=tag))
            for index in frames[key].index:
                memberships[index].append(tag)
    frame['panel_tags'] = memberships
    # Internal normalization strings are redundant; keep explicit flags only.
    columns = [col for col in frame if not col.startswith('_') or col in FLAGS]
    clean = frame[columns].astype(object).where(pd.notna(frame[columns]), None)
    payload = dict(version=DATASET_VERSION, year=year, batter_id=batter_id,
                   source_version=sha256(repr((DATASET_VERSION, FORMULA_VERSION, signature)).encode()).hexdigest(),
                   data_through=frame.game_date.max() if len(frame) else None,
                   columns=columns, rows=clean.values.tolist(), panel_specs=specs,
                   availability={col: bool(frame[col].notna().any()) for col in EXTRA_COLUMNS + ['base_state', 'batted_direction']})
    return json.dumps(payload, ensure_ascii=False, allow_nan=False, default=lambda value: value.item())
