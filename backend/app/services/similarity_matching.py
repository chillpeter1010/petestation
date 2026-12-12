"""B2 mass-aware one-to-one arsenal matching; no data loaders or UI."""
from __future__ import annotations
from collections import Counter
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
from app.services.similarity_core import CORE_KEYS, FEATURES, _features, _vector, fit_reference, IneligibleVector
from app.services.similarity_profile_math import standardized_distance

MATCH_VERSION='similarity_arsenal_v2b'
GAP_COST=2.75
MIN_RETAINED_MASS=.8
FEATURE_SETS={
    'core':dict(label='球形＋球速',keys=CORE_KEYS),
    'spin':dict(label='球形＋觀察旋轉',keys=CORE_KEYS+('rpm','spin_direction','direction_deviation')),
    'pose':dict(label='球形＋出手姿態',keys=CORE_KEYS+('arm_angle','extension')),
    'spin_pose':dict(label='球形＋旋轉＋姿態',keys=CORE_KEYS+('rpm','spin_direction','direction_deviation','arm_angle','extension')),
}


def prepare_pool(summary,feature_set='core',hand_mode='same',query_hand='R'):
    if feature_set not in FEATURE_SETS:raise ValueError('Unsupported feature set')
    keys=FEATURE_SETS[feature_set]['keys'];specs=_features(keys)
    reference=fit_reference(summary['profiles'],year=summary['year'],dataset_version=summary['dataset_version'],
        keys=keys,hand_mode=hand_mode,query_hand=query_hand)
    grouped={}
    for row in summary['profiles']:
        if row['eligible_core']:grouped.setdefault(row['player_id'],[]).append(row)
    usable={};excluded={};counts=Counter()
    for player in summary['players']:
        player_id=player['player_id'];reason=None
        if not player['eligible_core']:reason='below_player_core_threshold_or_unknown_hand'
        elif hand_mode=='same' and player['hand']!=query_hand:reason='different_throwing_hand'
        profiles=sorted(grouped.get(player_id,[]),key=lambda row:row['pitch_type'])
        if not reason and not profiles:reason='no_eligible_pitch_type'
        vectors=[]
        if not reason:
            try:
                for row in profiles:vectors.append(_vector(row,specs,hand_mode,query_hand,20,.8))
            except IneligibleVector as error:reason=str(error)
        mass=sum(row['usage_pct']/100 for row in profiles)
        if not reason and mass<MIN_RETAINED_MASS-1e-10:reason='less_than_80_percent_qualified_arsenal_mass'
        if reason:
            excluded[player_id]=reason;counts[reason]+=1;continue
        usable[player_id]=dict(player=player,profiles=profiles,mass=np.array([r['usage_pct']/100 for r in profiles]),
            vectors=np.array([[v[k] for k in keys] for v in vectors],float))
    return dict(reference=reference,players=usable,excluded=excluded,exclusion_counts=dict(counts),keys=keys)


def pair_distances(query,candidate,reference):
    specs=_features(reference['keys']);delta=candidate['vectors'][None,:,:]-query['vectors'][:,None,:]
    for i,f in enumerate(specs):
        if f.period:delta[:,:,i]=(delta[:,:,i]+f.period/2)%f.period-f.period/2
    return standardized_distance(delta,[reference['scales'][f.key]['scale'] for f in specs],[f.family for f in specs],reference['family_weights'])


def match_arsenals(query,candidate,reference,match_mode='shape'):
    if match_mode not in {'named','shape'}:raise ValueError('Unsupported arsenal matching mode')
    distances=pair_distances(query,candidate,reference);q=query['mass'];c=candidate['mass'];n=len(q);m=len(c)
    if n==0 or m==0 or np.any(q<=0) or np.any(c<=0) or q.sum()>1+1e-8 or c.sum()>1+1e-8:raise ValueError('Invalid complete arsenal weights')
    # Each real pair accounts for shared usage and differing usage. Dummy rows/columns
    # preserve both unmatched masses; omitted low-support source pitches keep their cost.
    impossible=1e9;cost=np.full((n+m,n+m),impossible)
    real=np.minimum(q[:,None],c[None,:])*distances+.5*np.abs(q[:,None]-c[None,:])*GAP_COST
    if match_mode=='named':
        allowed=np.array([[a['pitch_type']==b['pitch_type'] for b in candidate['profiles']] for a in query['profiles']])
        real=np.where(allowed,real,impossible)
    cost[:n,:m]=real
    for i in range(n):cost[i,m+i]=.5*q[i]*GAP_COST
    for j in range(m):cost[n+j,j]=.5*c[j]*GAP_COST
    cost[n:,m:]=0
    ri,ci=linear_sum_assignment(cost);pairs=[];used_q=set();used_c=set();shape_cost=0.;usage_cost=0.
    for i,j in zip(ri.tolist(),ci.tolist()):
        if i<n and j<m:
            shared=min(q[i],c[j]);shape_cost+=shared*distances[i,j];usage_cost+=.5*abs(q[i]-c[j])*GAP_COST
            pairs.append(dict(query_index=i,candidate_index=j,distance=float(distances[i,j]),shared_mass=float(shared),
                query_mass=float(q[i]),candidate_mass=float(c[j])))
            used_q.add(i);used_c.add(j)
    unknown_q=max(0.,1-float(q.sum()));unknown_c=max(0.,1-float(c.sum()))
    unmatched_q=[i for i in range(n) if i not in used_q];unmatched_c=[j for j in range(m) if j not in used_c]
    gap_cost=.5*GAP_COST*(unknown_q+unknown_c+sum(q[i] for i in unmatched_q)+sum(c[j] for j in unmatched_c))
    distance=float(shape_cost+usage_cost+gap_cost)
    return dict(algorithm_version=MATCH_VERSION,match_mode=match_mode,distance=distance,score=100*math.exp(-.6*distance),
        query_coverage=float(sum(q[i] for i in used_q)),candidate_coverage=float(sum(c[j] for j in used_c)),
        shared_mass=sum(p['shared_mass'] for p in pairs),pairs=pairs,unmatched_query=unmatched_q,unmatched_candidate=unmatched_c,
        unknown_query_mass=unknown_q,unknown_candidate_mass=unknown_c,
        decomposition=dict(shape=float(shape_cost),usage=float(usage_cost),unmatched=float(gap_cost)),gap_cost=GAP_COST)
