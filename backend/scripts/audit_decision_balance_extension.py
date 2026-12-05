"""Addendum: extend the frozen16.6 balance benchmark to every propensity input."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_formal_evaluation as m


def main():
    rows=[];sources={}
    for year in [2022,2023,2024]:
        path=m.OUT/f'evaluation_ledger_{year}.parquet'
        sources[path.relative_to(m.ROOT).as_posix()]=m.old.b.digest(path)
        frame=pd.read_parquet(path)
        original=m.read(m.OUT/f'evaluation_{year}.json')
        for (role,phase),group in frame.groupby(['role','phase']):
            action=group.changed.to_numpy(bool);p=group.propensity.to_numpy(float)
            values={key:pd.to_numeric(group[key],errors='coerce').to_numpy(float) for key in m.NUM}
            for key in m.CAT:
                text=group[key].astype('string').fillna('unknown')
                for level in text.unique():values[key+'='+str(level)]=text.eq(level).to_numpy(float)
            for scheme in ['overlap','ipw']:
                weights=m.balance.balancing_weights(action,p,scheme);fields=[]
                for key,x in values.items():
                    finite=np.isfinite(x)
                    for suffix,v,valid in [('value',x,finite),('missing',(~finite).astype(float),np.ones(len(x),bool))]:
                        left=action&valid;right=~action&valid
                        if left.sum()<2 or right.sum()<2:continue
                        scale=np.sqrt((v[left].var()+v[right].var())/2)
                        if scale<1e-9:
                            if abs(v[left].mean()-v[right].mean())<=1e-9:continue
                            scale=1e-8
                        fields.append({'field':key+':'+suffix,'before':float((v[left].mean()-v[right].mean())/scale),
                            'after':float((np.average(v[left],weights=weights[left])-np.average(v[right],weights=weights[right]))/scale)})
                previous=next(v for v in original['balance'] if v['role']==role and v['phase']==phase and v['scheme']==scheme)
                fields.sort(key=lambda v:-abs(v['after']))
                rows.append({'year':year,'role':role,'phase':phase,'scheme':scheme,'n':len(group),
                    'original_benchmark_max':previous['max_abs_smd_after'],'extended_max':abs(fields[0]['after']),
                    'top_fields':fields[:10],'all_fields':fields,'smd_passed':abs(fields[0]['after'])<=.1})
    report={'version':'decision_formal_balance_extension_v1','sources':sources,
        'reason':'16.6 inherited CORE/STATE/FULLCAT benchmark omitted added forecast inputs. This addendum includes all numeric/categorical action-propensity inputs and missingness on the same fixed evaluation rows/weights.',
        'benchmark_numeric':m.NUM,'benchmark_categorical':m.CAT,'rows':rows,
        'estimates_recomputed':False,'original_frozen_artifacts_changed':False,'formal_efficacy_passed':False}
    target=m.ROOT/'data/sample/petehub_pitcher_decision_balance_extension_v1.json'
    m.old.b.save_json(target,report)
    for row in rows:
        if row['year']==2024:print({k:v for k,v in row.items() if k not in ['all_fields','top_fields']})


if __name__=='__main__':main()
