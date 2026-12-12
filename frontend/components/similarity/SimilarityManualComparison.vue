<template>
  <section class="panel manual-comparison">
    <header><div><h2>A · 假想球路</h2><p>合成查詢，沒有球員身份或實測支持球數。</p></div><NuxtLink :to="similarityPlayerLink(detail.candidate,detail.year)" class="identity"><MlbPlayerHeadshot :player-id="detail.candidate.player_id" :name="detail.candidate.name" :size="56" :source-width="160" decorative shape="circle" /><div><strong>B · {{ detail.candidate.name }}</strong><p>{{ detail.candidate.teams.join('/') }} · {{ detail.candidate.hand }} · {{ detail.candidate.pitches }} 球</p></div></NuxtLink></header>
    <div class="scores"><div>自訂相似分數<strong>{{ fmt(detail.matching.score) }}</strong></div><div>A 配對比例<strong>{{ pct(detail.matching.query_coverage) }}</strong></div><div>B 配對覆蓋<strong>{{ pct(detail.matching.candidate_coverage) }}</strong></div><div>共同使用比例<strong>{{ pct(detail.matching.shared_mass) }}</strong></div></div>
    <p>成本：球形 {{ fmt(detail.matching.decomposition.shape,3) }} ＋ 比例差 {{ fmt(detail.matching.decomposition.usage,3) }} ＋ 未配對 {{ fmt(detail.matching.decomposition.unmatched,3) }} ＝ {{ fmt(detail.matching.distance,3) }}。A 的比例來自 {{ detail.canonical_query.usage_mode==='equal'?'明示等權':'手動使用比例' }}。</p>
    <div class="comparison-grid"><SimilarityPairPlot :detail="detail" :selected-pair="selectedPair" @select="selectedPair=$event" /><div><h3>逐對差異</h3><div class="pairs"><button v-for="(pair,i) in detail.matching.pairs" :key="i" :class="{active:selectedPair===i}" @click="selectedPair=i">{{ pair.query_pitch }} → {{ pair.candidate_pitch }} · {{ fmt(pair.distance,3) }}</button></div><p v-if="!detail.matching.pairs.length">沒有可保留的配對，已計入未配對成本。</p><template v-if="activePair"><p>{{ activePair.query_pitch }} → {{ activePair.candidate_pitch }}：A {{ pct(activePair.query_mass) }} ／ B {{ pct(activePair.candidate_mass) }}。差值為 B − A，環形角度取最短方向差。</p><DataTable density="research" :table="featureTable" :max-rows="12" row-key="key" /></template><h3>未配對球路</h3><p>A：{{ unmatched('query') }} ／ B：{{ unmatched('candidate') }}</p><p>B 未達球種門檻的來源剩餘比例 {{ pct(detail.matching.unknown_candidate_mass) }}，仍保留成本。</p></div></div>
  </section>
</template>
<script setup lang="ts">
import type {ManualComparison} from '~/types/similarity'
import type {TablePayload} from '~/types/api'
import {similarityNumber as fmt,similarityPlayerLink} from '~/utils/similarity'
import SimilarityPairPlot from './SimilarityPairPlot.vue'
const props=defineProps<{detail:ManualComparison}>(),selectedPair=ref(0),pct=(n:number)=>`${fmt(n*100)}%`
watch(()=>props.detail,()=>selectedPair.value=0)
const activePair=computed(()=>props.detail.matching.pairs[selectedPair.value])
const featureTable=computed<TablePayload>(()=>({columns:[['key','特徵'],['unit','單位'],['query','A 假想'],['candidate','B 實測'],['delta','B − A'],['scale','參考尺度'],['candidate_n','B 支持球']].map(([key,label])=>({key,label})),rows:(activePair.value?.features||[]).map(f=>({...f,query:fmt(f.query,2),candidate:fmt(f.candidate,2),delta:fmt(f.delta,2),scale:fmt(f.scale,2)}))}))
function unmatched(side:'query'|'candidate'){return props.detail.matching[side==='query'?'unmatched_query':'unmatched_candidate'].map(i=>props.detail[side==='query'?'query_profiles':'candidate_profiles'][i]?.pitch_type).join('、')||'無'}
</script>
<style scoped>
.panel{border:1px solid #303e54;padding:18px;min-width:0}.manual-comparison header{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}.identity{display:flex;align-items:center;gap:12px;color:#e3ecf8;text-decoration:none}.scores{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:18px 0}.scores>div{border:1px solid #303e54;padding:10px;color:#adbed3;font-size:12px}.scores strong{display:block;color:#e3ecf8;font-size:23px}.comparison-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px}.comparison-grid>div{min-width:0}.pairs{display:flex;gap:7px;flex-wrap:wrap}button{background:transparent;color:#deebfa;border:1px solid #52617b;border-radius:8px;padding:8px;cursor:pointer;font:inherit}.active{background:#efa633;color:#080a0e}p{color:#adbed3}h2{font-size:20px}h3{font-size:16px}@media(max-width:1050px){.comparison-grid{grid-template-columns:minmax(0,1fr)}}@media(max-width:600px){.scores{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
