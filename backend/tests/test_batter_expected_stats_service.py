import json
from datetime import date

import pandas as pd
import pytest

from app.services import batter_expected_stats_service as service
from app.services.pipeline_reliability_service import write_json_atomic

CSV = b'player_id,year,pa,bip,est_ba,est_slg,est_woba\n1,2026,100,60,.300,.550,.400\n'


def snapshot(root, **changes):
    payload = dict(year=2026, role="batter", grain="player_season", game_type="R",
        source_url=service.SOURCE_URL, snapshot_id="fixture-v1", fetched_at="2026-12-02T00:00:00+00:00",
        source_through=None, rows=service.parse_expected_csv(CSV, 2026))
    payload.update(changes)
    write_json_atomic(service.snapshot_path(2026, root), payload)
    return payload


def test_official_expected_values_replace_season_values_without_overwriting_actual_stats(tmp_path, monkeypatch):
    snapshot(tmp_path)
    monkeypatch.setattr(service.requests, "get", lambda *a, **k: pytest.fail("Request-time source download"))
    local = pd.DataFrame([dict(player_id=1, plate_appearances=101, xba=None, xslg=None, xwoba=.399, woba=.350),
                          dict(player_id=2, plate_appearances=20, xba=.200, xslg=.300, xwoba=.250, woba=.200)])
    result = service.attach_official_expected_stats(local, 2026, tmp_path)
    assert result.loc[0, "xba"] == .3 and result.loc[0, "xslg"] == .55 and result.loc[0, "xwoba"] == .4
    assert result.loc[0, "woba"] == .35 and result.loc[0, "plate_appearances"] == 101
    source = result.loc[0, "expected_stats_source"]
    assert source["official_pa"] == 100 and source["pa_difference"] == -1
    assert source["source_through"] is None
    assert result.loc[1, "xba"] == .2 and result.loc[1, "expected_stats_source"] is None
    assert pd.isna(local.loc[0, "xba"])  # Cached raw frame was not mutated.


@pytest.mark.parametrize("change", [dict(year=2025), dict(role="pitcher"), dict(grain="player_window"), dict(game_type="S")])
def test_wrong_season_role_or_scope_cannot_fill_missing_values(tmp_path, change):
    snapshot(tmp_path, **change)
    frame = pd.DataFrame([dict(player_id=1, plate_appearances=100, xba=None, xslg=None, xwoba=None)])
    assert service.attach_official_expected_stats(frame, 2026, tmp_path).equals(frame)


@pytest.mark.parametrize("bad", [b'<html>Unavailable</html>', CSV.replace(b'2026', b'2025'), CSV + b'1,2026,100,60,.3,.55,.4\n'])
def test_failed_refresh_preserves_previous_snapshot(tmp_path, monkeypatch, bad):
    snapshot(tmp_path)
    path = service.snapshot_path(2026, tmp_path)
    original = path.read_bytes()
    monkeypatch.setattr(service, "mlb_source_date", lambda: date(2026, 12, 2))
    response = type("Response", (), {"content": bad, "url": service.SOURCE_URL, "raise_for_status": lambda self: None})()
    monkeypatch.setattr(service.requests, "get", lambda *a, **k: response)
    with pytest.raises(ValueError):
        service.refresh_batter_expected_stats(2026, tmp_path)
    assert path.read_bytes() == original


def test_refresh_and_reader_use_new_snapshot_without_manual_cache_clear(tmp_path, monkeypatch):
    snapshot(tmp_path)
    frame = pd.DataFrame([dict(player_id=1, plate_appearances=100, xba=None, xslg=None, xwoba=None)])
    assert service.attach_official_expected_stats(frame, 2026, tmp_path).loc[0, "xba"] == .3
    monkeypatch.setattr(service, "mlb_source_date", lambda: date(2026, 12, 2))
    response = type("Response", (), {"content": CSV.replace(b'.300', b'.321'), "url": service.SOURCE_URL, "raise_for_status": lambda self: None})()
    monkeypatch.setattr(service.requests, "get", lambda *a, **k: response)
    result = service.refresh_batter_expected_stats(2026, tmp_path)
    payload = json.loads(service.snapshot_path(2026, tmp_path).read_text(encoding="utf-8"))
    assert result["status"] == "current" and payload["parameters"]["min"] == 1
    assert service.attach_official_expected_stats(frame, 2026, tmp_path).loc[0, "xba"] == .321


def test_future_season_is_rejected_before_network_access(monkeypatch):
    monkeypatch.setattr(service, "mlb_source_date", lambda: date(2026, 12, 2))
    monkeypatch.setattr(service.requests, "get", lambda *a, **k: pytest.fail("Future year request"))
    with pytest.raises(ValueError, match="date cap"):
        service.refresh_batter_expected_stats(2027)
