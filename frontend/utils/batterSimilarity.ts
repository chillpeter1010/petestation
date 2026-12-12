import type {BatterSimilarityParams,BatterSimilarityPlayer} from '~/types/batterSimilarity'
export const batterSimilarityPath='/batters/lab/similarity'
export const batterSimilarityModes={discipline:'打擊紀律',contact:'擊球品質',trajectory:'擊球型態',direction:'拉打方向',bat_tracking:'揮棒追蹤',timing:'Timing對位',performance:'實際產出'}
const id=(v:unknown)=>Number.isSafeInteger(Number(v))&&Number(v)>0?Number(v):null
export function parseBatterSimilarityQuery(q:Record<string,unknown>):BatterSimilarityParams{
 const year=Number(q.year),minimum=Number(q.minimum_pa)
 return {year:[2021,2022,2023,2024,2025,2026].includes(year)?year:2026,batterId:id(q.batter_id),candidateId:id(q.candidate_id),
  mode:Object.hasOwn(batterSimilarityModes,String(q.mode))?String(q.mode) as BatterSimilarityParams['mode']:'discipline',minimumPA:Number.isInteger(minimum)&&minimum>=50&&minimum<=700?minimum:100,
  team:String(q.team||'All').slice(0,16),side:['All','L','R','S'].includes(String(q.side))?String(q.side):'All',search:String(q.search||'').slice(0,100),topN:[5,10,15,20,25,30].includes(Number(q.top_n))?Number(q.top_n):10}
}
export function batterSimilarityQuery(p:BatterSimilarityParams){return {year:String(p.year),batter_id:p.batterId?String(p.batterId):undefined,candidate_id:p.candidateId?String(p.candidateId):undefined,mode:p.mode,minimum_pa:String(p.minimumPA),team:p.team,side:p.side,search:p.search||undefined,top_n:String(p.topN)}}
export function batterSimilarityPlayerLink(player:Pick<BatterSimilarityPlayer,'player_id'>,year:number){return{path:'/batter-personal',query:{year,batter_id:player.player_id}}}
