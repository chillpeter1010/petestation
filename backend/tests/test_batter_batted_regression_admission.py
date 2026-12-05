from app.services import batter_regression_service as service
from app.services.batter_supplement_source_service import refresh_supplement_source
from test_batter_regression_service import database
from test_batter_supplement_source_service import export
from types import SimpleNamespace

def test_official_distribution_is_one_player_all_bbe_and_percent100(tmp_path,monkeypatch):
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    from app.services import batter_supplement_source_service as sources
    monkeypatch.setattr(sources.requests,'get',lambda *a,**k:SimpleNamespace(content=export(),url='https://baseballsavant.mlb.com/leaderboard/batted-ball',raise_for_status=lambda:None))
    refresh_supplement_source('batted_ball',2026,tmp_path)
    data=service.get_batter_regression(2026)
    row=next(r for r in data.rows if r.player_id==1)
    metric=next(m for m in data.metrics if m.key=='pull_air_pct')
    assert row.values['pull_air_pct'].value==30
    assert row.values['pull_air_pct'].supported_n==10
    assert metric.scale=='percent_100' and metric.favorable_direction is None
    assert metric.source_id=='batted_ball'
