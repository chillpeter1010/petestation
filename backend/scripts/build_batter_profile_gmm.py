"""Offline exploratory comparison of three batter profile mixtures; never publishes to HTTP."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.linalg import helmert
from scipy.special import logsumexp
from scipy.stats import multivariate_normal
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
STYLE = ['pull_gb', 'pull_air', 'straight_gb', 'straight_air', 'oppo_gb', 'oppo_air']
BEHAVIOR = ['contact_pct', 'zone_swing_pct', 'chase_pct', 'air_pct', 'pull_minus_oppo']
RECIPES = {'behavior': BEHAVIOR, 'overall': BEHAVIOR + ['avg_bat_speed', 'sweet_spot_pct'], 'style': STYLE}
SCENARIOS = {k: ['main', 'pa100'] for k in RECIPES}
SCENARIOS['overall'] += ['ev90']
SCENARIOS['style'] += ['bbe100', 'unshrunk']
PROTOCOL = dict(version='batter_profile_gmm_v2', year=2026, seed=20261211,
    target='Retrospective descriptive batter profiles, exposed full 2026 season; no future target or ability score.',
    features=RECIPES, scenarios=SCENARIOS, fit_support=20, minimum_pa=None,
    k_candidates=[1, 2, 3, 4, 5], covariance_candidates=['full', 'tied', 'diag'],
    n_init=5, max_iter=300, reg_covar=.001,
    selection='Lowest BIC within each feature/transform/cohort among converged candidates without empty hard components; k1 allowed. BIC is not compared across recipes or transforms.',
    weights='Each native feature standardized on eligible reference; each ILR coordinate standardized. Equal per-coordinate weight; seven-feature model gives more coordinates to decisions/style than power.',
    projection='Complete positive-support rows outside reference are projected and separately flagged; missing values retained unassigned.',
    style_prior='Reference-pooled classified six-cell counts normalized to probability; add 1/6 to each pooled cell only to ensure positive prior. Prior learned only from current fitting rows.',
    style_shrinkage='Fixed exploratory total prior weight alpha=20; p=(counts+20*reference_prior)/(known_BBE+20). Not a validated reliability or talent estimator. Original zero/count/share/unknown fields unchanged.',
    style_transform='log(smoothed proportions) @ orthonormal Helmert.T, then reference z-scaling. Unshrunk control log(counts+0.5) @ Helmert.T.',
    sensitivity='PA100 refit for every recipe; overall substitutes EV90 for BatSpeed; style refits with >=100 classified BBE and without smoothing. No auto winner promotion.',
    stability='20 player-row bootstrap refits of preprocessing/prior and selected k/covariance, fixed selection, ARI on original references. Does not include pitch measurement uncertainty or k selection uncertainty.',
    seed_checks=3, bootstrap_repeats=20)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def filehash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path, payload):
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8')) != payload:
            raise ValueError(f'Immutable artifact differs: {path}')
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def context():
    pointer = ROOT / 'data/research/batter_core_gmm_v1/2026/current.json'
    p = json.loads(pointer.read_text(encoding='utf-8'))
    base = pointer.parent / 'runs' / p['run_id']
    source = {str(x.relative_to(ROOT)): filehash(x) for x in [pointer, base/'inputs.json', base/'result.json']}
    old = json.loads((base/'result.json').read_text(encoding='utf-8'))
    assert digest(old) == p['result_sha256']
    rows = json.loads((base/'inputs.json').read_text(encoding='utf-8'))
    protocol = dict(**PROTOCOL, source_run=p['run_id'], source_sha256=source,
        source_dates=old['sources'], data_through=old['data_through'],
        code_sha256=filehash(Path(__file__)), libraries={k:version(k) for k in ['numpy','scipy','scikit-learn','pandas']})
    run = digest(protocol)
    return rows, protocol, ROOT/'data/research/batter_profile_gmm_v2/2026/runs'/run


def frame_from(rows):
    result = []
    for r in rows:
        f = {k:r[k] for k in ['player_id','name','pa','bbe','pitches','style_missing_bbe']}
        f['teams'] = '/'.join(r['teams'])
        for key, cell in {**r['values'], **r['diagnostics']}.items():
            f[key] = cell['value']; f[key+'_n'] = cell['n']
        counts = r['style_counts']; known = sum(counts.values())
        assert known + r['style_missing_bbe'] == r['bbe']
        air = sum(counts[k] for k in STYLE if k.endswith('_air'))
        pull = counts['pull_gb']+counts['pull_air']; oppo = counts['oppo_gb']+counts['oppo_air']
        f.update(known_bbe=known,air_pct=100*air/known if known else None,air_pct_n=known,
                 pull_minus_oppo=100*(pull-oppo)/known if known else None,pull_minus_oppo_n=known)
        for k in STYLE: f[k+'_count'] = counts[k]
        result.append(f)
    frame = pd.DataFrame(result).sort_values('player_id').reset_index(drop=True)
    assert frame.player_id.is_unique
    return frame


def keys_for(recipe, scenario):
    return ['ev90' if k=='avg_bat_speed' and scenario=='ev90' else k for k in RECIPES[recipe]]


def transform(raw, reference, recipe, scenario, saved=None):
    raw = np.asarray(raw, float); reference = np.asarray(reference, float)
    prior = None
    if recipe == 'style':
        if scenario == 'unshrunk':
            y = np.log(raw+.5) @ helmert(6, full=False).T
            ref_y = np.log(reference+.5) @ helmert(6, full=False).T
        else:
            prior = np.asarray(saved['prior']) if saved else (reference.sum(axis=0)+1/6)/(reference.sum()+1)
            def apply(x):
                return np.log((x+20*prior)/(x.sum(axis=1,keepdims=True)+20)) @ helmert(6, full=False).T
            y, ref_y = apply(raw), apply(reference)
    else: y, ref_y = raw, reference
    center = np.asarray(saved['center']) if saved else ref_y.mean(axis=0)
    scale = np.asarray(saved['scale']) if saved else ref_y.std(axis=0)
    scale = np.where(scale<1e-8, 1., scale)
    return (y-center)/scale, dict(center=center.tolist(),scale=scale.tolist(),prior=prior.tolist() if prior is not None else None,
        kind='native_z' if recipe!='style' else 'count_plus_half_ilr_z' if scenario=='unshrunk' else 'reference_shrunk_ilr_z')


def candidate_search(x):
    records=[]; models=[]
    for cov in PROTOCOL['covariance_candidates']:
        for k in PROTOCOL['k_candidates']:
            try:
                with warnings.catch_warnings(record=True) as ws:
                    model=GaussianMixture(n_components=k,covariance_type=cov,n_init=PROTOCOL['n_init'],
                        max_iter=PROTOCOL['max_iter'],reg_covar=PROTOCOL['reg_covar'],random_state=PROTOCOL['seed']).fit(x)
                counts=np.bincount(model.predict(x),minlength=k)
                accepted=bool(model.converged_ and np.all(counts>0))
                record=dict(k=k,covariance=cov,bic=float(model.bic(x)),accepted=accepted,
                    converged=bool(model.converged_),minimum_group=int(counts.min()),warnings=[str(w.message) for w in ws])
                if accepted:models.append((record['bic'],k,cov,model))
            except (ValueError,np.linalg.LinAlgError) as e:
                record=dict(k=k,covariance=cov,bic=None,accepted=False,error=str(e))
            records.append(record)
    if not models:raise ValueError('No accepted candidates')
    return min(models,key=lambda x:x[:3])[3],records


def fit_model(frame, recipe, scenario):
    keys=keys_for(recipe,scenario)
    complete=frame[keys].notna().all(axis=1) & (frame[[k+'_n' for k in keys]]>0).all(axis=1)
    d=frame.loc[complete].copy()
    ref=(d[[k+'_n' for k in keys]]>=20).all(axis=1).to_numpy()
    if scenario=='pa100':ref = ref & (d.pa.to_numpy()>=100)
    if scenario=='bbe100':ref = ref & (d.known_bbe.to_numpy()>=100)
    raw=d[[k+'_count' for k in STYLE] if recipe=='style' else keys].to_numpy(float)
    x,prep=transform(raw,raw[ref],recipe,scenario)
    xf=x[ref]; original_reference=raw[ref]
    model,candidates=candidate_search(xf)
    k=model.n_components; assignments=model.predict(x); ref_labels=assignments[ref]
    probabilities=model.predict_proba(x)
    mapping={old:i+1 for i,old in enumerate(sorted(range(k),key=lambda j:tuple(model.means_[j])))}
    means=model.means_; cov=model.covariances_
    covariance=[(cov[i] if model.covariance_type=='full' else cov if model.covariance_type=='tied' else np.diag(cov[i])).tolist() for i in range(k)]
    # Independently reconstruct every assignment from ordinary Gaussian log densities.
    logs=np.column_stack([np.log(model.weights_[i])+multivariate_normal.logpdf(x,mean=means[i],cov=covariance[i]) for i in range(k)])
    rebuilt=np.exp(logs-logsumexp(logs,axis=1)[:,None])
    assert np.allclose(rebuilt,probabilities,atol=1e-8)
    seeds=[]
    for offset in range(1,PROTOCOL['seed_checks']+1):
        m=GaussianMixture(n_components=k,covariance_type=model.covariance_type,n_init=3,max_iter=300,reg_covar=.001,random_state=PROTOCOL['seed']+offset).fit(xf)
        seeds.append(dict(seed=PROTOCOL['seed']+offset,converged=bool(m.converged_),ari=float(adjusted_rand_score(ref_labels,m.predict(xf)))))
    bootstrap=[];rng=np.random.default_rng(PROTOCOL['seed'])
    for i in range(PROTOCOL['bootstrap_repeats']):
        sample=rng.integers(0,len(xf),len(xf))
        bx,bprep=transform(original_reference[sample],original_reference[sample],recipe,scenario)
        evalx,_=transform(original_reference,original_reference[sample],recipe,scenario,bprep)
        try:
            with warnings.catch_warnings(record=True):
                m=GaussianMixture(n_components=k,covariance_type=model.covariance_type,n_init=3,max_iter=300,reg_covar=.001,random_state=PROTOCOL['seed']+100+i).fit(bx)
            labels=m.predict(evalx)
            bootstrap.append(dict(repeat=i,converged=bool(m.converged_),nonempty=bool(len(np.unique(m.predict(bx)))==k),ari=float(adjusted_rand_score(ref_labels,labels))))
        except (ValueError,np.linalg.LinAlgError) as e:bootstrap.append(dict(repeat=i,converged=False,error=str(e)))
    groups=[]; obs=[]
    profile_keys=list(dict.fromkeys(keys+['avg_bat_speed','ev90','max_ev','centered_pct','on_time_pct','lined_up_pct','first_pitch_swing_pct','k_minus_bb_pct']))
    for old in range(k):
        mask=(assignments==old)&ref; members=d.loc[mask]
        near=np.flatnonzero(mask);near=sorted(near,key=lambda j:(float(np.square(x[j]-means[old]).sum()),int(d.iloc[j].player_id)))[:5]
        groups.append(dict(group=mapping[old],fit_n=int(mask.sum()),assigned_n=int((assignments==old).sum()),
            median_pa=float(members.pa.median()),median_bbe=float(members.bbe.median()),median_known_bbe=float(members.known_bbe.median()),
            means={f:float(members[f].mean()) if members[f].notna().any() else None for f in profile_keys},
            profile_n={f:int(members[f].notna().sum()) for f in profile_keys},
            sd={f:float(members[f].std()) if len(members)>1 and members[f].notna().sum()>1 else None for f in keys},
            representatives=[dict(player_id=int(d.iloc[j].player_id),name=d.iloc[j]['name']) for j in near]))
    for j,(_,r) in enumerate(d.iterrows()):
        obs.append(dict(player_id=int(r.player_id),name=r['name'],teams=r.teams,pa=int(r.pa),bbe=int(r.bbe),
            group=mapping[int(assignments[j])],membership=float(probabilities[j].max()),reference=bool(ref[j]),
            reason=None if ref[j] else 'Outside fitting reference; observed complete values projected, not a reliable-type certification.',
            probabilities={str(mapping[i]):float(p) for i,p in enumerate(probabilities[j])}))
    for _,r in frame.loc[~complete].iterrows():
        obs.append(dict(player_id=int(r.player_id),name=r['name'],teams=r.teams,pa=int(r.pa),bbe=int(r.bbe),group=None,membership=None,reference=False,reason='Missing required value or positive denominator; no imputation.',probabilities={}))
    valid_boot=[b['ari'] for b in bootstrap if b.get('converged') and b.get('nonempty')]
    one=min(c['bic'] for c in candidates if c['accepted'] and c['k']==1)
    return dict(recipe=recipe,scenario=scenario,features=keys,observed_n=len(frame),fit_n=int(ref.sum()),projection_n=int((~ref).sum()),missing_n=int((~complete).sum()),
        selected=dict(k=k,covariance=model.covariance_type,bic=float(model.bic(xf)),k1_bic=one,bic_gain_over_k1=float(one-model.bic(xf)),
            silhouette=float(silhouette_score(xf,ref_labels)) if k>1 else None),
        preprocessing=prep,model=dict(weights=model.weights_.tolist(),means=means.tolist(),full_covariances=covariance,group_mapping=mapping),
        candidates=candidates,seed_checks=seeds,bootstrap=bootstrap,
        bootstrap_summary=dict(valid=len(valid_boot),median_ari=float(np.median(valid_boot)) if valid_boot else None,p10_ari=float(np.quantile(valid_boot,.1)) if valid_boot else None,one_group_trivial=k==1),
        groups=sorted(groups,key=lambda g:g['group']),rows=sorted(obs,key=lambda r:r['player_id']),
        audit=dict(independent_probability_max_error=float(np.max(np.abs(rebuilt-probabilities))),unique_ids=len({r['player_id'] for r in obs})))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--freeze',action='store_true')
    parser.add_argument('--recipe',choices=list(RECIPES));parser.add_argument('--scenario',default='main')
    args=parser.parse_args();rows,protocol,out=context()
    if args.freeze:
        out.mkdir(parents=True,exist_ok=True);write_once(out/'protocol.json',protocol)
        (out/'builder_source.py').write_bytes(Path(__file__).read_bytes())
        frame_from(rows).to_csv(out/'inputs.csv',index=False,encoding='utf-8-sig')
        print(json.dumps(dict(run_id=out.name,directory=str(out.relative_to(ROOT)),protocol_frozen=True)),flush=True);return
    if not args.recipe or args.scenario not in SCENARIOS[args.recipe]:parser.error('Invalid recipe/scenario')
    assert json.loads((out/'protocol.json').read_text(encoding='utf-8'))==protocol,'Freeze protocol before fitting'
    path=out/f'{args.recipe}_{args.scenario}.json'
    if path.exists():print('Preserved existing result: '+path.name,flush=True);return
    print(f'Fitting {args.recipe}/{args.scenario}; source and protocol frozen',flush=True)
    with threadpool_limits(limits=1):result=fit_model(frame_from(rows),args.recipe,args.scenario)
    assert context()[1]==protocol,'Source changed during fitting; result not saved'
    result.update(version=PROTOCOL['version'],run_id=out.name,generated_at=datetime.now(timezone.utc).isoformat())
    write_once(path,result)
    pd.DataFrame(result['rows']).to_csv(out/f'{args.recipe}_{args.scenario}_assignments.csv',index=False,encoding='utf-8-sig')
    print(json.dumps({k:result[k] for k in ['recipe','scenario','fit_n','projection_n','missing_n','selected','bootstrap_summary']}) ,flush=True)


if __name__=='__main__':main()
