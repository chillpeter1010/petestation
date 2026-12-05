import pandas as pd
import pytest
from app.services.batter_swing_path_source_service import parse,METRICS

def test_pitch_group_identity_is_required_and_not_collapsed():
    rows=[dict(id=1,name='Test, Player',side='R',api_pitch_type=p,**{k:1.0 for k in METRICS}) for p in ['FF','SL']]
    frame=pd.DataFrame(rows)
    assert len(parse(frame.to_csv(index=False).encode()))==2
    with pytest.raises(ValueError,match='grouping'):parse(frame.drop(columns='api_pitch_type').to_csv(index=False).encode())
    with pytest.raises(ValueError,match='Duplicate'):parse(pd.concat([frame,frame]).to_csv(index=False).encode())
