"""Transparent Chinese descriptive tags from fixed-context league percentiles."""
from __future__ import annotations

import numpy as np
import pandas as pd

VERSION='batter_pr_tags_v1'
MIN_REFERENCE_SUPPORT=20
HIGH=80
LOW=20
METRICS={}


def metric(key,label,category,unit='%',kind='performance',direction='higher',high=None,low=None):
    METRICS[key]=dict(label=label,category=category,unit=unit,kind=kind,direction=direction,
        pr_note='PR高代表原值較多，無好壞順序' if kind=='tendency' else 'PR高代表原值較低' if direction=='lower' else 'PR高代表原值較高',
        high=high or label+'偏高',low=low or label+'偏低')


metric('avg_bat_speed','棒速','棒速','mph',high='高棒速',low='棒速偏低')
for key,label in [('avg_ev','平均擊球初速'),('ev90','擊球初速第90百分位'),('max_ev','最高擊球初速')]:
    metric(key,label,'擊球初速','mph')
metric('hard_hit_pct','強勁擊球率','擊球初速',high='強勁擊球比例高',low='強勁擊球比例低')
metric('barrel_pct','理想擊球率','擊球初速',high='理想擊球比例高',low='理想擊球比例低')
metric('contact_pct','觸球率','觸球',high='高觸球',low='觸球比例偏低')
metric('whiff_pct','揮空率','觸球',direction='lower',high='揮空偏少',low='揮空偏多')
metric('k_pct','三振率','成績',direction='lower',high='三振偏少',low='三振偏多')
metric('bb_pct','保送率','成績',high='保送比例高',low='保送比例低')
for key,label in [('avg','打擊率'),('obp','上壘率'),('slg','長打率'),('ops','上壘加長打率'),('iso','純長打率'),('woba','加權上壘率')]:
    metric(key,label,'成績','rate')
metric('sweet_spot_pct','甜蜜擊球角度比例','擊球角度',high='甜蜜擊球角度比例高',low='甜蜜擊球角度比例低')
metric('avg_la','平均擊球仰角','擊球角度','deg','tendency')
for key,label,high,low in [
    ('swing_pct','出棒率','出棒積極','出棒偏少'),
    ('zone_swing_pct','好球帶內出棒率','好球帶內積極出棒','好球帶內出棒偏少'),
    ('chase_pct','好球帶外出棒率','好球帶外追打偏多','好球帶外追打偏少'),
    ('first_pitch_swing_pct','首球出棒率','首球積極','首球觀望'),
    ('foul_continue_pct','界外延續比例','界外延續比例高','界外延續比例低')]:
    metric(key,label,'出棒習慣',kind='tendency',high=high,low=low)
for key,label in [('gb_pct','滾地球'),('fb_pct','飛球'),('ld_pct','平飛球'),('pu_pct','內野高飛球'),('air_pct','空中球')]:
    metric(key,label+'比例','擊球型態',kind='tendency',high=label+'傾向',low=label+'比例偏少')
for key,label in [('pull_pct','拉打'),('straight_pct','中間方向'),('oppo_pct','反方向')]:
    metric(key,label+'比例','擊球方向',kind='tendency',high=label+'傾向',low=label+'比例偏少')
for direction,label in [('pull','拉打'),('straight','中間方向'),('oppo','反方向')]:
    for typ,zh in [('gb','滾地球'),('air','空中球')]:
        metric(direction+'_'+typ+'_pct',label+zh+'比例','方向×型態',kind='tendency',high=label+zh+'偏多',low=label+zh+'偏少')
TIMING={
    'tied_up_pct':('tied_up_percent','水平擊球點擠壓比例','水平擊球點偏擠壓','tendency'),
    'centered_pct':('centered_percent','水平擊球點居中比例','水平擊球點居中比例高','performance'),
    'flail_pct':('flailed_percent','水平擊球點外側比例','水平擊球點偏外側','tendency'),
    'over_pct':('over_percent','垂直擊球點偏上比例','垂直擊球點偏上','tendency'),
    'lined_up_pct':('lined_up_percent','垂直擊球點對準比例','垂直擊球點對準比例高','performance'),
    'under_pct':('under_percent','垂直擊球點偏下比例','垂直擊球點偏下','tendency'),
    'early_pct':('early_percent','出棒偏早比例','出棒時機偏早','tendency'),
    'on_time_pct':('on_time_percent','出棒準時比例','出棒準時比例高','performance'),
    'late_pct':('late_percent','出棒偏晚比例','出棒時機偏晚','tendency'),
}
for key,(_,label,tag,kind) in TIMING.items():metric(key,label,'擊球點與時機',kind=kind,high=tag)


def percentiles(values,reference,direction='higher'):
    """Matches shared leaderboard average-tie endpoint ranks; interpolates observations outside reference."""
    reference=np.asarray(reference,float);reference=np.sort(reference[np.isfinite(reference)])
    values=np.asarray(values,float);result=np.full(values.shape,np.nan)
    valid=np.isfinite(values)
    if not len(reference):return result
    if len(reference)==1:result[valid]=50.;return result
    unique,starts,counts=np.unique(reference,return_index=True,return_counts=True)
    ranks=(starts+(counts-1)/2)/(len(reference)-1)*100
    result[valid]=np.interp(values[valid],unique,ranks,left=0,right=100)
    return 100-result if direction=='lower' else result


def attach_percentiles(cells:pd.DataFrame):
    result=cells.copy();result['pr']=np.nan;result['reference_n']=0;result['reference_member']=False
    for (_,key),g in result.groupby(['context','metric'],sort=False):
        valid=g['value'].notna()&np.isfinite(g['value'])&(g['n']>0)
        reference=valid&(g['n']>=MIN_REFERENCE_SUPPORT)
        if g['player_id'].duplicated().any():raise ValueError('Duplicate player/context/metric')
        ranked=percentiles(g['value'].to_numpy(float),g.loc[reference,'value'].to_numpy(float),METRICS[key]['direction'])
        ranked[~valid.to_numpy()]=np.nan
        result.loc[g.index,'pr']=ranked
        result.loc[g.index,'reference_n']=int(reference.sum())
        result.loc[g.index,'reference_member']=reference
    result['status']=np.where(result['value'].isna()|result['n'].le(0),'missing',
        np.where(result['pr'].isna(),'no_reference',np.where(result['reference_member'],'reference','small_sample_observation')))
    return result


def label_cells(cells):
    labels=[]
    for r in cells.to_dict('records'):
        pr=r['pr'];definition=METRICS[r['metric']]
        if pr is None or not np.isfinite(pr):continue
        level='high' if pr>=HIGH else 'low' if pr<=LOW else None
        if level is None:continue
        labels.append(dict(player_id=int(r['player_id']),context=r['context'],metric=r['metric'],
            label=definition[level],category=definition['category'],pr=float(pr),value=float(r['value']),n=int(r['n']),
            reference_n=int(r['reference_n']),status=r['status'],kind=definition['kind'],
            provisional=r['status']!='reference' or r['reference_n']<30))
    return labels
