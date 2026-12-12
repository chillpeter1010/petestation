<template>
  <main class="scouting-page">
    <header class="page-heading"><div><p class="eyebrow">Batter Lab · 中文情蒐</p><h1>打者標籤與情蒐報告</h1><p>六個觀察面向，保留每項特徵的原值、聯盟 PR 與支持量。</p></div><NuxtLink to="/batters/lab" class="button">返回打者研究室</NuxtLink></header>
    <p v-if="initialLoading" role="status">正在讀取情蒐名單…</p>
    <section v-if="indexError" class="panel" role="alert">{{ indexError }} <button @click="loadIndex">重試名單</button></section>
    <template v-if="index">
      <section class="panel selectors" aria-label="情蒐條件">
        <label>搜尋球員／隊伍<input v-model="search" type="search" placeholder="Henry Davis、Nolan Arenado、PIT…" /></label>
        <label>打者<select v-model.number="playerId"><option v-for="p in options" :key="p.player_id" :value="p.player_id">{{ p.name }} · {{ p.teams.join('/') }}</option></select></label>
        <label>對戰情境<select v-model="context"><option v-for="c in index.contexts" :key="c.context" :value="c.context">{{ c.label }}</option></select></label>
        <div class="examples"><button @click="choose(680779)">Henry Davis</button><button @click="choose(571448)">Nolan Arenado</button></div>
        <p v-if="!matches.length" role="status">沒有符合搜尋的球員；目前選取球員仍保留。</p>
      </section>
      <p class="scope">{{ index.year }} 年凍結整季研究 · 本地逐球截至 {{ index.data_through }} · {{ index.roster.length }} 位打者 · 搜尋與選人不改變聯盟 PR 母體</p>
      <p v-if="reportLoading" role="status">正在讀取 {{ selectedPlayer?.name }} 的報告…</p>
      <section v-else-if="reportError" class="panel" role="alert">{{ reportError }} <button @click="loadReport">重試報告</button> <button @click="loadIndex">重讀名單與版本</button></section>
      <template v-else-if="report && current">
        <section class="panel identity"><div><h2>{{ report.name }}</h2><p>{{ report.teams.join('／') }} · {{ report.pa ?? '—' }} PA · {{ report.bbe ?? '—' }} BBE（整季）</p><p>{{ contextLabel }}</p></div><NuxtLink class="button" :to="{path:'/batter-personal',query:{year:String(index.year),batter_id:String(report.player_id)}}">球員個人頁</NuxtLink></section>
        <section class="panel">
          <h2>主要特徵 <small>{{ current.tags.length }} 項</small></h2><p>點標籤查看支持數據與相關指標；原值不同時也保留，不只列支持標籤的資料。</p>
          <div class="tags"><button v-for="t in current.tags" :key="t.id" :aria-pressed="selectedTag===t.id" :class="{selected:selectedTag===t.id}" @click="selectEvidence(t.evidence_ids,t.id)"><span>{{ index.facets[t.facet] }}</span><strong>{{ t.label }}</strong><small>PR {{ fixed(t.pr,1) }}{{ t.provisional?' · 暫定觀察':'' }}</small></button></div>
          <p v-if="!current.tags.length">此情境沒有達到候選門檻的主要特徵；原始數據仍可展開。</p>
          <div v-if="focusedCells.length" class="evidence-cards" aria-live="polite"><article v-for="c in focusedCells" :key="c.id"><h3>{{ c.label }}</h3><strong>{{ formatted(c) }} · PR {{ fixed(c.pr,1) }}</strong><p>{{ c.pr_note }}</p><p>支持 {{ c.n }} · 實際分母 {{ c.denominator_n }} · 聯盟參考 {{ c.reference_n }} 人</p><p>{{ c.source_label }} · 截至 {{ c.source_through || '來源未提供' }}</p><p v-if="c.provisional" class="notice">小樣本、參考支持有限或缺值；不當作穩定能力結論。</p></article></div>
        </section>
        <section class="narratives" aria-label="三段情蒐">
          <article v-for="(paragraph,i) in current.paragraphs" :key="paragraph.title" class="panel"><p class="eyebrow">{{ i+1 }}</p><h2>{{ paragraph.title }}</h2><p v-if="paragraph.empty_reason">{{ paragraph.empty_reason }}</p><div v-for="(sentence,j) in paragraph.sentences" :key="j" class="claim"><p>{{ sentence.text }}</p><button @click="selectEvidence(sentence.evidence_ids)">查看這句依據</button></div></article>
        </section>
        <section v-if="focusedCells.length" class="panel"><h2>目前選取的文字／標籤依據</h2><p>共 {{ focusedCells.length }} 項。跨情境比較保留各自的 PR 母體與來源日期。</p><DataTable density="research" :table="focusedTable" row-key="id" :max-rows="50" /></section>
        <details class="panel" :key="`${report.player_id}:${context}`"><summary>展開本情境全部證據（{{ contextCells.length }} 項）</summary><label class="metric-search">搜尋指標<input v-model="metricSearch" type="search" placeholder="觸球、棒速、拉打…" /></label><p>— 代表缺值。傾向 PR 高表示較多，並非比較好；支持量與 coverage 不作 PR。</p><DataTable density="research" :table="allTable" row-key="id" :max-rows="60" /></details>
        <details class="panel"><summary>28 種基本標籤與六面向</summary><section v-for="(label,key) in index.facets" :key="key"><h3>{{ label }}</h3><p>{{ index.vocabulary.filter(v=>v.facet===key).map(v=>v.label).join('、') }}</p></section><p>左右投、球種及球數屬情境，不另造同義標籤；每人最多六項，不強迫湊滿。</p></details>
      </template>
      <details class="panel"><summary>資料來源、PR口徑與限制</summary><p v-for="warning in index.warnings" :key="warning">{{ warning }}</p><p>PR 80／20 為描述性候選門檻，不是經驗證的能力等級。擊球點是摘要，本頁沒有逐球影片；逐球點擊影片安排於情蒐 B7。</p><p class="version">來源 {{ index.source_run }}<br />報告 {{ index.run_id }}</p></details>
    </template>
  </main>
</template>

<script setup lang="ts">
import type {ScoutCell, ScoutIndex, ScoutReport} from '~/types/batterScout'
import type {TablePayload} from '~/types/api'
const api=useApi(),route=useRoute(),router=useRouter()
const index=shallowRef<ScoutIndex|null>(null),report=shallowRef<ScoutReport|null>(null)
const initialLoading=ref(true),reportLoading=ref(false),indexError=ref(''),reportError=ref('')
const playerId=ref(680779),context=ref('All_all'),search=ref(''),metricSearch=ref(''),selectedTag=ref(''),evidenceIds=ref<string[]>([])
let controller:AbortController|undefined,indexController:AbortController|undefined,generation=0,alive=true
const cache=new Map<number,ScoutReport>()
const scalar=(v:unknown)=>typeof v==='string'?v:''
const selectedPlayer=computed(()=>index.value?.roster.find(p=>p.player_id===playerId.value))
const matches=computed(()=>index.value?.roster.filter(p=>(p.name+' '+p.teams.join(' ')).toLowerCase().includes(search.value.trim().toLowerCase()))||[])
const options=computed(()=>selectedPlayer.value&&!matches.value.some(p=>p.player_id===playerId.value)?[selectedPlayer.value,...matches.value]:matches.value)
const current=computed(()=>report.value?.reports[context.value])
const contextLabel=computed(()=>index.value?.contexts.find(c=>c.context===context.value)?.label||context.value)
const contextCells=computed(()=>report.value?.cells.filter(c=>c.context===context.value)||[])
const focusedCells=computed(()=>report.value?.cells.filter(c=>evidenceIds.value.includes(c.id))||[])
function fixed(v:number|null|undefined,digits=1){return v===null||v===undefined||!Number.isFinite(v)?'—':v.toFixed(digits)}
function formatted(c:ScoutCell){return c.value===null?'—':fixed(c.value,c.unit==='rate'?3:1)+(c.unit==='%'?'%':c.unit==='mph'?' mph':c.unit==='deg'?'°':'')}
function evidenceTable(cells:ScoutCell[]):TablePayload{
 return {columns:[['label','指標'],['context','情境'],['value','原值'],['unit','單位'],['pr','聯盟PR'],['n','支持量'],['denominator_n','實際分母'],['reference_n','參考人數'],['coverage','有效覆蓋率%'],['source_label','來源'],['through','來源截止'],['meaning','PR意義'],['support','支持狀態']].map(([key,label])=>({key:key!,label:label!})),rows:cells.map(c=>({...c,value:c.value,coverage:c.coverage===null?null:c.coverage*100,context:index.value?.contexts.find(x=>x.context===c.context)?.label||c.context,through:c.source_through||'來源未提供',meaning:c.pr_note,support:c.value===null?'缺值':c.provisional?'小樣本／支持有限':'參考支持充足'}))}
}
const focusedTable=computed(()=>evidenceTable(focusedCells.value))
const allTable=computed(()=>evidenceTable(contextCells.value.filter(c=>c.label.toLowerCase().includes(metricSearch.value.trim().toLowerCase()))))
function selectEvidence(ids:string[],tag=''){evidenceIds.value=ids;selectedTag.value=tag}
function choose(id:number){search.value='';playerId.value=id}
function applyQuery(){
 if(!index.value)return
 const id=Number(scalar(route.query.batter_id))
 playerId.value=index.value.roster.some(p=>p.player_id===id)?id:680779
 const ctx=scalar(route.query.context)
 context.value=index.value.contexts.some(c=>c.context===ctx)?ctx:'All_all'
}
function syncQuery(){
 if(scalar(route.query.batter_id)===String(playerId.value)&&scalar(route.query.context)===context.value)return
 void router.replace({path:'/batters/lab/scouting',query:{batter_id:String(playerId.value),context:context.value}})
}
async function loadReport(){
 if(!index.value)return
 const token=++generation,id=playerId.value,run=index.value.run_id
 controller?.abort();evidenceIds.value=[];selectedTag.value='';reportError.value='';report.value=null;reportLoading.value=true
 try{
  controller=new AbortController()
  const data=cache.get(id)||await api.batterScoutReport(id,index.value.year,controller.signal)
  if(!alive||token!==generation||id!==playerId.value)return
  if(data.player_id!==id||data.run_id!==run)throw new Error('報告版本或球員不符，請重讀名單。')
  if(cache.size>=8)cache.delete(cache.keys().next().value!)
  cache.set(id,data);report.value=data
 }catch(error){if(alive&&token===generation)reportError.value=error instanceof Error?error.message:'報告載入失敗，請重試。'}
 finally{if(alive&&token===generation)reportLoading.value=false}
}
async function loadIndex(){
 initialLoading.value=true;indexError.value='';indexController?.abort();indexController=new AbortController()
 try{const data=await api.batterScoutIndex(2026,indexController.signal);if(!alive)return;index.value=data;cache.clear();applyQuery();await loadReport()}
 catch(error){if(alive)indexError.value=error instanceof Error?error.message:'情蒐名單載入失敗。'}
 finally{if(alive)initialLoading.value=false}
}
watch(playerId,()=>{syncQuery();void loadReport()})
watch(context,()=>{evidenceIds.value=[];selectedTag.value='';metricSearch.value='';syncQuery()})
watch(()=>route.query,applyQuery)
onMounted(()=>{void loadIndex()})
onBeforeUnmount(()=>{alive=false;++generation;controller?.abort();indexController?.abort();cache.clear()})
</script>

<style scoped>
.scouting-page{width:min(100%,1480px);margin:auto;padding:36px 24px 64px;display:grid;gap:18px;min-width:0}.page-heading,.identity{display:flex;justify-content:space-between;gap:20px;align-items:center}.panel{border:1px solid var(--color-border);padding:20px;min-width:0;background:var(--color-surface)}h1{font-size:clamp(28px,3vw,42px);margin:8px 0}h2{font-size:22px;margin:0 0 12px}h3{font-size:16px}p{line-height:1.7;color:var(--color-muted-text);margin:8px 0}.eyebrow{color:var(--color-primary);font-weight:700}.button,button,input,select{font:inherit;color:inherit;border:1px solid var(--color-border);background:var(--color-background);padding:10px 12px;border-radius:6px}.button{text-decoration:none;white-space:nowrap}button,summary{cursor:pointer}button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible,.button:focus-visible{outline:2px solid var(--color-primary);outline-offset:3px}label{display:grid;gap:8px;min-width:0}input,select{width:100%;min-width:0}.selectors{display:grid;grid-template-columns:1fr 1.3fr 1.2fr;gap:16px}.examples{grid-column:1/-1;display:flex;gap:10px;flex-wrap:wrap}.scope{font-size:14px}.tags{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.tags button{text-align:left;display:grid;gap:9px}.tags span,.tags small{font-size:13px;color:var(--color-muted-text)}.tags strong{font-size:18px}.tags .selected{border-color:var(--color-primary)}.narratives{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}.claim{padding-bottom:14px}.claim button{padding:5px 9px;font-size:13px}.evidence-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:14px;margin-top:18px}.evidence-cards article{border-top:1px solid var(--color-border);padding-top:12px}.notice{color:var(--color-primary)}summary{font-weight:700;line-height:1.7}.metric-search{max-width:420px;margin:18px 0}.version{overflow-wrap:anywhere;font-size:12px}.panel:deep(.table-scroll){max-width:100%}small{font-size:14px}@media(max-width:1050px){.narratives{grid-template-columns:1fr}.selectors{grid-template-columns:1fr 1fr}.tags{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:640px){.scouting-page{padding:22px 12px}.selectors,.tags{grid-template-columns:1fr}.page-heading,.identity{align-items:flex-start;flex-direction:column}.panel{padding:16px}}
</style>
