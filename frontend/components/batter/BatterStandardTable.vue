<template>
  <section class="standard-panel" aria-label="逐年正式季賽打擊成績">
    <header><h2>逐年 Standard</h2><button type="button" :aria-expanded="expanded" @click="expanded=!expanded">{{ expanded ? '收合至近三年' : '完整資料' }}</button></header>
    <p v-if="loading" role="status">載入逐年成績…</p>
    <p v-else-if="error" role="alert">逐年成績載入失敗。<button type="button" @click="load">重試</button></p>
    <template v-else-if="data?.rows.length">
      <div class="standard-scroll" role="region" aria-label="逐年成績，可左右捲動" tabindex="0">
        <table :class="{expanded}"><thead><tr><th scope="col">年度</th><th v-for="key in columns" :key="key" scope="col">{{ key === 'teams' ? '球隊' : key }}</th></tr></thead>
          <tbody><tr v-for="row in visibleRows" :key="row.year"><th scope="row">{{ row.year }}</th><td v-for="key in columns" :key="key" :title="String(row[key] ?? '')">{{ display(row[key],key) }}</td></tr></tbody>
          <tfoot v-if="data.total"><tr><th scope="row">合計</th><td v-for="key in columns" :key="key">{{ key === 'teams' ? `${data.seasons} 季` : display(data.total[key],key) }}</td></tr></tfoot>
        </table>
      </div>
      <p class="source-note">MLB 官方季賽 · {{ data.seasons }} 季 · 合計截至 {{ year }}<span v-if="data.source"> · <a :href="data.source.url" target="_blank" rel="noopener noreferrer">來源</a> {{ data.source.fetched_at.slice(0,10) }}</span></p>
    </template>
    <p v-else>目前沒有可用的逐年正式成績。</p>
  </section>
</template>
<script setup lang="ts">
import type {BatterStandard} from '~/types/batterStandard'
const props=defineProps<{playerId:number;year:number}>()
const api=useApi(),data=shallowRef<BatterStandard|null>(null),loading=ref(false),error=ref(false),expanded=ref(false)
const visibleRows=computed(()=>{const rows=(data.value?.rows || []).slice().sort((a,b)=>a.year-b.year);return expanded.value?rows:rows.slice(-3)})
const columns=computed(()=>expanded.value?['teams','G','PA','AB','R','H','2B','3B','HR','RBI','BB','SO','SB','CS','HBP','AVG','OBP','SLG','OPS']:['PA','AB','R','H','HR','SB','AVG','OBP','SLG','OPS'])
const rates=new Set(['AVG','OBP','SLG','OPS'])
function display(value:unknown,key:string){if(value===null||value===undefined||value==='')return '—';return rates.has(key)?String(value).replace(/^0\./,'.'):String(value)}
let generation=0,controller:AbortController|null=null
async function load(){
  const id=++generation;controller?.abort();controller=new AbortController();loading.value=true;error.value=false;data.value=null;expanded.value=false
  try{const result=await api.batterStandard(props.year,props.playerId,controller.signal);if(id===generation)data.value=result}
  catch{if(id===generation)error.value=true}finally{if(id===generation)loading.value=false}
}
watch(()=>[props.playerId,props.year],load,{immediate:true})
onBeforeUnmount(()=>{++generation;controller?.abort()})
</script>
<style scoped>
.standard-panel{min-width:0;border:1px solid var(--color-border);background:var(--color-surface)}header{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 10px;border-bottom:1px solid var(--color-border)}h2{margin:0;font-size:15px}button{padding:5px 8px;min-height:30px;border:1px solid var(--color-border-strong);background:var(--color-background);color:var(--color-text);font-size:12px;cursor:pointer}.standard-scroll{overflow-x:auto}table{width:100%;min-width:540px;border-spacing:0;table-layout:fixed;font-size:12px;font-variant-numeric:tabular-nums}table.expanded{min-width:1100px}th,td{text-align:right;padding:8px 5px;border-bottom:1px solid var(--color-border);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}thead th{position:sticky;top:0;z-index:2;color:var(--color-muted-text);background:var(--color-surface)}th:first-child{position:sticky;left:0;width:54px;text-align:left;background:var(--color-surface);z-index:1}thead th:first-child{z-index:3}tfoot th,tfoot td{position:sticky;bottom:0;background:var(--color-muted);font-weight:800;border-top:1px solid var(--color-border-strong)}tfoot th:first-child{background:var(--color-muted);z-index:2}p{margin:0;padding:10px;color:var(--color-muted-text);font-size:12px;line-height:1.5}.source-note{border-top:1px solid var(--color-border)}a{color:var(--color-primary)}
</style>
