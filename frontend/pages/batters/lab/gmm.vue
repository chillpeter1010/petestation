<template>
 <main class="gmm-study">
  <header class="heading"><div><p class="eyebrow">BATTER LAB · 描述性研究</p><h1>打者 GMM 輪廓</h1><p>2026 · 四個面向分開研究，保留原始數據與樣本數。</p></div><NuxtLink class="button" to="/batters/lab">返回 Batter Lab</NuxtLink></header>
  <p v-if="pending" role="status">正在讀取已完成的研究結果…</p><section v-else-if="error" class="panel" role="alert">{{ error }} <button @click="load">重試</button></section>
  <template v-if="study">
   <BatterPowerContactScatter :study="study" />
   <p class="notice">以下保留原單面向 GMM 原型供查閱；其群別不代表上方跨面向分群，研究特徵設計仍待修訂。</p>
   <nav class="tabs" aria-label="研究面向"><button v-for="f in study.facets" :key="f.key" :class="{active:facetKey===f.key}" :aria-pressed="facetKey===f.key" @click="facetKey=f.key">{{ f.label }}</button></nav>
   <section v-if="facet" class="panel"><div class="heading"><div><h2>{{ facet.label }}</h2><p>本地資料截至 {{ study.data_through||'—' }} · 研究快照 {{ study.run_id.slice(0,10) }}</p></div><button @click="download">匯出本面向 JSON</button></div>
    <div class="summary"><div>觀測球員<strong>{{ facet.observed_n }}</strong></div><div>分群參考<strong>{{ facet.fit_n }}</strong></div><div>小樣本投影<strong>{{ facet.projection_n }}</strong></div><div>欄位不足<strong>{{ facet.missing_n }}</strong></div><div>本次群數<strong>{{ facet.selected?.k??'—' }}</strong></div></div>
    <p>各必要欄位至少20筆支持者參與擬合；完整但不足20筆仍顯示分群投影。群號沒有能力高低順序，歸屬比例也不是準確率。</p>
    <p v-if="facet.selected?.k===1" class="notice">這次資料選出一群，未強行切成不同球員類型。</p>
    <p v-if="facet.state==='unavailable'" role="status">{{ facet.reason }}</p>
    <div class="groups"><button :class="{active:group==='All'}" @click="group='All'">全部球員</button><button v-for="g in facet.groups" :key="g.group" :class="{active:group===String(g.group)}" @click="group=String(g.group)">{{ g.label }} · {{ g.assigned_n }} 人（參考 {{ g.fit_n }}）</button><button :class="{active:group==='missing'}" @click="group='missing'">未分群 · {{ facet.missing_n }}</button></div>
    <h3>各群原始均值</h3><DataTable density="research" :table="groupsTable" row-key="group" :max-rows="6" />
    <p v-if="facetKey==='style'">此面向使用方向及型態皆已知的 BBE 分布；缺分類數與占全部 BBE 比例保留在球員明細。這次兩群平均比例接近，樣本量及分散程度不同，暫不命名成固定球員類型。</p>
   </section>
   <section v-if="facet" class="panel"><div class="controls"><label>圖表 X<select v-model="axisX"><option v-for="f in facet.fields" :key="f.key" :value="f.key">{{ f.label }} · {{ f.unit }}</option></select></label><label>圖表 Y<select v-model="axisY"><option v-for="f in facet.fields" :key="f.key" :value="f.key">{{ f.label }} · {{ f.unit }}</option></select></label></div>
    <EChart :option="chart" height="400px" @chart-click="pointClick" /><p>圓點：分群參考；菱形：小樣本投影。圖只顯示所選兩欄，分群仍使用本面向全部輸入。點球員可看明細。</p>
   </section>
   <section v-if="facet" class="panel"><div class="controls"><label>搜尋姓名／隊伍<input v-model="search" placeholder="Henry Davis、PIT…" type="search" /></label><label>樣本顯示<select v-model="sample"><option value="All">全部，含小樣本</option><option value="fit">分群參考</option><option value="small">小樣本投影</option></select></label></div><p>{{ filtered.length }} 人 · 第 {{ page+1 }}／{{ pages }} 頁。展示篩選不重跑模型。</p>
    <DataTable :key="facetKey" density="research" :table="playersTable" :max-rows="50" row-key="player_id" headshot-column="name" link-column="name" :headshot-size="44" :link-to="personal" expandable @row-toggle="rowClick"><template #expanded="{row}"><button @click="selectedId=Number(row.player_id)">查看 {{ row.name }} 的原值與樣本</button></template></DataTable>
    <div class="groups"><button :disabled="page===0" @click="page--">上一頁</button><button :disabled="page>=pages-1" @click="page++">下一頁</button></div>
   </section>
   <section v-if="selected&&facet" class="panel"><div class="heading"><h2>{{ selected.name }} · {{ facet.label }}</h2><NuxtLink class="button" :to="personal(selected as unknown as Record<string,unknown>)">球員個人頁</NuxtLink></div><p>{{ selected.teams.join('/') }} · {{ selected.pa }} PA · {{ selected.bbe }} BBE · {{ selected.group===null?'未分群':`群 ${selected.group}` }} · {{ selected.reason||'參與分群參考' }}</p>
    <DataTable density="research" :table="detailTable" row-key="key" :max-rows="20" /><p v-if="facetKey==='style'">{{ selected.style_missing_bbe }} 顆 BBE 缺少方向或型態分類；未補成任何方向。</p>
   </section>
   <details v-if="facet" class="panel"><summary>模型比較、版本與研究口徑</summary><p v-for="w in study.warnings" :key="w">{{ w }}</p><p v-for="(source,key) in study.sources" :key="key">{{ key }} · 截止 {{ source.source_through||'來源未提供' }} · 擷取 {{ source.fetched_at||'—' }} · {{ source.stale?'保留上次成功來源':'已准入來源快照' }}</p><p>本次選擇：{{ facet.selected?.covariance }} · BIC {{ number(facet.selected?.bic) }} · Silhouette {{ number(facet.selected?.silhouette) }}。三次換seed檢查是同一批資料的重現檢查，並非跨年驗證。</p><DataTable density="research" :table="modelsTable" row-key="key" :max-rows="10" /><p>建立時間 {{ study.generated_at }} · {{ study.version }} · {{ study.run_id }}</p></details>
  </template>
 </main>
</template>
<script setup lang="ts">
import EChart from '~/components/charts/EChart.vue'
import BatterPowerContactScatter from '~/components/charts/BatterPowerContactScatter.vue'
import type {EChartsOption,ScatterSeriesOption} from 'echarts'
import type {TablePayload} from '~/types/api'
import type {CoreFacet,CoreRow,CoreGmmStudy} from '~/types/batterCoreGmm'
import {exportResearch,researchError} from '~/types/researchModels'
const api=useApi(),route=useRoute(),router=useRouter(),path='/batters/lab/gmm'
const facets=['power','execution','decision','style'] as const
const valid=(v:unknown):CoreFacet=>facets.includes(v as CoreFacet)?v as CoreFacet:'power'
const facetKey=ref<CoreFacet>(valid(route.query.facet)),study=shallowRef<CoreGmmStudy|null>(null),pending=ref(true),error=ref('')
const group=ref('All'),search=ref(''),sample=ref('All'),page=ref(0),selectedId=ref<number|null>(null),axisX=ref(''),axisY=ref('')
let request:AbortController|undefined,active=true,generation=0
const facet=computed(()=>study.value?.facets.find(f=>f.key===facetKey.value))
const selected=computed(()=>facet.value?.rows.find(r=>r.player_id===selectedId.value))
const filtered=computed(()=>{const needle=search.value.trim().toLowerCase();return(facet.value?.rows||[]).filter(r=>(group.value==='All'||(group.value==='missing'?r.group===null:String(r.group)===group.value))&&(sample.value==='All'||(sample.value==='fit'?r.fit_reference:r.group!==null&&!r.fit_reference))&&(!needle||(r.name+' '+r.teams.join(' ')).toLowerCase().includes(needle)))})
const pages=computed(()=>Math.max(1,Math.ceil(filtered.value.length/50)))
function number(v:number|null|undefined,digits=2){return v===null||v===undefined||!Number.isFinite(v)?'—':v.toFixed(digits)}
function table(columns:[string,string][],rows:Record<string,unknown>[]):TablePayload{return{columns:columns.map(([key,label])=>({key,label})),rows}}
const fields=computed<[string,string][]>(()=>facet.value?.fields.map(f=>[f.key,`${f.label} · ${f.unit}`])||[])
const groupsTable=computed(()=>table([['group','群'],['fit_n','參考人數'],['assigned_n','含投影人數'],['median_pa','PA中位數'],['median_bbe','BBE中位數'],['median_support','欄位分母中位數'],...fields.value,['examples','接近群中心的球員']],(facet.value?.groups||[]).map(g=>({...g,...Object.fromEntries(Object.entries(g.means).map(([k,v])=>[k,number(v)])),examples:g.representatives.map(p=>p.name).join('、')}))))
const playersTable=computed(()=>table([['name','球員'],['team','隊伍'],['group_label','分群'],['membership_label','歸屬比例'],['sample_label','樣本狀態'],['support','最小欄位分母'],['pa','PA'],...fields.value],filtered.value.slice(page.value*50,(page.value+1)*50).map(r=>({...r,team:r.teams.join('/'),group_label:r.group===null?'—':`群 ${r.group}`,membership_label:r.membership===null?'—':`${number(r.membership*100,1)}%`,sample_label:r.group===null?'欄位不足':r.fit_reference?'分群參考':'小樣本投影',support:Math.min(...(facet.value?.fields||[]).map(f=>r.values[f.key]?.n||0)),...Object.fromEntries((facet.value?.fields||[]).map(f=>[f.key,number(r.values[f.key]?.value)]))}))))
const detailTable=computed(()=>table([['label','欄位'],['value','觀測值'],['n','分母樣本'],['denominator','分母定義'],['coverage','覆蓋'],...(facetKey.value==='style'?[['all_bbe','占全部BBE %'] as [string,string]]:[])],(facet.value?.fields||[]).map(f=>({key:f.key,label:f.label,value:`${number(selected.value?.values[f.key]?.value)} ${f.unit}`,n:selected.value?.values[f.key]?.n??0,denominator:selected.value?.values[f.key]?.denominator||'—',coverage:`${number((selected.value?.values[f.key]?.coverage||0)*100,1)}%`,all_bbe:number(selected.value?.style_all_bbe_shares[f.key])}))))
const modelsTable=computed(()=>table([['k','群數'],['covariance','協方差'],['bic_label','BIC（較低）'],['minimum_group','最小群人數'],['accepted_label','收斂且非空']],(facet.value?.candidates||[]).map(m=>({...m,key:`${m.covariance}:${m.k}`,bic_label:number(m.bic),accepted_label:m.accepted?'是':'否'}))))
const colors=['#e8a13c','#72b5da','#b897dc','#74c4b4','#d6c578']
const chart=computed<EChartsOption>(()=>{
 const series:ScatterSeriesOption[]=(facet.value?.groups||[]).map((g,i)=>({name:`群 ${g.group}`,type:'scatter',itemStyle:{color:colors[i%colors.length]},symbolSize:8,data:filtered.value.filter(r=>r.group===g.group).flatMap(r=>{const x=r.values[axisX.value]?.value,y=r.values[axisY.value]?.value;return x!=null&&y!=null?[{value:[x,y],player_id:r.player_id,name:r.name,symbol:r.fit_reference?'circle':'diamond'}]:[]})}))
 const label=(key:string)=>{const f=facet.value?.fields.find(f=>f.key===key);return f?`${f.label} · ${f.unit}`:key}
 return{backgroundColor:'transparent',grid:{left:65,right:30,top:55,bottom:65},legend:{textStyle:{color:'#c1d1e3'}},tooltip:{renderMode:'richText',formatter:(p:unknown)=>{const d=(p as {data?:{name:string;value:number[]}}).data;return d?`${d.name}\n${label(axisX.value)} ${number(d.value[0])}\n${label(axisY.value)} ${number(d.value[1])}`:''}},xAxis:{type:'value',name:label(axisX.value),nameLocation:'middle',nameGap:35,scale:true,axisLabel:{color:'#afc4df'},splitLine:{lineStyle:{color:'#29384b'}}},yAxis:{type:'value',name:label(axisY.value),nameLocation:'middle',nameGap:48,scale:true,axisLabel:{color:'#afc4df'},splitLine:{lineStyle:{color:'#29384b'}}},series}
})
function personal(row:Record<string,unknown>){return{path:'/batter-personal',query:{year:'2026',batter_id:String(row.player_id)}}}
function rowClick(row:Record<string,unknown>,expanded:boolean){if(expanded)selectedId.value=Number(row.player_id)}
function pointClick(event:Record<string,unknown>){const d=event.data as {player_id?:number}|undefined;if(d?.player_id)selectedId.value=d.player_id}
function download(){if(study.value&&facet.value)exportResearch({version:study.value.version,run_id:study.value.run_id,year:study.value.year,facet:facet.value},`batter-gmm-2026-${facetKey.value}.json`)}
async function load(){const ticket=++generation;request?.abort();const current=new AbortController();request=current;pending.value=true;error.value='';try{const data=await api.batterCoreGmm(2026,current.signal);if(active&&ticket===generation)study.value=data}catch(e){if(active&&ticket===generation&&!current.signal.aborted)error.value=researchError(e,'研究結果載入失敗。')}finally{if(active&&ticket===generation)pending.value=false}}
watch(facet,()=>{group.value='All';page.value=0;axisX.value=facet.value?.fields[0]?.key||'';axisY.value=facet.value?.fields[1]?.key||''})
watch([group,search,sample],()=>{page.value=0})
watch(facetKey,()=>{if(route.path===path)void router.replace({path,query:{facet:facetKey.value}})})
watch(()=>route.query.facet,v=>{if(route.path===path)facetKey.value=valid(v)})
onMounted(()=>void load());onBeforeUnmount(()=>{active=false;++generation;request?.abort()})
</script>
<style scoped>
.gmm-study{max-width:1600px;margin:0 auto;padding:24px;color:#e4edf8;font-size:14px;line-height:1.5;min-width:0;box-sizing:border-box}.heading{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:16px}.eyebrow{color:#e8a13c;font-size:12px;font-weight:bold}h1{font-size:30px;margin:4px 0}h2{font-size:21px;margin:0}h3{font-size:16px}p{color:#aebfd4}.panel{border:1px solid #314057;padding:18px;margin:18px 0;min-width:0}.button,button{display:inline-block;background:transparent;border:1px solid #52627a;color:#e4edf8;border-radius:8px;padding:8px 13px;font:inherit;text-decoration:none;cursor:pointer}.active{background:#e8a13c;color:#0d1117;border-color:#e8a13c}button:disabled{opacity:.4;cursor:default}.tabs,.groups{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}.tabs button{font-weight:bold}.summary{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:16px 0}.summary>div{border:1px solid #314057;padding:12px;color:#aebfd4}.summary strong{display:block;font-size:26px;color:#e4edf8}.controls{display:flex;gap:14px;flex-wrap:wrap}.controls label{display:grid;gap:6px;flex:1 1 200px;min-width:0}input,select{min-width:0;width:100%;box-sizing:border-box;padding:9px;background:#070b10;border:1px solid #52627a;color:#e4edf8;font:inherit}.notice{border-left:3px solid #e8a13c;padding-left:12px}summary{cursor:pointer;font-weight:bold}a:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid #e8a13c;outline-offset:3px}@media(max-width:700px){.summary{grid-template-columns:repeat(2,minmax(0,1fr))}.gmm-study{padding:16px}.panel{padding:12px}}
</style>
