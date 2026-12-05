import pandas as pd
from app.services.batter_service import _apply_batter_filters

def test_pitcher_hand_and_batted_type_are_or_within_and_between_groups():
    rows=pd.DataFrame([
        dict(p_throws='R',bb_type='ground_ball',is_in_play=True),
        dict(p_throws='L',bb_type='fly_ball',is_in_play=True),
        dict(p_throws='R',bb_type='line_drive',is_in_play=True),
        dict(p_throws='R',bb_type='popup',is_in_play=True),
        dict(p_throws='R',bb_type=None,is_in_play=False),
        dict(p_throws='L',bb_type=None,is_in_play=True)])
    def select(hand='All',batted='All'):
        return _apply_batter_filters(rows,'All','All','All','All',None,None,hand,batted)
    assert len(select())==6
    assert list(select('R').index)==[0,2,3,4]
    assert list(select('R','AIR').index)==[2,3]
    assert list(select('R,L','GB,FB').index)==[0,1]
    assert list(select('All','AIR,FB').index)==[1,2,3] # No duplicate observations for overlapping selections.
    assert len(select('L','GB'))==0
