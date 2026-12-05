import sys
from pathlib import Path
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_battery_clarification import decompose_probes,select_monitors
from app.services.pitcher_battery_integration import replay_probes
from tests.test_pitcher_battery_integration import app,pitch,probe

def attached(apps,pitches,probes):
    old={r['decision_id']:r for r in replay_probes(apps,pitches,probes)}
    return [dict(p,**{k:old[p['decision_id']][k] for k in ['battery_level','battery_known']}) for p in probes]

def test_decomposition_keeps_exact_original_and_future_invariance():
    apps=[app()];pitches=[pitch(10),pitch(30)];q=[probe(20)]
    a=decompose_probes(apps,pitches,attached(apps,pitches,q))[0]
    earlier=decompose_probes(apps,pitches[:1],attached(apps,pitches[:1],q))[0]
    assert a==earlier and a['ingame_fast_fraction']>0 and a['inherited_fast_fraction']==0

def test_cross_role_inherited_debt_and_current_load_are_separate():
    apps=[app(),app('b',200,300)];apps[1]['role']='SP';apps[1]['capacity_units']=110
    pitches=[pitch(10),pitch(220,aid='b')];q=[probe(230,aid='b')]
    row=decompose_probes(apps,pitches,attached(apps,pitches,q))[0]
    assert row['inherited_fast_fraction']>0 and row['ingame_fast_fraction']>0
    assert row['opening_level']<100

def test_unknown_not_zero():
    a=app();a['opening']=None
    q=[probe(20)]
    row=decompose_probes([a],[],attached([a],[],q))[0]
    assert row['opening_level'] is None and row['ingame_fast_fraction'] is None

def test_monitor_uses_only_past_counts_and_exact_ten_stride():
    f=pd.DataFrame(dict(decision_id=list('abcdefg'),appearance_id=['a']*5+['b']*2,anchor_at=range(7),load_prefix_pitches=[0,11,20,21,35,10,19]))
    chosen=f.loc[select_monitors(f),'decision_id'].tolist()
    assert chosen==['b','d','e','f']
    f['future_result']=[99]*7
    assert f.loc[select_monitors(f),'decision_id'].tolist()==chosen

def test_fast_monitor_selection_matches_legacy_group_iteration():
    rng=np.random.default_rng(197)
    f=pd.DataFrame(dict(decision_id=[str(i) for i in range(500)],appearance_id=rng.integers(0,12,500),anchor_at=np.arange(500),load_prefix_pitches=rng.integers(0,100,500)))
    keep=[]
    for _,g in f.sort_values(['anchor_at','decision_id']).groupby('appearance_id',sort=False):
        last=None
        for r in g.itertuples():
            if r.load_prefix_pitches>=10 and (last is None or r.load_prefix_pitches-last>=10):keep.append(r.decision_id);last=r.load_prefix_pitches
    assert set(f.loc[select_monitors(f),'decision_id'])==set(keep)

def test_saved_quality_labels_against_independent_entry_reference():
    import duckdb
    from scripts import build_pitcher_battery_clarification as b
    c=duckdb.connect()
    f=pd.read_parquet(b.OUT/'features_2024.parquet')
    apps=pd.read_parquet(b.prev.battery.OUT/'replay_1.0_2024.parquet').set_index('appearance_id')
    for role in ['SP','RP']:
        q=f[f.role.eq(role)&f.observed_stuff.eq(True)&f.observed_location.eq(True)].sort_values('decision_id').iloc[0]
        p=c.execute('select * from read_parquet(?) where pitcher_id=?',[str(b.prev.battery.old.SOURCE/'pitch_observations_2024.parquet'),int(q.outgoing_pitcher_id)]).fetchdf()
        entry=apps.loc[q.appearance_id,'entry_at']
        for target,column in [('stuff','research_stuff_plus'),('location','research_location_plus')]:
            vals=[]
            for lo,hi in [(q.load_prefix_pitches-9,q.load_prefix_pitches),(q.load_prefix_pitches+1,q.load_prefix_pitches+10)]:
                window=p[p.appearance_id.eq(q.appearance_id)&p.appearance_pitch_position.between(lo,hi)]
                assert len(window)==10
                residual=[]
                for row in window.itertuples():
                    prior=p[p.available_at.lt(entry)&p.time_reliable&p.plus_train_cutoff.lt(p.prior_at)&p.pitch_type.eq(row.pitch_type)&p.plus_model_id.eq(row.plus_model_id)&p[column].notna()]
                    if len(prior)>=20 and row.time_reliable and row.plus_train_cutoff<entry and pd.notna(getattr(row,column)):
                        residual.append(getattr(row,column)-prior[column].mean())
                assert len(residual)>=8
                vals.append(float(np.mean(residual)))
            assert abs(vals[0]-q['prior_'+target])<1e-8
            assert abs(vals[1]-q['future_'+target])<1e-8
            assert int(vals[1]-vals[0]<=-5)==q['y_'+target]
