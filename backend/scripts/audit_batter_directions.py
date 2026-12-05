"""Audit official event labels against local observations and the season reference."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
import duckdb
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_direction_service import attach_directions, DIRECTIONS, TYPE_FILTERS
from app.services.batter_supplement_source_service import read_supplement_source
from app.services.pipeline_reliability_service import write_json_atomic, utc_now

if __name__ == '__main__':
    year = 2026
    with duckdb.connect(str(get_season_duckdb_path(year, settings.data_dir)), read_only=True) as conn:
        table = resolve_pitch_table({r[0] for r in conn.execute('SHOW TABLES').fetchall()})
        frame = conn.execute(f"""SELECT game_pk,at_bat_number,pitch_number,batter,bb_type FROM {table}
            WHERE game_type='R' AND description='hit_into_play'
            QUALIFY row_number() OVER(PARTITION BY game_pk,at_bat_number,pitch_number)=1""").fetchdf()
    frame = attach_directions(frame, year)
    official = {r['player_id']: r['values'] for r in read_supplement_source('batted_ball', year)['rows']}
    counts, mismatches = {}, []
    for pid, group in frame.groupby('batter'):
        values = {key.lower(): int(group.batted_direction.eq(key).sum()) for key in DIRECTIONS}
        for direction in DIRECTIONS:
            for kind in ['GB', 'AIR']:
                values[f'{direction.lower()}_{kind.lower()}'] = int((group.batted_direction.eq(direction) & group.bb_type.isin(TYPE_FILTERS[kind])).sum())
        counts[int(pid)] = values
        source = official.get(int(pid))
        if source:
            expected = {key: round(source[key+'_rate'] * source['bbe']) for key in values}
            if values != expected:
                mismatches.append(dict(player_id=int(pid), local_bbe=len(group), official_bbe=source['bbe'], local_counts=values, official_counts=expected))
    result = dict(year=year, generated_at=utc_now(), local_bbe=len(frame),
        labeled_bbe=int(frame.batted_direction.notna().sum()), unlabeled_bbe=int(frame.batted_direction.isna().sum()),
        players=len(counts), official_comparable_players=len(set(counts)&set(official)),
        all_nine_counts_exact_players=len(set(counts)&set(official))-len(mismatches),
        mismatches=mismatches, henry_davis=counts[680779],
        method='Official hfPull event membership joined on game_pk/at_bat_number/pitch_number/batter; no inferred angle cutoffs')
    write_json_atomic(ROOT/'data/sample/petehub_batter_direction_events_2026_v1.json', result)
    print({key:value for key,value in result.items() if key!='mismatches'})
