<template>
  <section class="leaderboard-shell" :style="{ ...researchTableDensity, '--metric-count': columns.length }">
    <header>
      <div>
        <span class="eyebrow"><ListFilter :size="15" aria-hidden="true" /> Ranked results</span>
        <h2>{{ title }}</h2>
      </div>
      <div class="header-tools">
        <span>{{ sortedRows.length.toLocaleString() }} qualified hitters</span>
        <LeaderboardDisplayControls v-model:display-mode="displayMode" v-model:heatmap-enabled="heatmapEnabled" />
      </div>
    </header>
    <p class="pr-note">PR母體：同年度且符合目前 Minimum PA 的完整聯盟名單；隊伍與搜尋不改變母體。打擊率與品質欄位越高越佳，K%／Whiff% 越低越佳；PA、G、HR、BB、SO 等樣本或累計欄不排名。</p>
    <p v-if="view === 'contact' && rows.some(row => row.expected_stats_source)" class="pr-note">xBA／xSLG／xwOBA：Savant 官方整季摘要。PA 與其他欄位來自本地逐球統計，官方修訂可能有少量樣本差異。</p>

    <div v-if="sortedRows.length" class="table-scroll">
      <table>
        <colgroup><col class="rank-column" /><col class="player-column" /><col v-for="column in columns" :key="column.key" class="metric-column" /></colgroup>
        <thead>
          <tr>
            <th class="rank-column">#</th>
            <th class="player-column" :aria-sort="ariaSort('name')"><button type="button" @click="sortBy('name')">Player <SortIcon :size="13" /></button></th>
            <th v-for="column in columns" :key="column.key" :aria-sort="ariaSort(column.key)">
              <button type="button" :class="{ active: sortKey === column.key }" @click="sortBy(column.key)">
                {{ column.label }} <SortIcon :size="13" />
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in sortedRows" :key="row.player_id">
            <td class="rank-column">{{ index + 1 }}</td>
            <td class="player-column">
              <NuxtLink :to="playerLink(row)">
                <MlbPlayerHeadshot :player-id="row.player_id" :name="row.name" :size="44" :source-width="160" decorative shape="circle" />
                <span><strong :title="row.name">{{ row.name }}</strong><small>{{ row.team }} · {{ row.plate_appearances ?? '—' }} PA</small></span>
              </NuxtLink>
            </td>
            <td v-for="column in columns" :key="column.key" :class="metricClass(row, column.key)" :style="metricStyle(row, column.key)">
              {{ displayMetric(row, column) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">No hitters match the current filters.</p>
  </section>
</template>

<script setup lang="ts">
import { ArrowDownUp as SortIcon, ListFilter } from '@lucide/vue'
import type { BatterLeaderboardRow } from '~/types/api'
import { buildLeaderboardPercentiles, leaderboardHeatStyle, leaderboardMetricValue, type LeaderboardDisplayMode } from '~/utils/leaderboardDisplay'
import { researchTableDensity } from '~/utils/tableDensity'

type MetricKey = keyof BatterLeaderboardRow
type MetricFormat = 'integer' | 'rate' | 'percent' | 'decimal'

const props = defineProps<{
  rows: BatterLeaderboardRow[]
  percentileRows: BatterLeaderboardRow[]
  minimumPa: number
  view: 'standard' | 'contact'
  year: number
}>()

const sortKey = ref<MetricKey>('ops')
const sortDirection = ref<'asc' | 'desc'>('desc')
const displayMode = ref<LeaderboardDisplayMode>('actual')
const heatmapEnabled = ref(true)

const viewConfig: Record<typeof props.view, { title: string; defaultSort: MetricKey; columns: Array<{ key: MetricKey; label: string; format: MetricFormat }> }> = {
  standard: {
    title: 'Production & plate discipline', defaultSort: 'ops',
    columns: [
      { key: 'plate_appearances', label: 'PA', format: 'integer' }, { key: 'games', label: 'G', format: 'integer' },
      { key: 'home_runs', label: 'HR', format: 'integer' },
      { key: 'avg', label: 'AVG', format: 'rate' }, { key: 'obp', label: 'OBP', format: 'rate' },
      { key: 'slg', label: 'SLG', format: 'rate' }, { key: 'ops', label: 'OPS', format: 'rate' },
      { key: 'walks', label: 'BB', format: 'integer' }, { key: 'strikeouts', label: 'SO', format: 'integer' },
      { key: 'walk_rate', label: 'BB%', format: 'percent' }, { key: 'strikeout_rate', label: 'K%', format: 'percent' },
      { key: 'whiff_rate', label: 'Whiff%', format: 'percent' }
    ]
  },
  contact: {
    title: 'Quality of contact', defaultSort: 'xwoba',
    columns: [
      { key: 'woba', label: 'wOBA', format: 'rate' }, { key: 'xwoba', label: 'xwOBA', format: 'rate' },
      { key: 'xba', label: 'xBA', format: 'rate' }, { key: 'xslg', label: 'xSLG', format: 'rate' },
      { key: 'avg_ev', label: 'Avg EV', format: 'decimal' }, { key: 'hard_hit_rate', label: 'HardHit%', format: 'percent' },
      { key: 'barrel_rate', label: 'Barrel%', format: 'percent' }
    ]
  }
}

const config = computed(() => viewConfig[props.view])
const title = computed(() => config.value.title)
const columns = computed(() => config.value.columns)
const metricDirections = computed(() => props.view === 'standard' ? {
  avg: 'higher', obp: 'higher', slg: 'higher', ops: 'higher', walk_rate: 'higher', strikeout_rate: 'lower', whiff_rate: 'lower'
} as const : {
  woba: 'higher', xwoba: 'higher', xba: 'higher', xslg: 'higher', avg_ev: 'higher', hard_hit_rate: 'higher', barrel_rate: 'higher'
} as const)
const percentileMap = computed(() => buildLeaderboardPercentiles(
  props.percentileRows,
  row => String(row.player_id),
  Object.fromEntries(Object.entries(metricDirections.value).map(([key, direction]) => [key, {
    value: (row: BatterLeaderboardRow) => row[key as MetricKey] as number | null | undefined,
    direction
  }]))
))

watch(() => props.view, () => {
  sortKey.value = config.value.defaultSort
  sortDirection.value = 'desc'
})

const sortedRows = computed(() => props.rows.slice().sort((left, right) => {
  const usePercentile = displayMode.value === 'percentile' && sortKey.value in metricDirections.value
  const a = usePercentile ? percentileMap.value.get(String(left.player_id))?.[sortKey.value] : left[sortKey.value]
  const b = usePercentile ? percentileMap.value.get(String(right.player_id))?.[sortKey.value] : right[sortKey.value]
  const direction = sortDirection.value === 'asc' ? 1 : -1
  if (typeof a === 'number' && typeof b === 'number') return (a - b) * direction
  if (a === null || a === undefined) return 1
  if (b === null || b === undefined) return -1
  return String(a).localeCompare(String(b)) * direction
}))

function sortBy(key: MetricKey) {
  if (sortKey.value === key) sortDirection.value = sortDirection.value === 'asc' ? 'desc' : 'asc'
  else { sortKey.value = key; sortDirection.value = key === 'name' ? 'asc' : 'desc' }
}

function ariaSort(key: MetricKey) {
  return sortKey.value === key ? (sortDirection.value === 'asc' ? 'ascending' : 'descending') : 'none'
}

function formatMetric(value: unknown, format: MetricFormat) {
  if (value === null || value === undefined) return '—'
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) return String(value)
  if (format === 'percent') return `${(numeric * 100).toFixed(1)}%`
  if (format === 'rate') return numeric.toFixed(3)
  if (format === 'decimal') return numeric.toFixed(1)
  return Math.round(numeric).toLocaleString()
}

function displayMetric(row: BatterLeaderboardRow, column: { key: MetricKey; format: MetricFormat }) {
  const actual = formatMetric(row[column.key], column.format)
  return leaderboardMetricValue(displayMode.value, percentileMap.value.get(String(row.player_id)) || {}, String(column.key), actual)
}

function metricStyle(row: BatterLeaderboardRow, key: MetricKey) {
  return leaderboardHeatStyle(percentileMap.value.get(String(row.player_id))?.[String(key)], heatmapEnabled.value)
}

function metricClass(row: BatterLeaderboardRow, key: MetricKey) {
  if (key !== sortKey.value) return ''
  return row[key] !== null && row[key] !== undefined ? 'sorted-metric' : ''
}

function playerLink(row: BatterLeaderboardRow) {
  return { path: '/batter-personal', query: { year: props.year, team: row.team, batter_id: row.player_id } }
}
</script>

<style scoped>
.leaderboard-shell { min-width: 0; overflow: hidden; border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); box-shadow: var(--shadow-md); }
.leaderboard-shell > header { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 20px 22px; border-bottom: 1px solid var(--color-border); }
.leaderboard-shell header > span { color: var(--color-muted-text); font-family: inherit; font-size: 12px; font-weight: 700; font-variant-numeric: tabular-nums; }
.header-tools { display: flex; align-items: end; justify-content: flex-end; gap: 14px; flex-wrap: wrap; }
.header-tools > span { color: var(--color-muted-text); font-size: 12px; font-weight: 700; }
.pr-note { margin: 0; border-bottom: 1px solid var(--color-border); padding: 10px 22px; color: var(--color-muted-text); font-size: 12px; line-height: 1.5; }
.eyebrow { display: inline-flex; align-items: center; gap: 8px; color: var(--color-primary); font-size: 13px; font-weight: 900; letter-spacing: .08em; text-transform: uppercase; }
h2 { margin: 7px 0 0; color: var(--color-foreground); font-size: 28px; }
.table-scroll { max-height: 760px; overflow: auto; }
table { width: calc(var(--research-rank-width) + var(--batter-player-width, var(--research-player-width)) + var(--metric-count) * var(--research-metric-width)); table-layout: fixed; border-collapse: separate; border-spacing: 0; font-family: inherit; font-size: var(--research-font-size); font-weight: 700; font-variant-numeric: tabular-nums; }
th, td { box-sizing: border-box; height: var(--research-row-height); padding: var(--research-cell-padding); border-bottom: 1px solid var(--color-border); text-align: right; white-space: nowrap; }
th { position: sticky; top: 0; z-index: 2; height: 44px; padding-inline: 8px; color: var(--color-muted-text); background: var(--color-muted); }
th button { display: inline-flex; align-items: center; gap: 4px; border: 0; padding: 10px 0; color: inherit; background: transparent; cursor: pointer; font: inherit; font-size: 12px; font-weight: 900; text-transform: uppercase; }
th button.active { color: var(--color-primary); }
.rank-column { width: var(--research-rank-width); color: var(--color-muted-text); text-align: center; }
.metric-column { width: var(--research-metric-width); }
.player-column { width: var(--batter-player-width, var(--research-player-width)); text-align: left; }
th.player-column, td.player-column { position: sticky; left: 0; z-index: 1; background: var(--color-surface); }
th.player-column { z-index: 3; background: var(--color-muted); }
.player-column a { display: flex; align-items: center; gap: 11px; color: var(--color-text); text-decoration: none; }
.player-column span { display: grid; min-width: 0; gap: 3px; }
.player-column strong { overflow: hidden; text-overflow: ellipsis; font-family: "Fira Sans", sans-serif; font-size: 14px; }
.player-column small { color: var(--color-muted-text); font-size: 12px; }
tbody tr:hover td { background: color-mix(in srgb, var(--color-primary) 6%, var(--color-surface)); }
.sorted-metric { color: var(--color-primary); font-weight: 800; }
.empty { margin: 0; padding: 38px; color: var(--color-muted-text); text-align: center; }
@media (max-width: 680px) { .leaderboard-shell { --batter-player-width: 220px; } .leaderboard-shell > header { align-items: flex-start; flex-direction: column; padding: 17px; } .header-tools { justify-content: flex-start; } }
</style>
