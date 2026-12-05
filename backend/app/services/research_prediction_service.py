"""G1/G2 frozen exploratory temporal experiment; never touches Decision artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import sklearn
import scipy
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge, ElasticNet
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.api.schemas.research_models import MLJobRequest
from app.services.research_season_features import get_local_features, DEFINITIONS

PROTOCOL_PATH=Path(__file__).resolve().parents[3]/'data/research/research_workbench_eg_v1/protocol.json'


def protocol():return json.loads(PROTOCOL_PATH.read_text(encoding='utf-8'))


def task_catalog(role,include_coverage=True):
    p=protocol()['prediction'];metadata={d[0]:d for d in DEFINITIONS}
    coverage={}
    if include_coverage:
        for year in [2021,2022,2023]:
            source=get_local_features(year,role)
            for key in p['feature_whitelist']:coverage.setdefault(key,{})[str(year)]=sum(r['pa']>=100 and r.get(key) is not None and np.isfinite(r[key]) and (key!='pull_pct' or source.get('direction_state','available')=='available') for r in source['rows'])
    return dict(version=protocol()['version'],task='next_season_woba',role=role,target='Next-season local wOBA '+('allowed' if role=='pitcher' else ''),
        default_features=p['default_features'],features=[dict(key=k,label=metadata[k][1]+(' faced' if role=='batter' and k in {'avg_velocity','avg_spin'} else ''),unit=metadata[k][3],description=metadata[k][5],coverage=coverage.get(k,{}),available=all(n>=30 for n in coverage.get(k,{}).values()) if include_coverage else True) for k in p['feature_whitelist']],
        train=p['train'],validation=p['validation'],test=p['test'],minimum_feature_pa=100,minimum_label_pa=100,minimum_cases_per_split=30,
        max_features=8,seed=42,warnings=[protocol().get('revision',''),p['exposure'],p['coverage'],p['dependencies'],p['persistence_baseline'],'2025/26 are not read by this workflow. Same-player recurrence is intentional for next-season prediction, not a claim of generalization to unseen players.'])


def build_temporal_cases(role,feature_keys,loader=get_local_features):
    p=protocol()['prediction']
    if not set(feature_keys)<=set(p['feature_whitelist']):raise ValueError('Feature is outside the frozen past-only local whitelist')
    seasons={year:loader(year,role) for year in range(2021,2025)}
    splits={};coverage={}
    for split in ['train','validation','test']:
        config=p[split];prior=seasons[config['feature_year']];future={r['player_id']:r for r in seasons[config['label_year']]['rows']}
        counts=dict(prior_players=len(prior['rows']),low_prior_pa=0,missing_or_low_next_season=0,missing_target=0,missing_prior_target=0,missing_features=0)
        rows=[]
        for row in prior['rows']:
            if row['pa']<100:counts['low_prior_pa']+=1;continue
            target=future.get(row['player_id'])
            if target is None or target['pa']<100:counts['missing_or_low_next_season']+=1;continue
            if target['woba'] is None or not np.isfinite(target['woba']):counts['missing_target']+=1;continue
            if row.get('woba') is None or not np.isfinite(row['woba']):counts['missing_prior_target']+=1;continue
            if any(row.get(k) is None or not np.isfinite(row[k]) or (k=='pull_pct' and prior.get('direction_state','available')!='available') for k in feature_keys):counts['missing_features']+=1;continue
            rows.append(dict(player_id=row['player_id'],name=row['name'],feature_year=config['feature_year'],label_year=config['label_year'],features=[row[k] for k in feature_keys],prior_target=row['woba'],target=target['woba'],feature_pa=row['pa'],label_pa=target['pa']))
        rows.sort(key=lambda r:r['player_id'])
        if not 30<=len(rows)<=2000:raise ValueError(f'{split}: {len(rows)} complete common cases; need 30..2000. Check tracking era/missing sources or choose other features.')
        x=np.array([r['features'] for r in rows]);y=np.array([r['target'] for r in rows])
        if np.any(np.std(x,axis=0)<1e-12) or np.std(y)<1e-12:raise ValueError(f'{split}: constant feature/outcome')
        splits[split]=rows;counts['included']=len(rows);coverage[split]=counts
    manifest={str(y):dict(dataset_version=s['dataset_version'],source_through=s['source_through'],signature=s.get('signature',[])) for y,s in seasons.items()}
    return splits,coverage,manifest


def _scores(y,pred):
    return dict(mae=float(mean_absolute_error(y,pred)),rmse=float(np.sqrt(mean_squared_error(y,pred))),r_squared=float(r2_score(y,pred)))


def run_experiment(request:MLJobRequest,progress=lambda *args:None,save_selection=lambda x:None,loader=get_local_features):
    p=protocol();seed=request.seed
    progress('loading',5)
    splits,coverage,sources=build_temporal_cases(request.role,request.feature_keys,loader)
    arrays={s:(np.array([r['features'] for r in rows],float),np.array([r['target'] for r in rows],float)) for s,rows in splits.items()}
    xt,yt=arrays['train'];xv,yv=arrays['validation'];xs,ys=arrays['test']
    candidates=[('mean',DummyRegressor(strategy='mean')),('persistence',None)]
    candidates += [(f'ridge_alpha_{a}',make_pipeline(StandardScaler(),Ridge(alpha=a,solver='svd'))) for a in p['prediction']['ridge_alphas']]
    candidates += [(f'elastic_alpha_{a}',make_pipeline(StandardScaler(),ElasticNet(alpha=a,l1_ratio=.5,max_iter=10000,selection='cyclic',random_state=seed))) for a in p['prediction']['elastic_alphas']]
    candidates += [('random_forest',RandomForestRegressor(n_estimators=80,max_depth=5,min_samples_leaf=12,n_jobs=1,random_state=seed)),
        ('hist_gradient_boosting',HistGradientBoostingRegressor(max_iter=80,max_leaf_nodes=7,min_samples_leaf=15,l2_regularization=1.,early_stopping=False,random_state=seed))]
    development=[]
    for i,(name,model) in enumerate(candidates):
        progress('training '+name,10+int(50*i/len(candidates)))
        if model is not None:model.fit(xt,yt)
        validation_prediction=model.predict(xv) if model is not None else np.array([r['prior_target'] for r in splits['validation']])
        scaler=model.steps[0][1] if hasattr(model,'steps') else None
        development.append(dict(model=name,validation=_scores(yv,validation_prediction),parameters=model.get_params(deep=False).__repr__() if model is not None else 'previous-season player wOBA, no fitted parameters',preprocessing=dict(training_mean=scaler.mean_.tolist(),training_scale=scaler.scale_.tolist()) if scaler is not None else None))
    best=min(range(len(candidates)),key=lambda i:(development[i]['validation']['mae'],i))
    selection=dict(rule='minimum validation MAE; fixed candidate order breaks ties',selected=candidates[best][0],development=development,seed=seed,
        protocol_sha256=hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),sources=sources)
    # Durable record is written by worker BEFORE test diagnostics are requested.
    save_selection(selection)
    progress('historical test diagnostics',75)
    comparison=[];predictions=[];mean_baseline=candidates[0][1].predict(xs);baseline=np.array([r['prior_target'] for r in splits['test']])
    chosen=None
    for name,model in candidates:
        pred=model.predict(xs) if model is not None else baseline
        if not np.isfinite(pred).all():raise ValueError('Nonfinite predictions')
        comparison.append(dict(model=name,test=_scores(ys,pred),selected=name==selection['selected']))
        if name==selection['selected']:chosen=pred
        predictions.extend(dict(split='test',model=name,player_id=row['player_id'],name=row['name'],feature_year=row['feature_year'],label_year=row['label_year'],actual=float(ys[i]),predicted=float(pred[i])) for i,row in enumerate(splits['test']))
    delta=np.abs(ys-chosen)-np.abs(ys-baseline);rng=np.random.default_rng(seed)
    boot=np.array([rng.choice(delta,len(delta),replace=True).mean() for _ in range(300)])
    importance=permutation_importance(candidates[best][1],xs,ys,scoring='neg_mean_absolute_error',n_repeats=5,random_state=seed,n_jobs=1) if candidates[best][1] is not None else None
    progress('saving',95)
    code_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result=dict(version=p['version'],request=request.model_dump(),protocol=p,selection=selection,coverage=coverage,sources=sources,
        runtime=dict(numpy=np.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__),code_sha256=code_hash,
        data_sha256=hashlib.sha256(json.dumps(splits,sort_keys=True).encode()).hexdigest(),
        comparison=comparison,predictions=predictions,splits=splits,
        paired_mae_delta=dict(baseline='previous-season player wOBA',value=float(delta.mean()),ci95=[float(v) for v in np.quantile(boot,[.025,.975])],versus_mean=float((np.abs(ys-chosen)-np.abs(ys-mean_baseline)).mean()),method='300 player bootstrap resamples, fixed fitted models; excludes refitting/selection uncertainty; negative favors selected model'),
        importance=[dict(key=k,mean_mae_increase=float(importance.importances_mean[i]),permutation_sd=float(importance.importances_std[i])) for i,k in enumerate(request.feature_keys)] if importance is not None else [],
        warnings=task_catalog(request.role,include_coverage=False)['warnings']+['Test results and permutation importance are exploratory diagnostics after a frozen validation selection; repeated experiments expose the same test. Importance is not causal and correlated features share signal. No automatic model publication.'])
    return result
