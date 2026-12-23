import {scoutKey,type ScoutRequest,type ScoutResponse} from '~/utils/pitchScout'

import { createReplayRequests } from '~/utils/replayRequests'

export function usePitchScout(request:ComputedRef<ScoutRequest|null>,next:ComputedRef<ScoutRequest|null>){
  const api=useApi(),data=shallowRef<ScoutResponse|null>(null),loading=ref(false),error=ref(false)
  const cache=createReplayRequests<ScoutRequest,ScoutResponse>(scoutKey,64,()=>120000)
  let current:AbortController|undefined, ahead:AbortController|undefined
  let version=0, timer:ReturnType<typeof setTimeout>|undefined
  async function load(force=false){
    const token=++version,p=request.value
    current?.abort()
    data.value=null
    loading.value=false
    error.value=false
    if(!p)return
    const cached=force?undefined:cache.peek(p)
    if(cached){data.value=cached;return}
    current=new AbortController()
    loading.value=true
    try{
      const result=await cache.load(p,api.pitchScout,force,current.signal)
      if(token===version)data.value=result
    }catch{if(token===version)error.value=true}
    finally{if(token===version)loading.value=false}
  }
  watch(()=>request.value?scoutKey(request.value):'',()=>void load(),{immediate:true,flush:'sync'})
  watch([()=>next.value?scoutKey(next.value):'',data],()=>{
    clearTimeout(timer)
    ahead?.abort()
    const p=next.value
    if(!p||!data.value||cache.peek(p))return
    timer=setTimeout(()=>{
      ahead=new AbortController()
      void cache.load(p,api.pitchScout,false,ahead.signal).catch(()=>{})
    },80)
  },{immediate:true})
  onBeforeUnmount(()=>{++version;clearTimeout(timer);current?.abort();ahead?.abort()})
  return {data,loading,error,retry:()=>load(true)}
}
