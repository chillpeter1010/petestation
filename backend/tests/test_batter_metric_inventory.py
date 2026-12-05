from app.services.batter_metric_inventory import BASE, metric_catalog
from app.api.schemas.common import BatterLeaderboardRow
from app.services.batter_stuff_attack_service import AXIS_OPTIONS


def test_catalog_accounts_for_public_payload_and_every_existing_stuff_axis():
    metrics = metric_catalog()
    assert len({m["key"] for m in metrics}) == len(metrics)
    assert set(BASE) == set(BatterLeaderboardRow.model_fields) - {"player_id", "name", "team", "expected_stats_source"}
    axes = {b["field"] for m in metrics for b in m["bindings"] if b["surface"] == "local_axes"}
    assert axes == {a["key"] for a in AXIS_OPTIONS}
    assert all(m["formula"] and m["denominator"] and m["unit"] for m in metrics)


def test_summary_and_future_candidates_do_not_claim_local_pitch_reconstruction():
    catalog = {m["key"]: m for m in metric_catalog()}
    assert catalog["timing_summary_whiff_pct"]["key"] != catalog["whiff_rate"]["key"]
    assert "NOT reconstructable" in catalog["tied_up_pct"]["denominator"]
    assert catalog["squared_up_pct"]["state"] == "not_collected"
    assert catalog["pull_air_pct"]["state"] == "computable_not_implemented"
    assert "ALL BBE" in catalog["pull_air_pct"]["formula"]


def test_swing_path_mapping_covers_all_fields_and_preserves_grouped_scope():
    import importlib.util
    from pathlib import Path
    from app.services.batter_swing_path_source_service import METRICS
    spec=importlib.util.spec_from_file_location('b2_inventory',Path(__file__).parents[1]/'scripts/audit_batter_b2_closeout.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert set(module.SWING_PATH_MAPPING)==set(METRICS)
    keys={m['key'] for m in metric_catalog()}
    assert all(value[0] is None or value[0] in keys for value in module.SWING_PATH_MAPPING.values())
    assert module.SWING_PATH_MAPPING['competitive_swings'][0] is None
