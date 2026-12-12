<template>
  <section class="period-report" aria-label="打者週月報">
    <div class="report-filters">
      <label>報告週期<select v-model="filters.period"><option value="week">週報</option><option value="month">月報</option></select></label>
      <label class="period-choice">{{ filters.period === 'month' ? '選擇月份' : '選擇週次' }}
        <select v-model="selectedPeriod">
          <option value="">最近完整{{ filters.period === 'month' ? '月' : '週' }}{{ defaultPeriodLabel ? ` · ${defaultPeriodLabel}` : '' }}</option>
          <option v-if="selectedPeriod && !periodChoices.some(choice => choice.start === selectedPeriod)" :value="selectedPeriod">{{ selectedPeriod }}</option>
          <option v-for="choice in periodChoices" :key="choice.start" :value="choice.start">{{ choice.label }}</option>
        </select>
      </label>
      <label>比較基準<select v-model="filters.baseline"><option v-for="[key, label] in reportBaselines" :key="key" :value="key">{{ label }}</option></select></label>
      <details class="toolbar-menu">
        <summary>篩選</summary>
        <div class="menu-body menu-filters">
          <label>對戰手別<select v-model="filters.hand"><option v-for="[key, label] in reportHands" :key="key" :value="key">{{ label }}</option></select></label>
          <label>球種家族<select v-model="filters.family"><option v-for="[key, label] in reportFamilies" :key="key" :value="key">{{ label }}</option></select></label>
          <label>球數<select v-model="filters.count"><option v-for="[key, label] in reportCounts" :key="key" :value="key">{{ label }}</option></select></label>
        </div>
      </details>
      <details class="toolbar-menu">
        <summary>報告操作</summary>
        <div class="menu-body report-actions">
          <button type="button" @click="filters.anchor = ''">最近完整期</button>
          <button v-if="sourceThrough" type="button" @click="filters.anchor = sourceThrough">資料截止所在期</button>
          <button type="button" :disabled="pending" @click="refresh">重新讀取</button>
          <button v-if="report" type="button" @click="copyLink">複製報告連結</button>
          <button v-if="report" type="button" @click="exportReport">匯出 JSON</button>
        </div>
      </details>
    </div>
    <p v-if="actionStatus" role="status" class="action-status">{{ actionStatus }}</p>
    <label v-if="manualLink">報告連結<input :value="manualLink" readonly @focus="selectLink" /></label>
    <p v-if="pending" role="status" class="state-message">{{ report ? '正在檢查資料更新…' : '正在讀取報告…' }}</p>
    <p v-if="error" role="alert" class="state-message state-error">
      {{ error }}<template v-if="stale && report"> 目前顯示同條件上次成功的報告，來源截至 {{ report.data_through }}，本期觀察截至 {{ report.analysis_through }}。</template>
    </p>

    <template v-if="report">
      <section class="report-poster">
        <header class="report-header">
          <div>
            <h2>{{ playerName || `打者 #${batterId}` }} <small v-if="report.teams.length">({{ report.teams.join('／') }})</small></h2>
            <p>{{ filters.period === 'month' ? '月報' : '週報' }} · {{ reportWindowLabel(report.window) }}</p>
          </div>
          <SiteBrandMark />
        </header>
        <div class="score-strip">
          <b>{{ report.totals.games }} 場</b><b>{{ report.totals.pa }} 打席</b><b>{{ report.totals.pitches }} 球</b>
          <b>{{ report.totals.swings }} 揮棒</b><b>{{ report.totals.bbe }} BBE</b>
          <small>{{ reportScope(report) }}</small>
        </div>
        <p v-if="report.status === 'no_pitches'" class="state-message">這個期間沒有投球資料。</p>
        <div class="report-two-columns poster-grid">
          <section class="report-section">
            <div class="section-heading">
              <h3>本期與對照組</h3>
              <details class="metric-picker">
                <summary>選擇摘要指標（{{ chosenMetrics.length }}／6）</summary>
                <div class="metric-options">
                  <label v-for="[key, metric] in metricEntries" :key="key">
                    <input type="checkbox" :checked="chosenMetrics.includes(key)"
                      :disabled="!chosenMetrics.includes(key) && chosenMetrics.length >= 6" @change="toggleMetric(key)" />
                    {{ metric.label }}
                  </label>
                </div>
              </details>
            </div>
            <BatterReportComparisonChart :entries="cards" dots />
            <p v-if="!cards.length">展開選單可選最多六項摘要指標。</p>
          </section>
          <section class="report-section pitch-mix">
            <div class="section-heading">
              <h3>來球分布</h3>
              <div class="mix-toggle" role="group" aria-label="來球分布圖表">
                <button type="button" :aria-pressed="mixView === 'mix'" @click="mixView = 'mix'">球種比例</button>
                <button type="button" :aria-pressed="mixView === 'movement'" @click="mixView = 'movement'">Movement</button>
              </div>
            </div>
            <template v-if="mixView === 'movement'">
              <p v-if="report.pitches.length && report.pitches[0]?.h_break === undefined">
                這份報告快照未含位移資料。<button type="button" :disabled="pending" @click="refresh">重新讀取</button>
              </p>
              <BatterReportPitchPanel v-else :pitches="report.pitches" :evidence-keys="evidenceKeys" movement />
            </template>
            <template v-else>
              <div v-if="report.season_pitch_mix" class="mix-legend">
                <span><i /> 本期</span><span><i class="dashed" /> 本季截至本期期末</span>
              </div>
              <div class="mix-heading"><span>左投 · {{ report.pitch_mix.L.pitches }} 球</span><b>球種｜全部</b><span>右投 · {{ report.pitch_mix.R.pitches }} 球</span></div>
              <div v-for="row in mixRows" :key="row.key" class="mix-row" :style="{ '--family-color': row.color }">
                <div v-for="side in mixSides" :key="side" class="mix-side" :class="side">
                  <div class="mix-values">
                    <span>{{ mixRate(row.current?.[side].families[row.key]?.pct) }}</span>
                    <small v-if="row.season">{{ mixRate(row.season[side].families[row.key]?.pct) }}</small>
                  </div>
                  <div class="mix-tracks" aria-hidden="true">
                    <div class="mix-track"><i :style="{ width: mixWidth(row.current?.[side].families[row.key]?.pct) }" /></div>
                    <div v-if="row.season" class="mix-track season-track"><i :style="{ width: mixWidth(row.season[side].families[row.key]?.pct) }" /></div>
                  </div>
                </div>
                <span class="mix-type"><b>{{ row.label }}</b><small>{{ mixRate(row.current?.all.families[row.key]?.pct) }}</small>
                  <small v-if="row.season" class="mix-season-rate">{{ mixRate(row.season.all.families[row.key]?.pct) }}</small>
                </span>
              </div>
            </template>
          </section>
        </div>
        <div class="report-analysis">
          <section class="report-section">
            <div class="section-heading"><h3>本期變化</h3>
              <button v-if="selectedInsight" type="button" @click="selectedInsight = null">清除球點標示</button>
            </div>
            <BatterReportComparisonChart v-if="insightEntries.length" :entries="insightEntries">
              <template #detail="{ metricKey }">
                <template v-for="item in report.insights.filter(item => item.metric === metricKey)" :key="item.metric">
                  <p>{{ item.text }}</p>
                  <p>對照組扣除重疊期間後的支持量 {{ item.independent_reference_n }}</p>
                  <p v-if="item.mix_caveat">{{ item.mix_caveat }}</p>
                  <button type="button" :aria-pressed="selectedInsight === item.metric" @click="toggleInsight(item.metric)">
                    {{ selectedInsight === item.metric ? '取消標示' : `標示 ${item.pitch_keys.length} 球` }}
                  </button>
                </template>
              </template>
            </BatterReportComparisonChart>
            <p v-else>目前沒有達門檻的變化。</p>
            <div v-if="additionalChanges.length" class="additional-changes">
              <h4>補充比較</h4>
              <BatterReportComparisonChart :entries="additionalChanges" :legend="!insightEntries.length" />
            </div>
          </section>
          <section v-if="report.pitches.length" class="report-section">
            <BatterReportPitchPanel :pitches="report.pitches" :evidence-keys="evidenceKeys" />
          </section>
        </div>
      </section>

      <details class="report-section">
        <summary>情蒐文字摘要</summary>
        <div class="narrative-grid">
          <article v-for="item in narratives" :key="item.title"><h4>{{ item.title }}</h4><p>{{ item.text }}</p></article>
        </div>
        <details v-if="year === 2026" class="season-tags" @toggle="compareSeasonTags">
          <summary>整季標籤對照</summary>
          <p v-if="tagPending" role="status">正在查閱已凍結的情蒐標籤…</p>
          <p v-else-if="tagMessage">{{ tagMessage }}</p>
          <ul v-else-if="seasonTags.length"><li v-for="tag in seasonTags" :key="tag">{{ tag }}</li></ul>
          <NuxtLink class="site-action-link" :to="{ path: '/batters/lab/scouting', query: { batter_id: String(batterId) } }">查看整季情蒐 <span aria-hidden="true">↗</span></NuxtLink>
        </details>
      </details>

      <details class="report-section">
        <summary>完整指標圖（{{ metricEntries.length }} 項）</summary>
        <div class="full-chart-grid">
          <section v-for="group in metricGroups" :key="group.key">
            <h4>{{ group.label }}</h4>
            <BatterReportComparisonChart :entries="group.entries" />
          </section>
        </div>
      </details>
      <details class="report-section">
        <summary>對照期間與資料來源</summary>
        <p>對照組 {{ reportWindowLabel(report.reference_window) }} · {{ report.reference_totals.pa }} 打席 · 重疊 {{ report.overlap_pitches }} 球</p>
        <p>資料截至 {{ report.data_through }}（MLB 比賽日期） · {{ report.version }} · {{ report.source_version.slice(0, 12) }}</p>
      </details>
    </template>
  </section>
</template>

<script setup lang="ts">
import type { BatterReport, BatterReportQuery } from '~/types/batterReport'
import BatterReportPitchPanel from './BatterReportPitchPanel.vue'
import BatterReportComparisonChart from './BatterReportComparisonChart.vue'
import {
  parseReportFilters, reportBaselines, reportCounts, reportFamilies, reportHands,
  reportNarrative, reportPeriodChoices, reportPeriodStart, reportQueryParams, reportScope, reportWindowLabel
} from '~/utils/batterReportPresentation'

const props = defineProps<{ year: number; batterId: number; playerName: string }>()
const route = useRoute()
const router = useRouter()
const api = useApi()
const filters = reactive(parseReportFilters(route.query))
const defaultMetrics = ['ops', 'avg_bat_speed', 'chase_pct', 'contact_pct', 'avg_ev', 'hard_hit_pct']
const chosenMetrics = ref([...defaultMetrics])
const query = computed<BatterReportQuery>(() => ({
  year: props.year, batter_id: props.batterId, period: filters.period,
  anchor: filters.anchor.startsWith(String(props.year) + '-') ? filters.anchor : undefined,
  baseline: filters.baseline, hand: filters.hand, family: filters.family, count: filters.count
}))
const { report, options, pending, error, stale, refresh } = useBatterPeriodReport(query)
const dateOptions = computed(() => options.value?.year === props.year ? options.value : null)
const sourceThrough = computed(() => dateOptions.value?.data_through || report.value?.data_through)
const periodChoices = computed(() => dateOptions.value ?
  reportPeriodChoices(dateOptions.value.season_start, dateOptions.value.data_through, filters.period) : [])
const selectedPeriod = computed({
  get: () => reportPeriodStart(filters.anchor, filters.period),
  set: (start: string) => {
    filters.anchor = start && !start.startsWith(`${props.year}-`) ? dateOptions.value?.season_start ?? start : start
  },
})
const defaultPeriodLabel = computed(() => !filters.anchor && report.value
  ? periodChoices.value.find(choice => choice.start === report.value?.window.start)?.label : '')
const mixView = ref<'mix' | 'movement'>('mix')
const selectedInsight = ref<string | null>(null)
const actionStatus = ref('')
const manualLink = ref('')
const tagPending = ref(false)
const tagMessage = ref('')
const seasonTags = ref<string[]>([])
const tagDetailsOpen = ref(false)
let tagController: AbortController | null = null
let tagGeneration = 0

const metricEntries = computed(() => Object.entries(report.value?.metrics ?? {}))
const narratives = computed(() => report.value ? reportNarrative(report.value) : [])
const evidenceKeys = computed(() => report.value?.insights.find(row => row.metric === selectedInsight.value)?.pitch_keys ?? null)
const cards = computed(() => chosenMetrics.value.flatMap(key => {
  const metric = report.value?.metrics[key]
  return metric ? [[key, metric] as const] : []
}))
const insightEntries = computed(() => (report.value?.insights ?? []).flatMap(item => {
  const metric = report.value?.metrics[item.metric]
  return metric ? [[item.metric, metric] as const] : []
}))
const additionalChanges = computed(() => {
  const metrics = report.value?.metrics
  if (!metrics) return []
  const alreadyShown = new Set([...chosenMetrics.value, ...insightEntries.value.map(([key]) => key)])
  const priorities = ['zone_swing_pct', 'first_pitch_swing_pct', 'in_zone_contact_pct', 'out_zone_contact_pct',
    'k_pct', 'bb_pct', 'xwoba_contact', 'sweet_spot_pct', 'avg_la', 'pull_pct', 'avg_attack_angle', 'avg_swing_length']
  return priorities.flatMap(key => {
    const metric = metrics[key]
    return !alreadyShown.has(key) && metric?.delta != null ? [[key, metric] as const] : []
  }).slice(0, 5)
})
const metricGroupLabels = {
  results: '打席結果', discipline: '出棒與觸球', quality: '擊球品質', style: '方向與型態', tracking: '揮棒追蹤'
}
const metricGroups = computed(() => Object.entries(metricGroupLabels).map(([key, label]) => ({
  key, label, entries: metricEntries.value.filter(([, metric]) => metric.group === key)
})))
const familyColors = { fastball: '#ef7160', breaking: '#eab966', offspeed: '#69caa2', other: '#7c899a' }
const mixSides = ['L', 'R'] as const
const mixRows = computed(() => reportFamilies.slice(1).map(([key, label]) => ({
  key, label, color: familyColors[key as keyof typeof familyColors],
  current: report.value?.pitch_mix, season: report.value?.season_pitch_mix,
})))
function mixRate(value?: number | null) {
  return value == null ? '—' : `${value.toFixed(0)}%`
}
function mixWidth(value?: number | null) {
  return `${value ?? 0}%`
}

function toggleMetric(key: string) {
  if (chosenMetrics.value.includes(key)) chosenMetrics.value = chosenMetrics.value.filter(item => item !== key)
  else if (chosenMetrics.value.length < 6) chosenMetrics.value = [...chosenMetrics.value, key]
}
function toggleInsight(key: string) {
  selectedInsight.value = selectedInsight.value === key ? null : key
}
function selectLink(event: Event) {
  (event.target as HTMLInputElement).select()
}
function shareLocation() {
  const shown = report.value
  return router.resolve({
    path: '/batter-personal',
    query: { tab: 'period-report', year: String(props.year), batter_id: String(props.batterId),
      ...reportQueryParams(filters, shown?.window.start) }
  }).href
}
async function copyLink() {
  const url = new URL(shareLocation(), window.location.origin).href
  try {
    await navigator.clipboard.writeText(url)
    actionStatus.value = '已複製報告連結。'
    manualLink.value = ''
  } catch {
    manualLink.value = url
    actionStatus.value = '請複製下方連結。'
  }
}
function exportReport() {
  const shown = report.value
  if (!shown) return
  const data = { player_name: props.playerName || null, report: shown, narrative: narratives.value,
    compared_season_tags: seasonTags.value, stale: stale.value }
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = `batter-${shown.batter_id}-${shown.period}-${shown.window.start}.json`
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
  actionStatus.value = '已匯出目前報告。'
}

async function loadSeasonTags() {
  const shown = report.value
  const request = ++tagGeneration
  tagController?.abort()
  tagPending.value = false
  seasonTags.value = []
  tagMessage.value = ''
  if (!shown || shown.year !== 2026 || !tagDetailsOpen.value) return
  tagController = new AbortController()
  const { signal } = tagController
  tagPending.value = true
  try {
    const index = await api.batterScoutIndex(shown.year, signal)
    if (request !== tagGeneration || signal.aborted) return
    if (index.data_through > shown.analysis_through) {
      tagMessage.value = '整季標籤的資料晚於這份報告，請在獨立的整季情蒐頁查閱。'
      return
    }
    const snapshot = await api.batterScoutReport(shown.batter_id, shown.year, signal)
    if (request !== tagGeneration || signal.aborted) return
    if (snapshot.run_id !== index.run_id || snapshot.player_id !== shown.batter_id) return
    const { hand, family, count } = shown.context
    const context = count === 'all' ? `${hand}_${family}` :
      hand === 'All' && family === 'all' && count !== 'first' ? `All_all_${count}` : ''
    const byId = new Map(snapshot.cells.map(cell => [cell.id, cell]))
    seasonTags.value = (snapshot.reports[context]?.tags ?? []).filter(tag => !tag.provisional &&
      tag.evidence_ids.every(id => {
        const date = byId.get(id)?.source_through
        return date && date <= shown.analysis_through
      })).map(tag => tag.label)
    if (!seasonTags.value.length) tagMessage.value = '此情境沒有截止日可核對的整季標籤。'
  } catch {
    if (request === tagGeneration && !signal.aborted) tagMessage.value = '整季標籤目前無法讀取。'
  } finally {
    if (request === tagGeneration) tagPending.value = false
  }
}
function compareSeasonTags(event: Event) {
  tagDetailsOpen.value = (event.currentTarget as HTMLDetailsElement).open
  void loadSeasonTags()
}

const routeFiltersKey = computed(() => JSON.stringify(parseReportFilters(route.query)))
watch(routeFiltersKey, () => Object.assign(filters, parseReportFilters(route.query)))
watch(() => props.year, year => {
  if (filters.anchor && !filters.anchor.startsWith(String(year) + '-')) filters.anchor = ''
})
watch(filters, () => {
  const params = reportQueryParams(filters)
  if (route.query.tab !== 'period-report' || Object.entries(params).every(([key, value]) => route.query[key] === value)) return
  void router.replace({ query: { ...route.query, ...params, year: String(props.year), batter_id: String(props.batterId) } })
})
watch(query, () => { selectedInsight.value = null; actionStatus.value = ''; manualLink.value = '' })
watch(report, () => { selectedInsight.value = null; void loadSeasonTags() })
onBeforeUnmount(() => { ++tagGeneration; tagController?.abort() })
</script>

<style scoped>
.period-report { display: grid; gap: 14px; min-width: 0; color: var(--color-foreground); }
.report-header, .section-heading { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
.report-poster { padding: clamp(12px, 2vw, 22px); border: 1px solid color-mix(in srgb, var(--color-primary) 62%, var(--color-border)); border-radius: 6px; background: var(--color-surface); }
.report-header { padding: 3px 0 12px; }
.report-header > :last-child { width: clamp(48px, 9vw, 110px); max-height: 62px; }
.score-strip { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 15px; border-block: 1px solid var(--color-border); padding-block: 9px; font-variant-numeric: tabular-nums; }
.score-strip small { color: var(--color-muted-text); margin-inline-start: auto; }
h2 { margin: 0; color: var(--color-primary); line-height: 1.03; font-size: clamp(1.65rem, 3.2vw, 3rem); font-weight: 850; }
h2 small { font-size: .62em; }
h3 { margin: 0 0 8px; font-size: 1.17rem; }
h4 { margin: 0 0 5px; font-size: .9rem; }
p { margin: 4px 0; line-height: 1.55; }
.report-section p, .report-header p, .action-status { color: var(--color-muted-text); font-size: .88rem; }
.report-filters { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 8px; }
.report-filters > label { flex: 1 1 120px; }
.report-filters > label:nth-child(3) { flex-basis: 210px; }
.report-filters > .period-choice { flex-basis: 237px; }
label { display: grid; gap: 5px; font-size: .88rem; min-width: 0; }
input:not([type="checkbox"]), select, button { font: inherit; color: inherit; background: var(--color-background); border: 1px solid var(--color-border); border-radius: 5px; padding: 8px 10px; min-width: 0; }
input, select { box-sizing: border-box; width: 100%; color-scheme: dark; }
button, summary { cursor: pointer; }
button:disabled { cursor: default; opacity: .55; }
button[aria-pressed="true"] { border-color: var(--color-primary); }
.toolbar-menu { position: relative; }
.toolbar-menu > summary { border: 1px solid var(--color-border); border-radius: 5px; padding: 8px 10px; font-size: .88rem; }
.menu-body { position: absolute; z-index: 4; inset-block-start: calc(100% + 6px); inset-inline-end: 0; min-width: 180px; display: grid; gap: 8px; padding: 10px; background: var(--color-surface); border: 1px solid var(--color-border-strong); border-radius: 5px; box-shadow: 0 6px 20px #000a; }
.report-actions { gap: 4px; }
.report-actions button { text-align: start; font-size: .85rem; }
.report-section, .state-message { border: 1px solid var(--color-border); padding: 14px; min-width: 0; background: var(--color-surface); }
.state-error { border-color: var(--color-primary); }
.report-two-columns, .full-chart-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.report-analysis { display: grid; grid-template-columns: minmax(285px, .95fr) minmax(0, 2fr); gap: 0; align-items: start; margin-block-start: 14px; }
.poster-grid { margin-top: 14px; }
.poster-grid > .report-section { border: 0; padding: 0; }
.poster-grid > :last-child { border-inline-start: 1px solid var(--color-border); padding-inline-start: 14px; }
.mix-heading { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; text-align: center; padding-block: 5px 10px; color: var(--color-muted-text); font-size: .78rem; }
.mix-toggle { display: flex; gap: 4px; margin-block-end: 8px; font-size: .82rem; }
.mix-toggle button[aria-pressed="true"] { background: var(--color-primary); color: var(--color-on-primary); }
.additional-changes { margin-block-start: 12px; }
.mix-legend { display: flex; justify-content: flex-end; flex-wrap: wrap; gap: 4px 14px; font-size: .74rem; color: var(--color-muted-text); }
.mix-legend i { display: inline-block; vertical-align: middle; width: 16px; border-top: 3px solid currentColor; }
.mix-legend i.dashed { border-top-style: dashed; }
.mix-row { display: grid; grid-template-columns: minmax(0, 1fr) minmax(4.75rem, 16%) minmax(0, 1fr); gap: 6px; align-items: center; padding-block: 8px; border-top: 1px solid var(--color-border); font-variant-numeric: tabular-nums; }
.mix-side { display: flex; align-items: center; gap: 6px; min-width: 0; }
.mix-side.R { grid-column: 3; grid-row: 1; flex-direction: row-reverse; }
.mix-values { display: grid; min-width: 2.2rem; font-size: .78rem; text-align: center; }
.mix-values small, .mix-season-rate { color: var(--color-muted-text); }
.mix-tracks { flex: 1; min-width: 0; display: grid; gap: 5px; }
.mix-track { display: flex; height: 10px; background: rgb(159 176 200 / 12%); border-radius: 2px; overflow: hidden; }
.mix-side.L .mix-track { justify-content: end; }
.mix-track i { background: var(--family-color); }
.season-track { height: 4px; background: none; }
.season-track i { background: none; border-top: 3px dashed var(--family-color); opacity: .85; }
.mix-type { grid-column: 2; grid-row: 1; display: grid; justify-items: center; text-align: center; color: var(--family-color); font-size: .79rem; }
.metric-picker { font-size: .78rem; }
.metric-options { display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 4px 12px; max-width: 670px; margin: 8px 0; }
.metric-options label { display: flex; align-items: center; gap: 6px; }
.metric-options input { width: auto; accent-color: var(--color-primary); }
.narrative-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-top: 12px; }
.full-chart-grid { margin-top: 12px; }
.full-chart-grid section { min-width: 0; border: 1px solid var(--color-border); padding: 10px; }
.season-tags { margin-top: 12px; }
.season-tags ul { display: flex; flex-wrap: wrap; gap: 8px 20px; }
details.report-section > summary { font-weight: 700; }
@media (max-width: 980px) {
  .report-analysis { grid-template-columns: minmax(0, 1fr); gap: 14px; }
}
@media (max-width: 750px) {
  .report-two-columns, .narrative-grid, .full-chart-grid { grid-template-columns: minmax(0, 1fr); }
  .poster-grid > :last-child { border-inline-start: 0; padding-inline-start: 0; }
}
@media (max-width: 460px) {
  .report-section, .report-header { padding: 10px; }
  .toolbar-menu { flex: 1 1 104px; }
  .menu-filters { inset-inline-start: 0; inset-inline-end: auto; }
}
</style>
