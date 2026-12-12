import type {SimilarityParams,SimilarityPlayer} from '~/types/similarity'
export const similarityPath='/pitcher-similarity'
const member=<T extends string>(value:unknown,values:readonly T[],fallback:T):T=>values.includes(String(value) as T)?String(value) as T:fallback
const integer=(value:unknown,fallback:number|null)=>{const n=Number(value);return Number.isSafeInteger(n)&&n>0?n:fallback}
export function parseSimilarityQuery(q:Record<string,unknown>):SimilarityParams{
  const year=Number(q.year)
  return {year:[2021,2022,2023,2024,2025,2026].includes(year)?year:2026,pitcherId:integer(q.pitcher_id,null),candidateId:integer(q.candidate_id,null),
    featureSet:member(q.feature_set,['core','spin','pose','spin_pose'],'core'),matchMode:member(q.match_mode,['shape','named'],'shape'),handMode:member(q.hand_mode,['same','arm_side'],'same'),
    team:String(q.team||'All').slice(0,16),role:member(q.role,['All','SP','RP','Mixed'],'All'),search:String(q.search||'').slice(0,100),
    topN:[5,10,15,20,25,30].includes(Number(q.top_n))?Number(q.top_n):10,tab:member(q.tab,['search','subtypes'],'search'),
    subtype:String(q.subtype||'All').slice(0,80),subtypeHand:member(q.subtype_hand,['All','L','R'],'All'),subtypeTeam:String(q.subtype_team||'All').slice(0,16),
    subtypeSearch:String(q.subtype_search||'').slice(0,100),offset:Math.min(5000,Math.max(0,Number.isSafeInteger(Number(q.offset))?Number(q.offset):0))}
}
export function similarityQuery(p:SimilarityParams){return{year:String(p.year),pitcher_id:p.pitcherId?String(p.pitcherId):undefined,candidate_id:p.candidateId?String(p.candidateId):undefined,
  feature_set:p.featureSet,match_mode:p.matchMode,hand_mode:p.handMode,team:p.team,role:p.role,search:p.search||undefined,top_n:String(p.topN),tab:p.tab,
  subtype:p.subtype,subtype_hand:p.subtypeHand,subtype_team:p.subtypeTeam,subtype_search:p.subtypeSearch||undefined,offset:String(p.offset)}}
export function similarityPlayerLink(player:SimilarityPlayer,year:number){return{path:'/pitcher-personal',query:{year,pitcher_id:player.player_id,role:['SP','RP'].includes(player.role)?player.role:undefined}}}
export function similarityNumber(n:unknown,digits=1){return typeof n==='number'&&Number.isFinite(n)?n.toFixed(digits):'—'}
export function similarityReason(reason:string|null|undefined){if(!reason)return '';const [key,field]=reason.split(':');const reasons:Record<string,string>={
  below_player_core_threshold_or_unknown_hand:'投球樣本不足或手別缺值',different_throwing_hand:'不符合目前投球手別範圍',no_eligible_pitch_type:'沒有達門檻的球種',
  less_than_80_percent_qualified_arsenal_mass:'達門檻球路未涵蓋至少80%投球',missing:'特徵缺值',insufficient_support:'追蹤支持量不足',insufficient_joint_support:'共同追蹤支持量不足',
  unknown_or_conflicting_hand:'投球手別缺值或衝突',invalid_domain:'特徵數值不在有效範圍'};return reasons[key||'']?`${reasons[key||'']}${field?' · '+field:''}`:reason}
