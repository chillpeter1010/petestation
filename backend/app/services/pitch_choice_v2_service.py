"""Versioned pre-pitch inputs for the second pitch-choice study."""

from collections import defaultdict
from datetime import date
from pathlib import Path
import json

import duckdb
import pandas as pd

from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, SWING_DESCRIPTIONS, WHIFF_DESCRIPTIONS, sql_values
from app.services.player_archetype_slice4_service import _sha256, _sql_path
from app.services.player_archetype_slice6ab_service import _copy_atomic, _rows

VERSION = 'pitch-choice-v2-d1-d2-v1'
YEARS = tuple(range(2021, 2027))
FAMILIES = {'Fastball': ('FF', 'FA', 'FT', 'SI', 'FC'), 'Breaking': ('SL', 'ST', 'SV', 'CU', 'KC', 'CS'),
            'Offspeed': ('CH', 'FS', 'FO', 'SC'), 'Other': ('EP', 'KN')}
PROTOCOL = {
    'target': 'One physically classified regular-season pitch, family followed by exact recorded pitch code.',
    'time_unit': 'Official game date between games; same-PA adjacent event and earlier event sequence within the same game.',
    'game_split': {'2021–2024': 'development', '2025-01-01..2025-06-30': 'calibration',
                   '2025-07-01..2025-12-31': 'validation', '2026': 'exposed_retrospective'},
    'future_evaluation': 'Freeze an independently unexposed future window before model selection or inspection.',
    'candidate_min_history': 5,
    'candidate_sources': ['previous season same role', 'current season same role before date', 'earlier pitches in this game'],
    'candidate_scoring': 'Candidate support is separate from target eligibility. Keep unseen labels in full-vocabulary evaluation.',
    'schedule_gate': 'Exclude missing/non-final schedules, date mismatches, resumed and venue-conflict games from inputs and labels.',
    'history_scope': 'Catcher, pair, batter and pitcher history uses dates strictly before this date. Earlier same-game information is separate.',
    'prior_tag_scope': 'Transparent prior-season raw-data rules. Frozen all-season learned tags are not admitted as features.',
    'availability': {'event_ids': 'Join and audit only; player/catcher IDs also key historical actor profiles.',
                     'current_context': 'Retrospectively recorded pre-pitch count, bases, outs, batter side, score and role.',
                     'prior_events': 'Earlier game date or a verified earlier in-game event under the stated scopes.',
                     'labels': 'Available after the pitch. Persisted separately from inputs.',
                     'data_revisions': 'Local final archive can include later corrections. Live publication timestamps are unavailable.'},
    'role': 'First recorded pitching actor per game/fielding half is SP; other pitchers are RP.',
    'model_status': 'D1/D2 only. No scores, counterfactuals or individual strategy outputs.',
}


def _family_sql(column):
    clauses = [f"WHEN {column} IN ({sql_values(set(codes))}) THEN '{family}'" for family, codes in FAMILIES.items()]
    return 'CASE ' + ' '.join(clauses) + ' END'


def schedule_rows(root: Path, year: int, manifest_path: Path):
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    season = manifest['years'][str(year)]
    source = season['sources']['schedule']
    raw_path = root / 'venues' / source['path']
    if _sha256(raw_path) != source['sha256']:
        raise RuntimeError(f'{year}: archived schedule hash does not match its manifest')
    raw = json.loads(raw_path.read_text(encoding='utf-8'))
    conflicts = {item['game_pk'] for item in season['venue_conflicts']}
    by_game = defaultdict(list)
    for day in raw['dates']:
        for game in day['games']:
            if game['gameType'] == 'R':
                by_game[game['gamePk']].append((game.get('officialDate', day['date']), game))
    rows = []
    for pk, entries in by_game.items():
        days = {day for day, _ in entries}
        resumed = any(any(key in game for key in ('resumeDate', 'resumeGameDate', 'resumedFrom', 'resumedFromDate'))
                      for _, game in entries)
        reason = ('resumed_or_conflicting_game' if resumed or pk in conflicts or len(days) != 1 else
                  'nonfinal_schedule' if not any(game['status']['abstractGameState'] == 'Final' for _, game in entries) else None)
        rows.append((pk, date.fromisoformat(min(days)), reason))
    return pd.DataFrame(rows, columns=['game_pk', 'official_date', 'schedule_reason']), source['sha256']


def _raw_sql(table, schedule):
    return f"""
        WITH raw AS (
            SELECT p.game_date::DATE AS game_date, p.game_pk::BIGINT AS game_pk,
                   p.at_bat_number::INT AS at_bat_number, p.pitch_number::INT AS pitch_number,
                   p.pitcher::BIGINT AS pitcher_id, p.batter::BIGINT AS batter_id,
                   nullif(p.fielder_2::BIGINT, 0) AS catcher_id, p.player_name AS pitcher_name,
                   p.balls::INT AS balls, p.strikes::INT AS strikes, p.outs_when_up::INT AS outs,
                   concat((p.on_1b IS NOT NULL)::INT, (p.on_2b IS NOT NULL)::INT, (p.on_3b IS NOT NULL)::INT) AS base_state,
                   p.inning::INT AS inning, p.inning_topbot AS inning_half,
                   CASE WHEN p.p_throws IN ('L','R') THEN p.p_throws END AS pitcher_hand,
                   CASE WHEN p.stand IN ('L','R') THEN p.stand END AS batter_side,
                   p.fld_score::INT - p.bat_score::INT AS score_margin,
                   upper(nullif(trim(p.pitch_type), '')) AS pitch_type, p.description AS description,
                   CASE WHEN isfinite(p.release_speed) THEN p.release_speed END AS velo,
                   CASE WHEN isfinite(p.plate_x) THEN p.plate_x END AS plate_x,
                   CASE WHEN isfinite(p.plate_z) THEN p.plate_z END AS plate_z,
                   CASE WHEN isfinite(p.delta_run_exp) THEN p.delta_run_exp END AS run_value,
                   CASE WHEN isfinite(p.launch_speed) THEN p.launch_speed END AS exit_velo,
                   p.description IN ({sql_values(SWING_DESCRIPTIONS)}) AS swing,
                   p.description IN ({sql_values(WHIFF_DESCRIPTIONS)}) AS whiff,
                   p.description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) AS bbe,
                   CASE WHEN isfinite(p.plate_x) AND isfinite(p.plate_z) AND isfinite(p.sz_top)
                             AND isfinite(p.sz_bot) AND p.sz_top > p.sz_bot
                        THEN abs(p.plate_x) > .83 OR p.plate_z NOT BETWEEN p.sz_bot AND p.sz_top END AS outside,
                   CASE WHEN s.game_pk IS NULL THEN 'schedule_missing'
                        WHEN s.schedule_reason IS NOT NULL THEN s.schedule_reason
                        WHEN s.official_date IS DISTINCT FROM p.game_date::DATE THEN 'schedule_date_mismatch'
                        WHEN p.pitcher IS NULL OR p.batter IS NULL OR p.at_bat_number IS NULL OR p.pitch_number IS NULL
                             OR coalesce(p.inning_topbot, '') NOT IN ('Top','Bot') THEN 'identity_missing' END AS excluded
            FROM {table} p LEFT JOIN {schedule} s ON s.game_pk = p.game_pk
            WHERE p.game_type = 'R'
        )
        SELECT *, CASE WHEN coalesce(description,'') NOT IN ('automatic_ball','automatic_strike','pitchout','intent_ball')
                       THEN {_family_sql('pitch_type')} END AS family,
               CASE WHEN pitcher_id = first_value(pitcher_id) OVER (
                   PARTITION BY game_pk, inning_half ORDER BY at_bat_number, pitch_number) THEN 'SP' ELSE 'RP' END AS role,
               concat(year(game_date), ':', game_pk, ':', at_bat_number, ':', pitch_number, ':', pitcher_id) AS decision_id
        FROM raw
    """


def _sequence_sql():
    return """
        SELECT *, lag(pitch_number) OVER pa AS raw_prior_pitch_number, lag(pitch_type) OVER pa AS raw_prior_type,
               lag(family) OVER pa AS raw_prior_family, lag(description) OVER pa AS raw_prior_result,
               lag(pitcher_id) OVER pa AS raw_prior_pitcher_id, lag(batter_id) OVER pa AS raw_prior_batter_id,
               row_number() OVER game_order - 1 AS prior_game_events,
               histogram(pitch_type) FILTER (WHERE family IS NOT NULL) OVER earlier_game AS prior_game_mix
        FROM raw_pitches WHERE excluded IS NULL
        WINDOW pa AS (PARTITION BY game_pk, at_bat_number ORDER BY pitch_number),
               game_order AS (PARTITION BY game_pk, pitcher_id ORDER BY at_bat_number, pitch_number),
               earlier_game AS (game_order ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
    """


def _windows_sql():
    contexts = {
        'pitcher_context': 'pitcher_id, role, balls, strikes, batter_side',
        'catcher_context': 'catcher_id, balls, strikes, batter_side, outs, base_state',
        'pair_context': 'pitcher_id, catcher_id, role, balls, strikes, batter_side, outs, base_state',
        'h2h': 'pitcher_id, batter_id',
    }
    windows = {'p': 'pitcher_id, role', 'b': 'batter_id, pitcher_hand', **contexts}
    time = 'ORDER BY game_date RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 DAY PRECEDING'
    windows_sql = ',\n'.join(f'{name} AS (PARTITION BY {groups} {time})' for name, groups in windows.items())
    context_sql = ',\n'.join(f'histogram(pitch_type) FILTER (WHERE family IS NOT NULL) OVER {key} AS prior_{key}_mix'
                             for key in contexts)
    return f"""
        SELECT *, count(family) OVER p AS prior_pitcher_pitches,
               max(game_date) FILTER (WHERE family IS NOT NULL) OVER p AS prior_pitcher_last_date,
               histogram(pitch_type) FILTER (WHERE family IS NOT NULL) OVER p AS prior_pitcher_mix,
               count(velo) FILTER (WHERE family = 'Fastball') OVER p AS prior_fastball_velo_n,
               avg(velo) FILTER (WHERE family = 'Fastball') OVER p AS prior_fastball_velo,
               count(*) FILTER (WHERE family IS NOT NULL AND swing) OVER p AS prior_pitcher_swing_n,
               count(*) FILTER (WHERE family IS NOT NULL AND swing AND whiff) OVER p AS prior_pitcher_whiffs,
               max(game_date) FILTER (WHERE family IS NOT NULL) OVER b AS prior_batter_last_date,
               count(family) OVER b AS prior_batter_pitches,
               count(*) FILTER (WHERE family IS NOT NULL AND swing) OVER b AS prior_batter_swing_n,
               count(*) FILTER (WHERE family IS NOT NULL AND swing AND whiff) OVER b AS prior_batter_whiffs,
               count(*) FILTER (WHERE family IS NOT NULL AND outside) OVER b AS prior_batter_outside_n,
               count(*) FILTER (WHERE family IS NOT NULL AND outside AND swing) OVER b AS prior_batter_chases,
               count(exit_velo) FILTER (WHERE family IS NOT NULL AND bbe) OVER b AS prior_batter_exit_velo_n,
               avg(exit_velo) FILTER (WHERE family IS NOT NULL AND bbe) OVER b AS prior_batter_exit_velo,
               {context_sql}
        FROM sequenced WINDOW {windows_sql}
    """


def _split(year):
    if year < 2025:
        return "'development'"
    if year == 2025:
        return "CASE WHEN game_date <= DATE '2025-06-30' THEN 'calibration' ELSE 'validation' END"
    return "'exposed_retrospective'"


def _prior_sql(raw):
    return f"""
        CREATE TEMP TABLE old_pitcher AS
        SELECT pitcher_id, role, count(*) AS pitches, histogram(pitch_type) AS mix,
               count(*) FILTER (WHERE swing) AS swings, count(*) FILTER (WHERE swing AND whiff) AS whiffs
        FROM ({raw}) WHERE excluded IS NULL AND family IS NOT NULL GROUP BY pitcher_id, role;
        CREATE TEMP TABLE old_batter AS
        SELECT batter_id, pitcher_hand, count(*) FILTER (WHERE outside) AS outside_n,
               count(*) FILTER (WHERE outside AND swing) AS chases
        FROM ({raw}) WHERE excluded IS NULL AND family IS NOT NULL AND pitcher_hand IS NOT NULL GROUP BY batter_id, pitcher_hand;
    """


def _feature_sql(year):
    # Expand supported candidate keys from independently known summaries. Current pitch type is absent.
    mix = 'MAP{}::MAP(VARCHAR, UBIGINT)'
    hist = 'list_sort(list_distinct(list_concat(map_keys(old_mix), map_keys(prior_pitcher_mix), map_keys(prior_game_mix))))'
    candidates = f"list_filter({hist}, code -> coalesce(old_mix[code],0) + coalesce(prior_pitcher_mix[code],0) + coalesce(prior_game_mix[code],0) >= 5)"
    return f"""
        WITH scoped AS (
            SELECT h.decision_id, h.game_date, h.game_pk, h.at_bat_number, h.pitch_number, h.pitcher_id, h.batter_id,
                   h.catcher_id, h.pitcher_name, h.role, h.pitcher_hand, h.batter_side, h.balls, h.strikes, h.outs,
                   h.base_state, h.inning, h.inning_half, h.score_margin, {_split(year)} AS split,
                   CASE WHEN raw_prior_pitch_number = pitch_number - 1 THEN raw_prior_pitch_number END AS prior_pitch_number,
                   CASE WHEN raw_prior_pitch_number = pitch_number - 1 THEN raw_prior_type END AS prior_pitch_type,
                   CASE WHEN raw_prior_pitch_number = pitch_number - 1 THEN raw_prior_family END AS prior_pitch_family,
                   CASE WHEN raw_prior_pitch_number = pitch_number - 1 THEN raw_prior_result END AS prior_pitch_result,
                   CASE WHEN raw_prior_pitch_number = pitch_number - 1 THEN raw_prior_pitcher_id END AS prior_pitcher_id,
                   CASE WHEN raw_prior_pitch_number = pitch_number - 1 THEN raw_prior_batter_id END AS prior_batter_id,
                   prior_game_events, coalesce(h.prior_game_mix, {mix}) AS prior_game_mix,
                   prior_pitcher_pitches, prior_pitcher_last_date, coalesce(h.prior_pitcher_mix, {mix}) AS prior_pitcher_mix,
                   prior_fastball_velo_n, prior_fastball_velo,
                   prior_pitcher_swing_n, prior_pitcher_whiffs, prior_batter_last_date, prior_batter_pitches,
                   prior_batter_swing_n, prior_batter_whiffs, prior_batter_outside_n, prior_batter_chases,
                   prior_batter_exit_velo_n, prior_batter_exit_velo,
                   prior_pitcher_context_mix, CASE WHEN catcher_id IS NOT NULL THEN prior_catcher_context_mix END AS prior_catcher_context_mix,
                   CASE WHEN catcher_id IS NOT NULL THEN prior_pair_context_mix END AS prior_pair_context_mix, prior_h2h_mix,
                   coalesce(o.mix, {mix}) AS old_mix, coalesce(o.pitches, 0) AS old_pitcher_n,
                   CASE WHEN o.pitches >= 100 AND o.swings >= 35 THEN o.whiffs::DOUBLE / o.swings END AS old_pitcher_whiff_rate,
                   coalesce(b.outside_n, 0) AS old_batter_outside_n,
                   CASE WHEN b.outside_n >= 50 THEN b.chases::DOUBLE / b.outside_n END AS old_batter_chase_rate
            FROM histories h LEFT JOIN old_pitcher o ON h.pitcher_id = o.pitcher_id AND h.role = o.role
            LEFT JOIN old_batter b ON h.batter_id = b.batter_id AND h.pitcher_hand = b.pitcher_hand
            WHERE h.family IS NOT NULL
        )
        SELECT *, {candidates} AS candidate_pitch_types,
               CASE WHEN old_pitcher_whiff_rate >= .33 THEN 'prior_high_whiff'
                    WHEN old_pitcher_whiff_rate <= .20 THEN 'prior_low_whiff' END AS pitcher_prior_tag,
               CASE WHEN old_batter_chase_rate >= .40 THEN 'prior_high_chase'
                    WHEN old_batter_chase_rate <= .25 THEN 'prior_low_chase' END AS batter_prior_tag
        FROM scoped ORDER BY game_date, game_pk, at_bat_number, pitch_number
    """


def _table(conn, database):
    conn.execute(f"ATTACH '{_sql_path(database)}' AS season (READ_ONLY)")
    tables = {row[0] for row in conn.execute('SHOW TABLES FROM season').fetchall()}
    table = resolve_pitch_table(tables)
    if not table:
        raise RuntimeError(f'{database.name} has no pitch table')
    return f'season.{table}'


def _previous(conn, year, root, manifest):
    if year > YEARS[0]:
        previous, digest = schedule_rows(root, year - 1, manifest)
        conn.register('previous_schedule', previous)
        table = _table(conn, get_season_duckdb_path(year - 1, root))
        conn.execute(_prior_sql(_raw_sql(table, 'previous_schedule')))
        conn.execute('DETACH season')
        return digest
    conn.execute('CREATE TEMP TABLE old_pitcher(pitcher_id BIGINT, role VARCHAR, pitches BIGINT, mix MAP(VARCHAR, UBIGINT), swings BIGINT, whiffs BIGINT)')
    conn.execute('CREATE TEMP TABLE old_batter(batter_id BIGINT, pitcher_hand VARCHAR, outside_n BIGINT, chases BIGINT)')
    return None


def _audit(conn):
    # Reconstruct the actual predecessor from the unfiltered input by key, independently of lag().
    return _rows(conn, """
        SELECT count(*) AS decisions, count(*) - count(DISTINCT f.decision_id) AS duplicate_keys,
               count(*) FILTER (WHERE (f.prior_pitch_number IS DISTINCT FROM r.pitch_number)
                   OR (f.prior_pitch_type IS DISTINCT FROM r.pitch_type) OR (f.prior_pitch_result IS DISTINCT FROM r.description)
                   OR (f.prior_pitcher_id IS DISTINCT FROM r.pitcher_id)) AS previous_mismatches,
               count(*) FILTER (WHERE f.prior_pitch_number IS NOT NULL AND f.prior_pitch_family IS NULL) AS previous_unclassified,
               count(*) FILTER (WHERE f.prior_pitcher_last_date >= f.game_date OR f.prior_batter_last_date >= f.game_date) AS future_history,
               count(*) FILTER (WHERE f.catcher_id IS NULL) AS missing_catcher,
               count(*) FILTER (WHERE f.pitcher_prior_tag IS NOT NULL) AS pitcher_tags,
               count(*) FILTER (WHERE f.batter_prior_tag IS NOT NULL) AS batter_tags,
               count(*) FILTER (WHERE len(f.candidate_pitch_types) = 0) AS cold_candidates,
               count(*) FILTER (WHERE NOT list_contains(f.candidate_pitch_types, t.target_pitch_type)) AS target_outside_candidates,
               count(*) FILTER (WHERE t.decision_id IS NULL) AS missing_labels
        FROM features f LEFT JOIN labels t USING (decision_id)
        LEFT JOIN raw_pitches r ON r.game_pk = f.game_pk AND r.at_bat_number = f.at_bat_number
                                 AND r.pitch_number = f.pitch_number - 1 AND r.excluded IS NULL
    """)[0]


def _examples(conn):
    columns = """f.decision_id, f.game_date::VARCHAR AS game_date, f.game_pk, f.at_bat_number, f.pitch_number,
        f.pitcher_id, f.pitcher_name, f.role, f.batter_id, f.balls, f.strikes, f.outs, f.base_state,
        f.prior_pitch_number, f.prior_pitch_type, f.prior_pitch_result, f.prior_pitcher_pitches,
        f.prior_pitcher_last_date::VARCHAR AS prior_pitcher_last_date,
        f.prior_batter_last_date::VARCHAR AS prior_batter_last_date, f.old_pitcher_n,
        f.pitcher_prior_tag, f.batter_prior_tag, to_json(f.candidate_pitch_types) AS candidate_pitch_types,
        l.target_pitch_type, l.target_pitch_family"""
    cases = {
        'garcia_first_pitch': 'f.pitcher_id = 805299 AND f.pitch_number = 1',
        'garcia_adjacent_pitch': 'f.pitcher_id = 805299 AND f.prior_pitch_family IS NOT NULL',
        'senzatela_adjacent_pitch': 'f.pitcher_id = 622608 AND f.prior_pitch_family IS NOT NULL',
        'unclassified_previous_event': 'f.prior_pitch_number IS NOT NULL AND f.prior_pitch_family IS NULL',
        'unseen_target': 'len(f.candidate_pitch_types) > 0 AND NOT list_contains(f.candidate_pitch_types, l.target_pitch_type)',
    }
    results = {name: _rows(conn, f"""SELECT {columns} FROM features f JOIN labels l USING (decision_id)
        WHERE {condition} ORDER BY f.game_date DESC, f.game_pk, f.at_bat_number, f.pitch_number LIMIT 1""")
        for name, condition in cases.items()}
    for cases in results.values():
        for row in cases:
            row['candidate_pitch_types'] = json.loads(row['candidate_pitch_types'])
    return results


def build_year(root: Path, year: int, manifest_path: Path, output: Path):
    schedule, digest = schedule_rows(root, year, manifest_path)
    with duckdb.connect() as conn:
        conn.execute('SET threads = 4; SET memory_limit = "2GB"')
        prior_digest = _previous(conn, year, root, manifest_path)
        conn.register('scout_schedule', schedule)
        table = _table(conn, get_season_duckdb_path(year, root))
        conn.execute('CREATE TEMP TABLE raw_pitches AS ' + _raw_sql(table, 'scout_schedule'))
        identity = conn.execute('SELECT count(*) - count(DISTINCT (game_pk, at_bat_number, pitch_number)) FROM raw_pitches WHERE excluded IS NULL').fetchone()[0]
        if identity:
            raise RuntimeError(f'{year}: ambiguous raw pitch identities ({identity})')
        conn.execute('CREATE TEMP TABLE sequenced AS ' + _sequence_sql())
        conn.execute('CREATE TEMP TABLE histories AS ' + _windows_sql())
        conn.execute('DROP TABLE sequenced')
        conn.execute('CREATE TEMP TABLE features AS ' + _feature_sql(year))
        conn.execute('DROP TABLE histories')
        conn.execute('''CREATE TEMP TABLE labels AS SELECT decision_id, pitch_type AS target_pitch_type, family AS target_pitch_family,
                        description AS observed_result, velo AS observed_velocity, plate_x AS observed_plate_x,
                        plate_z AS observed_plate_z, run_value AS observed_run_value
                        FROM raw_pitches WHERE excluded IS NULL AND family IS NOT NULL''')
        audit = _audit(conn)
        if any(audit[key] for key in ('duplicate_keys', 'previous_mismatches', 'future_history', 'missing_labels')):
            raise RuntimeError(f'{year}: integrity check failed: {audit}')
        if audit['decisions'] != conn.execute('SELECT count(*) FROM labels').fetchone()[0]:
            raise RuntimeError(f'{year}: labels and features have different lengths')
        exclusions = _rows(conn, """SELECT coalesce(excluded, CASE WHEN family IS NULL THEN 'unclassified_or_nontarget' END) AS reason,
            count(*) AS events, count(DISTINCT game_pk) AS games FROM raw_pitches WHERE excluded IS NOT NULL OR family IS NULL
            GROUP BY 1 ORDER BY 1""")
        splits = _rows(conn, '''SELECT split, count(*) AS decisions, count(DISTINCT game_pk) AS games,
            min(game_date)::VARCHAR AS first_date, max(game_date)::VARCHAR AS last_date FROM features GROUP BY split ORDER BY first_date''')
        if conn.execute('SELECT count(*) FROM (SELECT game_pk FROM features GROUP BY game_pk HAVING count(DISTINCT split) > 1)').fetchone()[0]:
            raise RuntimeError(f'{year}: a game crosses split boundaries')
        schema = {name: [row[0] for row in conn.execute(f'DESCRIBE {name}').fetchall()] for name in ('features', 'labels')}
        if any(key.startswith(('target_', 'observed_')) for key in schema['features']):
            raise RuntimeError('Post-pitch fields found in predictive parquet')
        files = {}
        for name in ('features', 'labels'):
            path = output / f'{name}_{year}.parquet'
            _copy_atomic(conn, f'SELECT * FROM {name}', path)
            files[name] = {'name': path.name, 'sha256': _sha256(path)}
        return dict(year=year, schedule_sha256=digest, prior_schedule_sha256=prior_digest, files=files,
                    source_events=conn.execute('SELECT count(*) FROM raw_pitches').fetchone()[0],
                    audit=audit, excluded=exclusions, splits=splits, columns=schema,
                    examples=_examples(conn) if year == 2026 else {})
