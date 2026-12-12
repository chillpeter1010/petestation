<template>
  <div class="comparison" :class="{ 'comparison-dots': dots }">
    <div v-if="legend" class="comparison-legend">
      <span><i class="current-legend" />本期</span>
      <span><i class="reference" />對照組</span>
    </div>
    <details v-for="row in rows" :key="row.key" class="comparison-row">
      <summary>
        <strong class="metric-label">{{ shortLabels[row.key] || row.metric.label }}</strong>
        <div v-if="row.dots" class="dot-track" aria-hidden="true">
          <i v-if="row.dots.link" class="dot-link" :style="row.dots.link" />
          <i v-if="row.dots.reference !== null" class="dot reference-dot" :style="{ left: row.dots.reference }" />
          <i v-if="row.dots.current !== null" class="dot current-dot" :class="row.tone" :style="{ left: row.dots.current }" />
        </div>
        <div v-else class="metric-tracks" aria-hidden="true">
          <div class="track"><i :class="row.tone" :style="row.bars.current" /></div>
          <div class="track"><i class="reference" :style="row.bars.reference" /></div>
        </div>
        <div class="metric-values">
          <b :class="row.tone" :aria-label="`本期 ${reportValue(row.metric.current.value, row.metric.unit)}${toneLabel(row.tone)}`">{{ reportValue(row.metric.current.value, row.metric.unit) }}</b>
          <span class="reference-value" :aria-label="`對照組 ${reportValue(row.metric.reference.value, row.metric.unit)}`">{{ reportValue(row.metric.reference.value, row.metric.unit) }}</span>
        </div>
        <b class="metric-difference" :class="row.tone">
          {{ row.metric.delta_unit === 'pp' ? reportValue(row.metric.delta, 'number', true) + (row.metric.delta === null ? '' : ' pp') : reportValue(row.metric.delta, row.metric.delta_unit, true) }}
        </b>
      </summary>
      <div v-if="row.metric" class="metric-detail">
        <p>{{ row.metric.label }} · {{ row.metric.source === 'official_direction_events' ? '官方方向' : '逐球資料' }}</p>
        <dl>
          <div><dt>分母</dt><dd>{{ row.metric.current.denominator }}／{{ row.metric.reference.denominator }}</dd></div>
          <div><dt>覆蓋率</dt><dd>{{ coverage(row.metric.current.coverage) }}／{{ coverage(row.metric.reference.coverage) }}</dd></div>
          <div><dt>相對變化</dt><dd>{{ reportValue(row.metric.relative_change_pct, '%', true) }}</dd></div>
        </dl>
        <p v-if="row.metric.current.missing_reason || row.metric.reference.missing_reason">
          {{ row.metric.current.missing_reason || row.metric.reference.missing_reason }}
        </p>
        <slot name="detail" :metric-key="row.key" />
      </div>
    </details>
  </div>
</template>

<script setup lang="ts">
import type { BatterReport } from '~/types/batterReport'
import { reportComparisonBars, reportComparisonDots, reportComparisonTone, reportValue } from '~/utils/batterReportPresentation'

const props = withDefaults(defineProps<{
  entries: readonly (readonly [string, BatterReport['metrics'][string]])[]
  legend?: boolean
  dots?: boolean
}>(), { legend: true })
const rows = computed(() => props.entries.map(([key, metric]) => ({
  key, metric, tone: reportComparisonTone(key, metric.delta, metric.delta_unit),
  bars: reportComparisonBars(metric.current.value, metric.reference.value),
  dots: props.dots ? reportComparisonDots(metric.current.value, metric.reference.value) : null,
})))
const shortLabels: Record<string, string> = {
  ops: 'OPS', avg_bat_speed: '平均棒速', chase_pct: '追打率', avg_ev: '平均擊球初速',
  xbh_pct: '長打／打席', zone_swing_pct: '好球帶內出棒'
}
function coverage(value: number | null) {
  return reportValue(value === null ? null : value * 100, '%')
}
function toneLabel(tone: string) {
  return tone === 'better' ? '，優於對照組' : tone === 'worse' ? '，低於對照組表現' : ''
}
</script>

<style scoped>
.comparison { --report-better: #ff727a; --report-worse: #65d89e; --report-reference: #91caff; min-width: 0; }
.comparison-legend { display: flex; justify-content: flex-end; gap: 12px; font-size: .74rem; color: var(--color-muted-text); padding-block: 4px; }
.comparison-legend span { display: flex; gap: 5px; align-items: center; }
.comparison-legend i { width: 8px; height: 8px; border-radius: 2px; }
.current-legend { background: var(--color-foreground); }
.reference { background: var(--report-reference); }
.comparison-dots .comparison-legend i { border-radius: 50%; }
.comparison-dots .comparison-legend .reference { background: transparent; border: 1px solid var(--report-reference); }
.comparison-row { border-top: 1px solid var(--color-border); }
summary { list-style: none; cursor: pointer; display: grid; gap: 8px; align-items: center; grid-template-columns: minmax(100px, 1.3fr) minmax(22px, 1fr) minmax(68px, auto) minmax(58px, auto); min-height: 47px; }
summary::-webkit-details-marker { display: none; }
summary:hover .metric-label, summary:focus-visible .metric-label { color: var(--color-primary); }
.metric-label { font-size: .84rem; line-height: 1.25; overflow-wrap: anywhere; }
.metric-tracks, .metric-values { display: grid; gap: 4px; }
.track { position: relative; height: 4px; background: rgb(159 176 200 / 14%); border-radius: 2px; }
.track i { position: absolute; height: 100%; border-radius: inherit; }
.track .better { background: var(--report-better); }
.track .worse { background: var(--report-worse); }
.track .neutral { background: var(--color-foreground); }
.dot-track { position: relative; margin-inline: 8px; height: 2px; background: var(--color-border); }
.dot-link { position: absolute; height: 2px; background: var(--color-muted-text); }
.dot { position: absolute; top: 50%; transform: translate(-50%, -50%); border-radius: 50%; }
.reference-dot { width: 14px; height: 14px; border: 2px solid var(--report-reference); background: var(--color-surface); }
.current-dot { width: 7px; height: 7px; background: currentColor; }
.metric-values { text-align: right; gap: 1px; white-space: nowrap; font-size: .78rem; }
.reference-value { color: var(--report-reference); font-weight: 600; }
.metric-difference { text-align: right; font-size: .76rem; white-space: nowrap; }
.better { color: var(--report-better); }
.worse { color: var(--report-worse); }
.metric-detail { padding: 7px 11px 10px; border-left: 2px solid var(--color-border); font-size: .8rem; }
.metric-detail p { margin: 0 0 7px; color: var(--color-muted-text); }
.metric-detail dl { display: flex; flex-wrap: wrap; gap: 7px 14px; margin: 0 0 8px; }
.metric-detail dt { color: var(--color-muted-text); }
.metric-detail dd { margin: 0; }
@media(max-width:390px) { summary { grid-template-columns: minmax(72px, 1fr) minmax(16px, .6fr) auto auto; gap: 5px; } }
</style>
