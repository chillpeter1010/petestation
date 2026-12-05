from copy import deepcopy
from types import SimpleNamespace
import json

import pytest

from app.services import ballpark_refresh_service as service


def test_geometry_requires_matching_venue_year_and_all_anchors():
    path='M-233.3452378 233.3452378L0 400L233.3452378 233.3452378L0 -30Z'
    dimension=dict(venue_id=31,venue_name_short='PNC',distance_lf_line=330,distance_cf=400,distance_rf_line=330)
    season=dict(dimensions=[dimension],games={'1':dict(venue_id=31,venue_name='PNC'),'2':dict(venue_id=999,venue_name='Temporary')})
    manifest=dict(years={'2026':season,'2025':deepcopy(season)})
    catalog=service.geometry_catalog(manifest,f'e===31?`{path}`',dict(url='official',fetched_at='2026-12-04'),2026)
    assert catalog['2026'][0]['enabled']
    assert not catalog['2025'][0]['enabled']
    assert catalog['2025'][0]['outline_path'] is None
    assert catalog['2026'][1]['state']=='outline_source_missing'
    manifest['years']['2026']['dimensions'][0]['distance_cf']=410
    row=service.geometry_catalog(manifest,f'e===31?`{path}`',{},2026)['2026'][0]
    assert row['state']=='source_anchor_mismatch'
    assert row['outline_path'] is None
    assert abs(row['anchor_residuals_ft']['cf'])==10


def point(year=2026):
    return dict(year=str(year),play_id='6520d5ca-8b51-3ab9-9327-a3458c68369c',game_date=f'{year}-06-01',events='single',hc_x=1,hc_y=2,hc_x_ft=0,hc_y_ft=float('nan'))


def test_full_career_scope_and_duplicates_missing_zero_are_explicit():
    raw=[point(2010),point(2026)]
    rows=service.normalize_points(raw)
    assert len(rows)==1 and rows[0]['hc_x_ft']==0 and rows[0]['hc_y_ft'] is None
    assert str(raw[1]['hc_y_ft'])=='nan'  # Normalization never mutates raw evidence.
    with pytest.raises(ValueError,match='Duplicate'):service.normalize_points([point(),point()])
    with pytest.raises(ValueError,match='schema'):service.normalize_points([dict(year=2026)])


def test_failed_refresh_preserves_last_good_player_snapshot(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'settings',SimpleNamespace(data_dir=tmp_path))
    path=service.player_source_path(1);path.parent.mkdir(parents=True)
    snapshot=dict(version='good',rows=[point()],source=dict(fetched_at='2026-01-01T00:00:00+00:00'),local_inputs={})
    (path.parent/'good.json').write_text(json.dumps(snapshot),encoding='utf-8')
    path.write_text(json.dumps(dict(version='good',snapshot_path='good.json')),encoding='utf-8')
    original=path.read_bytes()
    import scripts.collect_ballpark_sources as collector
    def fail(*a,**k):raise TimeoutError('offline')
    monkeypatch.setattr(collector,'acquire',fail)
    with pytest.raises(TimeoutError):service.collect_player(1,dict(bbe=1,data_through='2026-06-01'),2026,True)
    assert path.read_bytes()==original
    assert service.read_player_source(1)['version']=='good'


def test_matching_local_fingerprint_and_recent_snapshot_avoids_network(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'settings',SimpleNamespace(data_dir=tmp_path))
    target=dict(bbe=2,data_through='2026-09-27')
    path=service.player_source_path(2);path.parent.mkdir(parents=True)
    snapshot=dict(version='fresh',normalizer=service.NORMALIZER,rows=[],source=dict(fetched_at=service.utc_now()),local_inputs={'2026':target})
    (path.parent/'fresh.json').write_text(json.dumps(snapshot),encoding='utf-8')
    path.write_text(json.dumps(dict(version='fresh',snapshot_path='fresh.json')),encoding='utf-8')
    import scripts.collect_ballpark_sources as collector
    monkeypatch.setattr(collector,'acquire',lambda *a,**k:pytest.fail('Unchanged source should not download'))
    assert service.collect_player(2,target,2026)=='reused'
