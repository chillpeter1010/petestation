"""Read-only, role-specific Statcast inputs for pitcher scouting and forecast evaluation."""

from datetime import date
from functools import lru_cache
from pathlib import Path

import duckdb

from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, SWING_DESCRIPTIONS, WHIFF_DESCRIPTIONS


def source_stamp(year: int, root: Path) -> tuple:
    path = get_season_duckdb_path(year, root)
    stat = path.stat()
    wal = path.with_suffix('.duckdb.wal')
    return (str(path), stat.st_size, stat.st_mtime_ns, wal.stat().st_mtime_ns if wal.exists() else 0)


def _sql_text(values):
    return ', '.join("'" + value + "'" for value in sorted(values))


def _source(conn, year: int, through: date):
    table = resolve_pitch_table({row[0] for row in conn.execute('SHOW TABLES').fetchall()})
    if not table:
        raise FileNotFoundError('此年度沒有逐球資料。')
    columns = {row[0] for row in conn.execute(f'DESCRIBE {table}').fetchall()}
    numeric = ('release_speed', 'pfx_x', 'pfx_z', 'release_extension', 'arm_angle', 'plate_x', 'plate_z',
               'sz_top', 'sz_bot', 'launch_speed')
    safe_numeric = ', '.join(f'CASE WHEN isfinite(try_cast({key} AS DOUBLE)) THEN try_cast({key} AS DOUBLE) END AS {key}'
                             if key in columns else f'NULL::DOUBLE AS {key}' for key in numeric)
    source = f"""
        WITH raw AS (
            SELECT game_date::DATE AS day, game_pk, pitcher, player_name, p_throws AS hand, stand,
                   at_bat_number, pitch_number, balls, strikes, inning_topbot, description, bb_type,
                   coalesce(nullif(upper(trim(pitch_type)), ''), 'UN') AS pitch_type,
                   {safe_numeric},
                   at_bat_number::BIGINT * 1000 + pitch_number::BIGINT AS sequence
            FROM {table}
            WHERE game_type = 'R' AND game_date::DATE BETWEEN ? AND ?
              AND game_pk IS NOT NULL AND pitcher IS NOT NULL AND at_bat_number IS NOT NULL
              AND pitch_number IS NOT NULL AND inning_topbot IN ('Top','Bot')
        ), ranked AS (
            SELECT *, min(sequence) OVER (PARTITION BY game_pk, inning_topbot) AS team_first,
                      min(sequence) OVER (PARTITION BY game_pk, inning_topbot, pitcher) AS pitcher_first
            FROM raw
        ), pitches AS (
            SELECT *, CASE WHEN pitcher_first = team_first THEN 'SP' ELSE 'RP' END AS role,
                   -12 * pfx_x AS hb, 12 * pfx_z AS ivb,
                   (plate_z - sz_bot) / nullif(sz_top - sz_bot, 0) AS z,
                   plate_x IS NOT NULL AND plate_z IS NOT NULL AND sz_top > sz_bot AS zone_known,
                   description IN ({_sql_text(SWING_DESCRIPTIONS)}) AS swing,
                   description IN ({_sql_text(WHIFF_DESCRIPTIONS)}) AS whiff,
                   description IN ({_sql_text(IN_PLAY_DESCRIPTIONS)}) AS bbe
            FROM ranked
        )
    """
    return source, [date(year, 1, 1), min(through, date(year, 12, 31))], columns


MEAN_FIELDS = {
    'velo': 'release_speed', 'hb': 'hb', 'ivb': 'ivb', 'extension': 'release_extension', 'arm': 'arm_angle',
}
RATE_FIELDS = {
    'whiff': ('whiff', 'swing'),
    'chase': ('swing', 'zone_known AND (abs(plate_x) > .83 OR z NOT BETWEEN 0 AND 1)'),
    'ground': ("bb_type = 'ground_ball'", "bbe AND nullif(bb_type,'') IS NOT NULL"),
    'hard': ('launch_speed >= 95', 'bbe AND launch_speed IS NOT NULL'),
    'high': ('z >= 2.0/3', 'zone_known'), 'low': ('z <= 1.0/3', 'zone_known'),
    'heart': ('abs(plate_x) <= .83/3 AND z BETWEEN 1.0/3 AND 2.0/3', 'zone_known'),
    'edge': ('abs(plate_x) BETWEEN .55 AND 1.10 AND z BETWEEN 0 AND 1', 'zone_known'),
}


def _aggregates():
    result = ['count(*) AS pitches']
    for key, column in MEAN_FIELDS.items():
        result.extend((f'coalesce(sum({column}),0) AS {key}_sum', f'count({column}) AS {key}_n'))
    for key, (event, eligible) in RATE_FIELDS.items():
        result.extend((f'100 * count(*) FILTER (WHERE ({eligible}) AND ({event})) AS {key}_sum',
                       f'count(*) FILTER (WHERE {eligible}) AS {key}_n'))
    return ', '.join(result)


@lru_cache(maxsize=4)
def appearance_rows(year: int, through: date, stamp: tuple):
    with duckdb.connect(stamp[0], read_only=True) as conn:
        source, params, _ = _source(conn, year, through)
        return conn.execute(source + f"""
            SELECT day, game_pk, pitcher, role, mode(player_name) AS name, mode(hand) AS hand,
                   pitch_type, {_aggregates()}
            FROM pitches GROUP BY day, game_pk, pitcher, role, pitch_type
            ORDER BY day, game_pk, pitcher, pitch_type
        """, params).fetchdf()


def evidence_rows(year: int, through: date, stamp: tuple, pitcher_id: int, role: str):
    with duckdb.connect(stamp[0], read_only=True) as conn:
        source, params, _ = _source(conn, year, through)
        return conn.execute(source + """
            SELECT day, game_pk, pitcher, at_bat_number, pitch_number, stand, balls, strikes,
                   pitch_type, release_speed, hb, ivb, description
            FROM pitches WHERE pitcher = ? AND role = ?
            ORDER BY day, game_pk, at_bat_number, pitch_number
        """, [*params, pitcher_id, role]).fetchdf()


def source_inventory(year: int, stamp: tuple):
    with duckdb.connect(stamp[0], read_only=True) as conn:
        source, params, columns = _source(conn, year, date(year, 12, 31))
        sql = source + 'SELECT max(day), count(*), ' + _aggregates() + ' FROM pitches'
        row = conn.execute(sql, params).fetchone()
        count_columns = [description[0] for description in conn.description][3:]
    return {
        'year': year, 'through': row[0].isoformat() if row[0] else None, 'pitches': row[1],
        'supports': {key: value for key, value in zip(count_columns, row[3:], strict=True) if key.endswith('_n')},
        'intended_target_available': False, 'arm_angle_column': 'arm_angle' in columns,
    }
