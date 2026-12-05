import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_stamina_review import replay
from scripts import review_pitcher_stamina_bridge as b

def frame(n):
    return pd.DataFrame(dict(decision_id=[str(i) for i in range(n)],game_pk=[1]*n,team_id=[1]*n,
        appearance_id=['a']*n,anchor_at=np.arange(n,dtype=float),inning=[1]*n,half=['top']*n,seen_pa_count=np.arange(n)))

def test_two_high_two_low_and_one_emission_per_appearance():
    f=frame(8);r=replay(f,[-2,-2,1,1,-2,-2,-2,1],[True]*8,0,[True]*8)
    assert r.emitted.tolist()==[False,True,False,False,False,False,False,False]
    assert r.active.tolist()==[False,True,True,False,False,False,False,False]
    assert r.released.tolist()==[False,False,False,True,False,False,False,False]

def test_unknown_resets_without_claiming_recovery():
    f=frame(4);r=replay(f,[-2,-2,np.nan,-2],[True]*4,0,[True]*4)
    assert r.unknown_reset.tolist()==[False,False,True,False]
    assert not r.released.any() and not r.active.iloc[2]

def test_half_and_pa_gap_cannot_supply_persistence():
    f=frame(4);f['half']=['top','bottom','bottom','bottom'];f['seen_pa_count']=[0,1,3,4]
    r=replay(f,[-2]*4,[True]*4,0,[True]*4)
    assert r.emitted.tolist()==[False,False,False,True]

def test_cooldown_runs_on_full_stream_and_survives_appearance_change():
    f=frame(5);f['appearance_id']=['a','a','b','b','b']
    r=replay(f,[-2]*5,[True]*5,0,[True]*5)
    assert r.emitted.tolist()==[False,True,False,False,True]

def test_future_append_outcomes_and_early_inning_do_not_change_past_replay():
    f=frame(6);score=[-2,-2,1,1,-2,-2]
    short=replay(f.iloc[:3],score[:3],[True]*3,0,[True]*3)
    f['actual_changed']=True;f['future_low']=False
    full=replay(f,score,[True]*6,0,[True]*6)
    pd.testing.assert_frame_equal(short,full.iloc[:3])
    assert full.emitted.iloc[1] and f.inning.iloc[1]==1

def test_activation_clean_does_not_borrow_later_clean_status():
    r=replay(frame(3),[-2,-2,-2],[True]*3,0,[True,False,True])
    assert r.active.iloc[2] and not r.activation_clean.iloc[2]

def test_domain_does_not_depend_on_monitor_future_or_primary_subgroup():
    f=pd.DataFrame(dict(role=['SP','RP','SP'],load_prefix_pitches=[35,10,81],anchor_at=[100.]*3,entry_at=[0.]*3,bridge_reference_at=[-1.]*3))
    a=b.domain(f);f['future_low']=[True,False,True];f['bridge_monitor']=[False]*3
    assert a.tolist()==[True,True,False] and a.equals(b.domain(f))

def test_reconstructed_all_pa_labels_match_frozen_monitor_targets():
    f=b.labelled(2022,'SP')
    assert f.future_known[f.bridge_target_observed].all()
    assert f.loc[~f.future_known,'future_level'].isna().all()
    assert f.loc[f.future_known,'starts'].gt(f.loc[f.future_known,'anchor_at']).all()
    assert (f.future_known&~f.bridge_monitor).any()
    assert f.monitor.equals(b.b.domain(f).rename('monitor'))
