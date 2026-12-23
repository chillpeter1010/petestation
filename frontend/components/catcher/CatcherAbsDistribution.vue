<script setup lang="ts">
import { absTotals, absZones, counts, percent, type AbsEvent, type AbsSeason } from '~/utils/catcherAbs'
const props=defineProps<{rows:AbsEvent[]; season:AbsSeason}>()
const dots=ref(false)
const zones=computed(()=>absZones(props.rows))
const frame=computed(()=>{
  const {bottom,top}=zones.value
  return top!=null && bottom!=null && top>bottom?{y:80*(5-top),height:80*(top-bottom)}:null
})
const pitchMix=computed(()=>{
  const reference=props.season.reference
  const totals=new Map<string,number>()
  for(const r of props.rows)if(r.type)totals.set(r.type,(totals.get(r.type)??0)+1)
  const n=Array.from(totals.values()).reduce((a,b)=>a+b,0)
  return [...new Set([...Object.keys(reference.counts),...totals.keys()])].map(type=>({
    type, n:totals.get(type)??0, share:n?100*(totals.get(type)??0)/n:null,
    ref:reference.n?100*(reference.counts[type]??0)/reference.n:null
  })).sort((a,b)=>b.n-a.n || (b.ref??0)-(a.ref??0))
})
const byCount=computed(()=>counts.map(label=>({label,...absTotals(props.rows.filter(r=>r.count===label))})))
const byOuts=computed(()=>[0,1,2].map(o=>({label:o+' 出局',...absTotals(props.rows.filter(r=>r.outs===o))})))
const byInning=computed(()=>Array.from({length:10},(_,i)=>({
  label:i===9?'10+':String(i+1),...absTotals(props.rows.filter(r=>i===9?r.inning>=10:r.inning===i+1))
})))
const share=ref(false)
</script>

<template>
  <div class="distribution">
    <section class="box zones">
      <header>
        <h2>挑戰位置</h2>
        <div class="switch"><button type="button" :aria-pressed="!dots" @click="dots=false">密度</button><button type="button" :aria-pressed="dots" @click="dots=true">逐球</button></div>
      </header>
      <div class="pair">
        <figure v-for="(panel,i) in zones.panels" :key="i" :class="{upheld:i===1}">
          <figcaption>{{ i===0?'改判':'維持原判' }} · {{ panel.points.length.toLocaleString() }} 球</figcaption>
          <svg viewBox="-28 -12 356 440" role="img" :aria-label="(i===0?'改判':'維持原判')+'的過壘位置，單位英尺'">
            <rect width="320" height="400" rx="8" fill="var(--color-background)" />
            <g class="grid">
              <path v-for="n in 4" :key="n" :d="'M0 '+n*80+'h320'" />
              <path v-for="n in 3" :key="n" :d="'M'+n*80+' 0v400'" />
            </g>
            <g fill="currentColor">
              <template v-if="dots">
                <circle v-for="(pt,j) in panel.points" :key="j" :cx="pt.x" :cy="pt.y" r="3.2" opacity=".66"><title>{{ pt.title }}</title></circle>
              </template>
              <template v-else>
                <rect v-for="cell in panel.cells" :key="cell.x+'-'+cell.y" :x="cell.x" :y="cell.y" width="9.6" height="9.6" rx="1" :opacity="Math.sqrt(cell.n/zones.peak)">
                  <title>{{ cell.n }} 球</title>
                </rect>
              </template>
            </g>
            <g v-if="frame" :transform="'translate(93.6 '+frame.y+')'" fill="none" stroke="var(--color-text)" stroke-width="2">
              <rect width="132.8" :height="frame.height" />
              <path v-for="k in 2" :key="k" :d="'M'+132.8*k/3+' 0v'+frame.height+'M0 '+frame.height*k/3+'h132.8'" stroke-width="1" opacity=".55" stroke-dasharray="4 4" />
            </g>
            <g text-anchor="middle" font-size="14" fill="var(--color-text-muted)">
              <text v-for="n in 5" :key="n" x="-14" :y="(5-n)*80+5">{{ n }}</text>
              <text v-for="n in 5" :key="'x'+n" :x="(n-1)*80" y="420">{{ n-3 }}</text>
            </g>
          </svg>
        </figure>
      </div>
      <p>捕手視角 · 橫向與高度皆為 ft。參考框採舊研究的左右 ±0.83 ft、篩選樣本的上下緣中位數，僅供定位。{{ dots?'每點一球。':'每格 0.125 ft，兩圖共用平方根色階，最深 '+zones.peak+' 球。' }}</p>
      <p v-if="rows.length>zones.panels[0].points.length+zones.panels[1].points.length">缺座標或超出圖面範圍的挑戰只計入統計。</p>
    </section>
    <section class="box">
      <header><h2>球種占比</h2><small>本次篩選 / 參考樣本</small></header>
      <div class="mix">
        <div v-for="p in pitchMix" :key="p.type">
          <div class="row"><strong>{{ p.type }} · {{ p.n }}</strong><span>{{ percent(p.share) }} / {{ percent(p.ref) }}</span></div>
          <div class="track"><i :style="{width:(p.share??0)+'%'}"/><b v-if="p.ref!==null" :style="{left:p.ref+'%'}"/></div>
        </div>
      </div>
      <p>金色為已知球種的挑戰占比。直線為{{ season.year===2026?'同期全部挑戰':'舊檔 MiLB 投球樣本' }}（{{ season.reference.start }} 至 {{ season.reference.end }}，{{ season.reference.n.toLocaleString() }} 球）。兩者分母不同，無法推算各球種被挑戰的機率。</p>
    </section>
    <section class="box">
      <header>
        <h2>局數分布</h2>
        <div class="switch"><button type="button" :aria-pressed="!share" @click="share=false">改判率</button><button type="button" :aria-pressed="share" @click="share=true">挑戰占比</button></div>
      </header>
      <div class="innings">
        <div v-for="item in byInning" :key="item.label" class="inning">
          <span>{{ item.label }} 局</span>
          <div class="track"><i :style="{width:(share?100*item.n/rows.length:item.rate??0)+'%'}" /></div>
          <strong>{{ percent(share?100*item.n/rows.length:item.rate) }}</strong>
          <small>{{ item.won }} / {{ item.n }}</small>
        </div>
      </div>
      <p>各列右側為改判數 / 挑戰數。10+ 合併延長賽。</p>
    </section>
    <section class="box">
      <header><h2>投球前的球數與出局數</h2></header>
      <div class="count-grid">
        <div v-for="item in [...byCount,...byOuts]" :key="item.label" class="tile">
          <strong>{{ item.label }}</strong>
          <b>{{ percent(item.rate) }}</b>
          <small>{{ item.won }} / {{ item.n }}</small>
        </div>
      </div>
      <p>球數以壞球－好球表示。每格顯示改判率與改判數 / 挑戰數，無挑戰時保留缺值。</p>
    </section>
  </div>
</template>

<style scoped>
.distribution{display:grid;grid-template-columns:1.14fr 1fr;gap:16px;font-variant-numeric:tabular-nums}
.box{min-width:0;padding:18px;border:1px solid var(--color-border);border-radius:12px;background:var(--color-surface);box-shadow:var(--shadow-sm)}
header,.row,.pair,.switch{display:flex;align-items:center;justify-content:space-between;gap:8px}
header,.row{flex-wrap:wrap}
header{margin-bottom:16px}
h2{font-size:18px;margin:0}
small,p,.row span{color:var(--color-text-muted);font-size:13px;line-height:1.55}
p{margin:14px 0 0}
button{border:1px solid var(--color-border-strong);background:var(--color-background);color:var(--color-text);border-radius:7px;font:inherit;font-weight:750;font-size:13px;padding:8px 12px;cursor:pointer}
button[aria-pressed=true]{background:var(--color-primary);color:var(--color-on-primary);border-color:var(--color-primary)}
.pair{align-items:start;gap:12px}
figure{width:50%;margin:0;color:#36af97;text-align:center;font-weight:800}
.upheld{color:var(--color-primary)}
svg{display:block;width:100%;max-height:470px;margin:10px auto 0}
.grid{fill:none;stroke:var(--color-border)}
.mix{display:grid;gap:13px;max-height:440px;overflow:auto;padding-right:8px;font-size:14px}
.track{height:7px;border-radius:5px;background:var(--color-border);position:relative;margin:5px 1px}
.track i{display:block;height:100%;background:var(--color-primary);border-radius:inherit}
.track b{position:absolute;width:2px;background:var(--color-text);top:-3px;height:13px}
.innings{display:grid;gap:15px;font-size:14px}
.inning{display:grid;grid-template-columns:56px minmax(25px,1fr) 62px 82px;align-items:center;text-align:right;gap:8px}
.inning span{text-align:left}
.count-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:7px}
.tile{display:grid;grid-template-columns:1fr auto;align-items:center;gap:5px;border-radius:8px;padding:10px;background:var(--color-background);font-size:14px}
.tile b{color:var(--color-primary)}
.tile small{grid-column:1/-1}
@media(max-width:1000px){.distribution{grid-template-columns:1fr}}
@media(max-width:600px){.box{padding:12px}.tile{display:flex;flex-direction:column;padding:8px 2px;font-size:13px}.tile small{font-size:12px}.pair{gap:4px}figcaption{font-size:13px}.inning{grid-template-columns:45px 1fr 51px 68px;gap:5px;font-size:13px}}
</style>
