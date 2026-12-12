import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import build_batter_pca_gmm as study


def test_reference_pca_retention_and_saved_projection_do_not_use_small_rows():
    rng=np.random.default_rng(4);a=rng.normal(size=100);b=rng.normal(size=100)
    reference=np.column_stack([a,2*a+.1*rng.normal(size=100),b])
    x,saved=study.transform(reference,reference,'power','p70')
    all_rows=np.vstack([reference,[900,500,-1000]])
    projected,with_small=study.transform(all_rows,reference,'power','p70')
    assert saved==with_small and np.allclose(x,projected[:-1])
    replay,_=study.transform(all_rows,reference,'power','p70',saved)
    assert np.allclose(replay,projected)
    n=saved['retained'];ratios=saved['variance_ratio']
    assert sum(ratios[:n])>=.70 and (n==1 or sum(ratios[:n-1])<.70)
    for c in saved['components']:assert c[np.argmax(abs(np.asarray(c)))]>0
    # Correlation loadings are not silently substituted by PCA coefficients.
    load=np.corrcoef(np.column_stack([reference,x]).T)[:3,3:]
    assert np.allclose(load,np.asarray(saved['original_feature_correlation_loadings'])[:,:n])


def test_closed_six_cell_pca_has_at_most_five_positive_dimensions_and_keeps_zeros():
    rng=np.random.default_rng(2);counts=rng.multinomial(30,[.2,.1,.15,.2,.1,.25],size=80)
    counts[0]=[0,0,30,0,0,0]
    shares=counts/counts.sum(axis=1,keepdims=True)*100;before=shares.copy()
    x,saved=study.transform(shares,shares,'style','p95')
    assert np.array_equal(shares,before) and saved['positive_rank']==5
    assert x.shape[1]<=5 and np.isfinite(x).all()
    ilr,p=study.transform(counts,counts,'style','ilr_p70')
    assert np.isfinite(ilr).all() and len(p['base_coordinate_names'])==5


def test_missing_and_projected_rows_never_change_reference_pca_or_gmm(monkeypatch):
    def one(x):
        m=GaussianMixture(n_components=1,random_state=5,reg_covar=.001).fit(x)
        return m,[dict(k=1,accepted=True,bic=float(m.bic(x))),dict(k=2,accepted=True,bic=float(m.bic(x))+20)]
    monkeypatch.setattr(study.shared,'candidate_search',one)
    keys=list(dict.fromkeys(sum(study.FEATURES.values(),[])+['air_pct','pull_minus_oppo','k_minus_bb_pct']))
    rows=[]
    for i in range(12):
        r=dict(player_id=i,name=f'P{i}',teams='T',pa=150,bbe=100,known_bbe=100)
        for j,key in enumerate(keys):r[key]=50+i*(1+j/10);r[key+'_n']=100
        rows.append(r)
    low=dict(rows[0],player_id=99,name='Low')
    for key in study.FEATURES['decision']:low[key]=999;low[key+'_n']=1
    missing=dict(rows[0],player_id=98,name='Missing',chase_pct=None)
    a=study.fit_model(pd.DataFrame(rows),'decision','p70')
    b=study.fit_model(pd.DataFrame(rows+[low,missing]),'decision','pa100_p70')
    assert a['preprocessing']==b['preprocessing'] and a['model']==b['model']
    assert b['fit_n']==12 and b['projection_n']==1 and b['missing_n']==1
    assert next(r for r in b['rows'] if r['player_id']==98)['group'] is None
    assert next(r for r in b['rows'] if r['player_id']==99)['pc_scores'] is not None
    assert b['bootstrap_summary']['one_group_trivial'] and not b['bootstrap']
