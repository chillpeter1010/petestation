<template>
  <div>
    <p class="context">保留本頁篩選；一般 Timing 回歸不套用 Stuff Attack 的 Stuff+ 門檻。</p>
    <button v-if="error" type="button" @click="load">重新載入</button>
    <RegressionWorkbench :dataset="dataset" :loading="pending" :error="error" chart-namespace="swing-timing"
      :selected-observation-id="selectedBatterId ? `batter:${filters.year}:${selectedBatterId}` : null"
      initial-x-key="on_time_pct" initial-y-key="k_pct" @select="select">
      <template #selected="{ row }"><NuxtLink :to="{ path: '/batter-personal', query: { year: filters.year, batter_id: row.player_id } }">開啟球員報告</NuxtLink></template>
    </RegressionWorkbench>
  </div>
</template>

<script setup lang="ts">
import type { SwingTimingResponse } from '~/types/api'
import { timingResearchDataset } from '~/utils/batterResearchAdapter'
type Filters = { year: number; pitchGroup: string; pitchType: string; pitcherHand: 'All' | 'L' | 'R'; batterSide: 'All' | 'L' | 'R'; batterTeam: string; pitcherTeam: string; minimumSwings: number; minimumPlateAppearances: number }
const props = defineProps<{ filters: Filters; search: string; selectedBatterId: number | null }>()
const emit = defineEmits<{ 'select-batter': [id: number] }>()
const api = useApi()
const response = shallowRef<SwingTimingResponse | null>(null), pending = ref(false), error = ref<string | null>(null)
let requestId = 0
const dataset = computed(() => {
  if (!response.value) return null
  const data = timingResearchDataset(response.value), needle = props.search.trim().toLowerCase()
  return { ...data, rows: data.rows.filter(row => !needle || `${row.name} ${row.teams.join(' ')}`.toLowerCase().includes(needle)) }
})
function select(id: string) { emit('select-batter', Number(id.split(':').at(-1))) }
async function load() {
  const id = ++requestId
  pending.value = true; error.value = null; response.value = null
  try { const value = await api.batterSwingTiming({ ...props.filters, includeRegression: true }); if (id === requestId) response.value = value }
  catch { if (id === requestId) error.value = '回歸資料載入失敗。' }
  finally { if (id === requestId) pending.value = false }
}
watch(() => JSON.stringify(props.filters), load, { immediate: true })
onBeforeUnmount(() => { requestId++ })
</script>

<style scoped>
.context { padding: 0 20px; color: var(--color-muted-text); font-size: 12px; line-height: 1.6; }
</style>
