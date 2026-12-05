import math
import pytest

from app.services.batter_spray_service import verified_official_point


@pytest.fixture
def event():
    return dict(game_date='2026-07-05',events='single',hc_x=106.09,hc_y=134.71,balls=1,strikes=0)


@pytest.fixture
def official():
    return dict(game_date='2026-07-05',events='single',hc_x=106.09,hc_y=134.71,
                pre_ball_count='1',pre_strike_count='0',hc_x_ft=-47.7,hc_y_ft=167.1)


def test_verified_source_coordinates_are_not_legacy_affine_or_projected_distance(event,official):
    point,reason=verified_official_point(event,official)
    assert point==(-47.7,167.1)
    assert reason is None
    assert not math.isclose(point[0],(event['hc_x']-125.42)*2.495)


@pytest.mark.parametrize('field,value,reason',[
    ('game_date','2026-07-06','official_identity_mismatch'),
    ('events','double','official_identity_mismatch'),
    ('hc_x',999,'official_raw_coordinate_mismatch'),
    ('hc_y',float('nan'),'official_raw_coordinate_mismatch'),
    ('pre_strike_count','2','official_count_mismatch'),
    ('hc_x_ft',float('nan'),'official_feet_missing'),
    ('hc_y_ft',None,'official_feet_missing'),
])
def test_mismatched_or_missing_sources_are_not_plotted(event,official,field,value,reason):
    official[field]=value
    assert verified_official_point(event,official)==(None,reason)


def test_zero_is_valid_and_missing_source_stays_missing(event,official):
    official.update(hc_x_ft=0,hc_y_ft=0)
    assert verified_official_point(event,official)==((0.,0.),None)
    assert verified_official_point(event,None)==(None,'official_point_missing')


def test_player_cache_survives_restart_and_preserves_identity_and_nulls(tmp_path,monkeypatch):
    import json
    from types import SimpleNamespace
    import duckdb
    from app.services import batter_spray_service as service
    db=tmp_path/'season.duckdb'
    with duckdb.connect(str(db)) as conn:
        conn.execute('CREATE TABLE pitches(game_type VARCHAR,game_pk BIGINT,at_bat_number INT,pitch_number INT,batter BIGINT,description VARCHAR,game_date DATE,events VARCHAR,hc_x DOUBLE,hc_y DOUBLE,balls INT,strikes INT,play_id VARCHAR,inning_topbot VARCHAR)')
        conn.execute("INSERT INTO pitches VALUES ('R',100,1,1,1,'hit_into_play','2026-07-05','single',106.09,134.71,1,0,'real-id','Bot'),('R',101,2,1,1,'hit_into_play','2026-07-06','field_out',110,100,0,0,NULL,'Top')")
    official=dict(year='2026',play_id='real-id',game_date='2026-07-05',events='single',hc_x=106.09,hc_y=134.71,pre_ball_count=1,pre_strike_count=0,hc_x_ft=0,hc_y_ft=150)
    manifest=dict(version='v1',years={'2026':dict(games={'100':dict(venue_id=31,venue_name='PNC'),'101':dict(venue_id=None)},dimensions=[],sources={})},
        official_spray={'1':dict(rows=[official],source=dict(url='official',fetched_at='2026-12-04'))},
        pilot_outline=dict(valid_years=[2026],path='M0 0L0 400',source=dict(url='official')))
    monkeypatch.setattr(service,'settings',SimpleNamespace(data_dir=tmp_path))
    monkeypatch.setattr(service,'get_season_duckdb_path',lambda *a:db)
    monkeypatch.setattr(service,'direction_path',lambda *a:tmp_path/'no-direction')
    monkeypatch.setattr(service,'player_source_path',lambda *a:tmp_path/'player-current.json')
    monkeypatch.setattr(service,'read_player_source',lambda *a:None)
    monkeypatch.setattr(service,'load_sources',lambda:manifest)
    monkeypatch.setattr(service,'attach_directions',lambda frame,year:frame.assign(batted_direction=None))
    service._spray_json.cache_clear()
    result=service.get_batter_spray(2026,1)
    assert result['coverage']['bbe']==2 and result['coverage']['official_feet']==1
    assert result['rows'][0]['x_ft']==0 and result['rows'][1]['x_ft'] is None
    assert result['rows'][1]['venue_id'] is None  # No inference from home team.
    assert result['default_venue_id']==31
    result['rows'].clear()
    assert len(service.get_batter_spray(2026,1)['rows'])==2
    service._spray_json.cache_clear()
    original=duckdb.connect
    monkeypatch.setattr(service.duckdb,'connect',lambda *a,**k:pytest.fail('Warm disk cache must not rescan pitches'))
    assert len(service.get_batter_spray(2026,1)['rows'])==2
    monkeypatch.setattr(service.duckdb,'connect',original)
    manifest['version']='v2';service._spray_json.cache_clear()
    newer=service.get_batter_spray(2026,1)
    assert newer['version']!=result['version']
    assert json.loads((tmp_path/'Batter/spray/cache/2026/1.json').read_text(encoding='utf-8'))['source_version']=='v2'
