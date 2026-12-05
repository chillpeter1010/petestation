import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_battery_integration import replay_probes

def app(aid='a',entry=0,exit=100):
    return dict(appearance_id=aid,entry_at=entry,exit_at=exit,age=30,role='RP',capacity_units=35.,load_reconciled=True,
        opening=100.,opening_status='prototype',history_latest_available_at=-1.,capacity_support=0.,long_SP_n_observed=0,
        prior_RP_n=5,bulk_usage_share=.1,opener_like=False,usage_proxy='setup_proxy',capacity_source='role_prior',
        sustained_SP_observed=False,previous_pitches=15,recent3_pitches=45,prior_consecutive_days=0,
        season_pitches_before=100,season_appearances_before=8,rest_hours=48.)

def probe(at,aid='a',name='q'):return dict(anchor_at=at,appearance_id=aid,decision_id=name)
def pitch(at,aid='a',reliable=True):return dict(available_at=at,appearance_id=aid,time_reliable=reliable)

def test_same_time_and_future_pitches_do_not_change_probe():
    base=replay_probes([app()],[pitch(10)],[probe(20)])[0]
    later=replay_probes([app()],[pitch(10),pitch(20),pitch(30)],[probe(20)])[0]
    assert base==later
    assert base['load_prefix_pitches']==1 and base['battery_latest_input_at']==10

def test_terminal_count_is_not_an_input():
    a=app();a['pitches']=999;a['exit']=0
    b=app();b['pitches']=1;b['exit']=100
    assert replay_probes([a],[pitch(10)],[probe(20)])==replay_probes([b],[pitch(10)],[probe(20)])

def test_probe_does_not_invent_load_or_reset_recovery():
    direct=replay_probes([app()],[pitch(10)],[probe(50)])[0]
    split=replay_probes([app()],[pitch(10)],[probe(20,name='early'),probe(50)])[1]
    assert abs(direct['battery_fast_units']-split['battery_fast_units'])<1e-12

def test_warmup_and_prefix_uncertainty_are_unknown():
    a=app();a['opening']=None;a['opening_status']='warmup_unknown'
    assert replay_probes([a],[],[probe(20)])[0]['battery_level'] is None
    x=replay_probes([app()],[pitch(10, reliable=False)],[probe(5,name='pre'),probe(20,name='post')])
    assert x[0]['battery_known']==1 and x[1]['battery_known']==0
    assert x[1]['battery_level'] is None

def test_capacity_transfer_does_not_reset_debt():
    a=app();b=app('b',200,300);b['role']='SP';b['capacity_units']=110
    row=replay_probes([a,b],[pitch(10)],[probe(210,aid='b')])[0]
    assert row['battery_fast_units']>0 and row['load_prefix_pitches']==0

def test_future_failed_closure_does_not_backfill_unknown():
    a=app();a['load_reconciled']=False
    row=replay_probes([a],[pitch(10)],[probe(50)])[0]
    assert row['battery_known']==1
