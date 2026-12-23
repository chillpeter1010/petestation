import json
from datetime import date

import pytest

from app.api.routes.ballpark import CHARTS, charts_for

TODAY = date(2026, 12, 16)


def publish(root, key="mandarin", **changes):
    snapshot = {
        "id": key, "version": 1, "display_rights": True, "license_ref": "test-only",
        "source": "billboard" if key == "hot100" else "kkbox-tw",
        "valid_until": "2026-12-31", "updated": "2026-12-10", "period": "week",
        "start": "2026-12-01", "end": "2026-12-07",
        "rows": [{"rank": i, "title": f"示例 {i}", "artist": "Test"} for i in range(1, CHARTS[key]+1)],
        **changes,
    }
    folder = root / snapshot["updated"][:7]
    folder.mkdir(exist_ok=True)
    path = folder / f"{key}.json"
    path.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    return path


def test_public_columns_and_limits(tmp_path):
    for key in CHARTS:
        publish(tmp_path, key)
    report = charts_for(tmp_path, TODAY)
    assert report["as_of"] == TODAY.isoformat()
    for chart in report["charts"]:
        assert chart["status"] == "current"
        assert len(chart["rows"]) == CHARTS[chart["id"]]
        assert set(chart) == {"id", "status", "updated", "period", "start", "end", "rows"}


def test_month_change_and_revocation(tmp_path):
    def result():
        return charts_for(tmp_path, TODAY)["charts"][1]

    assert result()["status"] == "unavailable"
    publish(tmp_path, period="month", start="2026-11-01", end="2026-11-30", updated="2026-11-30")
    assert result()["status"] == "stale"
    file = publish(tmp_path)
    assert result()["status"] == "current"
    file.write_text("{", encoding="utf-8")
    assert result()["status"] == "stale"
    file.write_text('{"display_rights":false}', encoding="utf-8")
    assert result() == {"id": "mandarin", "status": "restricted", "rows": []}
    publish(tmp_path, valid_until="2026-12-15")
    assert result()["status"] == "restricted"


@pytest.mark.parametrize("changes", [
    {"source": "billboard"}, {"updated": "2026-12-25"}, {"end": "2026-12-08"},
    {"period": "month"}, {"rows": []}, {"display_rights": False},
])
def test_bad_data_does_not_affect_other_charts(tmp_path, changes):
    publish(tmp_path, **changes)
    publish(tmp_path, "japanese")
    _, invalid, valid, _ = charts_for(tmp_path, TODAY)["charts"]
    assert invalid["rows"] == []
    assert valid["status"] == "current"


def test_normalized_duplicates_and_missing_rank(tmp_path):
    path = publish(tmp_path)
    rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    rows[1]["title"] = "示例　１"
    publish(tmp_path, rows=rows)
    assert charts_for(tmp_path, TODAY)["charts"][1]["status"] == "invalid"
    rows[1].update(title="Other", rank=3)
    publish(tmp_path, rows=rows)
    assert charts_for(tmp_path, TODAY)["charts"][1]["status"] == "invalid"
