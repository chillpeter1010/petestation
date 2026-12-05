import asyncio
import json

import duckdb
import pandas as pd
import pytest
from fastapi import FastAPI

from app.services import batter_regression_service as service
from app.services.batter_expected_stats_service import snapshot_path
from app.services.pipeline_reliability_service import write_json_atomic
from app.api.routes import batters


def database(tmp_path):
    folder = tmp_path / 'MLB2026'
    folder.mkdir()
    rows = []
    for player in [1,2,3]:
        for i, desc in enumerate(['hit_into_play','foul_tip','ball']):
            rows.append(dict(game_type='R',batter=player,game_pk=player,game_date='2026-05-01',
                at_bat_number=i+1,pitch_number=1,events='single' if i==0 else 'strikeout' if i==1 else 'walk',
                description=desc,pitch_type='FF',p_throws='R',stand='L' if player%2 else 'R',
                batter_team='X' if i==0 else 'Y',offense_team='Y',pitcher_team='Z',balls=0,strikes=0,zone=5,
                plate_x=.1,plate_z=2.5,sz_bot=1.5,sz_top=3.5,launch_speed=100 if i==0 else None,
                launch_angle=20 if i==0 else None,launch_speed_angle=6 if i==0 else None,
                bat_speed=70+player if i<2 else None,delta_run_exp=.1,woba_value=.9 if i==0 else 0 if i==1 else .7,
                woba_denom=1,estimated_ba_using_speedangle=.4 if i==0 else None,
                estimated_slg_using_speedangle=.6 if i==0 else None,estimated_woba_using_speedangle=.5 if i==0 else None))
    frame=pd.DataFrame(rows)
    with duckdb.connect(str(folder/'mlb_2026.duckdb')) as conn:
        conn.register('source',frame)
        conn.execute('CREATE TABLE pitches AS SELECT * FROM source')


def test_dataset_is_unique_versioned_and_retains_candidate_nulls(tmp_path,monkeypatch):
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    data=service.get_batter_regression(2026)
    assert len(data.rows)==3 and len({r.player_id for r in data.rows})==3
    assert set(data.rows[0].teams)=={'X','Y'}
    assert data.rows[0].values['avg_bat_speed'].value is not None
    assert data.rows[0].values['pull_air_pct'].status=='not_collected'
    assert data.rows[0].values['zone_cell_contact'].status=='incompatible_scope'
    assert data.rows[0].values['tied_up_pct'].value is None
    assert 'stuff_bin' not in data.scope.filters
    row=data.rows[0]
    assert row.values['swings'].value==2 and row.values['swings'].supported_n==3
    assert row.values['batted_balls'].value==1
    assert row.values['zone_swing_pct'].value==pytest.approx(200/3,abs=.001)
    assert row.values['rv_per_100_seen'].value==10 and row.values['adjusted_rv_per_100_seen'].value==10
    assert row.values['season_bat_speed'].status=='missing'
    assert row.values['bat_speed_delta'].status=='incompatible_scope'
    assert data.dataset_version==service.get_batter_regression(2026).dataset_version
    data.rows.clear()
    assert len(service.get_batter_regression(2026).rows)==3  # Caller cannot mutate cache.


def test_new_season_axes_use_known_support_bunts_and_signed_direction(tmp_path,monkeypatch):
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    with duckdb.connect(str(tmp_path/'MLB2026/mlb_2026.duckdb')) as conn:
        conn.execute('ALTER TABLE pitches ADD COLUMN attack_direction DOUBLE')
        conn.execute('ALTER TABLE pitches ADD COLUMN des VARCHAR')
        conn.execute("UPDATE pitches SET attack_direction=-12 WHERE batter=1 AND description='hit_into_play'")
        conn.execute("UPDATE pitches SET attack_direction=50, des='bunt', delta_run_exp=NULL WHERE batter=1 AND description='foul_tip'")
    data=service.get_batter_regression(2026)
    row=next(r for r in data.rows if r.player_id==1)
    assert row.values['avg_attack_direction'].value==-12
    assert row.values['avg_attack_direction'].supported_n==1
    assert row.values['swings'].value==2 # Bunts remain real swing events.
    assert row.values['rv_per_100_seen'].supported_n==2
    assert row.values['adjusted_rv_per_100_seen'].supported_n==2
    assert next(m for m in data.metrics if m.key=='avg_attack_direction').scale=='native'
    assert next(m for m in data.metrics if m.key=='swings').kind=='count'


def test_official_revision_invalidates_dataset_and_keeps_scope_explicit(tmp_path,monkeypatch):
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    local=service.get_batter_regression(2026)
    write_json_atomic(snapshot_path(2026,tmp_path),dict(year=2026,role='batter',grain='player_season',game_type='R',
        source_url='https://baseballsavant.mlb.com/leaderboard/expected_statistics',snapshot_id='fixture',fetched_at='2026-12-02T00:00:00Z',source_through=None,
        rows=[dict(player_id=1,pa=4,bbe=1,xba=.9,xslg=1.1,xwoba=.7)]))
    official=service.get_batter_regression(2026)
    assert official.dataset_version!=local.dataset_version
    assert official.scope_id==local.scope_id
    row=next(r for r in official.rows if r.player_id==1)
    assert row.values['xba'].value==.9 and row.values['xba'].supported_n==4
    assert next(m for m in official.metrics if m.key=='xba').source_id=='expected'
    assert next(r for r in official.rows if r.player_id==2).values['xba'].value is None


def test_collected_reference_admits_validated_rates_counts_and_invalidates_on_stale(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from app.services import batter_supplement_source_service as sources
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    first=service.get_batter_regression(2026)
    raw=dict(id=1,name='Test',avg_bat_speed=75,swing_length=7,batter_run_value=1)
    raw.update({key:0.0 for key in sources.BAT_RATES})
    raw.update({key:1 for key in sources.COUNTS['bat_tracking']})
    raw.update(swings_competitive=10,contact=6,whiffs=4,squared_up_per_swing=.2,
        squared_up_per_bat_contact=2/6,blast_per_swing=.1,blast_per_bat_contact=1/6)
    content=pd.DataFrame([raw]).to_csv(index=False).encode()
    monkeypatch.setattr(sources.requests,'get',lambda *a,**k:SimpleNamespace(content=content,
        url='https://baseballsavant.mlb.com/leaderboard/bat-tracking',raise_for_status=lambda:None))
    sources.refresh_supplement_source('bat_tracking',2026,tmp_path)
    second=service.get_batter_regression(2026)
    assert first.dataset_version!=second.dataset_version
    assert 'bat_tracking_reference' in second.sources
    row=next(r for r in second.rows if r.player_id==1)
    assert row.values['squared_up_pct'].value==20 and row.values['squared_up_pct'].supported_n==10
    assert row.values['blast_pct'].value==10 and row.values['swords'].value==1
    assert row.values['swords_pct'].value is None and 'not verified' in row.values['swords_pct'].reason
    assert next(m for m in second.metrics if m.key=='squared_up_pct').scale=='percent_100'
    write_json_atomic(sources.source_directory('bat_tracking',2026,tmp_path)/'last_attempt.json',dict(status='stale'))
    stale=service.get_batter_regression(2026)
    row=next(r for r in stale.rows if r.player_id==1)
    assert row.values['squared_up_pct'].value==20 and row.values['squared_up_pct'].status=='stale'


def test_event_derived_rates_use_unrounded_terminal_counts_and_zero_denominator(tmp_path,monkeypatch):
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    with duckdb.connect(str(tmp_path/'MLB2026/mlb_2026.duckdb')) as conn:
        conn.execute("UPDATE pitches SET events='home_run' WHERE batter=1 AND at_bat_number=1")
        conn.execute("UPDATE pitches SET events='sac_fly' WHERE batter=1 AND at_bat_number=2")
        conn.execute("UPDATE pitches SET events='walk' WHERE batter=2")
    data=service.get_batter_regression(2026)
    rows={r.player_id:r for r in data.rows}
    assert rows[1].values['iso'].value==3 and rows[1].values['iso'].supported_n==1
    assert rows[1].values['babip'].value==0 and rows[1].values['babip'].supported_n==1
    assert rows[2].values['iso'].value is None and rows[2].values['babip'].value is None


def test_official_tracking_rate_rejects_wrong_denominator_and_missing_zero_support():
    assert service._bat_reference_cell(dict(swings_competitive=0),'squared_up_pct')[0] is None
    raw=dict(swings_competitive=10,contact=6,whiffs=5,squared_up_per_swing=.2,squared_up_per_bat_contact=2/6)
    assert service._bat_reference_cell(raw,'squared_up_pct')[0] is None
    raw['whiffs']=4;raw['squared_up_per_bat_contact']=.5
    assert service._bat_reference_cell(raw,'squared_up_pct')[0] is None


def test_disk_cache_survives_memory_eviction_and_code_change_invalidates(tmp_path,monkeypatch):
    database(tmp_path)
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    first=service.get_batter_regression(2026)
    service._build_cached.cache_clear()
    original=service._compute_dataset
    monkeypatch.setattr(service,'_compute_dataset',lambda *args: pytest.fail('Valid disk cache must avoid season scan'))
    assert service.get_batter_regression(2026).dataset_version==first.dataset_version
    service._build_cached.cache_clear()
    monkeypatch.setattr(service,'_compute_dataset',original)
    monkeypatch.setattr(service,'_implementation_fingerprint',lambda:'changed-code')
    rebuilt=service.get_batter_regression(2026)
    assert rebuilt.dataset_version!=first.dataset_version


@pytest.mark.parametrize('query',['year=2026&mode=player_window','year=2026&start_date=2026-01-01','year=2026&pitcher_team=NYY','year=2020'])
def test_unsupported_queries_are_rejected_before_any_builder(query,monkeypatch):
    monkeypatch.setattr(batters,'get_batter_regression',lambda year: pytest.fail('Should not build an incompatible scope'))
    app=FastAPI();app.include_router(batters.router,prefix='/api/batters')
    messages=[]
    async def receive():
        return {'type':'http.request','body':b'','more_body':False}
    async def send(message):
        messages.append(message)
    asyncio.run(app(dict(type='http',asgi={'version':'3.0'},http_version='1.1',method='GET',
        scheme='http',path='/api/batters/lab/regression',raw_path=b'/api/batters/lab/regression',
        query_string=query.encode(),root_path='',headers=[],server=('test',80),client=('test',1)),receive,send))
    assert next(m['status'] for m in messages if m['type']=='http.response.start')==422
