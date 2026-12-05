"""Past-only persistence state machine for the frozen Slice20 research forecasts."""
import numpy as np
import pandas as pd

def replay(frame,score,eligible,threshold,clean):
    columns=['decision_id','game_pk','team_id','appearance_id','anchor_at','inning','half','seen_pa_count']
    f=frame[columns].copy()
    f['score']=np.asarray(score,float);f['eligible']=np.asarray(eligible,bool)
    f['clean']=np.asarray(clean,bool)
    f=f.sort_values(['game_pk','team_id','anchor_at','decision_id'])
    rows=[];team=None;previous=None;active=False;run=0;low=0;used=set();last_emit=None;activation_at=None;activation_clean=False
    for r in f.itertuples(index=False):
        key=(r.game_pk,r.team_id)
        if key!=team:
            team=key;previous=None;active=False;run=0;low=0;used=set();last_emit=None;activation_at=None
        adjacent=previous is not None and previous.appearance_id==r.appearance_id and previous.inning==r.inning and previous.half==r.half and previous.seen_pa_count+1==r.seen_pa_count
        reset=active and not adjacent
        if not adjacent:active=False;run=0;low=0;activation_at=None;activation_clean=False
        valid=r.eligible and np.isfinite(r.score)
        high=valid and threshold is not None and r.score<=threshold
        emitted=False;released=False;unknown_reset=False
        if not valid:
            unknown_reset=active;active=False;run=0;low=0;activation_at=None;activation_clean=False
        elif high:
            run+=1;low=0
            if not active and run>=2 and r.appearance_id not in used and (last_emit is None or r.seen_pa_count-last_emit>2):
                emitted=True;active=True;used.add(r.appearance_id);last_emit=r.seen_pa_count
                activation_at=r.anchor_at;activation_clean=r.clean
        else:
            run=0;low+=1
            if active and low>=2:
                released=True;active=False;activation_at=None;activation_clean=False
        rows.append(dict(decision_id=r.decision_id,high=high,eligible=valid,emitted=emitted,active=active,
            released=released,structural_reset=reset,unknown_reset=unknown_reset,activation_at=activation_at,activation_clean=activation_clean))
        previous=r
    return pd.DataFrame(rows).set_index('decision_id').loc[frame.decision_id].reset_index()
