<template>
  <main class="pitcher-research-page">
    <header><div><span>Pitcher Lab</span><h1>Pitcher Regression</h1><p>整季投手資料、被打結果與接觸品質；與打者共用回歸工作台。</p></div><NuxtLink class="action-link" to="/lab/pitcher-ml">ML 預測實驗</NuxtLink></header>
    <section class="filters" aria-label="投手研究樣本">
      <label>Season<select v-model.number="year"><option v-for="y in years" :key="y" :value="y">{{ y }}</option></select></label>
      <label>角色<select v-model="role"><option value="All">全部投手</option><option value="SP">先發主導（GS/G ≥ 50%）</option><option value="RP">後援主導（GS/G &lt; 50%）</option><option value="Mixed">先發、後援皆有</option></select></label>
      <label>Team<select v-model="team"><option value="All">All teams</option><option v-for="t in teams" :key="t" :value="t">{{ t }}</option></select></label>
      <label>Minimum IP<input v-model.number="minimumIp" type="number" min="0" max="300" step="5"></label>
      <label>球員搜尋<input v-model.trim="search" type="search" placeholder="姓名或隊伍"></label>
    </section>
    <p class="note">一位球員一列，轉隊合併整季；隊伍為顯示篩選，並非只計該隊。IP 以 outs÷3 運算。角色依全季 GS/G 分組；Mixed 是其中的混合出賽子集。日期窗／球種模式待逐項准入。</p>
    <button v-if="error" type="button" @click="load">重新載入</button>
    <RegressionWorkbench :dataset="filteredDataset" :loading="pending" :error="error" chart-namespace="pitcher-regression" :selected-observation-id="selectedId" :initial-x-key="xKey" :initial-y-key="yKey" @axes="setAxes" @select="selectedId=$event">
      <template #selected="{row}"><NuxtLink :to="{path:'/pitcher-personal',query:{year,pitcher_id:row.player_id}}">開啟投手報告</NuxtLink></template>
    </RegressionWorkbench>
    <details v-if="filteredDataset" class="sample-table"><summary>所選研究軸的投手數據表</summary><div class="table-scroll"><table><thead><tr><th>投手</th><th>球隊</th><th>{{ xKey }}</th><th>{{ yKey }}</th></tr></thead><tbody><tr v-for="row in filteredDataset.rows" :key="row.observation_id"><th><NuxtLink :to="{path:'/pitcher-personal',query:{year,pitcher_id:row.player_id}}">{{ row.name }}</NuxtLink></th><td>{{ row.teams.join('/') }}</td><td>{{ format(row.values[xKey]?.value) }}</td><td>{{ format(row.values[yKey]?.value) }}</td></tr></tbody></table></div></details>
  </main>
</template>
<script setup lang="ts">
import type {ResearchDataset} from '~/types/researchWorkbench'
import {researchError} from '~/types/researchModels'
const api=useApi(),route=useRoute(),router=useRouter(),years=[2026,2025,2024,2023,2022,2021]
const validYear=(v:unknown)=>years.includes(Number(v))?Number(v):2026
const validIp=(v:unknown)=>Number.isFinite(Number(v))?Math.min(300,Math.max(0,Number(v))):20
const year=ref(validYear(route.query.year)),role=ref(String(route.query.role||'All')),team=ref(String(route.query.team||'All')),minimumIp=ref(validIp(route.query.min_ip??20)),search=ref(String(route.query.search||''))
const xKey=ref(String(route.query.x||'stuff_plus')),yKey=ref(String(route.query.y||'woba')),selectedId=ref<string|null>(route.query.player?'pitcher:'+year.value+':'+route.query.player:null)
const dataset=shallowRef<ResearchDataset|null>(null),pending=ref(true),error=ref<string|null>(null)
let controller:AbortController|undefined,generation=0
const ownWrites=new Set<string>(),queryKeys=['year','role','team','min_ip','search','x','y','player']
const queryKey=(q:Record<string,unknown>)=>JSON.stringify(queryKeys.map(k=>String(q[k]??'')))
const teams=computed(()=>[...new Set(dataset.value?.rows.flatMap(r=>r.teams)||[])].sort())
const filteredDataset=computed<ResearchDataset|null>(()=>{if(!dataset.value)return null;const needle=search.value.toLowerCase();return {...dataset.value,rows:dataset.value.rows.filter(row=>{const g=row.values.games?.value??0,gs=row.values.starts?.value??0;return ((role.value==='All')||(role.value==='SP'&&g>0&&gs/g>=.5)||(role.value==='RP'&&g>0&&gs/g<.5)||(role.value==='Mixed'&&gs>0&&gs<g))&&(team.value==='All'||row.teams.includes(team.value))&&(row.values.ip?.value??0)>=validIp(minimumIp.value)&&(!needle||(row.name+' '+row.teams.join(' ')).toLowerCase().includes(needle))})}})
async function load(){controller?.abort();controller=new AbortController();const ticket=++generation;pending.value=true;error.value=null;dataset.value=null;try{const value=await api.pitcherRegression(year.value,controller.signal);if(ticket===generation)dataset.value=value}catch(e){if(ticket===generation&&!controller.signal.aborted)error.value=researchError(e,'投手研究資料載入失敗。')}finally{if(ticket===generation)pending.value=false}}
function setAxes(x:string,y:string){xKey.value=x;yKey.value=y}
const format=(n:unknown)=>n!=null&&Number.isFinite(Number(n))?Number(n).toFixed(3):'—'
onMounted(load)
watch(year,()=>{selectedId.value=null;load()},{flush:'sync'})
watch(()=>route.query,q=>{if(route.path!=='/lab/pitcher-metrics')return;if(ownWrites.delete(queryKey(q)))return;year.value=validYear(q.year);role.value=String(q.role||'All');team.value=String(q.team||'All');minimumIp.value=validIp(q.min_ip??20);search.value=String(q.search||'');xKey.value=String(q.x||'stuff_plus');yKey.value=String(q.y||'woba');selectedId.value=q.player?'pitcher:'+year.value+':'+q.player:null})
watch([year,role,team,minimumIp,search,xKey,yKey,selectedId],()=>{if(!import.meta.client||route.path!=='/lab/pitcher-metrics')return;const query={year:String(year.value),role:role.value,team:team.value,min_ip:String(validIp(minimumIp.value)),search:search.value||undefined,x:xKey.value,y:yKey.value,player:selectedId.value?.split(':').at(-1)};const key=queryKey(query);if(key===queryKey(route.query))return;ownWrites.add(key);void router.replace({path:'/lab/pitcher-metrics',query}).finally(()=>ownWrites.delete(key))})
onBeforeUnmount(()=>{++generation;controller?.abort()})
</script>
<style scoped>
.pitcher-research-page{max-width:1500px;margin:auto;padding:24px 24px 48px;display:grid;grid-template-columns:minmax(0,1fr);gap:18px;min-width:0}header{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}h1{margin:8px 0;font-size:38px}header span{color:var(--color-primary)}p{color:var(--color-muted-text);line-height:1.6}.note{font-size:12px;margin:0}.filters{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}label{display:grid;gap:6px;font-size:13px}input,select,button,.action-link{min-width:0;min-height:40px;padding:8px 10px;border:1px solid var(--color-border);border-radius:7px;background:var(--color-surface);color:var(--color-text);font:inherit}.action-link{display:inline-flex;align-items:center;text-decoration:none;color:var(--color-primary)}.table-scroll{max-height:480px;overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:9px;border-bottom:1px solid var(--color-border)}a{color:var(--color-primary)}summary{cursor:pointer}@media(max-width:850px){.filters{grid-template-columns:1fr 1fr}.pitcher-research-page{padding:20px 12px}}
</style>
