from datetime import date

import pandas as pd
import pytest

from app.services.batter_report_metrics import (
    CATALOG, calculate_metrics, metric_comparison, prepare_rows, select_insights,
)
from app.services.batter_report_service import _scope, _totals, period_windows, support_matrix


def test_week_month_and_reference_share_the_historical_cutoff():
    first, through = date(2026,3,25), date(2026,9,27)
    current, reference = period_windows('week',date(2026,6,14),through,'season_through',first)
    assert (current['start'], current['end_exclusive']) == ('2026-06-08','2026-06-15')
    assert reference['end_exclusive'] == '2026-06-15'
    current, reference = period_windows('month',date(2026,9,21),through,'previous_period',first)
    assert current['end_exclusive']=='2026-10-01' and not current['complete']
    assert current['observed_end_exclusive']=='2026-09-28'
    assert (reference['start'],reference['end_exclusive'])==('2026-08-01','2026-09-01')
    current, _ = period_windows('month',None,through,'season_before',first)
    assert current['start']=='2026-08-01' and current['complete']


def sample_rows():
    common = dict(batter=11,game_date='2026-06-12',at_bat_number=1,stand='R',p_throws='R',
                  balls=0,strikes=0,plate_x=0.,plate_z=2.,sz_top=3.5,sz_bot=1.5,
                  batter_team='PIT',batted_direction=None)
    return pd.DataFrame([
        dict(common,game_pk=99,pitch_number=1,pitch_type='FF',description='foul',events='',bat_speed=72.),
        dict(common,game_pk=99,pitch_number=2,pitch_type='CH',description='hit_into_play',events='single',
             woba_value=.9,woba_denom=1,launch_speed=97.,launch_angle=20.,bb_type='line_drive',
             launch_speed_angle=5,estimated_woba_using_speedangle=.72,batted_direction='Pull'),
        dict(common,game_pk=100,pitch_number=1,pitch_type='FF',description='called_strike',events='strikeout',
             woba_value=0.,woba_denom=1,batter_team='AZ'),
        dict(common,game_pk=101,pitch_number=1,pitch_type='FF',description='called_strike',events='strikeout',
             game_date='2026-06-20',woba_value=0.,woba_denom=1),
    ])


def test_complete_pa_before_filter_doubleheader_teams_and_evidence():
    rows = prepare_rows(sample_rows())
    window,_ = period_windows('week',date(2026,6,12),date(2026,9,27),'season_through',date(2026,3,25))
    current = _scope(rows,window,'All','all','all')
    assert _totals(current)==dict(pitches=3,games=2,pa=2,swings=2,bbe=1,unlocated=0)
    assert set(current.batter_team)=={'PIT','AZ'}
    fastballs = _scope(rows,window,'All','fastball','all')
    assert _totals(fastballs)['pa']==1
    assert fastballs.loc[fastballs.terminal,'selected_key'].tolist()==['100-1-1']
    metrics,evidence = calculate_metrics(current)
    assert metrics['avg']['value']==.5
    assert metrics['woba']['value']==pytest.approx(.45)
    assert metrics['pull_air_pct']['value']==100.
    assert current.loc[evidence['avg_bat_speed'],'selected_key'].tolist()==['99-1-1']
    assert metrics['babip']['value']==1
    assert metrics['csw_pct']['value']==pytest.approx(100/3)
    assert metrics['in_play_per_swing_pct']['value']==50
    assert metrics['xwoba_contact']['value']==.72
    assert metrics['weak_contact_pct']['value']==0
    with pytest.raises(ValueError):
        prepare_rows(pd.concat([sample_rows(),sample_rows().iloc[:1]]))


def test_missing_woba_and_observations_use_matching_denominators():
    raw = sample_rows()
    raw.loc[1,'woba_denom']=None
    raw['launch_angle'] = raw.launch_angle.astype('Float64')
    rows = prepare_rows(raw)
    measures,evidence = calculate_metrics(rows)
    assert measures['woba']['value'] is None and measures['woba']['n']==2
    assert measures['chase_pct']['value'] is None
    cmp = metric_comparison(measures,measures)
    assert cmp['woba']['delta'] is None
    assert cmp['avg_bat_speed']['delta']==0
    assert select_insights(cmp,rows,measures,evidence,False)==[]
    empty,_ = calculate_metrics(rows.iloc[:0])
    assert all(metric['value'] is None for metric in empty.values())
    assert len(CATALOG)==48 and len({x.key for x in CATALOG})==48
    support = {r['key']:r['status'] for r in support_matrix(set(),{},False)}
    assert support['pull_pct']==support['avg_bat_speed']==support['xwoba_contact']=='unsupported'
    assert not {'on_time_pct','squared_up_pct'} & support.keys()


def test_insight_percent_change_and_interchangeable_contact_metrics():
    def sample(whiffs):
        return prepare_rows(pd.DataFrame([
            dict(game_pk=game,at_bat_number=1,pitch_number=i+1,game_date='2026-06-10',batter=1,
                 description='swinging_strike' if i<whiffs else 'foul',events='',p_throws='R',
                 plate_x=0,plate_z=2,sz_bot=1.5,sz_top=3.5,batted_direction=None)
            for game in range(1,3) for i in range(20)
        ]))
    present,prior = sample(5),sample(10)
    metrics,evidence = calculate_metrics(present)
    reference,_ = calculate_metrics(prior)
    cmp = metric_comparison(metrics,reference)
    assert cmp['whiff_pct']['delta']==-25
    assert cmp['whiff_pct']['relative_change_pct']==-50
    assert cmp['csw_pct']['delta']==cmp['swstr_pct']['delta']==-25
    insights = select_insights(cmp,present,reference,evidence,True)
    assert len(insights)==1 and len(insights[0]['pitch_keys'])==40
    assert insights[0]['independent_reference_n']==40
    assert insights[0]['mix_caveat']
    ref_small = {k:{**v,'n':0} for k,v in reference.items()}
    assert select_insights(cmp,present,ref_small,evidence,False)==[]
