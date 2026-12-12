import {onBeforeRouteLeave} from 'vue-router'
import type {ManualSearch,ManualComparison,ManualRequest,ConversionOptions,ShapeGeometry} from '~/types/similarity'
import {manualPath,parseManualQuery,manualShareQuery,manualRequest,manualErrors,defaultManualDraft,defaultManualView,freshManualPitch,manualPitchNames,changeManualUnits,fromInches} from '~/utils/similarityManual'
import {researchError,exportResearch} from '~/types/researchModels'

export function useSimilarityManual(){
  const api=useApi(),route=useRoute(),router=useRouter(),initial=parseManualQuery(route.query)
  const draft=reactive(initial.draft),view=reactive(initial.view),shareError=ref(initial.error)
  const result=shallowRef<ManualSearch|null>(null),detail=shallowRef<ManualComparison|null>(null),submitted=shallowRef<ManualRequest|null>(null)
  const conversion=shallowRef<ConversionOptions|null>(null),geometry=shallowRef<ShapeGeometry|null>(null)
  const pending=ref(false),detailPending=ref(false),geometryPending=ref(false),dragging=ref(false),automatic=ref(true)
  const error=ref(''),detailError=ref(''),geometryError=ref(''),conversionError=ref(''),shareStatus=ref('')
  const errors=computed(()=>shareError.value?[shareError.value]:manualErrors(draft))
  const selected=computed(()=>draft.pitches.find(p=>p.pitch_type===view.selectedPitch)||draft.pitches[0]!)
  const teams=computed(()=>[...new Set(result.value?.candidates.flatMap(p=>p.teams)||[])].sort())
  const candidates=computed(()=>{const needle=view.search.toLowerCase();return(result.value?.candidates||[]).filter(p=>(view.team==='All'||p.teams.includes(view.team))&&(view.role==='All'||p.role===view.role||view.role==='Mixed'&&p.starts>0&&p.starts<p.games)&&(!needle||(p.name+' '+p.teams.join(' ')).toLowerCase().includes(needle)))})
  let started=false,active=true,suspended=false,generation=0,detailGeneration=0,geometryGeneration=0
  let timer:ReturnType<typeof setTimeout>|undefined,controller:AbortController|undefined,detailController:AbortController|undefined,geometryController:AbortController|undefined
  const optionsController=new AbortController(),ownWrites=new Set<string>()
  const key=(q:Record<string,unknown>)=>JSON.stringify(Object.keys(q).sort().filter(k=>q[k]!==undefined).map(k=>[k,q[k]]))
  function invalidate(clearCandidate=true){
    clearTimeout(timer);++generation;++detailGeneration;++geometryGeneration;controller?.abort();detailController?.abort();geometryController?.abort()
    result.value=null;detail.value=null;submitted.value=null;geometry.value=null;pending.value=false;detailPending.value=false;geometryPending.value=false;error.value='';detailError.value='';geometryError.value=''
    if(clearCandidate)view.candidateId=null
    if(started&&active&&automatic.value&&!dragging.value&&!errors.value.length)timer=setTimeout(()=>void run(),350)
  }
  async function run(){
    clearTimeout(timer);if(!active||errors.value.length)return
    const body=manualRequest(draft),ticket=++generation;controller?.abort();detailController?.abort();++detailGeneration
    const current=new AbortController();controller=current;pending.value=true;error.value='';result.value=null;detail.value=null;submitted.value=null
    try{const data=await api.similarityManualSearch(body,current.signal);if(!active||ticket!==generation)return;submitted.value=body;result.value=data;if(!view.candidateId)view.candidateId=data.candidates[0]?.player_id||null}
    catch(e){if(active&&ticket===generation&&!current.signal.aborted)error.value=researchError(e,'假想球路搜尋失敗，請確認模式與來源支持量。')}
    finally{if(ticket===generation)pending.value=false}
  }
  async function loadDetail(){
    const ticket=++detailGeneration;detailController?.abort();detail.value=null;detailError.value='';detailPending.value=false
    const currentResult=result.value,body=submitted.value,id=view.candidateId
    if(!active||!currentResult||!body||!id)return
    if(!currentResult.candidates.some(p=>p.player_id===id)){detailError.value='指定投手不在目前候選中，請重新選擇。';return}
    const current=new AbortController();detailController=current;detailPending.value=true
    try{const data=await api.similarityManualComparison(body,id,currentResult.result_version,current.signal);if(!active||ticket!==detailGeneration||data.result_version!==result.value?.result_version||data.candidate.player_id!==view.candidateId)return;detail.value=data}
    catch(e){if(active&&ticket===detailGeneration&&!current.signal.aborted)detailError.value=researchError(e,'比較明細讀取失敗。')}
    finally{if(ticket===detailGeneration)detailPending.value=false}
  }
  async function calculateGeometry(){
    const p=selected.value;if(typeof p.hb!=='number'||!Number.isFinite(p.hb)||typeof p.ivb!=='number'||!Number.isFinite(p.ivb)){geometryError.value='請先輸入有效的HB／IVB。';return}
    const ticket=++geometryGeneration;geometryController?.abort();const current=new AbortController();geometryController=current;geometryPending.value=true;geometryError.value='';geometry.value=null
    try{const data=await api.similarityGeometry({hb:p.hb,ivb:p.ivb,length_unit:draft.length_unit,spin_direction:p.spin_direction,spin_convention:draft.spin_convention},current.signal);if(active&&ticket===geometryGeneration)geometry.value=data}
    catch(e){if(active&&ticket===geometryGeneration&&!current.signal.aborted)geometryError.value=researchError(e,'幾何計算失敗。')}
    finally{if(ticket===geometryGeneration)geometryPending.value=false}
  }
  function applyGeometry(){const value=geometry.value?.direction_deviation;if(typeof value==='number')selected.value.direction_deviation=value}
  function addPitch(){if(draft.pitches.length>=8)return;const type=Object.keys(manualPitchNames).find(t=>!draft.pitches.some(p=>p.pitch_type===t));if(!type)return;const p=freshManualPitch(type);if(draft.usage_mode==='explicit')p.usage_pct=1;draft.pitches.push(p);view.selectedPitch=type}
  function removePitch(){if(draft.pitches.length<2)return;draft.pitches.splice(draft.pitches.indexOf(selected.value),1);view.selectedPitch=draft.pitches[0]!.pitch_type}
  function usage(mode:'equal'|'explicit'){suspended=true;draft.usage_mode=mode;for(const p of draft.pitches)p.usage_pct=mode==='equal'?null:100/draft.pitches.length;suspended=false;invalidate()}
  function units(k:Parameters<typeof changeManualUnits>[1],u:string){suspended=true;changeManualUnits(draft,k,u);suspended=false;invalidate()}
  function movePitch(type:string,hb:number,ivb:number){const p=draft.pitches.find(p=>p.pitch_type===type);if(!p)return;p.hb=fromInches(hb,draft.length_unit);p.ivb=fromInches(ivb,draft.length_unit)}
  function reset(){suspended=true;Object.assign(draft,defaultManualDraft(draft.year));Object.assign(view,defaultManualView());shareError.value='';suspended=false;invalidate()}
  function exportResult(){if(result.value)exportResearch({request:submitted.value,query:manualShareQuery(draft,view),result:result.value,comparison:detail.value,conversion:conversion.value},`synthetic-similarity-${draft.year}.json`)}
  async function copyShare(){try{const href=router.resolve({path:manualPath,query:manualShareQuery(draft,view)}).href;await navigator.clipboard.writeText(new URL(href,window.location.origin).toString());shareStatus.value='分享連結已複製。'}catch{shareStatus.value='無法存取剪貼簿，請直接複製網址列。'}}
  watch(()=>JSON.stringify(draft),()=>{if(!suspended)invalidate()},{flush:'sync'})
  watch(()=>view.selectedPitch,()=>{++geometryGeneration;geometryController?.abort();geometry.value=null;geometryPending.value=false;geometryError.value=''}, {flush:'sync'})
  watch(()=>dragging.value,()=>{if(!dragging.value)invalidate(false)})
  watch(()=>automatic.value,()=>{if(automatic.value)invalidate(false);else clearTimeout(timer)})
  watch(()=>[view.candidateId,result.value?.result_version],()=>{if(started)void loadDetail()},{flush:'post'})
  watch(()=>route.query,q=>{if(!active||route.path!==manualPath||ownWrites.delete(key(q)))return;const parsed=parseManualQuery(q);suspended=true;Object.assign(draft,parsed.draft);Object.assign(view,parsed.view);shareError.value=parsed.error;suspended=false;invalidate(false)},{flush:'sync'})
  watch(()=>[JSON.stringify(draft),JSON.stringify(view),dragging.value],()=>{
    if(!started||!active||dragging.value||shareError.value||route.path!==manualPath)return
    const query=manualShareQuery(draft,view),signature=key(query);if(signature===key(route.query))return
    ownWrites.add(signature);if(ownWrites.size>20)ownWrites.delete(ownWrites.values().next().value!)
    void router.replace({path:manualPath,query}).then(failure=>{if(failure)ownWrites.delete(signature)}).catch(()=>ownWrites.delete(signature))
  },{flush:'post'})
  function stop(){active=false;clearTimeout(timer);++generation;++detailGeneration;++geometryGeneration;controller?.abort();detailController?.abort();geometryController?.abort();optionsController.abort()}
  onBeforeRouteLeave(stop);onBeforeUnmount(stop)
  onMounted(()=>{started=true;void run();void api.similarityConversionOptions(optionsController.signal).then(data=>{if(active)conversion.value=data}).catch(()=>{if(active)conversionError.value='換算工具狀態讀取失敗。'})})
  return reactive({draft,view,selected,errors,dragging,automatic,result,detail,pending,detailPending,error,detailError,conversion,conversionError,geometry,geometryPending,geometryError,shareStatus,teams,candidates,
    run,loadDetail,calculateGeometry,applyGeometry,addPitch,removePitch,usage,units,movePitch,reset,exportResult,copyShare})
}
