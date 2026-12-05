"""Descriptive development-only dependence; never selects columns or thresholds."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_pitcher_feature_study as s

def main():
    f=pd.concat([pd.read_parquet(s.OUT/f'features_{y}.parquet') for y in [2021,2022,2023]],ignore_index=True)
    rows=[]
    with threadpool_limits(limits=2):
        for role in ['SP','RP']:
            q=f[f.role.eq(role)&s.b.domain(f)&s.b.primary(f,role)].copy()
            cols=s.core.fields('C');v=q[cols].apply(pd.to_numeric,errors='coerce').astype(float)
            keep=[k for k in cols if v[k].notna().sum()>=30 and v[k].nunique()>1]
            rho=v[keep].corr(method='spearman');pairs=[]
            for i,a in enumerate(keep):
                for bb in keep[i+1:]:
                    if abs(rho.loc[a,bb])>=.8:pairs.append(dict(a=a,b=bb,rho=float(rho.loc[a,bb]),joint_n=int(v[[a,bb]].notna().all(axis=1).sum())))
            filled=v[keep].fillna(v[keep].median());sd=filled.std().replace(0,1)
            singular=np.linalg.svd(((filled-filled.mean())/sd).to_numpy(dtype=float),compute_uv=False)
            light=q[['bridge_quality','bridge_physical','bridge_command']].copy()
            light['velocity_delta']=q.raw_current_release_speed-q.raw_early_release_speed
            rows.append(dict(role=role,eligible_monitors=len(q),matrix_columns=len(keep),standardized_median_filled_condition_number=float(singular[0]/singular[-1]) if singular[-1]>1e-12 else None,
                singular_floor=float(singular[-1]),high_correlation_pairs=sorted(pairs,key=lambda p:-abs(p['rho'])),shared_source_light_rank_correlation=light.corr(method='spearman').to_dict()))
            print(f'21.5 {role}: {len(pairs)} rank-correlated pairs; descriptive only',flush=True)
    s.save('feature_dependence.json',dict(rows=rows,method_sha256=s.digest(Path(__file__)),
        scope='2021-23 available primary monitor features including unknown futures; median-fill for matrix diagnostic only, not model preprocessing. Correlation/condition number never selected columns or thresholds. Pairwise supports vary. Shared-source lights are not independent votes.'))

if __name__=='__main__':main()
