import { createReplayRequests } from './replayRequests'
import type { BatterZoneRatesResponse } from '~/types/api'

export type HeatmapRequest = {year:number;batterId:number;pitcherHand:'All'|'L'|'R'}
export const heatmapRequestKey=(p:HeatmapRequest)=>`${p.year}:${p.batterId}:${p.pitcherHand}`

// Component-scoped: foreground and one-ahead prefetch share the same request.
export function createBatterHeatmapCache<T=BatterZoneRatesResponse>(now=()=>Date.now(),ttl=(data:T)=>(data as {benchmark_status?:string}).benchmark_status==='ready'?120_000:5_000){
  return createReplayRequests<HeatmapRequest,T>(heatmapRequestKey, 32, ttl, now)
}
