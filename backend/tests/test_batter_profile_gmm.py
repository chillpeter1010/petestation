import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture

spec=importlib.util.spec_from_file_location('profile_gmm',Path(__file__).resolve().parents[1]/'scripts/build_batter_profile_gmm.py')
study=importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_style_prior_uses_reference_only_and_preserves_observations():
    reference=np.array([[20,5,15,20,2,8],[10,30,12,9,6,13]],float)
    small=np.array([[0,0,1,0,0,0]],float)
    raw=np.vstack([reference,small]);before=raw.copy()
    x,saved=study.transform(raw,reference,'style','main')
    _,without=study.transform(reference,reference,'style','main')
    assert np.array_equal(raw,before)
    assert saved==without
    assert np.isfinite(x).all() and np.isclose(sum(saved['prior']),1)
    assert all(v>0 for v in saved['prior'])
    replay,_=study.transform(raw,reference,'style','main',saved)
    assert np.allclose(replay,x)


def test_projection_cannot_change_fit_scaling_or_model(monkeypatch):
    monkeypatch.setitem(study.PROTOCOL,'seed_checks',0)
    monkeypatch.setitem(study.PROTOCOL,'bootstrap_repeats',0)
    def one(x):
        m=GaussianMixture(n_components=1,reg_covar=.001,random_state=1).fit(x)
        return m,[dict(accepted=True,k=1,bic=float(m.bic(x)))]
    monkeypatch.setattr(study,'candidate_search',one)
    rows=[]
    for i in range(12):
        r=dict(player_id=i,name=f'Player {i}',teams='T',pa=200,bbe=100,pitches=500,known_bbe=100)
        for j,k in enumerate(study.BEHAVIOR):r[k]=50+i+j;r[k+'_n']=100
        for k in ['avg_bat_speed','ev90','max_ev','centered_pct','on_time_pct','lined_up_pct','first_pitch_swing_pct','k_minus_bb_pct']:r[k]=None
        rows.append(r)
    small=dict(rows[0],player_id=99,name='Small')
    for k in study.BEHAVIOR:small[k]=100;small[k+'_n']=1
    missing=dict(rows[0],player_id=98,name='Missing',contact_pct=None)
    a=study.fit_model(pd.DataFrame(rows),'behavior','main')
    b=study.fit_model(pd.DataFrame(rows+[small,missing]),'behavior','main')
    assert a['preprocessing']==b['preprocessing'] and a['model']==b['model']
    assert b['fit_n']==12 and b['projection_n']==1 and b['missing_n']==1
    assert next(r for r in b['rows'] if r['player_id']==99)['group']==1
    assert next(r for r in b['rows'] if r['player_id']==98)['group'] is None
    assert b['audit']['independent_probability_max_error']<1e-8
    c=study.fit_model(pd.DataFrame(rows+[small,missing]),'behavior','pa100')
    assert c['fit_n']==12 and c['preprocessing']==a['preprocessing']


def test_ev90_is_substitute_and_raw_six_cells_are_not_six_free_coordinates():
    keys=study.keys_for('overall','ev90')
    assert 'ev90' in keys and 'avg_bat_speed' not in keys and len(keys)==7
    counts=np.array([[10,20,5,30,4,15],[20,5,11,20,3,12]],float)
    x,_=study.transform(counts,counts,'style','main')
    assert x.shape==(2,5)
