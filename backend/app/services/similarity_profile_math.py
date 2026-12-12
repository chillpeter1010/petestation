"""Role-neutral fixed-family standardized distance. Source eligibility belongs to adapters."""
import numpy as np

def standardized_distance(delta,scales,families,family_weights):
    scales=np.asarray(scales,float)
    if not np.isfinite(scales).all() or np.any(scales<=0):raise ValueError('Positive finite reference scales required')
    counts={family:families.count(family) for family in dict.fromkeys(families)}
    total=sum(family_weights[family] for family in counts)
    weights=np.array([family_weights[family]/counts[family]/total for family in families])
    with np.errstate(over='ignore',invalid='ignore'):distance=np.sqrt(np.sum((np.asarray(delta,float)/scales)**2*weights,axis=-1))
    if not np.isfinite(distance).all():raise ValueError('Nonfinite feature distances; no result produced')
    return distance
