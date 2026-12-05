<template>
  <section class="batted-page" :class="{ embedded }">
    <header v-if="!embedded"><span>Batter Lab</span><h1>Batted Ball Profile</h1><p>擊球型態與方向分布；所有比例以全部 BBE 為分母，Pull AIR% 也一樣。</p></header>
    <h2 v-if="embedded">Batted Ball Profile</h2>
    <BatterSprayPanel v-if="selected" :year="year" :player-id="selected" :player-name="data?.rows.find(row=>row.player_id===selected)?.name" />
    <section v-if="!embedded" class="filters" aria-label="擊球分布篩選">
      <label>Season<select v-model.number="year"><option v-for="y in [2026,2025,2024,2023,2022,2021]" :key="y">{{ y }}</option></select></label>
      <label>Minimum BBE<input v-model.number="minimum" type="number" min="1" max="1000"></label>
      <label>Team<select v-model="team"><option value="All">All teams</option><option v-for="t in teams" :key="t">{{ t }}</option></select></label>
      <label>Player<select v-model.number="selected"><option :value="0">All hitters</option><option v-for="r in data?.rows || []" :key="r.player_id" :value="r.player_id">{{ r.name }}</option></select></label>
      <label>Search<input v-model.trim="search" type="search" placeholder="球員姓名或隊伍"></label>
    </section>
    <p v-if="pending" role="status">載入擊球分布…</p>
    <p v-else-if="error" role="alert">{{ error }} <button type="button" @click="load">重試</button></p>
    <template v-else-if="data">
      <p v-if="data.source?.state==='stale'" role="status">官方來源更新失敗，目前保留上次有效快照。</p>
      <p class="method">{{ rows.length }} hitters · 分布傾向沒有固定好壞方向，使用實際百分比，不套能力 PR 或紅藍熱圖。</p>
      <div class="table-scroll">
        <table>
          <colgroup><col class="rank-col"><col class="player-col"><col class="team-col"><col class="year-col"><col class="count-col"><col v-for="key in keys" :key="key" class="metric-col"></colgroup>
          <thead><tr><th rowspan="2">#</th><th rowspan="2">Player</th><th rowspan="2">Team</th><th rowspan="2">Year</th><th rowspan="2"><button @click="sort('bbe')">BBE {{ arrow('bbe') }}</button></th>
            <th rowspan="2"><button @click="sort('gb_pct')">GB% {{ arrow('gb_pct') }}</button></th>
            <th colspan="4">AIR = FB + LD + PU</th><th colspan="3">All Batted Balls</th><th colspan="6">Batted Ball Breakdown · / ALL BBE</th></tr>
            <tr><th v-for="key in keys.slice(1)" :key="key" :aria-sort="sortKey===key ? (descending?'descending':'ascending') : 'none'" :class="{selected:sortKey===key}"><button @click="sort(key)">{{ label(key) }} {{ arrow(key) }}</button></th></tr></thead>
          <tbody><tr v-for="(row,index) in rows" :key="row.player_id" :class="{focus:row.player_id===selected}">
            <td>{{ index+1 }}</td><td class="player"><NuxtLink :to="personal(row)"><MlbPlayerHeadshot :player-id="row.player_id" :name="row.name" :size="44" shape="circle" decorative /><span>{{ row.name }}<small v-if="row.source!=='official_summary'">Local types · direction unavailable</small></span></NuxtLink></td>
            <td>{{ row.team }}</td><td>{{ year }}</td><td>{{ row.bbe }}</td>
            <td v-for="key in keys" :key="key" :class="{selected:sortKey===key}">{{ percent(row.values[key]) }}</td>
          </tr></tbody>
        </table>
      </div>
      <p v-if="!rows.length">沒有符合篩選的打者。</p>
      <details><summary>來源與計算口徑</summary><p v-for="warning in data.warnings" :key="warning">{{ warning }}</p>
        <p v-if="data.source">官方摘要：<a :href="data.source.source_url" target="_blank" rel="noopener noreferrer">Baseball Savant</a> · 狀態 {{ data.source.state }} · 下載 {{ data.source.fetched_at.slice(0,10) }} · 來源截止 {{ data.source.source_through || '未提供' }}</p>
        <p v-else>本年度尚未收集官方方向摘要；只顯示可計算的本地擊球型態，方向保留空值。</p>
      </details>
    </template>
  </section>
</template>

<script setup lang="ts">
import BatterSprayPanel from './BatterSprayPanel.vue'
import type { BattedBallDataset,BattedBallRow } from '~/types/battedBall'
const props=withDefaults(defineProps<{embedded?:boolean;season?:number;playerId?:number}>(),{embedded:false})
const api=useApi(),route=useRoute(),router=useRouter()
const year=ref(Math.min(2026,Math.max(2021,props.season||Number(route.query.year)||2026)))
const minimum=ref(props.playerId||route.query.player?1:100),team=ref('All'),search=ref(''),selected=ref(props.playerId||Number(route.query.player)||0)
const data=shallowRef<BattedBallDataset|null>(null),pending=ref(true),error=ref('')
const sortKey=ref('pull_air_pct'),descending=ref(true)
const keys=['gb_pct','air_pct','fb_pct','ld_pct','pu_pct','pull_pct','straight_pct','oppo_pct','pull_gb_pct','straight_gb_pct','oppo_gb_pct','pull_air_pct','straight_air_pct','oppo_air_pct']
const teams=computed(()=>[...new Set(data.value?.rows.map(r=>r.team)||[])].sort())
const rows=computed(()=>{
  const needle=search.value.toLowerCase()
  return (data.value?.rows||[]).filter(r=>(!selected.value||r.player_id===selected.value)&&r.bbe>=Math.max(1,Number(minimum.value)||1)&&(team.value==='All'||r.team===team.value)&&(!needle||`${r.name} ${r.team}`.toLowerCase().includes(needle))).slice().sort((a,b)=>{
    const av=sortKey.value==='bbe'?a.bbe:a.values[sortKey.value],bv=sortKey.value==='bbe'?b.bbe:b.values[sortKey.value]
    if(av==null)return bv==null?a.player_id-b.player_id:1
    if(bv==null)return -1
    return (descending.value?bv-av:av-bv)||a.player_id-b.player_id
  })
})
let generation=0,controller:AbortController|undefined
async function load(){controller?.abort();controller=new AbortController();const id=++generation;pending.value=true;error.value='';data.value=null
  try{const value=await api.batterBattedBall(year.value,controller.signal);if(id===generation)data.value=value}
  catch{if(id===generation)error.value='擊球分布載入失敗。'}finally{if(id===generation)pending.value=false}}
function sort(key:string){descending.value=sortKey.value===key?!descending.value:true;sortKey.value=key}
function arrow(key:string){return sortKey.value===key?(descending.value?'↓':'↑'):'↕'}
function label(key:string){return key.replace('_pct','%').replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase()).replace(/Gb/g,'GB').replace(/Air/g,'AIR').replace(/Fb/g,'FB').replace(/Ld/g,'LD').replace(/Pu/g,'PU')}
function percent(value:number|null|undefined){return typeof value==='number'&&Number.isFinite(value)?`${value.toFixed(1)}%`:'—'}
function personal(row:BattedBallRow){return {path:'/batter-personal',query:{year:year.value,batter_id:row.player_id}}}
watch(year,()=>{if(!props.embedded)void router.replace({query:{...route.query,year:String(year.value)}});load()})
watch(()=>[props.season,props.playerId],()=>{if(props.embedded){if(props.season)year.value=props.season;selected.value=props.playerId||0;minimum.value=1}})
onMounted(load);onBeforeUnmount(()=>{generation++;controller?.abort()})
</script>

<style scoped>
.batted-page{max-width:1600px;margin:auto;padding:24px;display:grid;gap:16px}h1{margin:8px 0;font-size:36px}header>span{color:var(--brand-orange);font-weight:800}p,details{color:var(--color-muted-text);font-size:13px;line-height:1.6}.filters{display:grid;grid-template-columns:120px 150px 150px 1fr;gap:12px}label{display:grid;gap:6px;font-size:13px}input,select{min-height:40px;padding:8px;border:1px solid var(--color-border);border-radius:8px;background:var(--color-surface);color:var(--color-text);font:inherit}.table-scroll{overflow:auto;max-height:72vh;border:1px solid var(--color-border);border-radius:10px}table{border-collapse:separate;border-spacing:0;table-layout:fixed;width:1750px;font-size:14px;font-variant-numeric:tabular-nums}.rank-col{width:44px}.player-col{width:240px}.team-col,.year-col,.count-col{width:64px}.metric-col{width:88px}th,td{height:60px;padding:8px;border-bottom:1px solid var(--color-border);text-align:right}th{height:40px;background:var(--color-surface);font-size:12px}thead{position:sticky;top:0;z-index:3}th:first-child,td:first-child{text-align:center}.player{text-align:left;position:sticky;left:0;background:var(--color-background);z-index:1}.player a{display:flex;gap:10px;align-items:center;color:var(--color-text);font-weight:750;text-decoration:none}.player span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.player small{display:block;font-size:10px;color:var(--color-muted-text)}th button{border:0;padding:4px;background:transparent;color:inherit;font:inherit;font-weight:800;cursor:pointer}.selected{background:color-mix(in srgb,var(--brand-orange) 12%,var(--color-surface))}.focus td{border-bottom-color:var(--brand-orange)}@media(max-width:700px){.filters{grid-template-columns:1fr 1fr}.batted-page{padding:16px}}
@media(min-width:701px){.batted-page .filters{grid-template-columns:120px 150px 150px minmax(170px,1fr) minmax(170px,1fr)}}
.batted-page.embedded{max-width:none;padding:0;margin:0}
</style>
