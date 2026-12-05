import pandas as pd
from app.services.batter_direction_service import attach_directions, direction_path, batted_ball_mask


def test_official_membership_preserves_identity_order_and_unmatched(tmp_path):
    rows = pd.DataFrame(dict(game_pk=[10, 10, 10, 10], at_bat_number=[1, 2, 3, 1],
                             pitch_number=[3, 4, 2, 3], batter=[42, 42, 42, 99]))
    path = direction_path(2026, tmp_path)
    path.parent.mkdir(parents=True)
    rows.iloc[[1, 0]].assign(direction=['Oppo', 'Pull']).to_csv(path, index=False)
    result = attach_directions(rows, 2026, tmp_path)
    assert result.batted_direction.iloc[:2].tolist() == ['Pull', 'Oppo']
    assert result.batted_direction.iloc[2:].isna().all()
    assert len(result) == len(rows) and result.index.equals(rows.index)
    assert attach_directions(rows, 2025, tmp_path).batted_direction.isna().all()


def test_direction_cross_groups_intersect_and_unknown_is_not_straight():
    rows = pd.DataFrame(dict(is_in_play=[True]*6+[False],
        bb_type=['ground_ball','fly_ball','line_drive','popup','ground_ball','fly_ball',None],
        batted_direction=['Pull','Pull','Straight','Oppo',None,'Oppo','Pull']))
    def selected(*values):
        return rows.index[batted_ball_mask(rows, values)].tolist()
    assert selected('Pull') == [0, 1]
    assert selected('Pull', 'Oppo') == [0, 1, 3, 5]
    assert selected('AIR', 'Pull') == [1]
    assert selected('Pull GB', 'Oppo AIR') == [0, 3, 5]
    assert selected('Pull', 'Oppo AIR') == []
    assert selected('AIR', 'FB', 'Pull AIR') == [1]
    assert selected('Straight') == [2]


def test_success_state_repair_verifies_publication_and_never_downloads(tmp_path,monkeypatch):
    import importlib.util,json,hashlib
    from pathlib import Path
    from app.core.config import settings
    from app.services.pipeline_reliability_service import write_json_atomic
    spec=importlib.util.spec_from_file_location('direction_collector',Path(__file__).parents[1]/'scripts/collect_batter_directions.py')
    collector=importlib.util.module_from_spec(spec);spec.loader.exec_module(collector)
    monkeypatch.setattr(settings,'data_dir',tmp_path)
    monkeypatch.setattr(collector.requests,'get',lambda *a,**k:(_ for _ in ()).throw(AssertionError('State repair must not download')))
    path=direction_path(2026);path.parent.mkdir(parents=True)
    pd.DataFrame([dict(game_pk=1,at_bat_number=2,pitch_number=3,batter=42,direction='Pull')]).to_csv(path,index=False)
    write_json_atomic(path.parent/'manifest.json',dict(year=2026,status='available',rows=1,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),fetched_at='2026-12-03T00:00:00Z'))
    write_json_atomic(path.parent/'last_attempt.json',dict(status='failed',errors=['old failure']))
    collector.record_published_success(2026)
    state=json.loads((path.parent/'last_attempt.json').read_text(encoding='utf-8'))
    assert state['status']=='available' and state['rows']==1 and 'errors' not in state
    original=(path.parent/'last_attempt.json').read_bytes()
    path.write_bytes(b'corrupt source')
    import pytest
    with pytest.raises(ValueError,match='manifest verification'):
        collector.record_published_success(2026)
    assert (path.parent/'last_attempt.json').read_bytes()==original
