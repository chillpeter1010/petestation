<script setup lang="ts">
import type { CatcherDescriptiveDetailResponse, CatcherDescriptiveLeaderboardResponse, CatcherStrategyBridgeResponse } from '~/types/api'

const api = useApi()
const route = useRoute()
const router = useRouter()
const year = ref(Number(route.query.year) || 2021)
const catcherId = ref(Number(route.query.catcher_id) || 0)
const leaderboard = ref<CatcherDescriptiveLeaderboardResponse | null>(null)
const detail = ref<CatcherDescriptiveDetailResponse | null>(null)
const strategyBridge = ref<CatcherStrategyBridgeResponse | null>(null)
const loading = ref(true)
const errorMessage = ref('')
const strategyError = ref('')

const catcherOptions = computed(() => (leaderboard.value?.rows || []).slice().sort((a, b) => a.catcher_name.localeCompare(b.catcher_name)))
function number(value: number | null | undefined, digits = 2) { return value === null || value === undefined ? '—' : value.toFixed(digits) }
async function load() {
  loading.value = true
  errorMessage.value = ''
  strategyError.value = ''
  try {
    leaderboard.value = await api.catcherDescriptiveLeaderboard({ year: year.value })
    if (!leaderboard.value.rows.some(row => row.catcher_id === catcherId.value) && leaderboard.value.rows.length) catcherId.value = leaderboard.value.rows[0].catcher_id
    if (!catcherId.value) throw new Error('No catcher rows are available.')
    detail.value = await api.catcherDescriptiveDetail({ year: year.value, catcherId: catcherId.value })
    try {
      strategyBridge.value = await api.catcherDescriptiveStrategyBridge({ year: year.value, catcherId: catcherId.value })
    } catch (error: unknown) {
      strategyBridge.value = null
      strategyError.value = error instanceof Error ? error.message : 'Unable to load the strategy bridge.'
    }
    await router.replace({ query: { year: year.value, catcher_id: catcherId.value } })
  } catch (error: unknown) {
    detail.value = null
    strategyBridge.value = null
    errorMessage.value = error instanceof Error ? error.message : 'Unable to load catcher metrics.'
  } finally { loading.value = false }
}
watch(year, async () => { catcherId.value = 0; await load() })
watch(catcherId, (value, previous) => { if (value && previous) load() })
onMounted(load)
</script>

<template>
  <main class="catcher-lab-page">
    <ComparisonPageHeader eyebrow="Catcher Station · Research" title="Catcher Metrics Lab" description="Audit raw numerators, full-season pitcher-mix weights, and leave-catcher-out sensitivity diagnostics for every pitcher pairing." back-to="/fielders/catchers" back-label="Catcher Station" />
    <section class="controls">
      <label>Season<select v-model.number="year"><option v-for="option in [2021,2022,2023,2024,2025,2026]" :key="option" :value="option">{{ option }}</option></select></label>
      <label>Catcher<select v-model.number="catcherId"><option v-for="option in catcherOptions" :key="option.catcher_id" :value="option.catcher_id">{{ option.catcher_name }} · {{ option.team }}</option></select></label>
    </section>
    <p v-if="loading" class="state-panel">Loading catcher detail…</p>
    <p v-else-if="errorMessage" class="state-panel error">{{ errorMessage }}</p>
    <template v-else-if="detail">
      <section class="identity-panel">
        <MlbPlayerHeadshot :player-id="detail.catcher.catcher_id" :name="detail.catcher.catcher_name" :size="76" :source-width="160" shape="circle" />
        <div><span>{{ year }} single-season preview</span><h2>{{ detail.catcher.catcher_name }}</h2><p>{{ detail.catcher.team }} · {{ detail.catcher.display_ip }} IP · {{ detail.catcher.games }} games caught · {{ number(detail.catcher.baseline_coverage_pct, 1) }}% LCO diagnostic coverage</p></div>
        <NuxtLink to="/fielders/catchers/leaderboard">Back to leaderboard</NuxtLink>
      </section>
      <CatcherResearchDetail :year="year" :detail="detail" :strategy-bridge="strategyBridge" :strategy-error="strategyError" />
    </template>
  </main>
</template>

<style scoped>
.catcher-lab-page { display: grid; gap: 18px; padding: 24px; }
.controls, .identity-panel, .state-panel { border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-surface); box-shadow: var(--shadow-sm); }
.controls { display: grid; grid-template-columns: 140px minmax(260px,1fr); gap: 14px; padding: 16px; }
.controls label { display: grid; gap: 7px; color: var(--color-text-muted); font-size: 12px; font-weight: 800; }
.controls select { min-height: 42px; border: 1px solid var(--color-border-strong); border-radius: 8px; padding: 0 11px; color: var(--color-text); background: var(--color-surface); }
.identity-panel { display: grid; grid-template-columns: auto minmax(0,1fr) auto; align-items: center; gap: 16px; padding: 18px; }
.identity-panel span { color: var(--color-primary); font-size: 11px; font-weight: 900; text-transform: uppercase; }
.identity-panel h2 { margin: 4px 0; font-size: 28px; }
.identity-panel p { margin: 0; color: var(--color-text-muted); }
.identity-panel > a { color: var(--color-primary); font-weight: 850; text-decoration: none; }
.state-panel { margin: 0; padding: 28px; }
.state-panel.error { color: #c4473a; }
@media(max-width:600px) { .catcher-lab-page { padding: 14px; } .controls { grid-template-columns: 1fr; } .identity-panel { grid-template-columns: auto 1fr; } .identity-panel > a { grid-column: 1 / -1; } }
</style>
