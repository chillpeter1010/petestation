"""F1-F3: bounded, version-checked descriptive fitting on server observations."""
from __future__ import annotations

import hashlib
import json
import math
import warnings
from pathlib import Path

import numpy as np
import statsmodels.api as sm
import statsmodels
import scipy
from sklearn.linear_model import Ridge, ElasticNet
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, SplineTransformer
from statsmodels.stats.outliers_influence import variance_inflation_factor

from app.api.schemas.research_models import ModelFitRequest
from app.api.schemas.research_workbench import ResearchDataset

BINOMIAL_PAIRS={'hits':'at_bats','home_runs':'plate_appearances','walks':'plate_appearances','strikeouts':'plate_appearances',
    'hr':'pa','bb':'pa','so':'pa','whiffs':'swings','hard_hits':'bbe','barrels':'bbe'}


def get_dataset(role,year):
    if role=='pitcher':
        from app.services.pitcher_regression_service import get_pitcher_regression
        return get_pitcher_regression(year)
    from app.services.batter_regression_service import get_batter_regression
    return get_batter_regression(year)


def _number(value):
    try:return float(value) if math.isfinite(float(value)) else None
    except (ValueError,TypeError):return None


def fit_model(request:ModelFitRequest,dataset:ResearchDataset|None=None):
    dataset=dataset or get_dataset(request.role,request.year)
    if dataset.scope.role!=request.role or dataset.scope.season!=request.year or dataset.scope.grain!='player_season':raise ValueError('Dataset scope does not match request')
    if dataset.dataset_version!=request.dataset_version:raise RuntimeError('Dataset version changed; reload before fitting')
    definitions={m.key:m for m in dataset.metrics}
    keys=request.feature_keys+[request.target_key]+([request.trials_key] if request.trials_key else [])
    if any(k not in definitions or definitions[k].kind=='metadata' for k in keys):raise ValueError('Unknown or non-scalar field')
    for group in [{'ops','obp','slg'},{'k_minus_bb_pct','k_pct','bb_pct'},{'local_k_minus_bb_pct','local_k_pct','local_bb_pct'}]:
        if group<=set(keys):raise ValueError('Algebraically composed target/features; remove a redundant component')
    glm=request.method in {'binomial','poisson','negative_binomial'}
    if glm and BINOMIAL_PAIRS.get(request.target_key)!=request.trials_key:raise ValueError('GLM requires an admitted success-count / trials-exposure pair')
    if not glm and request.trials_key:raise ValueError('Exposure only applies to GLM')
    selected=set(request.observation_ids);known={r.observation_id for r in dataset.rows}
    if not selected<=known:raise ValueError('Unknown observation identity')
    complete=[];excluded={};candidate=[]
    for row in dataset.rows:
        if row.observation_id not in selected:continue
        candidate.append(row)
        invalid=[k for k in keys if row.values[k].status!='available' or _number(row.values[k].value) is None]
        if invalid:
            for key in invalid:excluded[key]=excluded.get(key,0)+1
            continue
        if glm:
            y=row.values[request.target_key].value;n=row.values[request.trials_key].value
            if n<=0 or y<0 or y!=int(y) or n!=int(n) or (request.method=='binomial' and y>n):
                excluded['invalid_count_exposure']=excluded.get('invalid_count_exposure',0)+1;continue
        complete.append(row)
    p=len(request.feature_keys);minimum=max(30,10*(p+1))
    if len(complete)<minimum:raise ValueError(f'Need {minimum} complete player-season cases; got {len(complete)}')
    x=np.array([[row.values[k].value for k in request.feature_keys] for row in complete],float)
    y=np.array([row.values[request.target_key].value for row in complete],float)
    if np.any(np.std(x,axis=0)<1e-12) or np.std(y)<1e-12:raise ValueError('Constant target/feature')
    standardized=StandardScaler().fit_transform(x);design=sm.add_constant(x,has_constant='add')
    checked=sm.add_constant(standardized,has_constant='add');rank=int(np.linalg.matrix_rank(checked))
    if rank<p+1:raise ValueError('Rank-deficient features; remove exact collinearity')
    condition=float(np.linalg.cond(checked));vif=[float(variance_inflation_factor(checked,i+1)) for i in range(p)]
    notes=['Same-season descriptive association; equal player weight except declared GLM trials/exposure. Not a causal effect or out-of-sample forecast.',
        'Multiple exploratory fits and related outcome components can create optimistic associations; intervals exclude selection uncertainty.']
    if condition>30 or max(vif)>10:notes.append('High feature collinearity; inspect VIF/condition number and coefficient instability.')
    if any(definitions[k].kind=='model' for k in keys):notes.append('Includes published model outputs; shared training targets may create target-lineage associations.')
    if len(set(definitions[k].source_id for k in keys))>1:notes.append('Sources may use distinct revision cutoffs/support; inspect their definitions.')
    coefficients=[];prediction=None;diagnostics={};probability=None
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        if request.method=='ols':
            fit=sm.OLS(y,design).fit(cov_type='HC3')
            prediction=fit.predict(design)
            ci=fit.conf_int(alpha=.05)
            coefficients=[dict(key=key,estimate=float(fit.params[i]),std_error=_number(fit.bse[i]),p_value=_number(fit.pvalues[i]),ci_low=_number(ci[i,0]),ci_high=_number(ci[i,1]),scale='native target per native feature unit' if i else 'native target') for i,key in enumerate(['intercept']+request.feature_keys)]
            diagnostics.update(r_squared=_number(fit.rsquared),adjusted_r_squared=_number(fit.rsquared_adj),uncertainty='HC3 95% conditional robust interval; single-season player observations')
        elif glm:
            exposure=np.array([r.values[request.trials_key].value for r in complete],float)
            family=sm.families.Binomial() if request.method=='binomial' else sm.families.Poisson() if request.method=='poisson' else sm.families.NegativeBinomial(alpha=1.)
            response=np.column_stack([y,exposure-y]) if request.method=='binomial' else y
            offset=None if request.method=='binomial' else np.log(exposure)
            fit=sm.GLM(response,design,family=family,offset=offset).fit(maxiter=100,cov_type='HC0')
            if not fit.converged:raise ValueError('GLM did not converge')
            pred=fit.predict(design,offset=offset)
            probability=pred if request.method=='binomial' else None
            prediction=pred*exposure if probability is not None else pred
            ci=fit.conf_int()
            coefficients=[dict(key=key,estimate=float(fit.params[i]),std_error=_number(fit.bse[i]),p_value=_number(fit.pvalues[i]),ci_low=_number(ci[i,0]),ci_high=_number(ci[i,1]),scale='log odds' if request.method=='binomial' else 'log rate; log exposure offset') for i,key in enumerate(['intercept']+request.feature_keys)]
            diagnostics.update(uncertainty='HC0 95% conditional interval; assumes independent player-season aggregates',pearson_dispersion=_number(fit.pearson_chi2/fit.df_resid),exposure_key=request.trials_key,nb_alpha=1. if request.method=='negative_binomial' else None)
            notes.append('Aggregated trials may be overdispersed; interpret dispersion and independent-player assumptions. NB uses fixed alpha=1, not estimated dispersion.')
        else:
            steps=[StandardScaler()]
            if request.method=='spline':steps.append(SplineTransformer(n_knots=4,degree=3,include_bias=False,extrapolation='constant'))
            steps.append(ElasticNet(alpha=request.alpha,l1_ratio=.5,max_iter=10000,selection='cyclic') if request.method=='elastic_net' else Ridge(alpha=request.alpha,solver='svd'))
            fit=make_pipeline(*steps).fit(x,y);prediction=fit.predict(x)
            if request.method!='spline':
                scaler=fit.steps[0][1];model=fit.steps[-1][1];coef=model.coef_/scaler.scale_;intercept=float(model.intercept_-np.dot(coef,scaler.mean_))
                coefficients=[dict(key=k,estimate=float(v),std_error=None,p_value=None,ci_low=None,ci_high=None,scale='native target per native feature unit') for k,v in zip(['intercept']+request.feature_keys,[intercept]+list(coef))]
            diagnostics.update(alpha=request.alpha,uncertainty='No ordinary OLS p-values/CI for regularized or spline fits')
            notes.append('Fixed-alpha in-sample descriptive fit. Spline uses cubic additive bases with four knots and constant extrapolation; this is not a tuned predictive model or GAM inference.')
        notes.extend(str(w.message)[:250] for w in caught)
    if not np.isfinite(prediction).all():raise ValueError('Nonfinite fitted values; no result published')
    residual=y-prediction;ss=float(np.sum((y-y.mean())**2));r2=1-float(np.sum(residual**2))/ss
    diagnostics.update(n=len(complete),candidates=len(candidate),excluded=len(candidate)-len(complete),excluded_by_field=excluded,rank=rank,condition_number=condition,vif={k:_number(v) for k,v in zip(request.feature_keys,vif)},mae=float(np.mean(abs(residual))),rmse=float(np.sqrt(np.mean(residual**2))),r_squared_count_scale= r2)
    code_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    fingerprint=hashlib.sha256(json.dumps([request.model_dump(),dataset.dataset_version,code_hash],sort_keys=True).encode()).hexdigest()
    return dict(version='research_fit_v1',fit_id=fingerprint,code_sha256=code_hash,runtime=dict(numpy=np.__version__,scipy=scipy.__version__,statsmodels=statsmodels.__version__),dataset_version=dataset.dataset_version,request=request.model_dump(),diagnostics=diagnostics,coefficients=coefficients,
        definitions=[definitions[k].model_dump(mode='json') for k in keys],sources={k:v.model_dump(mode='json') for k,v in dataset.sources.items()},
        observations=[dict(observation_id=r.observation_id,player_id=r.player_id,name=r.name,actual=float(y[i]),features={k:float(x[i,j]) for j,k in enumerate(request.feature_keys)},exposure=float(r.values[request.trials_key].value) if glm else None,predicted=float(prediction[i]),residual=float(residual[i]),probability=float(probability[i]) if probability is not None else None) for i,r in enumerate(complete)],warnings=list(dict.fromkeys(notes)))
