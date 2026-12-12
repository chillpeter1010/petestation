"""A3 fixed-feature, coverage-aware descriptive distance. No search route or ML."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
from types import MappingProxyType
from typing import Iterable

import numpy as np

VERSION='similarity_distance_v2a'
CORE_KEYS=('hb_in','ivb_in','velocity')
FAMILY_WEIGHTS=MappingProxyType({'shape':1.,'velocity':.15,'spin':.35,'pose':.35})


@dataclass(frozen=True)
class Feature:
    key:str
    family:str
    unit:str
    scale_floor:float
    support:str
    period:float|None=None
    mirror_sign:bool=False
    mirror_angle:bool=False


FEATURES=MappingProxyType({f.key:f for f in [
    Feature('hb_in','shape','in',1.5,'hb_in_n',mirror_sign=True),
    Feature('ivb_in','shape','in',1.5,'ivb_in_n'),
    Feature('velocity','velocity','mph',1.,'velocity_n'),
    Feature('rpm','spin','rpm',100.,'rpm_n'),
    Feature('spin_direction','spin','deg',30.,'spin_direction_n',period=360.,mirror_angle=True),
    Feature('observed_direction','spin','deg',30.,'observed_direction_n',period=360.,mirror_angle=True),
    Feature('direction_deviation','spin','deg',7.5,'direction_deviation_n'),
    Feature('arm_angle','pose','deg',8.,'arm_angle_n'),
    Feature('extension','pose','ft',.45,'extension_n'),
    Feature('release_x','pose','ft',.25,'release_x_n',mirror_sign=True),
    Feature('release_y','pose','ft',.45,'release_y_n'),
    Feature('release_z','pose','ft',.25,'release_z_n'),
]})


class IneligibleVector(ValueError):
    pass


def finite(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)


def signed_circular_gap(a:float,b:float,period=360.) -> float:
    if not finite(a) or not finite(b) or not finite(period) or period<=0:raise ValueError('Finite circular values and positive period required')
    return (b-a+period/2)%period-period/2


def convert_unit(value:float,source:str,target:str) -> float:
    if not finite(value):raise ValueError('Finite value required')
    units={'in':('length',.0254),'cm':('length',.01),'ft':('length',.3048),'m':('length',1.),
        'mph':('speed',.44704),'kmh':('speed',1/3.6),'deg':('angle',math.pi/180),'rad':('angle',1.)}
    if source not in units or target not in units or units[source][0]!=units[target][0]:raise ValueError('Incompatible units')
    return value*units[source][1]/units[target][1]


def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()


def _features(keys):
    if not keys or len(keys)>12 or len(keys)!=len(set(keys)):raise ValueError('Choose 1-12 unique registered features')
    if any(k not in FEATURES for k in keys):raise ValueError('Unadmitted feature; model Active Spin is not registered')
    return [FEATURES[k] for k in keys]


def _vector(row,features,hand_mode,query_hand,min_support,min_tracking):
    hand=row.get('hand')
    if hand not in {'L','R'}:raise IneligibleVector('unknown_or_conflicting_hand')
    if hand_mode=='same' and hand!=query_hand:raise IneligibleVector('different_throwing_hand')
    n=row.get('pitch_count')
    if not finite(n) or n<=0 or int(n)!=n:raise IneligibleVector('invalid_pitch_count')
    result={}
    for f in features:
        value=row.get(f.key);support=row.get(f.support)
        if not finite(value):raise IneligibleVector('missing:'+f.key)
        if (f.key=='velocity' and value<=0) or (f.key in {'rpm','extension'} and value<0):raise IneligibleVector('invalid_domain:'+f.key)
        if not finite(support) or support<min_support or support>n or int(support)!=support or support/n<min_tracking:
            raise IneligibleVector('insufficient_support:'+f.key)
        if hand_mode=='arm_side' and hand=='L':
            if f.mirror_sign:value=-value
            if f.mirror_angle:value=-value
        result[f.key]=value%f.period if f.period else value
    # Advanced families require shared observed rows, not independent marginal counts.
    joint=[]
    if any(f.family=='spin' for f in features):joint.append('spin_joint_n')
    if any(f.key in {'arm_angle','extension'} for f in features):joint.append('pose_joint_n')
    for key in joint:
        support=row.get(key)
        if not finite(support) or support<min_support or support>n or int(support)!=support or support/n<min_tracking:raise IneligibleVector('insufficient_joint_support:'+key)
    return result


def fit_reference(rows:Iterable[dict],*,year:int,dataset_version:str,keys=CORE_KEYS,hand_mode='same',query_hand='R',min_support=20,min_tracking=.8):
    """Fit once on the declared eligible season pool, before UI display filters."""
    if year not in range(2021,2027) or not dataset_version:raise ValueError('Year and dataset identity required')
    if hand_mode not in {'same','arm_side'} or (hand_mode=='same' and query_hand not in {'L','R'}):raise ValueError('Invalid handedness scope')
    if not finite(min_support) or min_support<1 or int(min_support)!=min_support or not finite(min_tracking) or not 0<min_tracking<=1:raise ValueError('Invalid support threshold')
    features=_features(tuple(keys));pool=[];excluded={};identities=set()
    for row in rows:
        if not row.get('eligible_core'):
            excluded['below_core_eligibility']=excluded.get('below_core_eligibility',0)+1;continue
        identity=(row.get('player_id'),row.get('pitch_type'))
        if not isinstance(identity[0],int) or isinstance(identity[0],bool) or identity[0]<=0 or not isinstance(identity[1],str) or not identity[1]:raise ValueError('Player/pitch-type identity required')
        if identity in identities:raise ValueError('Duplicate player/pitch-type profile in reference')
        identities.add(identity)
        try:
            values=_vector(row,features,hand_mode,query_hand,min_support,min_tracking)
        except IneligibleVector as error:
            excluded[str(error)]=excluded.get(str(error),0)+1;continue
        pool.append((identity,values))
    if len(pool)<3:raise ValueError('Need at least three complete eligible profiles in reference')
    pool.sort(key=lambda item:item[0])
    scales={}
    for f in features:
        values=np.array([v[f.key] for _,v in pool],float)
        if f.period:
            angles=values*2*np.pi/f.period;s=float(np.sin(angles).mean());c=float(np.cos(angles).mean());r=min(1.,math.hypot(s,c))
            if r<1e-8:raise ValueError('Circular reference has no unique mean:'+f.key)
            center=(math.atan2(s,c)*f.period/(2*math.pi))%f.period
            variation=math.sqrt(max(0.,-2*math.log(r)))*f.period/(2*math.pi)
        else:center=float(values.mean());variation=float(values.std(ddof=1))
        if not finite(variation) or variation<1e-8:raise ValueError('Zero-variation feature:'+f.key)
        scales[f.key]=dict(center=center,empirical_scale=variation,scale=max(variation,f.scale_floor),n=len(values),floor=f.scale_floor)
    code_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    reference=dict(version=VERSION,code_sha256=code_hash,year=year,dataset_version=dataset_version,keys=list(keys),hand_mode=hand_mode,
        query_hand=query_hand if hand_mode=='same' else None,min_support=min_support,min_tracking=min_tracking,
        definitions=[asdict(f) for f in features],family_weights=dict(FAMILY_WEIGHTS),scales=scales,
        reference_n=len(pool),excluded=excluded,pool_sha256=_digest(pool),
        weighting='Equal qualified player/pitch-type profiles; same-year retrospective pool before display filters',
        purpose='Descriptive shape distance, not performance grade/probability or future prediction')
    reference['reference_id']=_digest(reference)
    return reference


def compare_vectors(query:dict,candidate:dict,reference:dict,*,dataset_version:str):
    identity=reference.get('reference_id');body={k:v for k,v in reference.items() if k!='reference_id'}
    current_code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if identity!=_digest(body) or reference.get('version')!=VERSION or reference.get('code_sha256')!=current_code:raise ValueError('Reference modified or version mismatch')
    if dataset_version!=reference['dataset_version']:raise ValueError('Dataset/reference mismatch')
    features=_features(reference['keys'])
    args=(features,reference['hand_mode'],reference['query_hand'],reference['min_support'],reference['min_tracking'])
    q=_vector(query,*args);c=_vector(candidate,*args);terms=[];families={}
    for f in features:
        delta=signed_circular_gap(q[f.key],c[f.key],f.period) if f.period else c[f.key]-q[f.key]
        scale=reference['scales'][f.key]['scale'];squared=(delta/scale)**2
        families.setdefault(f.family,[]).append(squared)
        terms.append(dict(key=f.key,unit=f.unit,query=q[f.key],candidate=c[f.key],delta=delta,scale=scale,
            standardized_squared=squared,query_n=query[f.support],candidate_n=candidate[f.support]))
    family_means={k:sum(values)/len(values) for k,values in families.items()}
    weight=sum(reference['family_weights'][k] for k in family_means)
    squared=sum(reference['family_weights'][k]*v for k,v in family_means.items())/weight
    distance=math.sqrt(squared)
    return dict(version=VERSION,reference_id=identity,distance=distance,score=100*math.exp(-.6*distance),
        score_semantics='Uncalibrated monotone distance transform, not probability/ability PR',feature_terms=terms,
        family_squared=family_means,coverage=1.,symmetry='Symmetric for two complete vectors under one fixed reference; usage-weighted arsenal search is separately specified in B2')


def weighted_query_distance(distances:Iterable[tuple[float|None,float]]) -> float:
    """A3 aggregation contract: caller must supply every query weight, including gaps."""
    pairs=list(distances)
    if not pairs or any(not finite(w) or w<0 for _,w in pairs):raise ValueError('Invalid query weights')
    if not math.isclose(sum(w for _,w in pairs),1.,abs_tol=1e-8):raise ValueError('Weights must include complete normalized query mass')
    if any(not finite(d) or d<0 for d,w in pairs if w>0):raise IneligibleVector('Missing pair requires explicit B2 gap cost; never drop and renormalize')
    return sum(d*w for d,w in pairs if w>0)
