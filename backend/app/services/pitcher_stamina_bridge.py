"""Point-in-time research adapters; production Stamina and Plus stay frozen."""
from __future__ import annotations
import numpy as np
import pandas as pd
from app.services import stamina_lab_service as legacy
from app.services.physical_stability_service import SIGNALS

EARLY={'SP':20,'RP':5}
UNIT={'SP':20,'RP':5}
LATE={'SP':15,'RP':5}
MAX={'SP':100,'RP':60}
CURVE=['bridge_expected','bridge_population_expected','bridge_trait_slope','bridge_trait_reliability','bridge_trait_n','bridge_trait_seasons','bridge_trait_known']
QUALITY=['bridge_quality','bridge_quality_se','bridge_quality_reliability','bridge_quality_coverage','bridge_quality_known']
PHYSICAL=['bridge_physical','bridge_physical_se','bridge_physical_reliability','bridge_physical_coverage','bridge_physical_known']+[f'bridge_phys_{k}' for k in SIGNALS]
COMMAND=['bridge_command','bridge_command_se','bridge_command_reliability','bridge_command_coverage','bridge_command_known']
DIRECT=['bridge_observed','bridge_observed_n','bridge_observed_coverage','bridge_age_minutes','bridge_early_quality','bridge_early_location','bridge_early_velocity']

def valid_measurements(p):
    p=p.copy()
    if {'source_valid','roster_pitcher','alignment_status'}<=set(p):
        ok=(p.source_valid.fillna(False)&p.roster_pitcher.fillna(False)&p.alignment_status.eq('validated_order')).fillna(False)
        cols=['research_stuff_plus','research_location_plus','release_speed','release_spin_rate','spin_x','spin_y','pfx_x','pfx_z','release_pos_x','release_pos_z','release_extension','arm_angle']
        p.loc[~ok,[k for k in cols if k in p]]=np.nan
    return p

def add_early(frame,role):
    p=valid_measurements(frame);e=EARLY[role]
    early=p[p.pos.le(e)]
    a=early.groupby(['appearance_id','pitch_type'],dropna=False).agg(
        early_n=('event_id','size'),early_q=('research_stuff_plus','mean'),early_q_n=('research_stuff_plus','count'),
        early_l=('research_location_plus','mean'),early_l_n=('research_location_plus','count'),early_v=('release_speed','mean'),
        early_spin_x=('spin_x','mean'),early_spin_y=('spin_y','mean'),early_h=('pfx_x','mean'),early_z=('pfx_z','mean'),
        early_rx=('release_pos_x','mean'),early_rz=('release_pos_z','mean'),early_ex=('release_extension','mean'),early_arm=('arm_angle','mean')).reset_index()
    a['mix']=a.early_n/e
    ends=early.groupby('appearance_id').agg(early_end=('observed_at','max'),early_count=('event_id','size'),early_location=('research_location_plus','mean'))
    p=p.merge(a,on=['appearance_id','pitch_type'],how='left',validate='many_to_one').merge(ends,on='appearance_id',how='left',validate='many_to_one')
    p['appearance_pitch_number']=20+(p.pos-e)*20/UNIT[role]
    p['pitcher']=p.pitcher_id;p['context_adjusted_stuff']=p.research_stuff_plus
    p['early_pitch_type_baseline']=p.early_q;p['early_pitch_type_velocity']=p.early_v
    return p

def curve_design(p,spline,types):
    return legacy._game_state_design(p,spline,types)

def command_design(p,spline,types):
    w=((p.appearance_pitch_number-20)/20).clip(lower=0).to_numpy().reshape(-1,1)
    spl=spline.transform(w)
    one=pd.get_dummies(p.pitch_type,dtype=float).reindex(columns=types,fill_value=0).to_numpy()
    return np.column_stack([p.early_l_shrunk.to_numpy(),spl,one,*[spl*one[:,i:i+1] for i in range(len(types))]])

def attach_early_prior(p,parameters):
    out=legacy._apply_game_state_baseline(p,parameters)
    out['early_l_shrunk']=(out.early_l_n*out.early_l+5*out.prior_l)/(out.early_l_n+5)
    return out

def drifts(p,role):
    minimum=3 if role=='SP' else 2
    ok=p.early_n.ge(minimum)
    p=p.copy()
    p['velocity_drift']=(p.release_speed-p.early_v).abs().where(ok)
    p['spin_drift']=np.hypot(p.spin_x-p.early_spin_x,p.spin_y-p.early_spin_y).where(ok)
    p['movement_drift']=(12*np.hypot(p.pfx_x-p.early_h,p.pfx_z-p.early_z)).where(ok)
    p['release_point_drift']=(12*np.hypot(p.release_pos_x-p.early_rx,p.release_pos_z-p.early_rz)).where(ok)
    p['extension_drift']=(12*(p.release_extension-p.early_ex).abs()).where(ok)
    p['arm_angle_drift']=(p.arm_angle-p.early_arm).abs().where(ok)
    return p

def monitor_mask(f):
    keep=[];current=None;last=None
    for row in f[['decision_id','appearance_id','role','anchor_at','load_prefix_pitches']].sort_values(['appearance_id','anchor_at','decision_id']).itertuples(index=False):
        if current!=row.appearance_id:current=row.appearance_id;last=None
        n=row.load_prefix_pitches
        if n>=EARLY[row.role]+LATE[row.role] and (last is None or n-last>=UNIT[row.role]):keep.append(row.decision_id);last=n
    return f.decision_id.isin(keep)
