<template>
  <main class="regression-page">
    <header><h1>Batter Regression</h1><p>探索整季欄位的關聯；每位球員一列，使用實際值與來源支持量。</p><NuxtLink class="ml-link" to="/batters/lab/ml">ML 預測實驗</NuxtLink></header>
    <section class="filters" aria-label="Research sample filters">
      <label>Season<select v-model.number="year"><option v-for="y in years" :key="y" :value="y">{{ y }}</option></select></label>
      <label>模式<select disabled><option>整季 · player-season</option></select></label>
      <label>Minimum PA<input v-model.number="minimumPa" type="number" min="0" max="2000" /></label>
      <label>Team<select v-model="team"><option value="All">All teams</option><option v-for="t in teams" :key="t" :value="t">{{ t }}</option></select></label>
      <label>球員搜尋<input v-model.trim="search" type="search" placeholder="姓名或隊伍" /></label>
    </section>
    <p class="note">日期窗／球種／對手模式尚未開放。這裡的搜尋、隊伍與最低 PA 會改變研究樣本，與排行榜固定 PR 母體不同；轉隊球員以同一 ID 合計整季，不代表只在該隊的數據。</p>
    <button v-if="error" type="button" @click="load">重新載入資料</button>
    <RegressionWorkbench :dataset="filteredDataset" :loading="pending" :error="error" chart-namespace="batter-regression" :selected-observation-id="selectedId"
      :initial-x-key="xKey" :initial-y-key="yKey" @axes="setAxes" @select="selectedId = $event">
      <template #selected="{ row }"><NuxtLink :to="{ path: '/batter-personal', query: { year, batter_id: row.player_id } }">開啟球員報告</NuxtLink></template>
    </RegressionWorkbench>
  </main>
</template>

<script setup lang="ts">
import type { ResearchDataset } from '~/types/researchWorkbench'
const api = useApi(), route = useRoute(), router = useRouter()
const years = [2026, 2025, 2024, 2023, 2022, 2021]
const validYear = (value: unknown) => years.includes(Number(value)) ? Number(value) : 2026
const validPa = (value: unknown) => Number.isFinite(Number(value)) ? Math.min(2000, Math.max(0, Number(value))) : 100
const year = ref(validYear(route.query.year)), minimumPa = ref(validPa(route.query.min_pa ?? 100))
const team = ref(String(route.query.team || 'All')), search = ref(String(route.query.search || ''))
const xKey = ref(String(route.query.x || 'avg_bat_speed')), yKey = ref(String(route.query.y || 'xwoba'))
const selectedId = ref<string | null>(route.query.player ? `batter:${year.value}:${route.query.player}` : null)
const dataset = shallowRef<ResearchDataset | null>(null), pending = ref(true), error = ref<string | null>(null)
let controller: AbortController | undefined, requestGeneration = 0
const ownQueryWrites = new Set<string>()
const queryKey = (query: Record<string, unknown>) => JSON.stringify(['year', 'min_pa', 'team', 'search', 'x', 'y', 'player'].map(k => String(query[k] ?? '')))
const teams = computed(() => [...new Set(dataset.value?.rows.flatMap(r => r.teams).filter(t => t && t !== '-') || [])].sort())
const filteredDataset = computed<ResearchDataset | null>(() => {
  if (!dataset.value) return null
  const needle = search.value.toLowerCase()
  return { ...dataset.value, rows: dataset.value.rows.filter(row =>
    (row.values.plate_appearances?.value ?? 0) >= validPa(minimumPa.value)
    && (team.value === 'All' || row.teams.includes(team.value))
    && (!needle || `${row.name} ${row.teams.join(' ')}`.toLowerCase().includes(needle))) }
})
async function load() {
  controller?.abort(); controller = new AbortController(); const generation = ++requestGeneration
  pending.value = true; error.value = null; dataset.value = null
  try { const value = await api.batterRegression(year.value, controller.signal); if (generation === requestGeneration) dataset.value = value }
  catch { if (generation === requestGeneration && !controller?.signal.aborted) error.value = '回歸資料載入失敗，請重試。' }
  finally { if (generation === requestGeneration) pending.value = false }
}
function setAxes(x: string, y: string) { xKey.value = x; yKey.value = y }
onMounted(load)
watch(year, () => { selectedId.value = null; load() }, { flush: 'sync' })
watch(() => route.query, query => {
  if (route.path !== '/batters/lab/regression') return
  if (ownQueryWrites.delete(queryKey(query))) return
  year.value = validYear(query.year); minimumPa.value = validPa(query.min_pa ?? 100)
  team.value = String(query.team || 'All'); search.value = String(query.search || '')
  xKey.value = String(query.x || 'avg_bat_speed'); yKey.value = String(query.y || 'xwoba')
  selectedId.value = query.player ? `batter:${year.value}:${query.player}` : null
})
watch([year, minimumPa, team, search, xKey, yKey, selectedId], () => {
  if (!import.meta.client || route.path !== '/batters/lab/regression') return
  const query = { year: String(year.value), min_pa: String(validPa(minimumPa.value)), team: team.value,
    search: search.value || undefined, x: xKey.value, y: yKey.value, player: selectedId.value?.split(':').at(-1) }
  const key = queryKey(query)
  if (key === queryKey(route.query)) return
  ownQueryWrites.add(key)
  void router.replace({ path: '/batters/lab/regression', query }).finally(() => ownQueryWrites.delete(key))
})
onBeforeUnmount(() => { requestGeneration++; controller?.abort() })
</script>

<style scoped>
.ml-link{display:inline-flex;align-items:center;min-height:38px;padding:7px 14px;color:var(--color-primary);border:1px solid var(--color-border);border-radius:7px;text-decoration:none}
.regression-page { max-width: 1500px; margin: 0 auto; padding: 24px 24px 48px; display: grid; gap: 18px; }
h1 { margin: 12px 0; font-size: 38px; } header p, .note { color: var(--color-muted-text); line-height: 1.6; }
.filters { display: grid; grid-template-columns: repeat(4, minmax(100px, 1fr)) minmax(150px, 1.5fr); gap: 12px; }
label { display: grid; gap: 6px; font-size: 13px; } input, select, button { min-width: 0; min-height: 42px; padding: 8px 10px; border: 1px solid var(--color-border); border-radius: 7px; background: var(--color-surface); color: var(--color-foreground); font: inherit; }
.note { font-size: 12px; margin: 0; }
@media(max-width: 800px) { .filters { grid-template-columns: 1fr 1fr; } .regression-page { padding-top: 32px; } }
</style>
