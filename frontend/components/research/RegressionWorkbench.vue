<template>
  <section class="research-workbench" :aria-busy="loading">
    <header><h2>Regression · 關聯分析</h2><slot name="context" /></header>
    <p v-if="loading" role="status">正在載入研究資料…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!dataset || !dataset.rows.length">目前範圍沒有可用觀測資料。</p>
    <template v-else>
      <p v-for="warning in dataset.warnings" :key="warning" class="method">{{ warning }}</p>
      <p class="method">目前 {{ dataset.metrics.filter(canSelect).length }}／{{ dataset.metrics.length }} 個欄位有可用值；目錄包含尚未接入、未計算及不適用欄位，並非全部已開放。</p>
      <label class="availability-toggle"><input v-model="showUnavailable" type="checkbox">顯示未開放欄位（停用，原因見欄位目錄）</label>
      <div class="axis-controls">
        <label>搜尋欄位<input v-model="metricSearch" type="search" placeholder="名稱、類別或單位" /></label>
        <label>X axis<select v-model="xKey"><optgroup v-for="group in groups" :key="group.name" :label="group.name"><option v-for="metric in group.metrics" :key="metric.key" :value="metric.key" :disabled="!canSelect(metric)">{{ metric.label }} · {{ available(metric) }} 人{{ canSelect(metric) ? '' : ' · 不可用' }}</option></optgroup></select></label>
        <label>Y axis<select v-model="yKey"><optgroup v-for="group in groups" :key="group.name" :label="group.name"><option v-for="metric in group.metrics" :key="metric.key" :value="metric.key" :disabled="!canSelect(metric)">{{ metric.label }} · {{ available(metric) }} 人{{ canSelect(metric) ? '' : ' · 不可用' }}</option></optgroup></select></label>
        <button type="button" :disabled="!xMetric || !yMetric || xKey === yKey || cases.points.length < 3" @click="run">執行回歸</button>
      </div>
      <div class="definitions"><p v-for="metric in selectedMetrics" :key="metric.key"><strong>{{ metric.label }} · {{ metric.unit }}</strong> · {{ metric.description }}<br>分母／支持量：{{ metric.denominator || metric.support_unit }} · 最低 {{ metric.minimum_support }} {{ metric.support_unit }} · 原始尺度 {{ metric.scale }} · {{ direction(metric) }}</p></div>
      <p class="sample" aria-live="polite">候選 {{ cases.total }}；X 有效 {{ cases.xValid }}；Y 有效 {{ cases.yValid }}；共同有效 {{ cases.points.length }}；排除 {{ cases.excluded }}。每列等權重，使用全部有效觀測。</p>
      <p v-if="cases.excluded" class="method">排除狀態（可重疊）：{{ Object.entries(cases.reasons).map(([key, n]) => `${key}: ${n}`).join(' · ') }}</p>
      <p v-if="!result" role="status">{{ attempted ? '資料不足或軸沒有變異，無法估計；請調整條件。' : '尚未執行；條件或資料變更後需重新執行。' }}</p>
      <dl v-else class="result-grid" aria-live="polite">
        <div><dt>N</dt><dd>{{ result.n }}</dd></div><div><dt>Pearson r</dt><dd>{{ result.correlation.toFixed(3) }}</dd></div>
        <div><dt>Spearman ρ</dt><dd>{{ result.spearman?.toFixed(3) ?? '—' }}</dd></div><div><dt>R²</dt><dd>{{ result.rSquared.toFixed(3) }}</dd></div>
        <div><dt>斜率 · {{ fitUnit(yMetric) }}/{{ fitUnit(xMetric) }}</dt><dd>{{ result.slope.toPrecision(4) }}</dd></div>
        <div><dt>截距 · {{ fitUnit(yMetric) }}</dt><dd>{{ result.intercept.toPrecision(4) }}</dd></div>
        <div><dt>雙尾 p-value</dt><dd>{{ result.pValue < .001 ? '< 0.001' : result.pValue.toFixed(4) }}</dd></div>
      </dl>
      <div v-if="cases.points.length" class="plot-scroll">
        <svg viewBox="0 0 800 480" role="group" :aria-labelledby="`${plotId}-title`">
          <title :id="`${plotId}-title`">{{ xMetric?.label }} 與 {{ yMetric?.label }}；每點為一列觀測</title>
          <defs><clipPath :id="`${plotId}-clip`"><rect x="92" y="20" width="670" height="365" /></clipPath></defs>
          <rect class="plot-bg" x="92" y="20" width="670" height="365" />
          <g v-for="tick in ticks" :key="tick">
            <line class="grid" :x1="92 + tick * 670" :x2="92 + tick * 670" y1="20" y2="385" />
            <line class="grid" x1="92" x2="762" :y1="385 - tick * 365" :y2="385 - tick * 365" />
            <text :x="92 + tick * 670" y="410" text-anchor="middle">{{ format(xDomain[0] + tick * (xDomain[1] - xDomain[0]), xMetric) }}</text>
            <text x="84" :y="389 - tick * 365" text-anchor="end">{{ format(yDomain[0] + tick * (yDomain[1] - yDomain[0]), yMetric) }}</text>
          </g>
          <g :clip-path="`url(#${plotId}-clip)`">
            <line v-if="xReference !== null" class="reference" :x1="sx(xReference)" :x2="sx(xReference)" y1="20" y2="385" />
            <line v-if="yReference !== null" class="reference" x1="92" x2="762" :y1="sy(yReference)" :y2="sy(yReference)" />
            <line v-if="result" class="fit" :x1="sx(xDomain[0])" :x2="sx(xDomain[1])" :y1="sy(result.intercept + result.slope * xDomain[0])" :y2="sy(result.intercept + result.slope * xDomain[1])" />
            <g v-for="point in cases.points" :key="point.row.observation_id" class="point" :class="{ selected: point.row.observation_id === selectedObservationId }" tabindex="0" role="button" :aria-label="pointLabel(point)" @click="emit('select', point.row.observation_id)" @keydown.enter.prevent="emit('select', point.row.observation_id)" @keydown.space.prevent="emit('select', point.row.observation_id)">
              <circle class="point-hit-target" :cx="sx(point.x)" :cy="sy(point.y)" :r="point.row.observation_id === selectedObservationId ? 14 : 11" />
              <MlbPlayerScatterHeadshot :player-id="point.row.player_id" :name="point.row.name" :x="sx(point.x)" :y="sy(point.y)"
                :radius="point.row.observation_id === selectedObservationId ? 14 : 11" :selected="point.row.observation_id === selectedObservationId" />
              <title>{{ pointLabel(point) }}</title>
            </g>
          </g>
          <text class="axis-label" x="427" y="450" text-anchor="middle">{{ xMetric?.label }} · {{ xMetric?.unit }} · {{ direction(xMetric) }}</text>
          <text class="axis-label" x="16" y="205" transform="rotate(-90 16 205)" text-anchor="middle">{{ yMetric?.label }} · {{ yMetric?.unit }} · {{ direction(yMetric) }}</text>
        </svg>
      </div>
      <p v-if="xReference !== null || yReference !== null" class="method">虛線為相同範圍的來源參考值。</p>
      <p class="method">每點使用球員照片；無可用圖片時顯示姓名縮寫。</p>
      <p v-if="selectedRow" class="selection"><MlbPlayerHeadshot :player-id="selectedRow.player_id" :name="selectedRow.name" :size="44" decorative />已選：{{ selectedRow.name }} · {{ selectedRow.teams.join(' / ') }}<slot name="selected" :row="selectedRow" /></p>
      <p class="method">{{ dataset.scope.season }} · {{ dataset.scope.role }} · {{ dataset.scope.grain }} · {{ sourceDates }}<br>單變量 OLS 含截距；未提供信賴區間。相關與係數不代表因果，反覆選軸有多重探索風險；同分母、成分與模型 target 的關係須另行解讀。未宣稱樣本外預測能力。</p>
      <details><summary>欄位目錄與缺值原因（{{ dataset.metrics.length }}）</summary><ul><li v-for="metric in dataset.metrics" :key="metric.key"><strong>{{ metric.label }}</strong> · {{ metric.category }} · {{ available(metric) }}/{{ dataset.rows.length }} 有效 · {{ metric.formula }}<span v-if="reason(metric)"> · {{ reason(metric) }}</span></li></ul></details>
      <ResearchModelPanel v-if="dataset.scope.grain==='player_season' && !Object.keys(dataset.scope.filters).length && /^[a-f0-9]{64}$/.test(dataset.dataset_version)" :dataset="dataset" />
    </template>
  </section>
</template>

<script setup lang="ts">
import { useId } from 'vue'
import ResearchModelPanel from './ResearchModelPanel.vue'
import type { RegressionWorkbenchProps, RegressionWorkbenchEmits, ResearchMetric, ResearchObservation } from '~/types/researchWorkbench'
import { fitResearch, regressionCases, researchValue, researchDomain, researchFormat as format, researchSignature } from '~/utils/researchWorkbench'
const props = defineProps<RegressionWorkbenchProps>()
const emit = defineEmits<RegressionWorkbenchEmits>()
const xKey = ref(props.initialXKey || ''), yKey = ref(props.initialYKey || ''), metricSearch = ref('')
const showUnavailable = ref(false)
const result = shallowRef<ReturnType<typeof fitResearch>>(null), attempted = ref(false)
const instanceId = useId()
const plotId = computed(() => `${props.chartNamespace}-${instanceId}`.replace(/[^a-zA-Z0-9_-]/g, '-'))
const available = (metric: ResearchMetric) => (props.dataset?.rows || []).filter(row => researchValue(row, metric) !== null).length
const canSelect = (metric: ResearchMetric) => metric.kind !== 'metadata' && available(metric) > 0
const xMetric = computed(() => props.dataset?.metrics.find(m => m.key === xKey.value))
const yMetric = computed(() => props.dataset?.metrics.find(m => m.key === yKey.value))
const selectedMetrics = computed(() => [xMetric.value, yMetric.value].filter((m): m is ResearchMetric => Boolean(m)))
const cases = computed(() => regressionCases(props.dataset?.rows || [], xMetric.value, yMetric.value))
const xReference = computed(() => reference(xKey.value))
const yReference = computed(() => reference(yKey.value))
function reference(key: string): number | null { const v = props.referenceValues?.[key]; return typeof v === 'number' && Number.isFinite(v) ? v : null }
const xDomain = computed(() => researchDomain([...cases.value.points.map(p => p.x), ...(xReference.value === null ? [] : [xReference.value])]))
const yDomain = computed(() => researchDomain([...cases.value.points.map(p => p.y), ...(yReference.value === null ? [] : [yReference.value])]))
const selectedRow = computed(() => props.dataset?.rows.find(r => r.observation_id === props.selectedObservationId))
const groups = computed(() => {
  const grouped = new Map<string, ResearchMetric[]>()
  const needle = metricSearch.value.trim().toLowerCase()
  for (const metric of props.dataset?.metrics || []) {
    if (!showUnavailable.value && !canSelect(metric)) continue
    if (needle && !`${metric.label} ${metric.key} ${metric.category} ${metric.unit}`.toLowerCase().includes(needle) && ![xKey.value, yKey.value].includes(metric.key)) continue
    grouped.set(metric.category, [...(grouped.get(metric.category) || []), metric])
  }
  return [...grouped].map(([name, metrics]) => ({ name, metrics }))
})
const sourceDates = computed(() => Object.entries(props.dataset?.sources || {}).map(([key, source]) => `${key}: ${source.source_through || '來源截止日未提供'}${source.fetched_at ? `（下載 ${source.fetched_at.slice(0, 10)}）` : ''}`).join('；'))
const ticks = [0, .25, .5, .75, 1]
function direction(metric?: ResearchMetric) { return metric?.favorable_direction === 'higher' ? '高為佳' : metric?.favorable_direction === 'lower' ? '低為佳' : '描述性，無固定好壞方向' }
function fitUnit(metric?: ResearchMetric) { return metric?.scale === 'fraction_1' ? '比例 0–1' : metric?.scale === 'percent_100' ? '百分點' : metric?.unit }
function reason(metric: ResearchMetric) { return props.dataset?.rows.find(r => r.values[metric.key]?.reason)?.values[metric.key]?.reason }
function sx(x: number) { return 92 + (x - xDomain.value[0]) / (xDomain.value[1] - xDomain.value[0]) * 670 }
function sy(y: number) { return 385 - (y - yDomain.value[0]) / (yDomain.value[1] - yDomain.value[0]) * 365 }
function pointLabel(point: { row: ResearchObservation; x: number; y: number }) {
  return `${point.row.name} · ${point.row.teams.join('/')} · ${xMetric.value?.label} ${format(point.x, xMetric.value)} (n=${point.row.values[xKey.value]?.supported_n ?? '—'}) · ${yMetric.value?.label} ${format(point.y, yMetric.value)} (n=${point.row.values[yKey.value]?.supported_n ?? '—'})`
}
function run() {
  if (!props.dataset) return
  result.value = fitResearch(props.dataset.rows, xMetric.value, yMetric.value); attempted.value = true
  emit('run', { dataset_version: props.dataset.dataset_version, scope_id: props.dataset.scope_id, x_key: xKey.value, y_key: yKey.value,
    observation_ids: props.dataset.rows.map(r => r.observation_id), method: 'ols', weighting: 'equal_observation' })
}
watch(() => props.dataset?.metrics, () => {
  if (!props.dataset) return
  const allowed = props.dataset?.metrics.filter(canSelect) || []
  if (!allowed.some(m => m.key === xKey.value)) xKey.value = allowed[0]?.key || ''
  if (!allowed.some(m => m.key === yKey.value)) yKey.value = allowed.find(m => m.key !== xKey.value)?.key || ''
}, { immediate: true })
watch([() => props.initialXKey, () => props.initialYKey], ([x, y]) => { if (x) xKey.value = x; if (y) yKey.value = y })
watch([xKey, yKey], () => emit('axes', xKey.value, yKey.value))
watch(() => [researchSignature(props.dataset, props.dataset?.rows || [], xKey.value, yKey.value), props.loading, props.error], () => {
  result.value = null; attempted.value = false; emit('invalidate')
}, { flush: 'sync' })
</script>

<style scoped>
.research-workbench { padding: 20px; border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-surface); min-width: 0; }
h2 { margin-top: 0; font-size: 24px; } .axis-controls { display: grid; grid-template-columns: minmax(140px, .8fr) 1fr 1fr auto; gap: 12px; align-items: end; }
label { display: grid; gap: 6px; font-size: 13px; } input, select, button { min-height: 42px; min-width: 0; border: 1px solid var(--color-border); border-radius: 7px; padding: 8px; background: var(--color-background); color: var(--color-foreground); font: inherit; }
button { background: var(--color-primary); color: var(--color-on-primary); cursor: pointer; } button:disabled { opacity: .5; cursor: not-allowed; }
.method, .definitions, .sample { font-size: 12px; color: var(--color-muted-text); line-height: 1.6; } .definitions { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.availability-toggle { display: flex; align-items: center; gap: 8px; margin: 10px 0; } .availability-toggle input { min-height: auto; }
.result-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 12px; } dt { font-size: 12px; color: var(--color-muted-text); } dd { margin: 6px 0; font-size: 20px; font-variant-numeric: tabular-nums; }
.plot-scroll { overflow-x: auto; } svg { display: block; width: 100%; min-width: 720px; } .plot-bg { fill: var(--color-background); stroke: var(--color-border); } .grid { stroke: var(--color-border); } text { fill: var(--color-muted-text); font-size: 11px; } .axis-label { font-weight: 700; }
.point { cursor: pointer; } .point-hit-target { fill: transparent; } .point.selected .point-hit-target, .point:focus .point-hit-target { stroke: var(--color-primary); stroke-width: 3; } .fit { stroke: var(--color-primary); stroke-width: 2; }
.reference { stroke: var(--color-muted-text); stroke-dasharray: 5 5; }
.selection { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; } details { font-size: 12px; line-height: 1.6; } summary { cursor: pointer; }
.selection :deep(a) { display: inline-flex; align-items: center; min-height: 36px; padding: 7px 14px; border: 1px solid var(--color-border); border-radius: 999px; color: var(--color-text); background: var(--color-surface); font-weight: 750; text-decoration: none; }
.selection :deep(a:hover), .selection :deep(a:focus-visible) { border-color: var(--brand-orange); color: #111; background: var(--brand-orange); }
@media(max-width: 800px) { .axis-controls { grid-template-columns: 1fr 1fr; } .definitions { grid-template-columns: 1fr; } svg { min-width: 560px; min-height: 320px; } }
@media(max-width: 480px) { .axis-controls { grid-template-columns: 1fr; } }
</style>
