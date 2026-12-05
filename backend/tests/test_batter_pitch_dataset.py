import duckdb
import pytest

from app.services import batter_pitch_dataset_service as service
from app.services.batter_service import _normalize_batter_pitch_rows


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.setattr(service.settings, 'data_dir', tmp_path)
    monkeypatch.setattr(service, '_normalize_batter_pitch_rows',
                        lambda rows: _normalize_batter_pitch_rows(rows, include_scores=False))
    path = tmp_path / 'MLB2026/mlb_2026.duckdb'
    path.parent.mkdir()
    with duckdb.connect(str(path)) as conn:
        conn.execute('''CREATE TABLE pitches AS SELECT 'R' game_type, 1 batter, 101 game_pk,
                        1 at_bat_number, 1 pitch_number, '2026-06-01' game_date,
                        2 pitcher, 'called_strike' description, '' events,
                        NULL::DOUBLE plate_x, NULL::DOUBLE plate_z,
                        NULL::INTEGER on_1b, NULL::INTEGER on_2b, NULL::INTEGER on_3b''')
    service._dataset_json.cache_clear()
    yield path
    service._dataset_json.cache_clear()


def test_dataset_keeps_unlocated_pitches_and_empty_bases(source):
    result = service.get_batter_pitch_dataset(2026, 1)
    rows = [dict(zip(result['columns'], values)) for values in result['rows']]
    assert len(rows) == 1
    assert rows[0]['plate_x'] is None
    assert rows[0]['base_state'] == 0
    assert rows[0]['_is_called_strike'] is True
    assert rows[0]['panel_tags']
    assert result['availability']['base_state'] is True
    assert result['availability']['venue_id'] is False
    assert result['availability']['fielder_2'] is False


def test_source_version_invalidates_cache_and_returns_independent_data(source):
    first = service.get_batter_pitch_dataset(2026, 1)
    first['rows'].clear()
    assert len(service.get_batter_pitch_dataset(2026, 1)['rows']) == 1
    version = first['source_version']
    with duckdb.connect(str(source)) as conn:
        conn.execute('UPDATE pitches SET on_1b = 42')
    second = service.get_batter_pitch_dataset(2026, 1)
    assert second['source_version'] != version
    assert dict(zip(second['columns'], second['rows'][0]))['base_state'] == 1


def test_missing_runner_columns_not_misrepresented_as_empty_bases(source):
    with duckdb.connect(str(source)) as conn:
        conn.execute('ALTER TABLE pitches DROP COLUMN on_1b')
    result = service.get_batter_pitch_dataset(2026, 1)
    assert result['availability']['base_state'] is False
    assert dict(zip(result['columns'], result['rows'][0]))['base_state'] is None
    empty = service.get_batter_pitch_dataset(2026, 999)
    assert empty['rows'] == []
    assert len(empty['panel_specs']) == 32


def test_missing_year_is_explicit(source):
    with pytest.raises(FileNotFoundError):
        service.get_batter_pitch_dataset(2021, 1)
