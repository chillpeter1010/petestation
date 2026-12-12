"""Audit and report frozen within-facet PCA/GMM runs; no website or model-pointer writes."""
from datetime import datetime, timezone
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.stats import multivariate_normal
from sklearn.metrics import adjusted_rand_score

import build_batter_pca_gmm as study


def export():
    source,protocol,out=study.context();frame=study.shared.frame_from(source)
    assert json.loads((out/'protocol.json').read_text(encoding='utf-8'))==protocol
    assert study.shared.filehash(out/'builder_source.py')==protocol['code_sha256']
    assert study.shared.filehash(out/'helper_v2_source.py')==protocol['helper_sha256']
    models={};loading_rows=[];coefficient_rows=[];associations=[];profiles=[];candidates=[];worst=0.;checked=0
    for facet,scenarios in study.SCENARIOS.items():
        for scenario in scenarios:
            name=f'{facet}_{scenario}';r=json.loads((out/f'{name}.json').read_text(encoding='utf-8'))
            assert r['run_id']==out.name and r['observed_n']==662
            assert r['fit_n']+r['projection_n']+r['missing_n']==662
            assert len(r['rows'])==len({p['player_id'] for p in r['rows']})==662
            assert sum(p['reference'] for p in r['rows'])==r['fit_n']
            assert sum(p['group'] is None for p in r['rows'])==r['missing_n']
            accepted=[c for c in r['candidates'] if c['accepted']]
            assert np.isclose(r['selected']['bic'],min(c['bic'] for c in accepted))
            keys=r['features'];prep=r['preprocessing']
            complete=frame[keys].notna().all(axis=1)&(frame[[k+'_n' for k in keys]]>0).all(axis=1)
            d=frame.loc[complete];raw=d[[k+'_count' for k in keys] if facet=='style' and 'ilr' in scenario else keys].to_numpy(float)
            x,_=study.transform(raw,raw,facet,scenario,prep);m=r['model']
            logs=np.column_stack([np.log(w)+multivariate_normal.logpdf(x,mean=mean,cov=cov) for w,mean,cov in zip(m['weights'],m['means'],m['full_covariances'])])
            probabilities=np.exp(logs-logsumexp(logs,axis=1)[:,None]);saved={p['player_id']:p for p in r['rows']}
            target=np.array([[saved[int(pid)]['probabilities'][str(m['group_mapping'][str(i)])] for i in range(len(m['weights']))] for pid in d.player_id])
            error=float(abs(target-probabilities).max());assert error<1e-8
            worst=max(worst,error);checked+=len(d)
            assert np.allclose(x,[saved[int(pid)]['pc_scores'] for pid in d.player_id])
            reference=np.array([saved[int(pid)]['reference'] for pid in d.player_id],bool)
            for p in r['rows']:
                if p['group'] is not None:assert np.isclose(sum(p['probabilities'].values()),1)
            for i,f in enumerate(keys):
                for j,v in enumerate(prep['original_feature_correlation_loadings'][i]):
                    loading_rows.append(dict(model=name,feature=f,pc=j+1,correlation_loading=v,retained=j<prep['retained']))
            for j,c in enumerate(prep['all_components']):
                for i,v in enumerate(c):coefficient_rows.append(dict(model=name,base_coordinate=prep['base_coordinate_names'][i],pc=j+1,coefficient=v,retained=j<prep['retained']))
            for j in range(x.shape[1]):
                scores=pd.Series(x[reference,j]);ref=d.loc[reference]
                associations.append(dict(model=name,pc=j+1,n=int(reference.sum()),
                    spearman_log_pa=float(scores.corr(pd.Series(np.log1p(ref.pa.to_numpy())),method='spearman')),
                    spearman_log_bbe=float(scores.corr(pd.Series(np.log1p(ref.bbe.to_numpy())),method='spearman'))))
            for g in r['groups']:profiles.append(dict(model=name,group=g['group'],fit_n=g['fit_n'],median_pa=g['median_pa'],median_bbe=g['median_bbe'],median_support=g['median_min_support'],**g['means']))
            candidates.extend(dict(model=name,**c) for c in r['candidates'])
            models[name]=r
    comparisons=[]
    for name,r in models.items():
        if r['scenario']=='p70':continue
        main=models[r['facet']+'_p70'];a={p['player_id']:p for p in main['rows'] if p['reference']};b={p['player_id']:p for p in r['rows'] if p['reference']};ids=sorted(a.keys()&b.keys())
        comparisons.append(dict(main=r['facet']+'_p70',alternate=name,common_reference_n=len(ids),
            main_k=main['selected']['k'],alternate_k=r['selected']['k'],main_pcs=main['preprocessing']['retained'],alternate_pcs=r['preprocessing']['retained'],
            ari=float(adjusted_rand_score([a[i]['group'] for i in ids],[b[i]['group'] for i in ids])),
            trivial_both_one=main['selected']['k']==r['selected']['k']==1))
    for file,records in [('pca_loadings.csv',loading_rows),('pca_coefficients.csv',coefficient_rows),('pc_sample_associations.csv',associations),('group_profiles.csv',profiles),('candidate_comparison.csv',candidates)]:
        pd.DataFrame(records).to_csv(out/file,index=False,encoding='utf-8-sig')
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(2,4,figsize=(16,7.5))
    for col,facet in enumerate(study.FEATURES):
        r=models[facet+'_p70'];prep=r['preprocessing'];ax=axes[0,col]
        cumulative=np.cumsum(prep['variance_ratio']);ax.plot(range(1,len(cumulative)+1),cumulative*100,marker='o')
        for target in [70,85,95]:ax.axhline(target,color='#999999',linestyle='--',linewidth=.7)
        ax.axvline(prep['retained'],color='#cf9229',linestyle=':');ax.set(title=facet.title(),xlabel='Principal components',ylabel='Cumulative variance (%)',ylim=(0,105),xticks=list(range(1,len(cumulative)+1)))
        ax=axes[1,col];baseline=r['selected']['k1_bic']
        for cov in protocol['search']['covariance_candidates']:
            c=sorted([c for c in r['candidates'] if c['accepted'] and c['covariance']==cov],key=lambda c:c['k'])
            ax.plot([a['k'] for a in c],[a['bic']-baseline for a in c],marker='o',label=cov)
        ax.axhline(0,color='#777777',linestyle='--',linewidth=.7);ax.set(xlabel='Gaussian components',ylabel='BIC - best k1 BIC',xticks=protocol['search']['k_candidates']);ax.legend(fontsize=7)
    fig.suptitle('Within-facet PCA -> GMM | p70 primary; compare BIC only within each panel')
    fig.tight_layout();fig.savefig(out/'pca_and_bic.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    for ax,facet in zip(axes.flat,study.FEATURES):
        r=models[facet+'_p70'];ref=[p for p in r['rows'] if p['reference']]
        for g in r['groups']:
            scores=np.array([p['pc_scores'] for p in ref if p['group']==g['group']])
            if scores.shape[1]==1:ax.hist(scores[:,0],bins=22,alpha=.65,label=f"Group {g['group']} (n={len(scores)})")
            else:ax.scatter(scores[:,0],scores[:,1],s=12,alpha=.65,label=f"Group {g['group']} (n={len(scores)})")
        ax.set(title=f"{facet.title()} | {r['preprocessing']['retained']} PCs, k={r['selected']['k']}",xlabel='PC1',ylabel='Reference players' if r['preprocessing']['retained']==1 else 'PC2')
        ax.legend(fontsize=8)
    fig.suptitle('Primary reference observations only | Higher PCs and projected low-support rows remain in CSV/JSON')
    fig.tight_layout();fig.savefig(out/'primary_scores.png',dpi=160);plt.close(fig)
    summary=dict(version=protocol['version'],run_id=out.name,generated_at=datetime.now(timezone.utc).isoformat(),directory=str(out.relative_to(study.ROOT)),
        protocol=protocol,models=[{k:v for k,v in r.items() if k not in ['model','rows']} for r in models.values()],comparisons=comparisons,
        audit=dict(saved_parameter_rows_checked=checked,max_probability_error=worst,unique_players_per_model=662),
        export_code_sha256=study.shared.filehash(Path(__file__)),
        caveats=['Paper-inspired adaptation, not a reproduction of NPB data or its WAR-restricted cohort.',
                 'PCs are reference covariance summaries, not independent ability scores. Loading signs are anchors, not favorable directions.',
                 '70/85/95% settings are predeclared; BIC across dimensions, transformations or populations is not comparable.',
                 'Player bootstrap includes refitting PCA and its retention rule, but fixes selected k/covariance and excludes pitch-level error.',
                 'k1 ARI and membership are trivial; no stability percentage is reported for k1.',
                 'Raw six-cell style PCA respects closure via rank truncation but does not by itself use log-ratio geometry; ILR controls retained.',
                 'All662 rows retained per model; low-support projections and missing observations do not fit the reference.',
                 'No production API/UI/model-pointer changes, temporal holdout or causal/talent claims.'])
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    lines=['# Within-facet PCA then GMM','',f"Frozen run `{out.name}`. Local2026 data through {protocol['data_through']}; official source clocks in protocol.json.",'',
        'Primary p70 uses the minimum number of PCs reaching70% variance. PC scores are not whitened or rescaled. All662 batters remain in every model artifact.','',
        '| Model | Reference | Projected | Missing | Retained PCs | Variance | k | Covariance | Multi minus k1 BIC | Bootstrap median / p10 ARI |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |']
    for name,r in models.items():
        p=r['preprocessing'];s=r['selected'];b=r['bootstrap_summary']
        ari='not informative (k1)' if s['k']==1 else f"{b['median_ari']:.3f} / {b['p10_ari']:.3f}"
        lines.append(f"| {name} | {r['fit_n']} | {r['projection_n']} | {r['missing_n']} | {p['retained']} | {p['retained_fraction']:.1%} | {s['k']} | {s['covariance']} | {s['best_multi_minus_k1']:.2f} | {ari} |")
    lines+=['','Positive BIC difference favors k1 within that row. Do not compare BIC across rows with different inputs or dimensions.','',
        '![PCA and BIC](pca_and_bic.png)','','![Primary PC scores](primary_scores.png)','',
        '## Primary retained component correlation loadings','',
        'These are correlations of original features with PC scores, distinct from coefficient vectors (pca_coefficients.csv). Signs have no universal good/bad meaning.','']
    for facet in study.FEATURES:
        r=models[facet+'_p70'];p=r['preprocessing'];lines += [f"### {facet}",'','| PC | Largest original-feature correlation loadings |','| --- | --- |']
        for j in range(p['retained']):
            values=[(f,p['original_feature_correlation_loadings'][i][j]) for i,f in enumerate(r['features'])]
            values=sorted([x for x in values if x[1] is not None],key=lambda x:-abs(x[1]))[:4]
            lines.append(f"| PC{j+1} | "+', '.join(f'{f}: {v:+.3f}' for f,v in values)+' |')
    lines+=['','## Sensitivity on common reference players','','| Main | Alternate | Common N | PCs | k | ARI |','| --- | --- | ---: | --- | --- | --- |']
    for c in comparisons:
        ari='trivial (both k1)' if c['trivial_both_one'] else f"{c['ari']:.3f}"
        lines.append(f"| {c['main']} | {c['alternate']} | {c['common_reference_n']} | {c['main_pcs']} / {c['alternate_pcs']} | {c['main_k']} / {c['alternate_k']} | {ari} |")
    lines+=['','## Limits','']+['- '+c for c in summary['caveats']]
    (out/'comparison.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (study.ROOT/'data/sample/petehub_batter_pca_gmm_2026_v3.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    files={p.name:study.shared.filehash(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}
    (out/'manifest.json').write_text(json.dumps(dict(run_id=out.name,files=files),indent=2)+'\n',encoding='utf-8')
    assert study.context()[1]==protocol,'Source changed during export'
    print(json.dumps(dict(output=str(out.relative_to(study.ROOT)),models=len(models),audit=summary['audit'],
        primary=[dict(facet=f,pcs=models[f+'_p70']['preprocessing']['retained'],selected=models[f+'_p70']['selected'],bootstrap=models[f+'_p70']['bootstrap_summary']) for f in study.FEATURES],comparisons=comparisons)),flush=True)


if __name__=='__main__':export()
