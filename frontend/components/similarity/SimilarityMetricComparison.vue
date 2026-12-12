<template>
 <section class="metric-comparison"><header><h3>{{ kind==='composition'?'分布輪廓比較':'固定母體的標準差座標' }}</h3><span>A 橘色 · B 藍色</span></header><p>{{ kind==='composition'?'橫軸為原始百分比，包含未分類／未追蹤。':'0為該年度模式母體平均；正負只代表數值較高／低，不是能力好壞。' }}</p>
  <div v-for="field in features" :key="field.key" class="metric-row"><div class="metric-label"><strong>{{ field.label }}</strong><span>A {{ format(field.query,field.unit) }} ／ B {{ format(field.candidate,field.unit) }}</span></div><svg viewBox="0 0 600 53" role="img" :aria-label="`${field.label}，A ${field.query}，B ${field.candidate} ${field.unit}`"><line :x1="x(0)" y1="1" :x2="x(0)" y2="47" stroke="#6c7e96" /><rect :x="left(a(field))" y="6" :width="width(a(field))" height="12" rx="3" fill="#efa633" /><circle :cx="x(a(field))" cy="12" r="3" fill="#efa633" /><rect :x="left(b(field))" y="26" :width="width(b(field))" height="12" rx="3" fill="#a7d9fa" /><circle :cx="x(b(field))" cy="32" r="3" fill="#a7d9fa" /><title>A 分母支持 {{ field.query_cell.supported_n }} · B 分母支持 {{ field.candidate_cell.supported_n }}；{{ field.query_cell.denominator }} ／ {{ field.candidate_cell.denominator }}</title></svg></div>
  <div class="axis"><span>{{ kind==='composition'?'0%':(-extent).toFixed(1)+' SD' }}</span><span>{{ kind==='composition'?'50%':'0' }}</span><span>{{ kind==='composition'?'100%':extent.toFixed(1)+' SD' }}</span></div>
 </section>
</template>
<script setup lang="ts">
import type {BatterSimilarityTerm} from '~/types/batterSimilarity'
const props=defineProps<{features:BatterSimilarityTerm[];kind:'scalar'|'composition'}>()
const a=(f:BatterSimilarityTerm)=>props.kind==='composition'?f.query:f.query_z??0,b=(f:BatterSimilarityTerm)=>props.kind==='composition'?f.candidate:f.candidate_z??0
const extent=computed(()=>Math.ceil(Math.max(3,...props.features.flatMap(f=>[Math.abs(a(f)),Math.abs(b(f))]))*2)/2)
const x=(value:number)=>props.kind==='composition'?value/100*600:300+value/extent.value*300
const left=(value:number)=>Math.min(x(0),x(value)),width=(value:number)=>Math.abs(x(value)-x(0))
const format=(n:number,unit:string)=>`${n.toFixed(unit==='native'?3:2)}${unit==='%'?'%':unit==='native'?'':' '+unit}`
</script>
<style scoped>
.metric-comparison{min-width:0}.metric-comparison header,.metric-label{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.metric-comparison h3{font-size:16px;margin:0}.metric-comparison p,.metric-comparison span{font-size:12px;color:#adbed3}.metric-row{padding:9px 0;border-bottom:1px solid #263246}.metric-row svg{display:block;width:100%;height:auto}.axis{display:flex;justify-content:space-between;margin-top:6px}.metric-label strong{font-size:13px}
</style>
