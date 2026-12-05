import json
import io
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from app.services import batter_supplement_source_service as service


def export(year=2026):
    row=dict(id=1,name='Test',year=year,bbe=10)
    row.update({key:0.0 for key in service.BATTED_RATES})
    row.update(gb_rate=.4,air_rate=.6,fb_rate=.3,ld_rate=.2,pu_rate=.1,
        pull_rate=.5,straight_rate=.3,oppo_rate=.2,pull_gb_rate=.2,straight_gb_rate=.1,oppo_gb_rate=.1,
        pull_air_rate=.3,straight_air_rate=.2,oppo_air_rate=.1)
    return pd.DataFrame([row]).to_csv(index=False).encode()


def test_explicit_rates_year_identity_and_denominator_validation():
    rows,fields=service.parse_source(export(),'batted_ball',2026)
    assert rows[0]['values']['pull_air_rate']==.3 and len(fields)==15
    with pytest.raises(ValueError,match='season mismatch'):
        service.parse_source(export(2025),'batted_ball',2026)
    frame=pd.read_csv(io.BytesIO(export()))
    frame.loc[0,'pull_air_rate']=.8
    with pytest.raises(ValueError,match='identity mismatch'):
        service.parse_source(frame.to_csv(index=False).encode(),'batted_ball',2026)
    with pytest.raises(ValueError,match='duplicate'):
        service.parse_source(pd.concat([frame,frame]).to_csv(index=False).encode(),'batted_ball',2026)


def test_failed_refresh_keeps_last_valid_immutable_snapshot(tmp_path,monkeypatch):
    def response(content):
        return SimpleNamespace(content=content,url='https://baseballsavant.mlb.com/leaderboard/batted-ball?season%5B%5D=2026',raise_for_status=lambda:None)
    monkeypatch.setattr(service.requests,'get',lambda *a,**k:response(export()))
    first=service.refresh_supplement_source('batted_ball',2026,tmp_path)
    folder=service.source_directory('batted_ball',2026,tmp_path)
    original=(folder/'current.json').read_bytes()
    snapshot=Path(first['snapshot_path']).read_bytes()
    monkeypatch.setattr(service.requests,'get',lambda *a,**k:response(b'<html>Bad export</html>'))
    with pytest.raises(ValueError):
        service.refresh_supplement_source('batted_ball',2026,tmp_path)
    assert (folder/'current.json').read_bytes()==original
    assert Path(first['snapshot_path']).read_bytes()==snapshot
    assert json.loads((folder/'last_attempt.json').read_text())['status']=='stale'
    assert service.read_supplement_source('batted_ball',2026,tmp_path)['rows'][0]['player_id']==1
    revised=pd.read_csv(io.BytesIO(export()));revised.loc[0,'bbe']=20
    monkeypatch.setattr(service.requests,'get',lambda *a,**k:response(revised.to_csv(index=False).encode()))
    second=service.refresh_supplement_source('batted_ball',2026,tmp_path)
    assert second['revision_changed'] and second['previous_snapshot_id']==first['snapshot_id']
    assert Path(first['snapshot_path']).read_bytes()==snapshot


def test_unavailable_source_and_date_boundaries(tmp_path,monkeypatch):
    monkeypatch.setattr(service.requests,'get',lambda *a,**k:(_ for _ in ()).throw(TimeoutError('offline')))
    with pytest.raises(TimeoutError):
        service.refresh_supplement_source('batted_ball',2026,tmp_path)
    folder=service.source_directory('batted_ball',2026,tmp_path)
    assert json.loads((folder/'last_attempt.json').read_text())['status']=='unavailable'
    with pytest.raises(ValueError):
        service.refresh_supplement_source('bat_tracking',2022,tmp_path)
