"""Strict-prefix battery probes; never consume a target PA or terminal count."""
from collections import deque
from .pitcher_battery_foundation import RecoveryState

RAW = ['load_age','load_previous','load_recent3','load_3d','load_5d','load_streak',
       'load_season_pitches','load_season_appearances','load_entry_rest','load_prefix_pitches','load_idle_hours']
CAP = ['battery_capacity','battery_capacity_support','battery_long_sp_n','battery_prior_rp_n','battery_bulk_share','battery_opener']
STATE = ['battery_fast_units','battery_chronic_units','battery_readiness','battery_ceiling','battery_level','battery_known']


def replay_probes(apps, pitches, probes):
    lookup = {r['appearance_id']:r for r in apps}
    events = [(a['entry_at'],0,a['appearance_id'],None) for a in apps]
    events += [(a['exit_at'],3,a['appearance_id'],None) for a in apps if a['exit_at'] is not None]
    events += [(max(p['available_at'],lookup[p['appearance_id']]['entry_at']),2,p['appearance_id'],p) for p in pitches if p['appearance_id'] in lookup]
    events += [(p['anchor_at'],1,p['appearance_id'],p) for p in probes if p['appearance_id'] in lookup]
    events.sort(key=lambda e:(e[0],e[1],e[2],str(e[3].get('decision_id','')) if e[3] else ''))
    state=RecoveryState(fast_time_scale=1.)
    recent=deque(); last_pitch=None; latest_input=None; uncertain_until=-float('inf')
    counts={}; outputs=[]
    for at,kind,aid,item in events:
        a=lookup[aid]
        if kind==1 and at<a['entry_at']:
            outputs.append(dict(decision_id=item['decision_id'],battery_status='anchor_before_entry',battery_known=0))
            continue
        state.advance(at,a['age'])
        if kind==0:
            counts[aid]=0
        elif kind==2:
            state.consume(a['role'],1,a['capacity_units'],aid)
            counts[aid]=counts.get(aid,0)+1
            recent.append(at);last_pitch=at;latest_input=at
            if not item['time_reliable']:uncertain_until=max(uncertain_until,at+28*86400)
        elif kind==3:
            latest_input=at
            if not a['load_reconciled']:uncertain_until=max(uncertain_until,at+28*86400)
        else:
            while recent and recent[0]<at-5*86400:recent.popleft()
            known=a['opening'] is not None and at>=uncertain_until
            snap=state.snapshot(a['capacity_units'],known)
            out=dict(decision_id=item['decision_id'],battery_status='supported' if known else a['opening_status'] if a['opening'] is None else 'prefix_source_uncertain',
                battery_known=int(known),battery_feature_at=at,battery_latest_input_at=latest_input,
                battery_capacity_at=a['history_latest_available_at'],battery_capacity=a['capacity_units'],
                battery_capacity_support=a['capacity_support'],battery_long_sp_n=a['long_SP_n_observed'],battery_prior_rp_n=a['prior_RP_n'],
                battery_bulk_share=a['bulk_usage_share'],battery_opener=int(a['opener_like']),battery_usage=a['usage_proxy'],
                battery_capacity_source=a['capacity_source'],battery_sustained_sp=a['sustained_SP_observed'],
                battery_fast_units=snap['fast_units'],battery_chronic_units=snap['chronic_units'],battery_readiness=snap['readiness_fraction'],
                battery_ceiling=snap['ceiling'],battery_level=snap['battery'],load_age=a['age'],load_previous=a['previous_pitches'],
                load_recent3=a['recent3_pitches'],load_3d=sum(t>=at-3*86400 for t in recent),load_5d=len(recent),
                load_streak=a['prior_consecutive_days'],load_season_pitches=a['season_pitches_before'],load_season_appearances=a['season_appearances_before'],
                load_entry_rest=a['rest_hours'],load_prefix_pitches=counts.get(aid,0),load_idle_hours=(at-last_pitch)/3600 if last_pitch is not None else None)
            outputs.append(out)
    return outputs
