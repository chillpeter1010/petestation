"""Export real before/after missingness for the narrowly scoped expected-stat repair."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import duckdb
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_service import list_batter_leaderboard, _load_batter_duckdb_leaderboard
from app.services.batter_expected_stats_service import snapshot_path
from app.services.pipeline_reliability_service import write_json_atomic


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2026)
    args = parser.parse_args()
    year = args.year
    before = _load_batter_duckdb_leaderboard(year).to_dict("records")
    after = list_batter_leaderboard(year)
    source_path = snapshot_path(year)
    source = json.loads(source_path.read_text(encoding="utf-8"))
    ids = {670541, 665742, 695578, 592450, 624413, 660271, 680779}
    import pandas as pd

    def missingness(rows):
        rows = [r for r in rows if (r.get("plate_appearances") or 0) >= 100]
        return dict(players=len(rows), **{f"missing_{k}": sum(pd.isna(r.get(k)) for r in rows) for k in ("xba", "xslg", "xwoba")})

    path = get_season_duckdb_path(year, settings.data_dir)
    with duckdb.connect(str(path), read_only=True) as conn:
        table = resolve_pitch_table({r[0] for r in conn.execute("SHOW TABLES").fetchall()})
        raw_counts = conn.execute(f"""SELECT batter, count(*) AS bbe,
            count(*) FILTER(WHERE events NOT IN ('sac_fly','sac_fly_double_play','sac_bunt','sac_bunt_double_play')
                AND estimated_ba_using_speedangle IS NULL) AS missing_expected_ab,
            count(*) FILTER(WHERE estimated_ba_using_speedangle IS NULL) AS missing_bbe_including_sacrifices
            FROM {table} WHERE game_type='R' AND description='hit_into_play'
            AND batter IN ({','.join(str(i) for i in sorted(ids))}) GROUP BY batter""").fetchall()
    selected = [{k: r[k] for k in ("player_id", "name", "plate_appearances", "xba", "xslg", "xwoba", "expected_stats_source")}
                for r in after if r["player_id"] in ids]
    payload = dict(version="batter_expected_stats_repair_v1", year=year, min_pa=100,
        cause="A4 incorrectly blanked an entire local season when any required expected AB contribution was missing; a current official season summary exists.",
        before=missingness(before), after=missingness(after), examples=selected,
        missing_local_inputs=[dict(player_id=r[0], bbe=r[1], missing_expected_ab=r[2], missing_bbe_including_sacrifices=r[3]) for r in raw_counts],
        source={k: source[k] for k in ("source_url", "fetched_at", "source_through", "snapshot_id", "raw_path", "parameters")},
        snapshot_hash=hashlib.sha256(source_path.read_bytes()).hexdigest(),
        boundaries=["Official whole-season x-stats only; no use for pitch-type, arbitrary dates or opponent splits.",
                    "Local actual stats and PA are retained; official PA/BBE and revision differences are explicit metadata.",
                    "The old season-start Batter CSV is not a substitute for this current snapshot.",
                    "A failed refresh preserves the last validated snapshot; reading pages never downloads data."])
    assert payload["after"]["missing_xba"] == payload["after"]["missing_xslg"] == 0
    output = ROOT / "data/sample/petehub_batter_expected_stats_repair_v1.json"
    write_json_atomic(output, payload)
    print(json.dumps(dict(before=payload["before"], after=payload["after"], output=str(output)), ensure_ascii=True))
