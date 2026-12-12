import {onBeforeRouteLeave} from 'vue-router'
import type {SimilarityOptions,SimilaritySearch,SimilarityComparison,SimilaritySubtypeResponse} from '~/types/similarity'
import {parseSimilarityQuery,similarityQuery,similarityPath} from '~/utils/similarity'
import {researchError,exportResearch} from '~/types/researchModels'

export function useSimilarityWorkspace(){
  const api=useApi(),route=useRoute(),router=useRouter(),params=reactive(parseSimilarityQuery(route.query))
  const directory=shallowRef<SimilarityOptions|null>(null),result=shallowRef<SimilaritySearch|null>(null),detail=shallowRef<SimilarityComparison|null>(null),subtypes=shallowRef<SimilaritySubtypeResponse|null>(null)
  const pending=ref(false),detailPending=ref(false),subtypePending=ref(false),error=ref(''),detailError=ref(''),subtypeError=ref('')
  let started=false,active=true,scopeGeneration=0,detailGeneration=0,subtypeGeneration=0
  let scopeController:AbortController|undefined,detailController:AbortController|undefined,subtypeController:AbortController|undefined,subtypeTimer:ReturnType<typeof setTimeout>|undefined
  const ownWrites=new Set<string>(),queryKey=(q:Record<string,unknown>)=>JSON.stringify(similarityQuery(parseSimilarityQuery(q)))
  const teams=computed(()=>[...new Set(directory.value?.players.flatMap(p=>p.teams)||[])].sort())
  const visibleCandidates=computed(()=>{const needle=params.search.toLowerCase();return(result.value?.candidates||[]).filter(p=>
    (params.team==='All'||p.teams.includes(params.team))&&(params.role==='All'||p.role===params.role||params.role==='Mixed'&&p.starts>0&&p.starts<p.games)&&
    (!needle||(p.name+' '+p.teams.join(' ')).toLowerCase().includes(needle)))})
  const selectedPlayer=computed(()=>directory.value?.players.find(p=>p.player_id===params.pitcherId)||null)
  const scopeQuery=()=>({year:params.year,pitcher_id:params.pitcherId||undefined,feature_set:params.featureSet,match_mode:params.matchMode,hand_mode:params.handMode})
  function scopeChanged(){params.candidateId=null}
  function selectCandidate(id:number){params.candidateId=id}
  async function loadScope(){
    if(!active)return
    const ticket=++scopeGeneration;scopeController?.abort();detailController?.abort();++detailGeneration
    const controller=new AbortController();scopeController=controller;const year=params.year;const query=scopeQuery()
    pending.value=true;error.value='';result.value=null;detail.value=null;detailError.value=''
    try{
      if(directory.value?.year!==year){directory.value=null;const options=await api.similarityOptions(year,controller.signal);if(ticket!==scopeGeneration||!active)return;directory.value=options}
      if(!params.pitcherId){params.pitcherId=directory.value?.players.find(p=>p.feature_sets?.includes('core'))?.player_id||null;if(!params.pitcherId)error.value='該年度沒有合格投手。';return}
      const data=await api.similaritySearch({...query,pitcher_id:params.pitcherId,limit:1000},controller.signal)
      if(ticket!==scopeGeneration||!active)return
      if(data.dataset_version!==directory.value?.dataset_version)throw new Error('研究資料已更新，請重新載入。')
      result.value=data
      if(!params.candidateId)params.candidateId=data.candidates[0]?.player_id||null
    }catch(e){if(ticket===scopeGeneration&&!controller.signal.aborted&&active)error.value=researchError(e,e instanceof Error?e.message:'相似投手搜尋失敗。')}
    finally{if(ticket===scopeGeneration)pending.value=false}
  }
  async function loadDetail(){
    const ticket=++detailGeneration;detailController?.abort();detail.value=null;detailError.value='';detailPending.value=false
    const current=result.value,id=params.candidateId
    if(!active||!id||current?.state!=='available')return
    if(!current.candidates.some(p=>p.player_id===id)){detailError.value='指定比較投手不符合目前模式，請從排名重新選擇。';return}
    const controller=new AbortController();detailController=controller;detailPending.value=true
    try{
      const data=await api.similarityComparison({year:current.year,pitcher_id:current.query_player.player_id,candidate_id:id,
        feature_set:current.feature_set,match_mode:current.match_mode,hand_mode:current.hand_mode,expected_version:current.result_version||undefined},controller.signal)
      if(ticket!==detailGeneration||!active)return
      if(data.result_version!==result.value?.result_version||data.candidate.player_id!==params.candidateId)return
      detail.value=data
    }catch(e){if(ticket===detailGeneration&&!controller.signal.aborted&&active)detailError.value=researchError(e,'投手比較載入失敗。')}
    finally{if(ticket===detailGeneration)detailPending.value=false}
  }
  async function loadSubtypes(){
    const ticket=++subtypeGeneration;subtypeController?.abort();subtypes.value=null;subtypeError.value='';subtypePending.value=false
    if(!active||params.tab!=='subtypes')return
    const controller=new AbortController();subtypeController=controller;subtypePending.value=true
    try{const data=await api.similaritySubtypes({year:params.year,subtype:params.subtype,hand:params.subtypeHand,team:params.subtypeTeam,find:params.subtypeSearch,offset:params.offset,limit:100},controller.signal)
      if(ticket===subtypeGeneration&&active)subtypes.value=data
    }catch(e){if(ticket===subtypeGeneration&&!controller.signal.aborted&&active)subtypeError.value=researchError(e,'球形分類載入失敗。')}
    finally{if(ticket===subtypeGeneration)subtypePending.value=false}
  }
  watch(()=>[params.year,params.pitcherId,params.featureSet,params.matchMode,params.handMode],()=>{if(started)void loadScope()})
  watch(()=>[params.candidateId,result.value?.result_version],()=>{if(started)void loadDetail()},{flush:'post'})
  watch(()=>[params.year,params.tab,params.subtype,params.subtypeHand,params.subtypeTeam,params.subtypeSearch,params.offset],()=>{
    clearTimeout(subtypeTimer);subtypeController?.abort();++subtypeGeneration;subtypes.value=null
    if(started)subtypeTimer=setTimeout(()=>void loadSubtypes(),200)
  })
  watch(()=>[params.subtype,params.subtypeHand,params.subtypeTeam,params.subtypeSearch],()=>params.offset=0)
  watch(()=>route.query,q=>{if(!active||route.path!==similarityPath)return;const key=queryKey(q);if(ownWrites.delete(key))return;Object.assign(params,parseSimilarityQuery(q))},{flush:'sync'})
  watch(()=>Object.values(params),()=>{
    if(!active||!started||route.path!==similarityPath)return
    const query=similarityQuery(params),key=queryKey(query);if(key===queryKey(route.query))return
    ownWrites.add(key);if(ownWrites.size>20)ownWrites.delete(ownWrites.values().next().value!)
    void router.replace({path:similarityPath,query}).then(failure=>{if(failure)ownWrites.delete(key)}).catch(()=>ownWrites.delete(key))
  },{flush:'post'})
  function stop(){active=false;++scopeGeneration;++detailGeneration;++subtypeGeneration;scopeController?.abort();detailController?.abort();subtypeController?.abort();clearTimeout(subtypeTimer)}
  onBeforeRouteLeave(stop);onBeforeUnmount(stop)
  onMounted(()=>{started=true;void loadScope();if(params.tab==='subtypes')void loadSubtypes()})
  function exportResult(){if(result.value)exportResearch({query:similarityQuery(params),result:result.value,comparison:detail.value},`pitcher-similarity-${params.year}-${params.pitcherId}.json`)}
  return reactive({params,directory,result,detail,subtypes,pending,detailPending,subtypePending,error,detailError,subtypeError,teams,visibleCandidates,selectedPlayer,
    scopeChanged,selectCandidate,loadScope,loadDetail,loadSubtypes,exportResult})
}
