"""Export completed frozen three-direction GMM comparisons and scientific BIC figures."""
from datetime import datetime, timezone
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

from build_batter_profile_gmm import context, filehash, RECIPES, SCENARIOS, ROOT


def export():
    _,protocol,out=context()
    assert json.loads((out/'protocol.json').read_text(encoding='utf-8'))==protocol
    assert filehash(out/'builder_source.py')==protocol['code_sha256']
    models={}
    for recipe in RECIPES:
        for scenario in SCENARIOS[recipe]:
            name=f'{recipe}_{scenario}';r=json.loads((out/f'{name}.json').read_text(encoding='utf-8'))
            assert r['run_id']==out.name and r['recipe']==recipe and r['scenario']==scenario
            assert r['observed_n']==r['fit_n']+r['projection_n']+r['missing_n']==662
            assert len(r['rows'])==len({p['player_id'] for p in r['rows']})==662
            assert sum(p['reference'] for p in r['rows'])==r['fit_n']
            assert sum(p['group'] is None for p in r['rows'])==r['missing_n']
            for p in r['rows']:
                if p['group'] is not None:
                    assert np.isclose(sum(p['probabilities'].values()),1)
                    assert np.isclose(max(p['probabilities'].values()),p['membership'])
            assert r['audit']['independent_probability_max_error']<1e-8
            accepted=[c for c in r['candidates'] if c['accepted']]
            assert np.isclose(r['selected']['bic'],min(c['bic'] for c in accepted))
            multi=min((c for c in accepted if c['k']>1),key=lambda c:c['bic'])
            r['best_multi']=dict(k=multi['k'],covariance=multi['covariance'],delta_from_best_k1=multi['bic']-r['selected']['k1_bic'])
            models[name]=r
    comparisons=[]
    for name,r in models.items():
        if r['scenario']=='main':continue
        a={p['player_id']:p for p in models[r['recipe']+'_main']['rows'] if p['reference']}
        b={p['player_id']:p for p in r['rows'] if p['reference']}
        ids=sorted(a.keys()&b.keys())
        comparisons.append(dict(main=r['recipe']+'_main',alternate=name,common_reference_n=len(ids),
            main_k=models[r['recipe']+'_main']['selected']['k'],alternate_k=r['selected']['k'],
            ari=float(adjusted_rand_score([a[i]['group'] for i in ids],[b[i]['group'] for i in ids])),
            trivial_both_one=models[r['recipe']+'_main']['selected']['k']==r['selected']['k']==1))
    summary=dict(version=protocol['version'],run_id=out.name,generated_at=datetime.now(timezone.utc).isoformat(),
        source_run=protocol['source_run'],data_through=protocol['data_through'],protocol=protocol,
        export_code_sha256=filehash(Path(__file__)),directory=str(out.relative_to(ROOT)),
        models=[{k:v for k,v in r.items() if k not in ['rows','model','preprocessing']} for r in models.values()],
        comparisons=comparisons,
        caveats=['BIC comparisons are within the same features, transform and reference only, not an across-recipe performance ranking.',
                 'One-component ARI=1 and membership=1 are trivial and provide no evidence for distinct or reliable player types.',
                 'Bootstrap resamples player rows and refits preprocessing at fixed selected k/covariance; it excludes measurement and selection uncertainty.',
                 'Smoothing alpha20 is a fixed exploratory choice, not a validated correction for all sample effects.',
                 'PA100 and BBE100 cohorts are sensitivity screens, not a claim that smaller observations have no value.',
                 'Frozen exposed 2026 summaries; not a temporal holdout, predictive validation or pure independent talent measurement.'])
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    candidates=[];profiles=[]
    for name,r in models.items():
        candidates.extend(dict(model=name,**c) for c in r['candidates'])
        for g in r['groups']:
            profiles.append(dict(model=name,group=g['group'],fit_n=g['fit_n'],median_pa=g['median_pa'],median_bbe=g['median_bbe'],**g['means']))
    pd.DataFrame(candidates).to_csv(out/'candidate_comparison.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(profiles).to_csv(out/'group_profiles.csv',index=False,encoding='utf-8-sig')
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(1,3,figsize=(14,4.5))
    for ax,(recipe,title) in zip(axes,[(k,k.title()) for k in RECIPES]):
        r=models[recipe+'_main'];baseline=r['selected']['k1_bic']
        for cov in protocol['covariance_candidates']:
            rows=sorted([c for c in r['candidates'] if c['accepted'] and c['covariance']==cov],key=lambda c:c['k'])
            ax.plot([c['k'] for c in rows],[c['bic']-baseline for c in rows],marker='o',label=cov)
        ax.axhline(0,color='#777777',linestyle='--',linewidth=1)
        ax.set(title=f"{title} | reference n={r['fit_n']}",xlabel='Number of Gaussian components',ylabel='BIC - best one-component BIC')
        ax.set_xticks(protocol['k_candidates']);ax.legend()
    fig.suptitle('Three exploratory batter profiles | Lower BIC preferred within each panel')
    fig.tight_layout();fig.savefig(out/'bic_comparison.png',dpi=160);plt.close(fig)
    lines=['# Three-direction batter GMM comparison','',f"Frozen run: `{out.name}`; 2026 local data through {protocol['data_through']}. Official source dates remain in protocol.json.",'',
           'All 662 observed batters retained. Complete rows below fitting support are projected; missing inputs remain unassigned. No website or current model pointer was changed.','',
           '| Model | Reference | Projected | Missing | k | Covariance | Best multi minus k1 BIC | Bootstrap median ARI |',
           '| --- | ---: | ---: | ---: | ---: | --- | ---: | --- |']
    for name,r in models.items():
        s=r['selected'];b=r['bootstrap_summary'];ari='trivial (k1)' if s['k']==1 else f"{b['median_ari']:.3f}"
        lines.append(f"| {name} | {r['fit_n']} | {r['projection_n']} | {r['missing_n']} | {s['k']} | {s['covariance']} | {r['best_multi']['delta_from_best_k1']:.2f} | {ari} |")
    lines += ['', 'Positive BIC difference favors one component. Differences cannot rank separate recipes, transformations or cohorts.', '',
              '![BIC comparison](bic_comparison.png)','',
              'The main models use five behavior/style fields, seven output-inclusive fields, and a five-dimensional ILR of six BBE cells, respectively. Style main uses fixed alpha20 prior smoothing; unshrunk is the count+0.5 control. Raw observations are never replaced by smoothed values.', '',
              'Player assignments, probabilities, raw group profiles and model parameters are saved separately. Group numbers have no favorable order. No natural baseball types should be named from a one-component result.', '',
              '## Sensitivity comparisons','', '| Main | Alternate | Common reference | k main / alternate | ARI |', '| --- | --- | ---: | --- | --- |']
    for c in comparisons:
        ari='trivial (both k1)' if c['trivial_both_one'] else f"{c['ari']:.3f}"
        lines.append(f"| {c['main']} | {c['alternate']} | {c['common_reference_n']} | {c['main_k']} / {c['alternate_k']} | {ari} |")
    lines += ['', '## Limits','']+['- '+c for c in summary['caveats']]
    (out/'comparison.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    evidence=ROOT/'data/sample/petehub_batter_profile_gmm_2026_v2.json'
    evidence.write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    files={p.name:filehash(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}
    (out/'manifest.json').write_text(json.dumps(dict(run_id=out.name,files=files,export_code_sha256=filehash(Path(__file__))),indent=2)+'\n',encoding='utf-8')
    assert context()[1]==protocol,'Frozen source changed while exporting'
    print(json.dumps(dict(output=str(out.relative_to(ROOT)),models=[dict(name=k,**r['selected'],best_multi_delta=r['best_multi']['delta_from_best_k1'],bootstrap=r['bootstrap_summary']) for k,r in models.items()],comparisons=comparisons)),flush=True)


if __name__=='__main__':export()
