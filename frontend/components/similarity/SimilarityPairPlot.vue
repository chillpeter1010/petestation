<template>
  <section class="pair-plot">
    <header><h3>配對球種平均位移</h3><span>A 橘色圓圈 · B 藍色方框</span></header>
    <svg viewBox="0 0 600 430" role="img" aria-label="配對球種平均水平及垂直位移圖">
      <g v-for="tick in ticks" :key="tick">
        <line :x1="x(tick)" y1="25" :x2="x(tick)" y2="365" stroke="#273244" />
        <line x1="65" :y1="y(tick)" x2="565" :y2="y(tick)" stroke="#273244" />
        <text :x="x(tick)" y="387" text-anchor="middle">{{ tick }}</text><text x="55" :y="y(tick)+4" text-anchor="end">{{ tick }}</text>
      </g>
      <line :x1="x(0)" y1="25" :x2="x(0)" y2="365" stroke="#71829a" />
      <line x1="65" :y1="y(0)" x2="565" :y2="y(0)" stroke="#71829a" />
      <g v-for="(pair,index) in detail.matching.pairs" :key="index" role="button" tabindex="0" :aria-label="`${pair.query_pitch} 對 ${pair.candidate_pitch}`"
        @click="emit('select',index)" @keydown.enter.prevent="emit('select',index)" @keydown.space.prevent="emit('select',index)">
        <line :x1="x(hb(detail.query_profiles[pair.query_index]!))" :y1="y(detail.query_profiles[pair.query_index]!.ivb_in)"
          :x2="x(hb(detail.candidate_profiles[pair.candidate_index]!))" :y2="y(detail.candidate_profiles[pair.candidate_index]!.ivb_in)"
          :stroke="index===selectedPair?'#fff':'#71829a'" :stroke-width="index===selectedPair?3:1.5" />
        <title>{{ pair.query_pitch }} → {{ pair.candidate_pitch }} · 距離 {{ pair.distance.toFixed(3) }}</title>
      </g>
      <g v-for="point in points" :key="point.key">
        <circle v-if="point.side==='A'" :cx="x(hb(point.p))" :cy="y(point.p.ivb_in)" r="8" :fill="getPitchColor(point.p.pitch_type)" stroke="#efa633" stroke-width="3" />
        <rect v-else :x="x(hb(point.p))-7" :y="y(point.p.ivb_in)-7" width="14" height="14" :fill="getPitchColor(point.p.pitch_type)" stroke="#a7d9fa" stroke-width="3" />
        <text :x="x(hb(point.p))+11" :y="y(point.p.ivb_in)-9">{{ point.side }} {{ point.p.pitch_type }}</text>
        <title>{{ point.side }} {{ point.p.pitch_name }} · HB {{ hb(point.p).toFixed(2) }} in · IVB {{ point.p.ivb_in.toFixed(2) }} in · {{ point.p.velocity.toFixed(1) }} mph · {{ point.p.core_n===null?'假想輸入':point.p.core_n+' 追蹤球' }}</title>
      </g>
      <text x="315" y="420" text-anchor="middle">{{ detail.hand_mode==='arm_side'?'臂側標準化水平位移':'捕手視角水平位移' }} HB（in）</text>
      <text transform="translate(17,200) rotate(-90)" text-anchor="middle">誘導垂直位移 IVB（in）</text>
    </svg>
    <div class="rose-heading"><h3>方向示意</h3><select v-model="direction" aria-label="方向圖欄位"><option value="spin_direction">觀察旋轉軸</option><option value="observed_direction">位移方向</option></select></div>
    <svg viewBox="0 0 600 250" role="img" aria-label="旋轉或位移方向示意圖">
      <circle cx="300" cy="120" r="88" fill="none" stroke="#45536b" />
      <line x1="212" y1="120" x2="388" y2="120" stroke="#273244" /><line x1="300" y1="32" x2="300" y2="208" stroke="#273244" />
      <text x="300" y="20" text-anchor="middle">0°</text><text x="400" y="124">90°</text><text x="300" y="232" text-anchor="middle">180°</text><text x="175" y="124">270°</text>
      <g v-for="point in directions" :key="point.key"><line x1="300" y1="120" :x2="point.x" :y2="point.y" :stroke="point.side==='A'?'#efa633':'#a7d9fa'" :stroke-dasharray="point.side==='B'?'5 4':undefined" stroke-width="2" />
        <circle :cx="point.x" :cy="point.y" r="5" :fill="getPitchColor(point.p.pitch_type)" /><title>{{ point.side }} {{ point.p.pitch_name }} · {{ point.angle.toFixed(1) }}°</title>
      </g>
    </svg>
    <p>這些是球種平均值與方向示意，並非逐球軌跡。跨左右投時只做明示的臂側標準化。缺方向值不繪製。</p>
  </section>
</template>
<script setup lang="ts">
import type {SimilarityPlotData,SimilarityPlotProfile} from '~/types/similarity'
import {getPitchColor} from '~/utils/pitchColors'
const props=defineProps<{detail:SimilarityPlotData;selectedPair:number}>(),emit=defineEmits<{select:[index:number]}>()
const direction=ref<'spin_direction'|'observed_direction'>('spin_direction')
const hb=(p:SimilarityPlotProfile)=>props.detail.hand_mode==='arm_side'&&p.hand==='L'?-p.hb_in:p.hb_in
const points=computed(()=>[...props.detail.query_profiles.map(p=>({p,side:'A',key:'A'+p.pitch_type})),...props.detail.candidate_profiles.map(p=>({p,side:'B',key:'B'+p.pitch_type}))])
const extent=computed(()=>Math.ceil(Math.max(25,...points.value.flatMap(({p})=>[Math.abs(hb(p))+6,Math.abs(p.ivb_in)+6]))/5)*5)
const ticks=computed(()=>Array.from({length:7},(_,i)=>Math.round((-1+i/3)*extent.value)))
const x=(v:number)=>65+(v+extent.value)/(2*extent.value)*500,y=(v:number)=>365-(v+extent.value)/(2*extent.value)*340
const directions=computed(()=>points.value.flatMap(point=>{let angle=point.p[direction.value];if(angle===null||!Number.isFinite(angle))return[];if(props.detail.hand_mode==='arm_side'&&point.p.hand==='L')angle=(360-angle)%360;return[{...point,angle,x:300+88*Math.sin(angle*Math.PI/180),y:120-88*Math.cos(angle*Math.PI/180)}]}))
</script>
<style scoped>
.pair-plot{min-width:0}.pair-plot header,.rose-heading{display:flex;justify-content:space-between;gap:12px;align-items:center;flex-wrap:wrap}.pair-plot h3{font-size:16px;margin:8px 0}.pair-plot span,.pair-plot p{font-size:12px;color:#a5b6cc}.pair-plot svg{width:100%;display:block}.pair-plot svg text{fill:#b8cce3;font-size:12px}.pair-plot [role=button]{cursor:pointer}.pair-plot [role=button]:focus{outline:2px solid #efa633}.pair-plot select{background:#080c12;color:#dce7f5;border:1px solid #45536b;padding:7px}
</style>
