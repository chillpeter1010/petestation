<script setup lang="ts">
import { absSituation, absTotals, bases, counts, initialAbsFilters, percent, roleNames, type AbsSeason, type AbsRole } from '~/utils/catcherAbs'

const api=useApi()
const year=ref(useRoute().query.year==='2025'?2025:2026)
const season=shallowRef<AbsSeason>()
const loading=ref(true), failed=ref(false)
const filters=reactive(initialAbsFilters())
const modes={overview:'挑戰分布',player:'球員排行',team:'球隊排行',detail:'逐球明細'} as const
const mode=ref<keyof typeof modes>('overview')
let request:AbortController|undefined
function reset(){Object.assign(filters,initialAbsFilters())}
async function load(){
  request?.abort()
  const controller=new AbortController()
  request=controller
  loading.value=true
  failed.value=false
  season.value=undefined
  try{
    const data=await api.catcherAbs(year.value,controller.signal)
    if(controller.signal.aborted)return
    if(data.year!==year.value || !Array.isArray(data.rows))throw new Error('ABS season mismatch')
    season.value=data
  }catch{
    if(!controller.signal.aborted)failed.value=true
  }finally{
    if(!controller.signal.aborted)loading.value=false
  }
}
onMounted(load)
onBeforeUnmount(()=>request?.abort())
watch(year,()=>{reset();void load()})
watch(()=>filters.role,()=>{filters.team='';filters.player=''})
watch(()=>filters.team,()=>{filters.player=''})
watch(mode,next=>{if(next==='team')filters.player='';if(next!=='detail')filters.result=''})
const all=computed(()=>season.value?.rows??[])
const roles=computed<AbsRole[]>(()=>year.value===2025?['catcher','batter']:['catcher','pitcher','batter'])
const pool=computed(()=>absSituation(all.value,{...initialAbsFilters(),role:filters.role}))
const teams=computed(()=>[...new Set(pool.value.map(r=>r.team))].sort())
const players=computed(()=>[...new Map(pool.value.filter(r=>!filters.team||r.team===filters.team)
  .map(r=>[r.id,r.name])).entries()].sort((a,b)=>a[1].localeCompare(b[1])))
const types=computed(()=>[...new Set(all.value.flatMap(r=>r.type?[r.type]:[]))].sort())
const population=computed(()=>absSituation(all.value,filters))
const rows=computed(()=>population.value.filter(r=>(!filters.team||r.team===filters.team) &&
  (!filters.player||String(r.id)===filters.player) && (mode.value!=='detail'||!filters.result||r.won===(filters.result==='won'))))
const totals=computed(()=>absTotals(rows.value))
const breakdown=computed(()=>roles.value.map(role=>({role,...absTotals(rows.value.filter(r=>r.role===role))})))
const advanced=computed(()=>[filters.inning,filters.half,filters.count,filters.outs,filters.bases,filters.stand,filters.types.length].filter(Boolean).length)
const fmt=(n:number)=>n.toLocaleString('en-US')
</script>

<template>
  <main class="abs-page">
    <ComparisonPageHeader eyebrow="Catcher Station · Challenge" title="ABS 挑戰研究"
      description="從挑戰方觀點比較改判位置、球種與球數。改判率只計已提出挑戰的球。"
      back-to="/fielders/catchers" back-label="Catcher Station" />
    <section class="filters panel" aria-label="挑戰篩選">
      <div class="primary">
        <label>Season<select v-model.number="year"><option :value="2026">2026 MLB</option><option :value="2025">2025 MiLB</option></select></label>
        <label>挑戰方<select v-model="filters.role">
          <option value="">全部角色</option><option v-for="role in roles" :key="role" :value="role">{{ roleNames[role] }}</option>
          <option v-if="year===2026" value="defense">守方合計</option>
        </select></label>
        <label>球隊<select v-model="filters.team"><option value="">全部球隊</option><option v-for="team in teams" :key="team">{{ team }}</option></select></label>
        <label v-if="mode!=='team'">挑戰球員<select v-model="filters.player"><option value="">全部球員</option>
          <option v-for="[id,name] in players" :key="id" :value="String(id)">{{ name }}</option>
        </select></label>
        <button type="button" @click="reset">重設篩選</button>
      </div>
      <details>
        <summary>情境篩選 · {{ advanced }} 項</summary>
        <div class="secondary">
          <label>局數<select v-model="filters.inning"><option value="">全部</option><option v-for="i in 9" :key="i" :value="String(i)">{{ i }} 局</option><option>10+</option></select></label>
          <label>半局<select v-model="filters.half"><option value="">全部</option><option>上</option><option>下</option></select></label>
          <label>壞球－好球<select v-model="filters.count"><option value="">全部</option><option v-for="count in counts" :key="count">{{ count }}</option></select></label>
          <label>出局數<select v-model="filters.outs"><option value="">全部</option><option>0</option><option>1</option><option>2</option></select></label>
          <label>壘況<select v-model="filters.bases"><option value="">全部</option><option v-for="(label,i) in bases" :key="label" :value="String(i)">{{ label }}</option></select></label>
          <label>打者站位<select v-model="filters.stand"><option value="">全部</option><option value="L">左打</option><option value="R">右打</option></select></label>
        </div>
        <fieldset><legend>球種 · 未勾選時包含全部</legend>
          <label v-for="pitch in types" :key="pitch"><input v-model="filters.types" type="checkbox" :value="pitch">{{ pitch }}</label>
        </fieldset>
      </details>
    </section>
    <p v-if="loading" role="status">正在讀取 {{ year }} 挑戰紀錄…</p>
    <p v-else-if="failed || !season" role="alert">無法載入 ABS 研究資料。 <button type="button" @click="load">重試</button></p>
    <template v-else>
      <div class="source"><strong>{{ year===2026?'MLB · 部分賽季':'MiLB · 打者及捕手' }}</strong>
        <span>{{ season.start }} 至 {{ season.end }} · 原始樣本 {{ fmt(season.rows.length) }} 球</span>
        <span>Baseball Savant · 研究快照</span>
      </div>
      <nav aria-label="ABS 研究檢視">
        <button v-for="(name,key) in modes" :key="key" type="button" :aria-pressed="mode===key" @click="mode=key">{{ name }}</button>
        <label v-if="mode==='detail'">判決<select v-model="filters.result"><option value="">全部結果</option><option value="won">改判</option><option value="held">維持原判</option></select></label>
      </nav>
      <p v-if="!rows.length" class="panel empty" role="status">沒有符合目前條件的挑戰。 <button type="button" @click="reset">重設篩選</button></p>
      <template v-else>
        <section class="score panel" aria-label="挑戰摘要" aria-live="polite">
          <div><span>挑戰次數</span><b>{{ fmt(totals.n) }}</b></div>
          <div><span>改判</span><b>{{ fmt(totals.won) }}</b></div>
          <div><span>維持原判</span><b>{{ fmt(totals.n-totals.won) }}</b></div>
          <div class="rate"><span>{{ filters.result?'已依判決篩選':'改判率' }}</span><b>{{ filters.result?'—':percent(totals.rate) }}</b></div>
        </section>
        <div v-if="(!filters.role||filters.role==='defense')&&!filters.result" class="breakdown">
          <span v-for="r in breakdown.filter(b=>b.n)" :key="r.role">{{ roleNames[r.role] }}　{{ fmt(r.won) }} / {{ fmt(r.n) }} · {{ percent(r.rate) }}</span>
        </div>
        <CatcherAbsDistribution v-if="mode==='overview'" :rows="rows" :season="season"/>
        <CatcherAbsTables v-else :mode="mode" :year="year" :population="population" :rows="rows" :team="filters.team" :player="filters.player"/>
      </template>
      <details class="panel notes"><summary>研究口徑與資料限制</summary>
        <p>資料取自 abs2025 的 Savant 匯出檔。每次挑戰依場次、打席和球次去重。2025 MiLB 使用打者及捕手的分類檔。2026 MLB 使用打者、捕手及投手的挑戰檔，未再合併被挑戰打者的鏡像資料。</p>
        <p>2026 沿用舊研究標記，打者挑戰後判為壞球，或守方挑戰後判為好球，計為改判。球隊以該球挑戰者所屬的攻守方認定。改判率為改判數除以已知結果的挑戰數，無法代表未挑戰球的判決品質或捕手接捕能力。</p>
      </details>
    </template>
  </main>
</template>

<style scoped>
.abs-page{display:grid;grid-template-columns:minmax(0,1fr);gap:18px;padding:24px;color:var(--color-text);font-variant-numeric:tabular-nums}
.panel{border:1px solid var(--color-border);border-radius:12px;background:var(--color-surface);box-shadow:var(--shadow-sm);padding:16px}
.primary,.secondary{display:grid;grid-template-columns:repeat(3,minmax(115px,155px)) minmax(205px,320px) max-content;align-items:end;gap:14px}
.secondary{grid-template-columns:repeat(auto-fit,minmax(116px,1fr));margin-top:14px}
label{display:grid;gap:7px;font-size:13px;color:var(--color-text-muted);font-weight:800;min-width:0}
select,button{min-height:42px;border:1px solid var(--color-border-strong);background:var(--color-surface);color:var(--color-text);font:inherit;font-weight:750;font-size:14px;border-radius:8px;padding:0 12px;cursor:pointer;min-width:0}
select{width:100%}
button[aria-pressed=true]{color:var(--color-on-primary);background:var(--color-primary);border-color:var(--color-primary)}
button:hover{border-color:var(--color-primary)}
:is(summary,button,input,select):focus-visible{outline:2px solid var(--color-primary);outline-offset:3px}
.filters details{margin-top:14px;border-top:1px solid var(--color-border);padding-top:12px}
summary{cursor:pointer;font-size:14px;font-weight:800}
.source,.breakdown,nav,fieldset,fieldset label,nav label{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.source,.breakdown,.notes p{font-size:14px;line-height:1.55;color:var(--color-text-muted)}
.source strong,.rate b{color:var(--color-primary)}
.source span:last-child,nav label{margin-left:auto}
nav label select{width:auto}
fieldset{border:0;margin:14px 0 0;padding:0;gap:10px 16px}
legend{font-weight:700;font-size:13px;margin-bottom:9px}
input{accent-color:var(--color-primary)}
.score{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:20px}
.score div{display:grid;gap:4px;padding-left:14px;border-left:3px solid var(--color-border)}
.score .rate{border-color:var(--color-primary)}
.score span{font-size:13px;color:var(--color-text-muted);font-weight:750}
.score b{font-size:clamp(22px,2.4vw,34px)}
.breakdown{gap:10px 24px}
@media(max-width:950px){.primary{grid-template-columns:repeat(2,minmax(0,1fr))}.source span:last-child{margin-left:0}}
@media(max-width:620px){.abs-page{padding:12px;gap:12px}.score,nav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.score{padding:14px}.primary{gap:10px}.primary label:nth-child(4),nav label{grid-column:1/-1}nav label{margin:0}select{padding:0 6px}}
</style>
