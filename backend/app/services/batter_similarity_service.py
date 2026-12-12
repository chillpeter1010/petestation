"""D2 read-only, same-season batter profiles. No raw scan, downloads, training or fake splits."""
from collections import Counter
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from app.core.config import settings
from app.services.batter_similarity_contract import VERSION,MODES,GROUPS,fields,TRACKING
from app.services.batter_similarity_data import directory,signature,digest,finite
from app.services.similarity_service import SnapshotUnavailable
from app.services.similarity_profile_math import standardized_distance

DISTANCE_VERSION='batter_profile_distance_v1'

def inventory_key(year,root=None):
    if year not in range(2021,2027):raise ValueError('Supported years: 2021-2026')
    root=Path(root or settings.data_dir);path=directory(root)/f'{year}.json'
    if not path.exists():raise SnapshotUnavailable('該年度打者相似摘要尚未建立。')
    stat=path.stat();return str(path.resolve()),stat.st_mtime_ns,stat.st_size,json.dumps(signature(year,root),sort_keys=True)

@lru_cache(maxsize=3)
def read_inventory(key):
    path=Path(key[0]);data=json.loads(path.read_text(encoding='utf-8'))
    if data['source']!=json.loads(key[3]) or data['version']!=VERSION:raise SnapshotUnavailable('打者摘要來源已更新，需離線重建；請稍後重試。')
    if data['dataset_version']!=digest({k:v for k,v in data.items() if k!='dataset_version'}):raise SnapshotUnavailable('打者摘要內容校驗失敗。')
    ids=[r['player_id'] for r in data['rows']]
    if len(ids)!=len(set(ids)) or any(not isinstance(pid,int) or isinstance(pid,bool) or pid<=0 for pid in ids) or data['year']!=data['source']['year']:raise SnapshotUnavailable('打者摘要身份或年度契約不合。')
    stat=path.stat()
    if (stat.st_mtime_ns,stat.st_size)!=(key[1],key[2]):raise SnapshotUnavailable('打者摘要更新中，請重試。')
    return data

def eligibility(row,mode,minimum_pa):
    if row['pa']<minimum_pa:return '低於最低PA'
    for f in fields(mode):
        cell=row['values'].get(f['key'])
        if not cell or not finite(cell['value']):return f"缺欄位：{f['key']}"
        if cell['supported_n']<f['minimum_support']:return f"支持量不足：{f['key']}"
        if cell['coverage']<TRACKING-1e-8:return f"來源覆蓋不足80%：{f['key']}"
        if f['unit']=='%' and not -1e-8<=cell['value']<=100+1e-8:return f"比例範圍錯誤：{f['key']}"
    if MODES[mode]['kind']=='composition':
        for group in MODES[mode]['groups']:
            if abs(sum(row['values'][k]['value'] for k in GROUPS[group]['keys'])-100)>1e-5:return f'分布分母不一致：{group}'
    return None

@lru_cache(maxsize=24)
def _reference(key,mode,minimum_pa):
    snapshot=read_inventory(key);eligible=[];excluded={}
    for row in snapshot['rows']:
        reason=eligibility(row,mode,minimum_pa)
        if reason:excluded[row['player_id']]=reason
        else:eligible.append(row)
    defs=fields(mode);scales={};reason=None
    if len(eligible)<3:
        common=Counter(v for v in excluded.values() if v!='低於最低PA').most_common(1)
        reason='此年度／模式沒有至少3名完整且達支持門檻的打者。'+('主要原因：'+common[0][0] if common else '')
    else:
        for f in defs:
            values=np.array([r['values'][f['key']]['value'] for r in eligible]);center=float(values.mean());variation=float(values.std(ddof=1))
            if MODES[mode]['kind']=='scalar' and variation<1e-8:reason=f"參考欄位無變異：{f['key']}"
            scales[f['key']]=dict(center=center,empirical_scale=variation,scale=max(variation,f['scale_floor']) if f['scale_floor'] else None)
    reference=dict(version=DISTANCE_VERSION,mode=mode,kind=MODES[mode]['kind'],minimum_pa=minimum_pa,year=snapshot['year'],dataset_version=snapshot['dataset_version'],
        fields=defs,scales=scales,reference_n=len(eligible),family_weights={f['family']:1. for f in defs},
        formula='等權特徵家族的標準化平方差平均後開根號' if MODES[mode]['kind']=='scalar' else '每組含未知bucket的Hellinger平方距離，組間平均後開根號',
        code_sha256=hashlib.sha256(Path(__file__).read_bytes()+Path(__file__).with_name('similarity_profile_math.py').read_bytes()).hexdigest())
    reference['reference_id']=digest(reference)
    return dict(reference=reference,players={r['player_id']:r for r in eligible},excluded=excluded,exclusion_counts=dict(Counter(excluded.values())),unavailable=reason)

def player_view(row):return {k:row[k] for k in ['player_id','name','teams','bat_side','pa','pitches','bbe','source_through']}
def metadata(data):
    return dict(version=VERSION,algorithm_version=DISTANCE_VERSION,year=data['year'],dataset_version=data['dataset_version'],sources=data['sources'],
        source_through=max((r['source_through'] for r in data['rows']),default=None),
        score_semantics='100 × exp(−0.6 × distance)，未校準描述性轉換；非機率、能力PR或成績預測，不可跨模式比較分數。',
        thresholds=dict(minimum_pa_default=100,minimum_reference_n=3,tracking_fraction=TRACKING),
        warnings=['同年regular整季、每位球員一列，轉隊合併；不提供假日期／球種／左右投split。',
            '固定完整特徵資格，不對缺欄候選少算項；支持量與覆蓋率不當成能力分數。',
            'Minimum PA會改變參考母體；展示隊伍／打擊側／姓名不改變母體或原排名。',
            'Timing與Bat Tracking為官方摘要，各自保留支持樣本；fetch時間不等於資料截止日。',
            '型態／方向保留未知bucket，沒有把未知樣本刪掉再重縮到100%。',
            'Observed bat side依當季出賽站位；S代表本地觀測過兩側，不是生涯登錄身份。'])

@lru_cache(maxsize=12)
def _options(key,minimum_pa):
    data=read_inventory(key);modes=[];available={r['player_id']:[] for r in data['rows']}
    for mode,spec in MODES.items():
        pool=_reference(key,mode,minimum_pa)
        if not pool['unavailable']:
            for pid in pool['players']:available[pid].append(mode)
        modes.append(dict(key=mode,**spec,fields=fields(mode),eligible_count=len(pool['players']),available=not bool(pool['unavailable']),reason=pool['unavailable']))
    return {**metadata(data),'minimum_pa':minimum_pa,'modes':modes,'players':[{**player_view(r),'available_modes':available[r['player_id']]} for r in sorted(data['rows'],key=lambda r:(r['name'],r['player_id']))],
        'inventory':dict(registry_count=data['registry_count'],admitted_fields=len(data['admitted_fields']),field_coverage=data['coverage'],identity_audit=data['identity_audit'])}

def options(year,minimum_pa=100,root=None):return _options(inventory_key(year,root),minimum_pa)

def refresh_existing_snapshot(year,root=None):
    """Offline daily stage: rebuild only previously published years, including after optional-source failures."""
    from app.services.batter_similarity_data import build
    root=Path(root or settings.data_dir)
    if not (directory(root)/f'{year}.json').exists():return dict(status='skipped',year=year,reason='No published batter similarity snapshot')
    try:
        snapshot=read_inventory(inventory_key(year,root));rebuilt=False
    except (SnapshotUnavailable,ValueError,KeyError):
        snapshot=build(year,root);rebuilt=True
    return dict(status='current',year=year,rebuilt=rebuilt,dataset_version=snapshot['dataset_version'],rows=len(snapshot['rows']))

def distance_rows(query,candidate,reference):
    defs=reference['fields']
    q=np.array([query['values'][f['key']]['value'] for f in defs]);c=np.array([candidate['values'][f['key']]['value'] for f in defs]);families=[f['family'] for f in defs]
    if reference['kind']=='scalar':return float(standardized_distance(c-q,[reference['scales'][f['key']]['scale'] for f in defs],families,reference['family_weights']))
    squared=(np.sqrt(np.clip(q/100,0,1))-np.sqrt(np.clip(c/100,0,1)))**2/2
    unique=list(dict.fromkeys(families))
    return math.sqrt(sum(float(squared[[i for i,g in enumerate(families) if g==family]].sum()) for family in unique)/len(unique))

@lru_cache(maxsize=64)
def _ranking(key,batter_id,mode,minimum_pa):
    if mode not in MODES:raise ValueError('Unknown batter profile mode')
    data=read_inventory(key);query=next((r for r in data['rows'] if r['player_id']==batter_id),None)
    if query is None:raise KeyError('該年度沒有指定打者；保留原ID，請手動選擇。')
    pool=_reference(key,mode,minimum_pa);base={**metadata(data),'mode':mode,'kind':MODES[mode]['kind'],'minimum_pa':minimum_pa,'query_player':player_view(query),'reference':pool['reference'],'exclusions':pool['exclusion_counts']}
    reason=pool['unavailable'] or pool['excluded'].get(batter_id)
    if reason:return {**base,'state':'unavailable','reason':reason,'candidates':[],'result_version':None,'total_candidates':0}
    result_version=digest([data['dataset_version'],pool['reference']['reference_id'],batter_id,DISTANCE_VERSION]);candidates=[]
    for pid,row in pool['players'].items():
        if pid==batter_id:continue
        d=distance_rows(query,row,pool['reference'])
        candidates.append({**player_view(row),'distance':d,'score':100*math.exp(-.6*d),
            'minimum_support':min(row['values'][f['key']]['supported_n'] for f in fields(mode)),
            'coverage':min(row['values'][f['key']]['coverage'] for f in fields(mode))})
    candidates.sort(key=lambda r:(r['distance'],r['player_id']))
    for rank,row in enumerate(candidates,1):row['rank']=rank
    return {**base,'state':'available','reason':None,'candidates':candidates,'result_version':result_version,'total_candidates':len(candidates)}

def search(year,batter_id,mode='discipline',minimum_pa=100,root=None):return _ranking(inventory_key(year,root),batter_id,mode,minimum_pa)

def comparison(year,batter_id,candidate_id,mode='discipline',minimum_pa=100,expected_version=None,root=None):
    key=inventory_key(year,root);ranked=_ranking(key,batter_id,mode,minimum_pa)
    if expected_version and expected_version!=ranked['result_version']:raise SnapshotUnavailable('條件或資料已變更，請重新搜尋。')
    if ranked['state']!='available':raise ValueError(ranked['reason'])
    selected=next((r for r in ranked['candidates'] if r['player_id']==candidate_id),None)
    if selected is None:raise ValueError('比較對象不在當前完整候選中。')
    pool=_reference(key,mode,minimum_pa);q=pool['players'][batter_id];c=pool['players'][candidate_id];ref=pool['reference'];terms=[];families=set(f['family'] for f in ref['fields'])
    for f in ref['fields']:
        a=q['values'][f['key']];b=c['values'][f['key']];scale=ref['scales'][f['key']]['scale'];center=ref['scales'][f['key']]['center']
        squared=((b['value']-a['value'])/scale)**2 if scale else (math.sqrt(max(0.,min(1.,a['value']/100)))-math.sqrt(max(0.,min(1.,b['value']/100))))**2/2
        count=sum(x['family']==f['family'] for x in ref['fields']) if scale else 1
        terms.append({**f,'query':a['value'],'candidate':b['value'],'delta':b['value']-a['value'],'query_cell':a,'candidate_cell':b,
            'reference_center':center,'reference_scale':scale,'query_z':(a['value']-center)/scale if scale else None,'candidate_z':(b['value']-center)/scale if scale else None,
            'distance_squared_contribution':squared/count/len(families)})
    return {**{k:v for k,v in ranked.items() if k not in {'candidates','total_candidates','exclusions'}},'candidate':selected,'features':terms}
