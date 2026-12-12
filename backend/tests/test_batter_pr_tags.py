import numpy as np
import pandas as pd

from app.services.batter_pr_tag_service import attach_percentiles,label_cells,percentiles


def test_shared_tie_endpoint_percentiles_and_lower_direction():
    assert np.allclose(percentiles([1,1,3],[1,1,3]),[25,25,100])
    assert np.allclose(percentiles([1,1,3],[1,1,3],'lower'),[75,75,0])
    assert np.allclose(percentiles([7],[7]),[50])
    assert np.isnan(percentiles([7],[])[0])


def test_fixed_context_reference_small_observation_and_missing_support():
    rows=[dict(player_id=i,context='All_all',metric='contact_pct',value=v,n=100) for i,v in enumerate([50.,60.,70.])]
    base=attach_percentiles(pd.DataFrame(rows))
    rows += [dict(player_id=9,context='All_all',metric='contact_pct',value=100.,n=5),
             dict(player_id=10,context='All_all',metric='contact_pct',value=100.,n=0),
             dict(player_id=11,context='All_all',metric='contact_pct',value=None,n=20),
             dict(player_id=0,context='L_all',metric='contact_pct',value=100.,n=20)]
    result=attach_percentiles(pd.DataFrame(rows))
    assert np.allclose(base.pr,result.iloc[:3].pr)
    low=result[result.player_id==9].iloc[0]
    assert low.pr==100 and low.status=='small_sample_observation' and low.reference_n==3
    assert result.loc[result.player_id.isin([10,11]),'pr'].isna().all()
    assert result.loc[result.context=='L_all','pr'].iloc[0]==50


def test_tendency_high_means_more_not_better_and_low_n_stays_provisional():
    frame=pd.DataFrame([dict(player_id=i,context='All_all',metric='chase_pct',value=v,n=100) for i,v in enumerate([10.,20.,30.])])
    ranked=attach_percentiles(frame)
    tags=label_cells(ranked)
    assert next(r for r in tags if r['player_id']==2)['label']=='好球帶外追打偏多'
    assert next(r for r in tags if r['player_id']==0)['label']=='好球帶外追打偏少'
    assert all(r['kind']=='tendency' for r in tags)
    assert all(r['provisional'] for r in tags) # tiny reference remains disclosed
