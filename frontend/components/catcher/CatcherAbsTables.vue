<script setup lang="ts">
import { absRanks, bases, percent, roleNames, type AbsEvent } from '~/utils/catcherAbs'
import { leaderboardHeatStyle, leaderboardMetricValue, type LeaderboardDisplayMode } from '~/utils/leaderboardDisplay'
import type { TablePayload } from '~/types/api'

const props=defineProps<{
  year:number; mode:'player'|'team'|'detail'; population:AbsEvent[]; rows:AbsEvent[]; team:string; player:string
}>()
const minimum=ref(1), display=ref<LeaderboardDisplayMode>('actual'), heat=ref(true)
const limit=ref(50)
watch([()=>props.rows,()=>props.mode,minimum],()=>{limit.value=50})
const ranks=computed(()=>absRanks(props.population,props.mode==='player',minimum.value))
const columns=(labels:Record<string,string>)=>Object.entries(labels).map(([key,label])=>({key,label}))
const titles={player:'球員挑戰排行',team:'球隊挑戰排行',detail:'逐球挑戰明細'}
const table=computed<TablePayload>(()=>{
  if(props.mode==='detail'){
    return {
      columns:columns({date:'日期',team:'隊伍',name:'球員',group:'挑戰方',result:'判決',wpa:'WPA（百分點）',
        inning:'局',count:'球數',outs:'出局',base:'壘況',type:'球種',mph:'mph',x:'X (ft)',z:'Z (ft)',game:'Game',pa:'PA',pitch:'P'}),
      rows:[...props.rows].sort((a,b)=>(b.wpa??-Infinity)-(a.wpa??-Infinity)||b.date.localeCompare(a.date)).map(r=>({
        ...r,key:[r.game,r.pa,r.pitch].join('/'),player_id:r.id,group:roleNames[r.role],result:r.won?'改判':'維持',
        inning:r.inning+r.half,base:bases[r.bases],type:r.type??'—',mph:r.mph?.toFixed(1)??'—',
        x:r.x?.toFixed(2)??'—',z:r.z?.toFixed(2)??'—',wpa:r.wpa===null?'—':(100*r.wpa).toFixed(1)
      }))
    }
  }
  const player=props.mode==='player'
  const labels:Record<string,string>=player?{name:'球員'}:{}
  return {
    columns:columns({...labels,team:'球隊',group:'挑戰方',n:'挑戰',won:'改判',upheld:'維持',rate:display.value==='actual'?'改判率':'改判率 PR'}),
    rows:ranks.value.filter(r=>(!props.team || r.team===props.team) && (!props.player || String(r.player_id)===props.player))
      .map(r=>({...r,upheld:r.n-r.won,rate:leaderboardMetricValue(display.value,{rate:r.pr!},'rate',percent(r.rate))}))
  }
})
function link(row:Record<string,unknown>){
  const pitcher=row.role==='pitcher'
  return {path:pitcher?'/pitcher-personal':'/batter-personal',query:{year:props.year,[pitcher?'pitcher_id':'batter_id']:row.player_id}}
}
function cellStyle(row:Record<string,unknown>,column:{key:string}){
  return column.key==='rate'?leaderboardHeatStyle(row.pr as number|undefined,heat.value)??{}:{}
}
</script>

<template>
  <section class="rankings">
    <div v-if="mode!=='detail'" class="tools">
      <label>最少挑戰次數
        <select v-model.number="minimum"><option v-for="n in [1,5,10,20,30,50]" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <LeaderboardDisplayControls v-model:display-mode="display" v-model:heatmap-enabled="heat"/>
    </div>
    <p v-if="mode==='detail'">WPA 取該球主隊勝率變化，客隊挑戰時反向。這是挑戰方觀點的事後數值，無法歸因於挑戰本身。點欄名可排序。</p>
    <p v-else>改判率 PR 依當季與情境篩選、至少 {{ minimum }} 次挑戰計算。{{ mode==='player'?'球員按球隊與挑戰角色拆列，各角色分開比較。':'打方與守方分開比較。' }}球隊與球員選擇僅篩選顯示列。改判率越高 PR 越高，小樣本不代表穩定能力。</p>
    <p v-if="year===2025 && mode!=='team'">球員連結開啟本站 MLB 個人頁，部分 MiLB 球員可能沒有該年大聯盟紀錄。</p>
    <DataTable :key="mode" :title="titles[mode]" density="research" :table="table" :max-rows="limit" row-key="key"
      :link-column="mode==='team'?'':'name'" headshot-column="name" :headshot-size="44" :link-to="link"
      :cell-style-for="cellStyle" empty-text="沒有符合樣本門檻的資料。"/>
    <footer v-if="table.rows.length">
      <span>顯示 {{ Math.min(limit,table.rows.length) }} / {{ table.rows.length }} 筆</span>
      <button v-if="limit<table.rows.length" type="button" @click="limit+=100">再顯示 100 筆</button>
    </footer>
  </section>
</template>

<style scoped>
.rankings{min-width:0;display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}
.tools,footer{display:flex;flex-wrap:wrap;align-items:end;gap:14px;justify-content:space-between}
label{display:grid;gap:6px;font-weight:800;font-size:13px}
p,footer{color:var(--color-text-muted);font-size:14px;line-height:1.6;margin:0}
footer{align-items:center}
button,select{padding:8px 12px;background:var(--color-surface);border:1px solid var(--color-border-strong);border-radius:8px;color:var(--color-text);font:inherit;cursor:pointer}
button:hover{border-color:var(--color-primary)}
</style>
