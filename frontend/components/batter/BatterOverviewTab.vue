<template>
  <div class="overview-layout">
    <div class="overview-columns">
      <section class="overview-column overview-summary" aria-label="數據、逐年成績與WPA">
        <BatterTimingFingerprint compact class="compact-fingerprint" :timing="timing" :loading="timingLoading" />
        <BatterTrendChart compact class="compact-trend" :rows="gameLog.rows" />
        <BatterStandardTable v-if="selectedId" :player-id="selectedId" :year="overview?.meta.year || 2026" />
      </section>
      <section class="overview-column overview-percentiles" aria-label="PR排名">
        <BatterPercentileProfile class="percentile-panel" :year="overview?.meta.year || 0" :player-id="selectedId"
          :name="String(selectedBatter.name || '')" :team="String(selectedBatter.team || '')" :metrics="percentileMetrics" />
      </section>
      <section class="overview-column overview-spray" aria-label="落點圖與逐球資訊">
        <BatterSprayPanel v-if="selectedId" compact :year="overview?.meta.year || 2026" :player-id="selectedId" :player-name="String(selectedBatter.name || '')" />
      </section>
    </div>
    <div class="overview-secondary">
    <section class="panel pitch-panel">
      <header><div><span>Attack map</span><h2>Performance by pitch type</h2></div><small>{{ pitchMix.rows.length }} pitch types</small></header>
      <div class="pitch-list">
        <div class="pitch-head"><span>Pitch</span><span>Usage</span><span>AVG</span><span>Whiff</span><span>Hard hit</span></div>
        <div v-for="pitchRow in pitchMix.rows.slice(0, 8)" :key="String(pitchRow.Pitch)">
          <strong><i :style="{ background: pitchColor(String(pitchRow.Pitch)) }" />{{ pitchRow.Pitch }}</strong>
          <span>{{ percentValue(pitchRow['Usage%']) }}</span><span>{{ pitchRow.AVG ?? '-' }}</span><span>{{ percentValue(pitchRow['Whiff%']) }}</span><span>{{ percentValue(pitchRow['HH%']) }}</span>
        </div>
      </div>
    </section>
    <section class="panel recent-panel">
      <header><div><span>Latest games</span><h2>Recent results</h2></div><small>{{ gameLog.rows.length }} games</small></header>
      <div class="game-list">
        <article v-for="game in gameLog.rows.slice(0, 7)" :key="String(game.Date)"><time>{{ formatDate(game.Date) }}</time><strong>vs {{ game.Opponent }}</strong><span>{{ game.H }}-for-{{ game.AB }}</span><b :class="{ positive: Number(game.HR) > 0 }">{{ Number(game.HR) > 0 ? `${game.HR} HR` : `${game.SO} K` }}</b></article>
      </div>
    </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import BatterStandardTable from './BatterStandardTable.vue'
import BatterSprayPanel from './BatterSprayPanel.vue'
import type { AnalysisResponse, SwingTimingPlayerDetailResponse, TablePayload } from '~/types/api'
import type { BatterPercentileMetric } from './BatterPercentileProfile.vue'

const props = withDefaults(defineProps<{ overview: AnalysisResponse | null; timing?: SwingTimingPlayerDetailResponse | null; timingLoading?: boolean }>(), { timing: null, timingLoading: false })
const empty: TablePayload = { columns: [], rows: [] }
const gameLog = computed(() => props.overview?.tables?.season_game_log || empty)
const pitchMix = computed(() => props.overview?.tables?.pitch_mix || empty)
const selectedBatter = computed(() => {
  const batter = props.overview?.charts?.selected_batter
  return batter && typeof batter === 'object' ? batter as Record<string, unknown> : {}
})
const percentileMetrics = computed(() => { const metrics = props.overview?.charts?.percentile_profile; return Array.isArray(metrics) ? metrics as BatterPercentileMetric[] : [] })
const selectedId=computed(()=>Number(selectedBatter.value.batter_id || 0))
function percentValue(value: unknown) { const number = parsePercent(value); return number === null ? '-' : `${number.toFixed(1)}%` }
function parsePercent(value: unknown) { if (value === null || value === undefined || value === '-') return null; const number = Number(String(value).replace('%', '').trim()); return Number.isFinite(number) ? number : null }
function formatDate(value: unknown) { const text = String(value || ''); const parts = text.split('-'); return parts.length === 3 ? `${parts[1]}/${parts[2]}` : text }
function pitchColor(pitch: string) { const colors: Record<string, string> = { '4-Seam Fastball': '#ef4444', Changeup: '#22c55e', Sinker: '#f97316', Cutter: '#8b6b4a', Sweeper: '#b58b2a', Slider: '#eab308', Curveball: '#3b82f6', 'Split-Finger': '#14b8a6' }; return colors[pitch] || '#94a3b8' }
</script>

<style scoped>
.overview-layout { display: grid; gap: 14px; min-width:0; }
.overview-columns { display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:start;min-width:0; }
.overview-column { min-width:0;align-content:start; }
.overview-spray { width:100%;max-width:520px;justify-self:center; }
.overview-summary { display:grid;gap:10px; }
.overview-secondary { display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px; }
.metric-note { grid-column: 1 / -1; margin: 0; color: var(--color-muted-text); font-size: 12px; }
.percentile-panel { height:auto;padding:12px; }
.percentile-panel :deep(header) { gap:8px;margin-bottom:10px; }
.percentile-panel :deep(header p) { font-size:12px; }
.percentile-panel :deep(header h2) { font-size:19px; }
.percentile-panel :deep(.guide) { font-size:12px; }
.percentile-panel :deep(.metric-list) { gap:7px; }
.percentile-panel.right :deep(.metric-row) { grid-template-columns:100px minmax(65px,1fr) 48px;gap:8px;min-height:32px; }
.percentile-panel :deep(.metric-label) { font-size:12px;overflow-wrap:anywhere; }
.percentile-panel :deep(.metric-value) { font-size:13px; }
.percentile-panel :deep(.metric-track) { height:22px; }
.percentile-panel :deep(.metric-dot) { width:25px;height:25px;font-size:11px; }
.panel { border: 1px solid var(--color-border); border-radius: 0; background: var(--color-surface); box-shadow: var(--shadow-sm); }
.panel header span { color: var(--color-muted-text); font-size: 12px; font-weight: 850; letter-spacing: .03em; text-transform: uppercase; }
.compact-fingerprint { grid-column: auto; }
.panel { min-width: 0; overflow: hidden; }
.panel > header { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 15px; border-bottom: 1px solid var(--color-border); }
.panel h2 { margin: 3px 0 0; color: var(--color-foreground); font-size: 20px; }
.panel header small { color: var(--color-muted-text); font-size: 12px; }
.pitch-list { display: grid; padding: 4px 13px 10px; }
.pitch-list > div { display: grid; grid-template-columns: minmax(150px, 1.4fr) repeat(4, minmax(64px, .7fr)); align-items: center; gap: 8px; min-height: 48px; border-bottom: 1px solid var(--color-border); font: 600 14px "Fira Code", monospace; }
.pitch-list > div > span { text-align: right; }
.pitch-list strong { display: flex; align-items: center; gap: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: "Fira Sans", sans-serif; }
.pitch-list i { width: 8px; height: 8px; flex: 0 0 auto; border-radius: 50%; }
.pitch-head { color: var(--color-muted-text); font-size: 12px !important; font-weight: 850 !important; text-transform: uppercase; }
.game-list { display: grid; }
.game-list article { display: grid; grid-template-columns: 54px minmax(80px, 1fr) 66px 66px; align-items: center; gap: 8px; min-height: 54px; padding: 8px 14px; border-bottom: 1px solid var(--color-border); font-size: 14px; }
.game-list time, .game-list span { color: var(--color-muted-text); font-family: "Fira Code", monospace; }
.game-list b { border-radius: 0; padding: 5px 7px; color: var(--color-muted-text); background: var(--color-muted); font-size: 12px; text-align: center; }
.game-list b.positive { color: #111; background: var(--color-primary); }
@media (max-width: 1179px) { .overview-columns { grid-template-columns:repeat(2,minmax(0,1fr)); }.overview-spray{grid-column:1/-1} }
@media (max-width: 760px) { .overview-columns,.overview-secondary { grid-template-columns:1fr; }.overview-spray{grid-column:auto} }
@media (max-width: 620px) { .pitch-list { overflow-x: auto; } .pitch-list > div { min-width: 520px; } }
</style>
