"""Slice21 finite representations and past-only alert-policy kernels."""
from collections import deque
import numpy as np
import pandas as pd

RAW=['release_speed','release_spin_rate','pfx_x','pfx_z','release_extension','release_pos_x','release_pos_z','arm_angle','plate_x','plate_z_norm']
COMMON=['current_pitches','current_bf','load_entry_rest','load_3d','load_season_pitches','load_season_appearances','load_age','inning','defense_lead',
        'raw_prefix_n','raw_age_minutes','raw_overall_coverage','raw_reference_coverage']
SUMMARY=['bridge_observed','bridge_expected','bridge_early_quality','bridge_early_location','bridge_trait_reliability','bridge_trait_n','bridge_observed_n','bridge_observed_coverage']
RAW_FIELDS=[f'raw_{scope}_{k}' for scope in ['current','early','reference'] for k in RAW]
CATS=['outs','base_state','pitcher_hand','phase','raw_main_type']

def fields(rep):
    assert rep in ['A','B','C']
    return COMMON+(SUMMARY if rep in ['A','C'] else [])+(RAW_FIELDS if rep in ['B','C'] else [])

def raw_valid(p):
    p=p.copy()
    valid=(p.source_valid.fillna(False)&p.roster_pitcher.fillna(False)&p.alignment_status.eq('validated_order')).fillna(False)
    p[RAW]=p[RAW].apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan)
    p.loc[~valid,RAW]=np.nan
    p.loc[~p.plate_z_norm.between(-2,4),['plate_x','plate_z_norm']]=np.nan
    return p

def alert_replay(frame,score,eligible,threshold,clean,policy='P0'):
    """P1 re-arms only after observed release; P2 changes persistence only."""
    assert policy in ['P0','P1','P2']
    cols=['decision_id','game_pk','team_id','appearance_id','anchor_at','inning','half','seen_pa_count']
    f=frame[cols].copy();f['score']=np.asarray(score,float);f['eligible']=np.asarray(eligible,bool);f['clean']=np.asarray(clean,bool)
    rows=[];team=None;previous=None;active=False;run=0;low=0;used=set();last_emit=None;activation_at=None;activation_clean=False;recent=deque(maxlen=3)
    for r in f.sort_values(['game_pk','team_id','anchor_at','decision_id']).itertuples(index=False):
        key=(r.game_pk,r.team_id)
        if key!=team:
            team=key;previous=None;active=False;run=0;low=0;used=set();last_emit=None;activation_at=None;activation_clean=False;recent.clear()
        adjacent=previous is not None and previous.appearance_id==r.appearance_id and previous.inning==r.inning and previous.half==r.half and previous.seen_pa_count+1==r.seen_pa_count
        reset=active and not adjacent
        if not adjacent:active=False;run=0;low=0;activation_at=None;activation_clean=False;recent.clear()
        valid=r.eligible and np.isfinite(r.score) and threshold is not None
        high=bool(valid and r.score<=threshold);emitted=False;released=False;unknown_reset=False
        if not valid:
            unknown_reset=active;active=False;run=0;low=0;activation_at=None;activation_clean=False;recent.clear()
        else:
            recent.append(high)
            if high:
                run+=1;low=0;persist=sum(recent)>=2 if policy=='P2' else run>=2
                if not active and persist and r.appearance_id not in used and (last_emit is None or r.seen_pa_count-last_emit>2):
                    emitted=True;active=True;used.add(r.appearance_id);last_emit=r.seen_pa_count;activation_at=r.anchor_at;activation_clean=r.clean
            else:
                run=0;low+=1
                if active and low>=2:
                    released=True;active=False;activation_at=None;activation_clean=False
                    if policy=='P1':used.discard(r.appearance_id)
        rows.append(dict(decision_id=r.decision_id,high=high,eligible=bool(valid),emitted=emitted,active=active,released=released,
            structural_reset=bool(reset),unknown_reset=bool(unknown_reset),activation_at=activation_at,activation_clean=bool(activation_clean)))
        previous=r
    return pd.DataFrame(rows).set_index('decision_id').loc[frame.decision_id].reset_index()
