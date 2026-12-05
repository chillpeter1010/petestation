import pandas as pd
import pytest
from app.services.batter_batted_ball_service import local_bbe_summary

def test_all_bbe_denominator_types_mirror_and_missing():
    frame=pd.DataFrame([
        dict(batter=1,bb_type='ground_ball',hc_x=80.,hc_y=100.,stand='R'),
        dict(batter=1,bb_type='fly_ball',hc_x=170.,hc_y=100.,stand='L'),
        dict(batter=1,bb_type='line_drive',hc_x=None,hc_y=None,stand='L'),
        dict(batter=1,bb_type='popup',hc_x=125.42,hc_y=100.,stand='R')])
    row=local_bbe_summary(frame)[1]
    assert row['bbe']==4 and row['classified_bbe']==4 and row['xy_stand_bbe']==3
    assert row['local_values']['gb_pct']==25 and row['local_values']['air_pct']==75
    assert row['research_direction_values']['pull_pct']==50
    assert row['research_direction_values']['pull_air_pct']==25 # One AIR / all four BBE, not one / three AIR.
    assert row['research_direction_values']['straight_pct']==25

def test_unknown_type_retains_coverage_gap():
    frame=pd.DataFrame([dict(batter=2,bb_type=None,hc_x=125.,hc_y=100.,stand=None)])
    row=local_bbe_summary(frame)[2]
    assert row['bbe']==1 and row['classified_bbe']==0 and row['xy_stand_bbe']==0


def test_failed_refresh_updates_profile_state_without_touching_pointer_or_snapshot(tmp_path,monkeypatch):
    import duckdb,json
    from types import SimpleNamespace
    from app.services import batter_batted_ball_service as service,batter_service
    from app.services.batter_supplement_source_service import refresh_supplement_source,source_directory
    from app.services.pipeline_reliability_service import write_json_atomic
    from test_batter_supplement_source_service import export
    monkeypatch.setattr(service.settings,'data_dir',tmp_path)
    folder=tmp_path/'MLB2026';folder.mkdir()
    frame=pd.DataFrame([dict(batter=1,game_pk=1,at_bat_number=1,pitch_number=1,
        bb_type='ground_ball',hc_x=80.,hc_y=100.,stand='R',game_type='R',description='hit_into_play')])
    with duckdb.connect(str(folder/'mlb_2026.duckdb')) as conn:
        conn.register('raw',frame);conn.execute('CREATE TABLE pitches AS SELECT * FROM raw')
    monkeypatch.setattr(batter_service,'list_batter_leaderboard',lambda year:[dict(player_id=1,name='Test',team='X',plate_appearances=10)])
    from app.services import batter_supplement_source_service as sources
    monkeypatch.setattr(sources.requests,'get',lambda *a,**k:SimpleNamespace(content=export(),url='official',raise_for_status=lambda:None))
    refresh_supplement_source('batted_ball',2026,tmp_path)
    first=service.get_batted_ball_dataset(2026)
    source=source_directory('batted_ball',2026,tmp_path)
    pointer=(source/'current.json').read_bytes()
    write_json_atomic(source/'last_attempt.json',dict(status='stale',message='fixture source timeout'))
    second=service.get_batted_ball_dataset(2026)
    assert first['source']['state']=='available' and second['source']['state']=='stale'
    assert first['version']!=second['version']
    assert first['rows'][0]['values']==second['rows'][0]['values']
    assert (source/'current.json').read_bytes()==pointer
    snapshot=json.loads(pointer)['snapshot_path']
    assert snapshot in {item[0] for item in service.batted_ball_signature(2026)}
