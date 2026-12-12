"""Versioned descriptive batter mixtures. Fitting is offline; HTTP reads published artifacts only."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import warnings
import numpy as np
from scipy.linalg import helmert
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score,adjusted_rand_score
from threadpoolctl import threadpool_limits
from app.core.config import settings

VERSION='batter_core_gmm_v1'
SEED=20261207
FEATURES={
 'power':[('max_ev','Max EV','mph'),('avg_bat_speed','競爭揮棒速度','mph')],
 'execution':[('contact_pct','Contact%','%'),('centered_pct','Centered%','%'),('on_time_pct','On Time%','%'),('lined_up_pct','Lined Up%','%')],
 'decision':[('zone_swing_pct','區內出棒率','%'),('chase_pct','追打率','%'),('first_pitch_swing_pct','首球出棒率','%')],
 'style':[(d+'_'+t,' '+label+' '+typ,'%') for d,label in [('pull','拉打'),('straight','中間'),('oppo','反方向')] for t,typ in [('gb','滾地'),('air','空中')]],
}
LABELS={'power':'力量／輸出潛力','execution':'觸球與對位','decision':'出棒決策','style':'擊球方向與型態'}
PROTOCOL=dict(version=VERSION,year=2026,grain='one batter per regular season, transfers combined',minimum_pa=None,
 fit_support=20,projection='Complete values with support1-19 remain assigned and flagged; missing values are never imputed.',
 input_features={k:[f[0] for f in v] for k,v in FEATURES.items()},
 k_candidates=[1,2,3,4,5],covariance_candidates=['full','diag'],n_init=5,max_iter=300,reg_covar=.001,seed=SEED,
 selection='Lowest BIC among converged candidates with nonempty hard components; one-component baseline allowed.',
 style_transform='Six measured direction/type counts on classified BBE only; +0.5 pseudocount for ILR transform only. Raw counts and all-BBE shares unchanged.',
 scalar_transform='StandardScaler fitted only on complete >=20-per-feature reference rows; no PR input or outcome target.',
 interpretation='Retrospective descriptive clusters, not independent ability grades, prediction, causal effects or calibrated membership confidence.')

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def base(root=None):return Path(root or settings.data_dir)/'research/batter_core_gmm_v1'

def ilr(counts):
    x=np.asarray(counts,float)
    if x.ndim!=2 or x.shape[1]!=6 or not np.isfinite(x).all() or (x<0).any() or (x.sum(axis=1)<=0).any():raise ValueError('Style requires six nonnegative observed counts and positive classified support')
    return np.log(x+.5)@helmert(6,full=False).T

def prepare(rows,facet):
    defs=FEATURES[facet];complete=[];fit=[];raw=[];reasons={}
    for row in rows:
        cells=[row['values'].get(f[0],{}) for f in defs]
        valid=all(isinstance(c.get('value'),(int,float)) and np.isfinite(c['value']) and c.get('n',0)>0 for c in cells)
        if not valid:reasons[row['player_id']]='缺少本面向必要數值或分母；原有觀測仍保留。';continue
        complete.append(row);fit.append(all(c['n']>=20 for c in cells))
        raw.append([row['style_counts'][f[0]] if facet=='style' else c['value'] for f,c in zip(defs,cells)])
    if not complete:return complete,np.empty((0,len(defs))),np.array(fit,bool),reasons,None
    raw=np.asarray(raw,float);mask=np.array(fit,bool);transformed=ilr(raw) if facet=='style' else raw
    if mask.sum()<3:return complete,transformed,mask,reasons,None
    center=transformed[mask].mean(axis=0);scale=transformed[mask].std(axis=0);scale[scale<1e-8]=1
    return complete,(transformed-center)/scale,mask,reasons,dict(center=center.tolist(),scale=scale.tolist(),transform='ilr' if facet=='style' else 'native_z')

def fit_facet(rows,facet):
    complete,x,mask,reasons,transform=prepare(rows,facet)
    output=dict(key=facet,label=LABELS[facet],fields=[dict(key=k,label=l.strip(),unit=u) for k,l,u in FEATURES[facet]],
        observed_n=len(rows),complete_n=len(complete),fit_n=int(mask.sum()),projection_n=int((~mask).sum()),missing_n=len(rows)-len(complete),candidates=[],groups=[])
    if transform is None:return {**output,'state':'unavailable','reason':'無足夠完整參考列。','rows':[{**r,'group':None,'membership':None,'fit_reference':False,'reason':reasons.get(r['player_id'],'參考樣本不足')} for r in rows]}
    xf=x[mask];models=[]
    with threadpool_limits(limits=1):
        for cov in PROTOCOL['covariance_candidates']:
            for k in PROTOCOL['k_candidates']:
                if len(xf)<k:continue
                try:
                    with warnings.catch_warnings(record=True) as messages:
                        model=GaussianMixture(n_components=k,covariance_type=cov,n_init=5,max_iter=300,reg_covar=.001,random_state=SEED).fit(xf)
                    counts=np.bincount(model.predict(xf),minlength=k);accepted=bool(model.converged_ and np.all(counts>0))
                    record=dict(k=k,covariance=cov,bic=float(model.bic(xf)),converged=bool(model.converged_),minimum_group=int(counts.min()),accepted=accepted,warnings=[str(w.message) for w in messages])
                    if accepted:models.append((record['bic'],k,cov,model))
                except (ValueError,np.linalg.LinAlgError) as error:record=dict(k=k,covariance=cov,bic=None,accepted=False,error=str(error))
                output['candidates'].append(record)
        if not models:return {**output,'state':'unavailable','reason':'所有候選未收斂或有空群。','rows':[{**r,'group':None,'membership':None,'fit_reference':False,'reason':'本面向沒有可用分群，原有觀測仍保留。'} for r in rows]}
        _,k,cov,model=min(models,key=lambda item:(item[0],item[1],item[2]))
        probabilities=model.predict_proba(x);assignment=probabilities.argmax(axis=1);fit_assignment=assignment[mask]
        silhouette=float(silhouette_score(xf,fit_assignment)) if 1<k<len(xf) else None
        repeats=[]
        for seed in [SEED+1,SEED+2,SEED+3]:
            alternate=GaussianMixture(n_components=k,covariance_type=cov,n_init=3,max_iter=300,reg_covar=.001,random_state=seed).fit(xf)
            repeats.append(dict(seed=seed,converged=bool(alternate.converged_),ari=float(adjusted_rand_score(fit_assignment,alternate.predict(xf)))))
    # Canonical group numbers sort transformed centers, not a performance order.
    order=sorted(range(k),key=lambda i:tuple(model.means_[i]));labels={old:new+1 for new,old in enumerate(order)}
    selected_rows={}
    for index,row in enumerate(complete):
        selected_rows[row['player_id']]={**row,'group':labels[int(assignment[index])],'membership':float(probabilities[index].max()),
            'probabilities':{str(labels[i]):float(v) for i,v in enumerate(probabilities[index])},'fit_reference':bool(mask[index]),
            'reason':None if mask[index] else '小樣本投影：至少一項分母少於20，未參與分群擬合。'}
    for old in order:
        indices=np.flatnonzero((assignment==old)&mask);members=[complete[i] for i in indices]
        center=model.means_[old];near=sorted(indices,key=lambda i:(float(np.square(x[i]-center).sum()),complete[i]['player_id']))[:3]
        output['groups'].append(dict(group=labels[old],label=f'群 {labels[old]}',fit_n=len(members),assigned_n=int((assignment==old).sum()),
            median_pa=float(np.median([r['pa'] for r in members])),median_bbe=float(np.median([r['bbe'] for r in members])),
            median_support=float(np.median([min(r['values'][f[0]]['n'] for f in FEATURES[facet]) for r in members])),
            means={key:float(np.mean([r['values'][key]['value'] for r in members])) for key,_,_ in FEATURES[facet]},
            representatives=[dict(player_id=complete[i]['player_id'],name=complete[i]['name']) for i in near]))
    output.update(state='ready',selected=dict(k=k,covariance=cov,bic=float(model.bic(xf)),silhouette=silhouette,seed_checks=repeats),
        transform=transform,model=dict(weights=model.weights_.tolist(),means=model.means_.tolist(),covariances=model.covariances_.tolist(),precisions_cholesky=model.precisions_cholesky_.tolist(),group_mapping=labels),
        rows=[selected_rows.get(r['player_id'],{**r,'group':None,'membership':None,'fit_reference':False,'reason':reasons.get(r['player_id'])}) for r in rows])
    return output

@lru_cache(maxsize=2)
def _read(path,mtime,size,expected):
    payload=json.loads(Path(path).read_text(encoding='utf-8'))
    if payload.get('version')!=VERSION or digest(payload)!=expected:raise ValueError('GMM研究產物完整性校驗失敗。')
    return payload

def read_study(year=2026,root=None):
    pointer_path=base(root)/str(year)/'current.json'
    if not pointer_path.exists():raise FileNotFoundError('該年度GMM研究尚未建立。')
    pointer=json.loads(pointer_path.read_text(encoding='utf-8'));run=pointer['run_id']
    if len(run)!=64 or any(ch not in '0123456789abcdef' for ch in run):raise ValueError('Invalid GMM research identity')
    path=pointer_path.parent/'runs'/run/'result.json';stat=path.stat()
    data=_read(str(path),stat.st_mtime_ns,stat.st_size,pointer['result_sha256'])
    if data['year']!=year or data['run_id']!=run:raise ValueError('研究年度或版本不符。')
    # Published research is a frozen snapshot, not a live leaderboard; never refit on GET.
    return data

@lru_cache(maxsize=2)
def _public_view(run,root,year):
    data=read_study(year,root)
    if data['run_id']!=run:raise ValueError('研究快照更新中，請重試。')
    facets=[]
    for facet in data['facets']:
        keys={f['key'] for f in facet['fields']};rows=[]
        for r in facet['rows']:
            row={k:r.get(k) for k in ['player_id','name','teams','pa','pitches','bbe','group','membership','probabilities','fit_reference','reason']}
            row['values']={k:v for k,v in r['values'].items() if k in keys}
            row.update(style_missing_bbe=r['style_missing_bbe'] if facet['key']=='style' else 0,
                style_all_bbe_shares=r['style_all_bbe_shares'] if facet['key']=='style' else {},diagnostics={})
            rows.append(row)
        facets.append({**{k:v for k,v in facet.items() if k not in ['rows','model','transform']},'rows':rows})
    return {**{k:v for k,v in data.items() if k not in ['facets','protocol']},'facets':facets}

def public_study(year=2026,root=None):
    data=read_study(year,root)
    return _public_view(data['run_id'],str(Path(root or settings.data_dir)),year)
