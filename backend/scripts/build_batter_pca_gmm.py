"""Paper-inspired within-facet z-score -> PCA -> GMM; frozen descriptive research only."""
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.stats import multivariate_normal
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits

import build_batter_profile_gmm as shared

ROOT=shared.ROOT
FEATURES={
    'power':['avg_bat_speed','ev90','max_ev'],
    'execution':['contact_pct','centered_pct','on_time_pct','lined_up_pct','sweet_spot_pct'],
    'decision':['zone_swing_pct','chase_pct','first_pitch_swing_pct'],
    'style':shared.STYLE,
}
SCENARIOS={k:['p70','p85','p95','pa100_p70'] for k in FEATURES}
SCENARIOS['style'] += ['ilr_p70','smooth_ilr_p70','bbe100_p70']
SEARCH={k:shared.PROTOCOL[k] for k in ['k_candidates','covariance_candidates','n_init','max_iter','reg_covar','seed']}
PROTOCOL=dict(version='batter_pca_gmm_v3',year=2026,features=FEATURES,scenarios=SCENARIOS,search=SEARCH,
    paper='https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2026.1612463/full',
    adaptation='Within-facet standardized PCA then GMM inspired by the paper, not a replication of its NPB data, 115 indicators, WAR>=1 cohort, R implementation or unspecified covariance search.',
    reference='Complete observed features with every original feature denominator>=20. PA100 or classified-BBE100 only for specified sensitivity runs. No WAR selection.',
    retention='Primary minimal number of PCs explaining >=70% reference variance; predeclared85%/95% sensitivity. Exclude numerical zero eigenvalues. No whitening or second standardization of PC scores.',
    style='Primary PCA of six classified-BBE percentages, a closed composition with rank<=5. Additional count+0.5 ILR and fixed alpha20 reference-prior ILR controls from preserved v2 helpers; raw observations unchanged.',
    preprocessing='Scaler and PCA fit on current reference only; native z scores then full-SVD PCA. Each PC sign anchored by making its largest absolute coefficient positive. Correlation loadings and coefficient vectors stored separately.',
    selection='Lowest BIC within fixed feature/transform/cohort/retained-PC setting over converged nonempty candidates; k1 retained. BIC across different dimensions/transforms is not a ranking.',
    projection='Complete positive-support non-reference rows projected through saved reference transforms; missing features retained unassigned, no imputation.',
    stability='For k>1:3 additional seeds and20 player bootstrap refits of scaler/PCA/retention at fixed selected k/covariance, evaluate original reference ARI. k1 stability is trivial and not repeated. Does not include reselecting k/covariance, pitch-level error or temporal validation.',
    bootstrap_repeats=20,seed_checks=3,
    context='Retrospective exposed2026 season; PC axes describe covariance, not independent abilities; no outcome target, ability total or causal/talent claims.')


def context():
    rows,old,old_folder=shared.context()
    old_manifest=old_folder/'manifest.json'
    source={**old['source_sha256'],str(old_manifest.relative_to(ROOT)):shared.filehash(old_manifest)}
    protocol=dict(**PROTOCOL,source_run=old['source_run'],previous_v2_run=old_folder.name,source_sha256=source,
        source_dates=old['source_dates'],data_through=old['data_through'],
        code_sha256=shared.filehash(Path(__file__)),helper_sha256=shared.filehash(Path(shared.__file__)),
        libraries={k:version(k) for k in ['numpy','scipy','scikit-learn','pandas']})
    return rows,protocol,ROOT/'data/research/batter_pca_gmm_v3/2026/runs'/shared.digest(protocol)


def transform(raw,reference,facet,scenario,saved=None):
    """Saved transforms can project any complete positive-support row without fitting."""
    raw=np.asarray(raw,float);reference=np.asarray(reference,float)
    style_ilr=facet=='style' and 'ilr' in scenario
    recipe='style' if style_ilr else 'native'
    mode='main' if scenario=='smooth_ilr_p70' else 'unshrunk'
    z,base=shared.transform(raw,reference,recipe,mode,saved['base'] if saved else None)
    target=.85 if scenario=='p85' else .95 if scenario=='p95' else .70
    if saved:
        x=(z-np.asarray(saved['pca_center']))@np.asarray(saved['components']).T
        return x,saved
    zr,_=shared.transform(reference,reference,recipe,mode,base)
    pca=PCA(svd_solver='full').fit(zr)
    count=int(np.searchsorted(np.cumsum(pca.explained_variance_ratio_),target)+1)
    positive=int((pca.explained_variance_>max(float(pca.explained_variance_[0]),1.)*1e-10).sum())
    count=min(count,positive)
    if count<1:raise ValueError('No positive PCA variance')
    components=pca.components_.copy()
    for i in range(len(components)):
        if components[i,np.argmax(abs(components[i]))]<0:components[i]*=-1
    scores=(z-pca.mean_)@components[:count].T
    reference_scores=(zr-pca.mean_)@components.T
    original_reference=reference/reference.sum(axis=1,keepdims=True)*100 if style_ilr else reference
    loadings=np.corrcoef(np.column_stack([original_reference,reference_scores]).T)[:reference.shape[1],reference.shape[1]:]
    # Constants have undefined correlation, never silently call them zero correlation.
    loadings=[[float(v) if np.isfinite(v) else None for v in row] for row in loadings]
    saved=dict(base=base,pca_center=pca.mean_.tolist(),components=components[:count].tolist(),all_components=components.tolist(),
        explained_variance=pca.explained_variance_.tolist(),variance_ratio=pca.explained_variance_ratio_.tolist(),
        retained=count,retained_fraction=float(pca.explained_variance_ratio_[:count].sum()),target=target,
        original_feature_correlation_loadings=loadings,positive_rank=positive,
        base_coordinate_names=[f'ILR{i+1}' for i in range(z.shape[1])] if style_ilr else FEATURES[facet])
    return scores,saved


def covariance_list(model):
    c=model.covariances_
    return [(c[i] if model.covariance_type=='full' else c if model.covariance_type=='tied' else np.diag(c[i])).tolist() for i in range(model.n_components)]


def fixed_fit(x,k,cov,seed):
    return GaussianMixture(n_components=k,covariance_type=cov,n_init=3,max_iter=300,reg_covar=.001,random_state=seed).fit(x)


def fit_model(frame,facet,scenario):
    keys=FEATURES[facet]
    complete=frame[keys].notna().all(axis=1)&(frame[[k+'_n' for k in keys]]>0).all(axis=1)
    d=frame.loc[complete].copy()
    ref=(d[[k+'_n' for k in keys]]>=20).all(axis=1).to_numpy()
    if scenario=='pa100_p70':ref=ref&(d.pa.to_numpy()>=100)
    if scenario=='bbe100_p70':ref=ref&(d.known_bbe.to_numpy()>=100)
    raw=d[[k+'_count' for k in keys] if facet=='style' and 'ilr' in scenario else keys].to_numpy(float)
    original_reference=raw[ref]
    x,prep=transform(raw,original_reference,facet,scenario);xf=x[ref]
    model,candidates=shared.candidate_search(xf);k=model.n_components
    assignment=model.predict(x);ref_labels=assignment[ref];prob=model.predict_proba(x)
    cov=covariance_list(model)
    logs=np.column_stack([np.log(model.weights_[i])+multivariate_normal.logpdf(x,mean=model.means_[i],cov=cov[i]) for i in range(k)])
    rebuilt=np.exp(logs-logsumexp(logs,axis=1)[:,None]);assert np.allclose(rebuilt,prob,atol=1e-8)
    mapping={old:i+1 for i,old in enumerate(sorted(range(k),key=lambda j:tuple(model.means_[j])))}
    seeds=[];bootstrap=[]
    if k>1:
        for i in range(PROTOCOL['seed_checks']):
            m=fixed_fit(xf,k,model.covariance_type,SEARCH['seed']+i+1)
            seeds.append(dict(seed=SEARCH['seed']+i+1,converged=bool(m.converged_),ari=float(adjusted_rand_score(ref_labels,m.predict(xf)))))
        rng=np.random.default_rng(SEARCH['seed'])
        for i in range(PROTOCOL['bootstrap_repeats']):
            sample=rng.integers(0,len(xf),len(xf));bs=original_reference[sample]
            try:
                bx,bprep=transform(bs,bs,facet,scenario)
                ex,_=transform(original_reference,bs,facet,scenario,bprep)
                with warnings.catch_warnings(record=True):m=fixed_fit(bx,k,model.covariance_type,SEARCH['seed']+100+i)
                bootstrap.append(dict(repeat=i,converged=bool(m.converged_),nonempty=len(np.unique(m.predict(bx)))==k,
                    retained_pcs=bprep['retained'],ari=float(adjusted_rand_score(ref_labels,m.predict(ex)))))
            except (ValueError,np.linalg.LinAlgError) as error:bootstrap.append(dict(repeat=i,converged=False,error=str(error)))
    valid=[b['ari'] for b in bootstrap if b.get('converged') and b.get('nonempty')]
    all_profile=list(dict.fromkeys(keys+sum(FEATURES.values(),[])+['air_pct','pull_minus_oppo','k_minus_bb_pct']))
    groups=[];assigned=[]
    for old in range(k):
        mask=(assignment==old)&ref;members=d.loc[mask];indices=np.flatnonzero(mask)
        nearest=sorted(indices,key=lambda j:(float(np.square(x[j]-model.means_[old]).sum()),int(d.iloc[j].player_id)))[:5]
        groups.append(dict(group=mapping[old],fit_n=int(mask.sum()),assigned_n=int((assignment==old).sum()),
            median_pa=float(members.pa.median()),median_bbe=float(members.bbe.median()),median_known_bbe=float(members.known_bbe.median()),
            median_min_support=float(members[[f+'_n' for f in keys]].min(axis=1).median()),
            pc_means=x[mask].mean(axis=0).tolist(),
            means={f:float(members[f].mean()) if members[f].notna().any() else None for f in all_profile},
            profile_n={f:int(members[f].notna().sum()) for f in all_profile},
            sd={f:float(members[f].std()) if members[f].notna().sum()>1 else None for f in keys},
            representatives=[dict(player_id=int(d.iloc[j].player_id),name=d.iloc[j]['name']) for j in nearest]))
    for j,(_,r) in enumerate(d.iterrows()):
        assigned.append(dict(player_id=int(r.player_id),name=r['name'],teams=r.teams,pa=int(r.pa),bbe=int(r.bbe),reference=bool(ref[j]),
            group=mapping[int(assignment[j])],membership=float(prob[j].max()),pc_scores=x[j].tolist(),
            probabilities={str(mapping[i]):float(p) for i,p in enumerate(prob[j])},
            reason=None if ref[j] else 'Complete observation outside fitting reference; projected with reference PCA, not a reliability certificate.'))
    for _,r in frame.loc[~complete].iterrows():
        assigned.append(dict(player_id=int(r.player_id),name=r['name'],teams=r.teams,pa=int(r.pa),bbe=int(r.bbe),reference=False,
            group=None,membership=None,pc_scores=None,probabilities={},reason='Missing required raw value or positive denominator; not imputed.'))
    one=min(c['bic'] for c in candidates if c['accepted'] and c['k']==1)
    multi=min(c['bic'] for c in candidates if c['accepted'] and c['k']>1)
    return dict(facet=facet,scenario=scenario,features=keys,observed_n=len(frame),fit_n=int(ref.sum()),projection_n=int((~ref).sum()),missing_n=int((~complete).sum()),
        preprocessing=prep,candidates=candidates,
        selected=dict(k=k,covariance=model.covariance_type,bic=float(model.bic(xf)),k1_bic=one,best_multi_minus_k1=multi-one,
            silhouette=float(silhouette_score(xf,ref_labels)) if k>1 else None),
        model=dict(weights=model.weights_.tolist(),means=model.means_.tolist(),full_covariances=cov,group_mapping=mapping),
        groups=sorted(groups,key=lambda g:g['group']),rows=sorted(assigned,key=lambda r:r['player_id']),seed_checks=seeds,bootstrap=bootstrap,
        bootstrap_summary=dict(valid=len(valid),median_ari=float(np.median(valid)) if valid else None,p10_ari=float(np.quantile(valid,.1)) if valid else None,
            one_group_trivial=k==1,pc_counts=sorted({b['retained_pcs'] for b in bootstrap if 'retained_pcs' in b})),
        audit=dict(independent_probability_max_error=float(abs(rebuilt-prob).max()),unique_ids=len({r['player_id'] for r in assigned})))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--freeze',action='store_true');parser.add_argument('--facet',choices=list(FEATURES));parser.add_argument('--scenario',default='p70')
    args=parser.parse_args();rows,protocol,out=context()
    if args.freeze:
        out.mkdir(parents=True,exist_ok=True);shared.write_once(out/'protocol.json',protocol)
        (out/'builder_source.py').write_bytes(Path(__file__).read_bytes())
        (out/'helper_v2_source.py').write_bytes(Path(shared.__file__).read_bytes())
        shared.frame_from(rows).to_csv(out/'inputs.csv',index=False,encoding='utf-8-sig')
        print(json.dumps(dict(run_id=out.name,directory=str(out.relative_to(ROOT)),frozen=True)),flush=True);return
    if not args.facet or args.scenario not in SCENARIOS[args.facet]:parser.error('Invalid facet/scenario')
    assert json.loads((out/'protocol.json').read_text(encoding='utf-8'))==protocol,'Freeze protocol first'
    path=out/f'{args.facet}_{args.scenario}.json'
    if path.exists():print('Preserved '+path.name,flush=True);return
    print(f'Fitting {args.facet}/{args.scenario}',flush=True)
    with threadpool_limits(limits=1):r=fit_model(shared.frame_from(rows),args.facet,args.scenario)
    assert context()[1]==protocol,'Source changed; result not saved'
    r.update(version=PROTOCOL['version'],run_id=out.name,generated_at=datetime.now(timezone.utc).isoformat())
    shared.write_once(path,r)
    pd.DataFrame(r['rows']).to_csv(out/f'{args.facet}_{args.scenario}_assignments.csv',index=False,encoding='utf-8-sig')
    print(json.dumps(dict(facet=args.facet,scenario=args.scenario,fit_n=r['fit_n'],projected=r['projection_n'],missing=r['missing_n'],
        pcs=r['preprocessing']['retained'],variance=r['preprocessing']['retained_fraction'],selected=r['selected'],bootstrap=r['bootstrap_summary'])),flush=True)


if __name__=='__main__':main()
