<template>
  <section v-if="rows.length" class="diagnostic-plot"><h3>實際值 × 模型估計值</h3><div class="plot-scroll"><svg viewBox="0 0 650 450" role="img" aria-label="模型估計對實際結果散點圖">
    <rect x="65" y="20" width="555" height="350" class="plot-bg"/><line x1="65" y1="370" x2="620" y2="20" class="reference"/>
    <g v-for="tick in [0,.25,.5,.75,1]" :key="tick"><text :x="65+555*tick" y="392" text-anchor="middle">{{ number(domain[0]+span*tick) }}</text><text x="58" :y="374-350*tick" text-anchor="end">{{ number(domain[0]+span*tick) }}</text></g>
    <g v-for="row in rows" :key="row.player_id" tabindex="0" role="button" :aria-label="`${row.name}：實際${row.actual}，估計${row.predicted}`" @click="selected=row" @keydown.enter.prevent="selected=row" @keydown.space.prevent="selected=row"><MlbPlayerScatterHeadshot :player-id="row.player_id" :name="row.name" :x="65+(row.actual-domain[0])/span*555" :y="370-(row.predicted-domain[0])/span*350" :radius="selected?.player_id===row.player_id?13:9" :selected="selected?.player_id===row.player_id"/><title>{{ row.name }} · {{ number(row.actual) }} / {{ number(row.predicted) }}</title></g>
    <text x="345" y="427" text-anchor="middle">實際值</text><text x="15" y="195" transform="rotate(-90 15 195)" text-anchor="middle">模型估計值</text>
  </svg></div><p v-if="selected">{{ selected.name }} · 實際 {{ number(selected.actual) }} · 估計 {{ number(selected.predicted) }} · 殘差 {{ number(selected.actual-selected.predicted) }} <NuxtLink :to="{path:role==='pitcher'?'/pitcher-personal':'/batter-personal',query:role==='pitcher'?{year,pitcher_id:selected.player_id}:{year,batter_id:selected.player_id}}">球員頁</NuxtLink></p></section>
</template>
<script setup lang="ts">
import type {ModelObservation} from '~/types/researchModels'
const props=defineProps<{rows:ModelObservation[];role:'batter'|'pitcher';year:number}>()
const selected=ref<ModelObservation|null>(null)
const domain=computed(()=>{const v=props.rows.flatMap(r=>[r.actual,r.predicted]).filter(Number.isFinite);const lo=Math.min(...v),hi=Math.max(...v),gap=Math.max((hi-lo)*.06,.001);return [lo-gap,hi+gap]})
const span=computed(()=>domain.value[1]!-domain.value[0]!)
const number=(v:number)=>Number.isFinite(v)?v.toFixed(3):'—'
watch(()=>props.rows,()=>selected.value=null)
</script>
<style scoped>
.diagnostic-plot{min-width:0}.plot-scroll{max-width:100%;overflow-x:auto}svg{display:block;width:100%;min-width:450px}.plot-bg{fill:var(--color-background);stroke:var(--color-border)}.reference{stroke:var(--color-muted-text);stroke-dasharray:5 5}text{fill:var(--color-muted-text);font-size:11px}h3{font-size:16px}p{font-size:13px}a{color:var(--color-primary)}g[role=button]{cursor:pointer}
</style>
