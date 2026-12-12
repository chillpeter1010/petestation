"""Frozen-input descriptive EDA. No GMM fitting, downloads, API or model publication."""
import hashlib
import itertools
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
KEYS = ['avg_bat_speed', 'max_ev', 'ev90', 'contact_pct', 'centered_pct',
        'on_time_pct', 'lined_up_pct', 'sweet_spot_pct', 'zone_swing_pct',
        'chase_pct', 'first_pitch_swing_pct', 'air_pct', 'pull_pct',
        'pull_minus_oppo', 'pull_air_given_air', 'pull_gb_given_gb', 'k_minus_bb_pct']
LABELS = ['Bat speed', 'Max EV', 'EV90', 'Contact', 'Centered', 'On time',
          'Lined up', 'Sweet spot', 'Z-Swing', 'Chase', 'First swing',
          'AIR', 'Pull', 'Pull - Oppo', 'Pull within AIR', 'Pull within GB', 'K-BB']
LABEL = dict(zip(KEYS, LABELS))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(value):
    return json.loads(json.dumps(value, default=lambda x: x.item() if hasattr(x, 'item') else str(x)))


def corr_pair(frame, a, b, mask):
    pair = frame.loc[mask, [a, b]].dropna()
    if len(pair) < 3 or (pair.nunique() < 2).any():
        return dict(n=len(pair), pearson=None, spearman=None)
    return dict(n=len(pair), pearson=float(pair.corr().iloc[0, 1]),
                spearman=float(pair.corr(method='spearman').iloc[0, 1]))


def build():
    base = ROOT / 'data/research/batter_core_gmm_v1/2026'
    pointer = base / 'current.json'
    ptr = json.loads(pointer.read_text(encoding='utf-8'))
    run = base / 'runs' / ptr['run_id']
    inputs, result_path = run / 'inputs.json', run / 'result.json'
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in [pointer, inputs, result_path]}
    rows = json.loads(inputs.read_text(encoding='utf-8'))
    result = json.loads(result_path.read_text(encoding='utf-8'))
    identity = hashlib.sha256((sha(inputs) + sha(Path(__file__))).encode()).hexdigest()[:16]
    out = base / 'eda_v1' / identity
    out.mkdir(parents=True, exist_ok=True)
    data = []
    for r in rows:
        cells = {**r['values'], **r['diagnostics']}
        flat = {k: r[k] for k in ['player_id', 'name', 'pa', 'pitches', 'bbe']}
        flat['teams'] = '/'.join(r['teams'])
        for key, cell in cells.items():
            flat[key] = cell['value']
            flat[key + '_n'] = cell['n']
        c = r['style_counts']; known = sum(c.values())
        assert known + r['style_missing_bbe'] == r['bbe']
        air = sum(c[k] for k in ['pull_air', 'straight_air', 'oppo_air'])
        gb = known - air
        derived = dict(air_pct=(air, known),
                       pull_pct=(c['pull_air'] + c['pull_gb'], known),
                       pull_minus_oppo=(c['pull_air'] + c['pull_gb'] - c['oppo_air'] - c['oppo_gb'], known),
                       pull_air_given_air=(c['pull_air'], air), pull_gb_given_gb=(c['pull_gb'], gb))
        for key, (num, den) in derived.items():
            flat[key] = 100 * num / den if den else None
            flat[key + '_n'] = den
        flat['style_missing_bbe'] = r['style_missing_bbe']
        data.append(flat)
    frame = pd.DataFrame(data)
    assert frame.player_id.is_unique and len(frame) == result['players']
    assert all(frame[k].dropna().between(0, 100).all() for k in KEYS if k.endswith('_pct') and k != 'k_minus_bb_pct')
    frame.to_csv(out / 'observations.csv', index=False, encoding='utf-8-sig')
    inventory, bands = [], []
    for k in KEYS:
        v = frame[k].dropna(); n = frame[k + '_n']
        q = v.quantile([0, .05, .25, .5, .75, .95, 1])
        inventory.append(dict(feature=k, available=int(v.size), missing=int(frame[k].isna().sum()),
                              n1_19=int(((n > 0) & (n < 20) & frame[k].notna()).sum()),
                              n20plus=int(((n >= 20) & frame[k].notna()).sum()),
                              n100plus=int(((n >= 100) & frame[k].notna()).sum()),
                              mean=float(v.mean()), sd=float(v.std()), skew=float(v.skew()),
                              quantiles={str(t): float(a) for t, a in q.items()},
                              rho_log_support=corr_pair(frame.assign(logn=np.log1p(n)), k, 'logn', n > 0)))
        for label, mask in [('1-19', n.between(1, 19)), ('20-99', n.between(20, 99)), ('100+', n >= 100)]:
            s = frame.loc[mask, k].dropna()
            bands.append(dict(feature=k, support=label, players=len(s), median=float(s.median()) if len(s) else None,
                              p05=float(s.quantile(.05)) if len(s) else None,
                              p95=float(s.quantile(.95)) if len(s) else None,
                              boundary_pct=float(100 * s.isin([0, 100]).mean()) if len(s) and k not in ['max_ev', 'ev90', 'avg_bat_speed', 'k_minus_bb_pct', 'pull_minus_oppo'] else None))
    correlations = []
    for a, b in itertools.combinations(KEYS, 2):
        for cohort, mask in [('all_available', pd.Series(True, index=frame.index)),
                             ('both_n20plus', (frame[a + '_n'] >= 20) & (frame[b + '_n'] >= 20)),
                             ('pa100_both_n20plus', (frame.pa >= 100) & (frame[a + '_n'] >= 20) & (frame[b + '_n'] >= 20))]:
            correlations.append(dict(a=a, b=b, cohort=cohort, **corr_pair(frame, a, b, mask)))
    pd.DataFrame(inventory).drop(columns=['quantiles', 'rho_log_support']).to_csv(out / 'coverage.csv', index=False)
    pd.DataFrame(bands).to_csv(out / 'support_bands.csv', index=False)
    pd.DataFrame(correlations).to_csv(out / 'correlations.csv', index=False)
    candidates = dict(
        power_contact=['ev90', 'contact_pct'],
        approach=['zone_swing_pct', 'chase_pct'],
        batted_ball_style=['air_pct', 'pull_minus_oppo'],
        joint_six=['ev90', 'contact_pct', 'zone_swing_pct', 'chase_pct', 'air_pct', 'pull_minus_oppo'],
        joint_with_sweet_spot=['ev90', 'contact_pct', 'sweet_spot_pct', 'zone_swing_pct', 'chase_pct', 'air_pct', 'pull_minus_oppo'],
        behavior_style=['contact_pct', 'zone_swing_pct', 'chase_pct', 'air_pct', 'pull_minus_oppo'],
        joint_bat_speed=['avg_bat_speed', 'contact_pct', 'sweet_spot_pct', 'zone_swing_pct', 'chase_pct', 'air_pct', 'pull_minus_oppo'])
    pca = {}
    for name, keys in candidates.items():
        for cohort in ['n20plus', 'pa100_n20plus']:
            mask = frame[keys].notna().all(axis=1) & (frame[[k + '_n' for k in keys]] >= 20).all(axis=1)
            if cohort.startswith('pa100'): mask &= frame.pa >= 100
            d = frame.loc[mask]; x = StandardScaler().fit_transform(d[keys]); model = PCA().fit(x)
            scores = model.transform(x)
            pca[name + ':' + cohort] = dict(n=len(d), features=keys,
                variance_ratio=model.explained_variance_ratio_.tolist(),
                components=model.components_.tolist(),
                pc_rho_log_pa=[float(pd.Series(scores[:, i]).corr(pd.Series(np.log1p(d.pa.to_numpy())), method='spearman')) for i in range(len(keys))])
    previous = []
    for facet in result['facets']:
        for g in facet['groups']:
            members = [r for r in facet['rows'] if r['fit_reference'] and r['group'] == g['group']]
            previous.append(dict(facet=facet['key'], group=g['group'], n=len(members), median_pa=g['median_pa'],
                median_bbe=g['median_bbe'], means=g['means'],
                sd={k['key']:float(np.std([r['values'][k['key']]['value'] for r in members], ddof=1)) for k in facet['fields']}))
    plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
    fig, ax = plt.subplots(figsize=(12, 10))
    m = np.full((len(KEYS), len(KEYS)), np.nan)
    for i, a in enumerate(KEYS):
        for j, b in enumerate(KEYS):
            mask = (frame.pa >= 100) & (frame[a + '_n'] >= 20) & (frame[b + '_n'] >= 20)
            m[i, j] = corr_pair(frame, a, b, mask)['spearman']
    im = ax.imshow(m, cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(KEYS)), LABELS, rotation=65, ha='right'); ax.set_yticks(range(len(KEYS)), LABELS)
    for i in range(len(KEYS)):
        for j in range(len(KEYS)):
            ax.text(j, i, f'{m[i,j]:.2f}', ha='center', va='center', fontsize=7, color='white' if abs(m[i,j])>.65 else 'black')
    fig.colorbar(im, ax=ax, label='Spearman rho (association, not performance)')
    ax.set_title('2026 batter EDA | PA >= 100, each pair support >= 20\nPairwise complete cases; exact N in correlations.csv')
    fig.tight_layout(); fig.savefig(out / 'correlation.png', dpi=160); plt.close(fig)
    pairs = [('max_ev','avg_bat_speed'), ('ev90','contact_pct'), ('zone_swing_pct','chase_pct'),
             ('air_pct','pull_minus_oppo'), ('sweet_spot_pct','centered_pct'), ('pull_gb_given_gb','pull_air_given_air')]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    for ax, (a,b) in zip(axes.flat, pairs):
        d=frame.dropna(subset=[a,b]); low=(d[a+'_n']<20)|(d[b+'_n']<20)
        ax.scatter(d.loc[low,a], d.loc[low,b], c='#adadad', alpha=.45, s=14, marker='x', label='Either support <20')
        high=d.loc[~low]; im=ax.scatter(high[a], high[b], c=np.log10(1+high.pa), cmap='viridis', s=14, alpha=.7, label='Both support >=20')
        c=corr_pair(frame,a,b,(frame.pa>=100)&(frame[a+'_n']>=20)&(frame[b+'_n']>=20))
        ax.set(xlabel=LABEL[a]+(' (mph)' if a in ['max_ev','ev90'] else ' (%)'), ylabel=LABEL[b]+(' (mph)' if b=='avg_bat_speed' else ' (percentage points)' if b=='pull_minus_oppo' else ' (%)'), title=f"PA100+ / support20+: rho={c['spearman']:.2f}, n={c['n']}")
        ax.legend(fontsize=7); fig.colorbar(im,ax=ax,label='log10(1 + PA)')
    fig.suptitle('2026 frozen batter observations | No fitted clusters',fontsize=14)
    fig.tight_layout();fig.savefig(out/'feature_pairs.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(14,8))
    for ax,k in zip(axes.flat,['max_ev','ev90','avg_bat_speed','contact_pct','sweet_spot_pct','chase_pct']):
        for label,mask,color in [('support 1-19',frame[k+'_n'].between(1,19),'#bbbbbb'),('support 20-99',frame[k+'_n'].between(20,99),'#de9b36'),('support 100+',frame[k+'_n']>=100,'#347da5')]:
            v=frame.loc[mask,k].dropna()
            if len(v):ax.hist(v,bins=np.histogram_bin_edges(frame[k].dropna(),bins=18),density=True,histtype='step',linewidth=1.8,color=color,label=f'{label} (n={len(v)})')
        ax.set(xlabel=LABEL[k],ylabel='Within-band density',title=LABEL[k]);ax.legend(fontsize=7)
    fig.suptitle('Sample-support sensitivity | Different players, not an equal-opportunity experiment')
    fig.tight_layout();fig.savefig(out/'support_distributions.png',dpi=160);plt.close(fig)
    summary=dict(version='batter_core_eda_v1',generated_at=datetime.now(timezone.utc).isoformat(),year=2026,
        source_run=ptr['run_id'],data_through=result['data_through'],source_sha256=hashes,code_sha256=sha(Path(__file__)),
        libraries={k:version(k) for k in ['numpy','pandas','scikit-learn','matplotlib']},
        players=len(frame),pa100plus=int((frame.pa>=100).sum()),input_features=KEYS,
        coverage=inventory,support_bands=bands,correlations=correlations,descriptive_pca=pca,existing_group_diagnostics=previous,
        output_directory=str(out.relative_to(ROOT)),
        caveats=['Frozen 2026 exposed season, retrospective EDA, not an unseen validation set.',
                 'Pairwise N varies. PA100 and support20 cohorts are sensitivity screens, not reliability certification.',
                 'Support associations compare different players; opportunity effects are not identified causally.',
                 'PCA describes standardized covariance only; it does not establish natural clusters or talent.',
                 'Style proportions are classified-only BBE. Full six cells are compositional; summary axes discard interactions.',
                 'Official Timing/bat-speed summaries and local measures have distinct denominators and dates.',
                 'No new GMM, imputation, outlier deletion, production API changes or UI verification.'])
    for path, digest in hashes.items(): assert sha(ROOT/path)==digest,'Frozen inputs changed during EDA'
    (out/'eda.json').write_text(json.dumps(clean(summary),ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(output=str(out.relative_to(ROOT)), players=len(frame), pa100plus=summary['pa100plus'],
        candidate_n={k:v['n'] for k,v in pca.items()}, source_hashes_unchanged=True), ensure_ascii=True))


if __name__ == '__main__':
    build()
