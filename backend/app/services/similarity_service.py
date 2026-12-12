"""B1-B4 local-snapshot search. GET never aggregates raw pitches or trains."""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import time

from app.core.config import settings
from app.services.similarity_data import signature
from app.services.similarity_core import compare_vectors, _features, _vector, IneligibleVector
from app.services.similarity_matching import FEATURE_SETS, MATCH_VERSION, GAP_COST, MIN_RETAINED_MASS, prepare_pool, match_arsenals
from app.services.similarity_subtypes import classify, DESCRIPTIONS, VERSION as SUBTYPE_VERSION

class SnapshotUnavailable(RuntimeError):pass

def _hash(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()

def inventory_key(year,root=None):
    if year not in range(2021,2027):raise ValueError('Supported years: 2021-2026')
    root=Path(root or settings.data_dir);path=root/f'research/player_similarity_v1/inventory/{year}.json'
    if not path.exists():raise SnapshotUnavailable('年度研究摘要尚未建立，請稍後重試。')
    stat=path.stat()
    return (str(path.resolve()),stat.st_mtime_ns,stat.st_size,json.dumps(signature(year,root),sort_keys=True))

@lru_cache(maxsize=3)
def read_inventory(key):
    path=Path(key[0]);snapshot=json.loads(path.read_text(encoding='utf-8'))
    if snapshot['source']!=json.loads(key[3]):raise SnapshotUnavailable('年度研究摘要需要更新，請稍後重試。')
    if snapshot['dataset_version']!=_hash({k:v for k,v in snapshot.items() if k!='dataset_version'}):raise SnapshotUnavailable('研究摘要校驗失敗，請稍後重試。')
    stat=path.stat()
    if (stat.st_mtime_ns,stat.st_size)!=(key[1],key[2]):raise SnapshotUnavailable('研究摘要更新中，請重試。')
    return snapshot

def player_view(p):
    return {**{k:p[k] for k in ['player_id','name','latest_team','hand','role','games','starts','pitches','core_n','source_through','eligible_core']},'teams':p.get('teams') or []}

def profile_view(row):
    keys=['player_id','pitch_type','pitch_name','pitch_count','core_n','usage_pct','hb_in','ivb_in','velocity','rpm',
        'spin_direction','observed_direction','direction_deviation','arm_angle','extension','arm_side_hb_in',
        'hand','source_through','spin_joint_n','pose_joint_n']
    return {**{k:row.get(k) for k in keys},'subtype':classify(row),
        'supports':{k:row.get(k) for k in row if k.endswith('_n')},'ml_active_spin':None,
        'subtype_version':SUBTYPE_VERSION}

def metadata(snapshot):
    return dict(year=snapshot['year'],dataset_version=snapshot['dataset_version'],algorithm_version=MATCH_VERSION,
        source_through=max((p['source_through'] for p in snapshot['players']),default=None),thresholds=snapshot['thresholds'],
        score_semantics='自訂距離轉換分數，非相似機率或能力PR。',
        warnings=['同年regular season，轉隊合併；隊伍為展示篩選。資料是事後修訂本地快照。',
            '同模式使用固定特徵；缺特徵候選整組排除，不減少計分項目。',
            '少量／未追蹤球路保留未配對成本；分數不是成績好壞。',
            'ML Active Spin尚未准入；官方Active Spin彙總未代入模型估計。',
            '角色沿Personal的GS/G > 30%為SP；Mixed為同季曾先發也曾後援，屬重疊子集。'])

@lru_cache(maxsize=3)
def _options(key):
    snapshot=read_inventory(key);groups={}
    for row in snapshot['profiles']:
        if row['eligible_core']:groups.setdefault(row['player_id'],[]).append(row)
    players=[]
    for p in sorted(snapshot['players'],key=lambda p:(p['name'],p['player_id'])):
        profiles=groups.get(p['player_id'],[]);available=[]
        if p['eligible_core'] and sum(r['usage_pct']/100 for r in profiles)>=MIN_RETAINED_MASS-1e-10:
            for name,spec in FEATURE_SETS.items():
                try:
                    for row in profiles:_vector(row,_features(spec['keys']),'same',p['hand'],20,.8)
                except IneligibleVector:continue
                available.append(name)
        players.append({**player_view(p),'feature_sets':available,'pitch_types':[r['pitch_type'] for r in profiles]})
    return {**metadata(snapshot),'players':players,'feature_sets':[
        dict(key=k,label=v['label'],keys=list(v['keys']),available=any(k in p['feature_sets'] for p in players),reason=None) for k,v in FEATURE_SETS.items()
    ]+[dict(key='ml_spin',label='ML Active Spin（未開放）',keys=[],available=False,reason='缺可重現的既有模型產物；不以官方彙總替代。')],
        'subtypes':[dict(key=k,label=k,description=v) for k,v in DESCRIPTIONS.items()],
        'matching_modes':[dict(key='shape',label='最佳球形配對'),dict(key='named',label='同球種配對')],
        'gap_cost':GAP_COST,'minimum_retained_mass':MIN_RETAINED_MASS}

def get_options(year,root=None):return _options(inventory_key(year,root))

@lru_cache(maxsize=16)
def _pool(key,feature_set,hand_mode,hand):
    return prepare_pool(read_inventory(key),feature_set,hand_mode,hand)

@lru_cache(maxsize=40)
def _ranking(key,pitcher_id,feature_set,match_mode,hand_mode):
    start=time.perf_counter();snapshot=read_inventory(key)
    player=next((p for p in snapshot['players'] if p['player_id']==pitcher_id),None)
    if player is None:raise KeyError('該年度找不到指定投手，請重新選擇球員。')
    base={**metadata(snapshot),'query_player':player_view(player),'feature_set':feature_set,'match_mode':match_mode,'hand_mode':hand_mode}
    if player['hand'] not in {'L','R'}:return {**base,'state':'unavailable','reason':'指定投手缺可靠投球手別。','candidates':[],'exclusions':{},'reference':None,'result_version':None}
    try:pool=_pool(key,feature_set,hand_mode,player['hand'])
    except ValueError as error:return {**base,'state':'unavailable','reason':str(error),'candidates':[],'exclusions':{},'reference':None,'result_version':None}
    q=pool['players'].get(pitcher_id)
    if q is None:return {**base,'state':'unavailable','reason':pool['excluded'].get(pitcher_id,'資料不足'),'candidates':[],
        'exclusions':pool['exclusion_counts'],'reference':None,'result_version':None}
    candidates=[]
    for candidate_id,candidate in pool['players'].items():
        if candidate_id==pitcher_id:continue
        match=match_arsenals(q,candidate,pool['reference'],match_mode)
        candidates.append({**player_view(candidate['player']),**{k:match[k] for k in ['score','distance','query_coverage','candidate_coverage','shared_mass','decomposition']},
            'matched_pairs':len(match['pairs']),'unmatched_query_types':[q['profiles'][i]['pitch_type'] for i in match['unmatched_query']],
            'unmatched_candidate_types':[candidate['profiles'][i]['pitch_type'] for i in match['unmatched_candidate']]})
    candidates.sort(key=lambda p:(p['distance'],p['player_id']))
    for rank,row in enumerate(candidates,1):row['rank']=rank
    reference={k:pool['reference'][k] for k in ['reference_id','reference_n','keys','family_weights','scales','weighting','excluded']}
    version=_hash([snapshot['dataset_version'],MATCH_VERSION,reference['reference_id'],feature_set,match_mode,hand_mode,pitcher_id,GAP_COST])
    return {**base,'state':'available','reason':None,'candidates':candidates,'exclusions':pool['exclusion_counts'],
        'reference':reference,'result_version':version,'compute_ms':1000*(time.perf_counter()-start)}

def search(year,pitcher_id,feature_set='core',match_mode='shape',hand_mode='same',*,limit=30,team='All',role='All',find='',root=None):
    if feature_set not in FEATURE_SETS or match_mode not in {'named','shape'} or hand_mode not in {'same','arm_side'}:raise ValueError('Unsupported similarity mode')
    ranked=_ranking(inventory_key(year,root),pitcher_id,feature_set,match_mode,hand_mode)
    needle=find.strip().casefold()
    rows=[p for p in ranked['candidates'] if (team=='All' or team in p['teams']) and
        (role=='All' or role==p['role'] or role=='Mixed' and 0<p['starts']<p['games']) and
        (not needle or needle in (p['name']+' '+' '.join(p['teams'])).casefold())]
    return {**ranked,'candidates':rows[:limit],'total_candidates':len(ranked['candidates']),'display_count':len(rows),
        'display_filters':dict(team=team,role=role,search=find),'limit':limit}

def comparison(year,pitcher_id,candidate_id,feature_set='core',match_mode='shape',hand_mode='same',*,expected_version=None,root=None):
    key=inventory_key(year,root);ranked=_ranking(key,pitcher_id,feature_set,match_mode,hand_mode)
    if expected_version and expected_version!=ranked['result_version']:raise SnapshotUnavailable('搜尋條件或資料已變更，請重新搜尋。')
    if ranked['state']!='available':raise ValueError(ranked['reason'])
    selected=next((r for r in ranked['candidates'] if r['player_id']==candidate_id),None)
    if selected is None:raise ValueError('指定比較投手不在目前合格候選中。')
    pool=_pool(key,feature_set,hand_mode,ranked['query_player']['hand']);q=pool['players'][pitcher_id];c=pool['players'][candidate_id]
    match=match_arsenals(q,c,pool['reference'],match_mode)
    pairs=[]
    for item in match['pairs']:
        a=q['profiles'][item['query_index']];b=c['profiles'][item['candidate_index']]
        explanation=compare_vectors(a,b,pool['reference'],dataset_version=ranked['dataset_version'])
        pairs.append({**item,'query_pitch':a['pitch_type'],'candidate_pitch':b['pitch_type'],'features':explanation['feature_terms'],'family_squared':explanation['family_squared']})
    return {**metadata(read_inventory(key)),'result_version':ranked['result_version'],'query_player':ranked['query_player'],
        'candidate':selected,'feature_set':feature_set,'match_mode':match_mode,'hand_mode':hand_mode,
        'query_profiles':[profile_view(r) for r in q['profiles']],'candidate_profiles':[profile_view(r) for r in c['profiles']],
        'matching':{**match,'pairs':pairs},'reference':ranked['reference']}

def subtypes(year,subtype='All',hand='All',team='All',find='',offset=0,limit=100,root=None):
    snapshot=read_inventory(inventory_key(year,root));players={p['player_id']:p for p in snapshot['players']};rows=[]
    for p in snapshot['profiles']:
        if not p['eligible_core']:continue
        player=players[p['player_id']];label=classify(p)
        if subtype!='All' and label!=subtype:continue
        if hand!='All' and player['hand']!=hand:continue
        if team!='All' and team not in (player['teams'] or []):continue
        if find.strip().casefold() not in (player['name']+' '+' '.join(player['teams'] or [])).casefold():continue
        rows.append({**player_view(player),**profile_view(p)})
    rows.sort(key=lambda p:(p['subtype'],p['name'],p['pitch_type']))
    return {**metadata(snapshot),'subtype_version':SUBTYPE_VERSION,'total':len(rows),'offset':offset,'limit':limit,'rows':rows[offset:offset+limit],
        'descriptions':DESCRIPTIONS,'notice':'規則描述不代表能力或人體機制。Hard/Depth Slider未判定Gyro；缺ML Active Spin不補造Gyro分類。'}
