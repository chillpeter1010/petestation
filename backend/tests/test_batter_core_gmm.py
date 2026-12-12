import json
from copy import deepcopy
import numpy as np
import pytest
from scipy.special import logsumexp
from scipy.stats import multivariate_normal
from app.services import batter_core_gmm_service as gmm

def observations():
    rng=np.random.default_rng(97);rows=[]
    for pid in range(80):
        a,b=rng.normal([100 if pid<40 else 115,65 if pid<40 else 78],[1.5,.7])
        rows.append(dict(player_id=pid+1,name=f'Player {pid+1}',teams=['X'],pa=40,pitches=100,bbe=30,
            values={'max_ev':dict(value=float(a),n=30),'avg_bat_speed':dict(value=float(b),n=40)},style_counts={}))
    return rows

def test_ilr_real_zeros_are_not_modified_and_missing_style_is_rejected():
    raw=np.array([[20,0,10,5,0,5],[0,0,0,0,0,10]],float);before=raw.copy()
    transformed=gmm.ilr(raw)
    assert transformed.shape==(2,5) and np.isfinite(transformed).all()
    assert np.array_equal(raw,before)
    with pytest.raises(ValueError):gmm.ilr(np.zeros((1,6)))
    with pytest.raises(ValueError):gmm.ilr([[1,-1,0,0,0,0]])

def test_small_sample_projects_without_entering_reference_and_missing_stays_missing():
    rows=observations();_,_,_,_,before=gmm.prepare(rows,'power')
    small=deepcopy(rows[0]);small.update(player_id=999,name='Small');small['values']['max_ev'].update(n=1,value=70)
    missing=deepcopy(small);missing['player_id']=1000;missing['values']['avg_bat_speed']['value']=None
    all_rows=rows+[small,missing];complete,_,mask,reasons,after=gmm.prepare(all_rows,'power')
    assert before==after and len(complete)==81 and mask.sum()==80 and 1000 in reasons
    result=gmm.fit_facet(all_rows,'power')
    assert len(result['rows'])==82 and result['projection_n']==1 and result['missing_n']==1
    assert result['rows'][-2]['group'] is not None and not result['rows'][-2]['fit_reference']
    assert result['rows'][-2]['values']['max_ev']['n']==1
    assert result['rows'][-1]['group'] is None and result['rows'][-1]['values']['max_ev']['value']==70

def test_selection_and_saved_model_independently_reconstruct_membership():
    rows=observations();result=gmm.fit_facet(rows,'power');complete,x,_,_,_=gmm.prepare(rows,'power')
    best=min(c['bic'] for c in result['candidates'] if c['accepted'])
    assert result['selected']['bic']==pytest.approx(best)
    assert any(c['k']==1 and c['accepted'] for c in result['candidates'])
    saved=result['model'];logp=[]
    for i,weight in enumerate(saved['weights']):
        cov=np.array(saved['covariances'][i]);cov=np.diag(cov) if result['selected']['covariance']=='diag' else cov
        logp.append(np.log(weight)+multivariate_normal.logpdf(x[0],mean=saved['means'][i],cov=cov))
    p=np.exp(logp-logsumexp(logp));row=result['rows'][0]
    for i,v in enumerate(p):assert row['probabilities'][str(saved['group_mapping'][i])]==pytest.approx(v)
    assert row['membership']==pytest.approx(max(p)) and sum(row['probabilities'].values())==pytest.approx(1)
    assert sum(g['fit_n'] for g in result['groups'])==result['fit_n']

def test_reader_verifies_content_identity_and_never_fits(tmp_path,monkeypatch):
    run='a'*64;folder=gmm.base(tmp_path)/'2026/runs'/run;folder.mkdir(parents=True)
    data=dict(version=gmm.VERSION,run_id=run,year=2026,facets=[])
    (folder/'result.json').write_text(json.dumps(data),encoding='utf-8')
    pointer=folder.parent.parent/'current.json';pointer.write_text(json.dumps(dict(run_id=run,result_sha256=gmm.digest(data))),encoding='utf-8')
    monkeypatch.setattr(gmm,'fit_facet',lambda *a:(_ for _ in ()).throw(AssertionError('HTTP cannot fit')))
    assert gmm.read_study(2026,tmp_path)==data
    data['facets']=['tampered'];(folder/'result.json').write_text(json.dumps(data),encoding='utf-8')
    with pytest.raises(ValueError):gmm.read_study(2026,tmp_path)
    pointer.write_text(json.dumps(dict(run_id='../escape',result_sha256='x')),encoding='utf-8')
    with pytest.raises(ValueError):gmm.read_study(2026,tmp_path)
    with pytest.raises(FileNotFoundError):gmm.read_study(2025,tmp_path)
