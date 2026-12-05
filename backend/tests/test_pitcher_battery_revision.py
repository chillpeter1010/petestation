import copy
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.build_pitcher_battery_revision import replay_events, FIELDS, SCALES, OUT, old
from app.services.pitcher_battery_foundation import RecoveryState
import pandas as pd


class RevisionTests(unittest.TestCase):
    def row(self, aid='a', at=0):
        return dict(appearance_id=aid, entry_at=at, exit_at=at+100, age=30, role='RP',
                    capacity_units=35., capacity_source='role_prior', opening=100., exit=50.)

    def test_entry_invariant_to_future_dose(self):
        r=self.row()
        a=replay_events([r],[])[1.][0]
        b=replay_events([r],[dict(appearance_id='a',available_at=50)]*20)[1.][0]
        self.assertEqual(a['opening'],b['opening'])
        self.assertGreater(a['exit'],b['exit'])

    def test_unknown_retained_and_zero_outing_does_not_charge(self):
        r=self.row();r['opening']=None;r['exit']=None
        x=replay_events([r],[])[1.][0]
        self.assertIsNone(x['opening']);self.assertIsNone(x['exit'])
        a=replay_events([self.row()],[])[1.][0]
        self.assertEqual(a['exit_fast_debt'],0)

    def test_role_change_does_not_refill(self):
        a=self.row();b=self.row('b',200);b['role']='SP';b['capacity_units']=110
        out=replay_events([a,b],[dict(appearance_id='a',available_at=50)]*20)[1.]
        self.assertGreater(out[1]['opening_fast_debt'],19)
        self.assertLess(out[1]['opening'],100)

    def test_slower_recovery_retains_more_debt(self):
        a=self.row();b=self.row('b',86400)
        out=replay_events([a,b],[dict(appearance_id='a',available_at=50)]*20)
        self.assertGreater(out[.8][1]['opening'],out[1.25][1]['opening'])

    def test_forbidden_entry_inputs(self):
        self.assertFalse(set(FIELDS)&{'pitches','exit','target','game_pk','pitcher_id'})
        self.assertEqual(SCALES,[.8,1.,1.25])

    def test_scale_and_excess_debt(self):
        s=RecoveryState();s.consume('RP',80,35,'a')
        self.assertEqual(s.snapshot(35)['battery'],0)
        self.assertEqual(s.fast_units,80)
        s.advance(0);s.advance(86400)
        self.assertGreater(s.fast_units,0)

    def test_saved_labels_against_independent_past_only_reference(self):
        import duckdb
        c=duckdb.connect()
        for year in [2021,2024]:
            labels=pd.read_parquet(OUT/f'labels_{year}.parquet')
            apps=pd.read_parquet(old.OUT/f'appearances_{year}.parquet')
            ids=labels[labels.target.notna()].appearance_id.sort_values().head(2)
            for aid in ids:
                app=apps[apps.appearance_id.eq(aid)].iloc[0]
                pitches=c.execute('select * from read_parquet(?) where pitcher_id=?',[str(old.SOURCE/f'pitch_observations_{year}.parquet'),int(app.pitcher_id)]).fetchdf()
                future=pitches[pitches.appearance_id.eq(aid)].sort_values('appearance_pitch_position').head(10)
                residuals=[]
                for _,p in future.iterrows():
                    prior=pitches[pitches.available_at.lt(app.entry_at)&pitches.pitch_type.eq(p.pitch_type)&pitches.plus_model_id.eq(p.plus_model_id)&pitches.time_reliable&pitches.plus_train_cutoff.lt(pitches.prior_at)&pitches.research_stuff_plus.notna()]
                    if len(prior)>=20 and p.time_reliable and p.plus_train_cutoff<app.entry_at and pd.notna(p.research_stuff_plus):
                        self.assertGreater(p.available_at,app.entry_at)
                        residuals.append(p.research_stuff_plus-prior.research_stuff_plus.mean())
                saved=labels[labels.appearance_id.eq(aid)].iloc[0]
                self.assertEqual(len(residuals),saved.valid10)
                self.assertAlmostEqual(sum(residuals)/len(residuals),saved.target,places=8)

    def test_incomplete_or_unsupported_labels_remain_unknown(self):
        for year in old.YEARS:
            labels=pd.read_parquet(OUT/f'labels_{year}.parquet')
            missing=labels.physical10.lt(10)|labels.valid10.lt(8)|labels.physical10.isna()
            self.assertTrue(labels.loc[missing,'target'].isna().all())
            self.assertTrue(labels.loc[labels.target.notna(),'valid10'].ge(8).all())

if __name__=='__main__':unittest.main()
