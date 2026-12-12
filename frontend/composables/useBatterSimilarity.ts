import {onBeforeRouteLeave} from 'vue-router'
import type {BatterSimilarityOptions,BatterSimilaritySearch,BatterSimilarityComparison} from '~/types/batterSimilarity'
import {parseBatterSimilarityQuery,batterSimilarityQuery,batterSimilarityPath} from '~/utils/batterSimilarity'
import {researchError,exportResearch} from '~/types/researchModels'

export function useBatterSimilarity(){
 const api=useApi(),route=useRoute(),router=useRouter(),params=reactive(parseBatterSimilarityQuery(route.query))
 const directory=shallowRef<BatterSimilarityOptions|null>(null),result=shallowRef<BatterSimilaritySearch|null>(null),detail=shallowRef<BatterSimilarityComparison|null>(null)
 const pending=ref(false),detailPending=ref(false),error=ref(''),detailError=ref('')
 let started=false,active=true,generation=0,detailGeneration=0,controller:AbortController|undefined,detailController:AbortController|undefined
 const ownWrites=new Set<string>(),queryKey=(q:Record<string,unknown>)=>JSON.stringify(batterSimilarityQuery(parseBatterSimilarityQuery(q)))
 const selectedPlayer=computed(()=>directory.value?.players.find(p=>p.player_id===params.batterId)||null)
 const teams=computed(()=>[...new Set(directory.value?.players.flatMap(p=>p.teams)||[])].sort())
 const candidates=computed(()=>{const needle=params.search.toLowerCase();return(result.value?.candidates||[]).filter(p=>(params.team==='All'||p.teams.includes(params.team))&&(params.side==='All'||p.bat_side===params.side)&&(!needle||(p.name+' '+p.teams.join(' ')).toLowerCase().includes(needle)))})
 const scopeQuery=()=>({year:params.year,batter_id:params.batterId||undefined,mode:params.mode,minimum_pa:params.minimumPA})
 function scopeChanged(){params.candidateId=null}
 async function load(){
  if(!active)return
  const ticket=++generation;controller?.abort();detailController?.abort();++detailGeneration;const current=new AbortController();controller=current
  const year=params.year,minimum=params.minimumPA,query=scopeQuery();pending.value=true;error.value='';result.value=null;detail.value=null;detailError.value=''
  try{
   if(!Number.isInteger(minimum)||minimum<50||minimum>700)throw Error('Minimum PA須為50–700的整數。')
   if(directory.value?.year!==year||directory.value?.minimum_pa!==minimum){directory.value=null;const options=await api.batterSimilarityOptions(year,minimum,current.signal);if(!active||ticket!==generation)return;directory.value=options}
   if(!params.batterId){params.batterId=directory.value?.players.find(p=>p.available_modes?.includes(params.mode))?.player_id||null;if(!params.batterId)error.value='此年度／模式沒有可用打者，請換模式。';return}
   const data=await api.batterSimilaritySearch({...query,batter_id:params.batterId},current.signal)
   if(!active||ticket!==generation)return
   if(data.dataset_version!==directory.value?.dataset_version)throw Error('來源摘要已更新，請重新載入。')
   result.value=data;if(!params.candidateId)params.candidateId=data.candidates[0]?.player_id||null
  }catch(e){if(active&&ticket===generation&&!current.signal.aborted)error.value=researchError(e,e instanceof Error?e.message:'打者相似搜尋失敗。')}
  finally{if(ticket===generation)pending.value=false}
 }
 async function loadDetail(){
  const ticket=++detailGeneration;detailController?.abort();detail.value=null;detailError.value='';detailPending.value=false
  const ranked=result.value,id=params.candidateId;if(!active||ranked?.state!=='available'||!id)return
  if(!ranked.candidates.some(p=>p.player_id===id)){detailError.value='指定比較打者不在當前合格候選中；請從排名重新選擇。';return}
  const current=new AbortController();detailController=current;detailPending.value=true
  try{const data=await api.batterSimilarityComparison({year:ranked.year,batter_id:ranked.query_player.player_id,candidate_id:id,mode:ranked.mode,minimum_pa:ranked.minimum_pa,expected_version:ranked.result_version||undefined},current.signal)
   if(!active||ticket!==detailGeneration||data.result_version!==result.value?.result_version||data.candidate.player_id!==params.candidateId)return;detail.value=data
  }catch(e){if(active&&ticket===detailGeneration&&!current.signal.aborted)detailError.value=researchError(e,'打者差異明細載入失敗。')}
  finally{if(ticket===detailGeneration)detailPending.value=false}
 }
 watch(()=>[params.year,params.batterId,params.mode,params.minimumPA],()=>{if(started)void load()})
 watch(()=>[params.candidateId,result.value?.result_version],()=>{if(started)void loadDetail()},{flush:'post'})
 watch(()=>route.query,q=>{if(!active||route.path!==batterSimilarityPath)return;const key=queryKey(q);if(ownWrites.delete(key))return;Object.assign(params,parseBatterSimilarityQuery(q))},{flush:'sync'})
 watch(()=>Object.values(params),()=>{
  if(!active||!started||route.path!==batterSimilarityPath)return
  const query=batterSimilarityQuery(params),key=queryKey(query);if(key===queryKey(route.query))return
  ownWrites.add(key);if(ownWrites.size>20)ownWrites.delete(ownWrites.values().next().value!)
  void router.replace({path:batterSimilarityPath,query}).then(failure=>{if(failure)ownWrites.delete(key)}).catch(()=>ownWrites.delete(key))
 },{flush:'post'})
 function stop(){active=false;++generation;++detailGeneration;controller?.abort();detailController?.abort()}
 onBeforeRouteLeave(stop);onBeforeUnmount(stop);onMounted(()=>{started=true;void load()})
 function exportResult(){if(result.value)exportResearch({query:batterSimilarityQuery(params),result:result.value,comparison:detail.value},`batter-similarity-${params.year}-${params.batterId}.json`)}
 return reactive({params,directory,result,detail,pending,detailPending,error,detailError,selectedPlayer,teams,candidates,scopeChanged,load,loadDetail,exportResult})
}
