import pandas as pd
import pytest
from app.services.batter_stance_service import parse_stance,publish_stance,stance_path,METRICS

def content(sides):
    return pd.DataFrame([dict(id=1,name='Test, Player',bat_side=s,side=s,**{k:1.5 for k in METRICS}) for s in sides],columns=['id','name','bat_side','side',*METRICS]).to_csv(index=False).encode()

def test_switch_hitter_sides_stay_distinct_and_invalid_duplicates_rejected():
    assert len(parse_stance(content(['L','R'])))==2
    with pytest.raises(ValueError,match='identity'):parse_stance(content(['R','R']))
    with pytest.raises(ValueError):parse_stance(b'<html>bad export</html>')

def test_publish_empty_and_failure_preserves_valid_file(tmp_path):
    first=publish_stance(content(['R']),2026,'R','https://baseballsavant.mlb.com/visuals/batting-stance',tmp_path)
    path=stance_path(2026,'R',tmp_path);original=path.read_bytes()
    stale=publish_stance(content([]),2026,'R','test',tmp_path)
    assert stale['status']=='stale' and path.read_bytes()==original
    empty=publish_stance(content([]),2021,'L','test',tmp_path)
    assert empty['status']=='unavailable' and empty['rows']==0
    assert first['support'].startswith('minSwings=1')
