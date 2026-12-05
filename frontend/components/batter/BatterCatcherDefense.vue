<template>
  <section class="defense-panel">
    <header><h2>Catcher Defense · {{ year }}</h2><NuxtLink :to="{ path: '/fielders/catchers/lab', query: { year, catcher_id: playerId } }">Open Catcher Lab</NuxtLink></header>
    <p v-if="pending">Loading catcher defense…</p>
    <p v-else-if="error" role="alert">Catcher defense is unavailable for this season.</p>
    <template v-else-if="detail">
      <p>{{ detail.catcher.catcher_name }} · {{ detail.catcher.team }} · {{ detail.catcher.games }} catcher games · {{ detail.catcher.display_ip }} IP</p>
      <CatcherResearchDetail :year="year" :detail="detail" :strategy-bridge="strategyBridge" :strategy-error="strategyError" :strategy-pending="strategyPending" />
      <p>Pop Time, exchange time, throwing velocity, crouch and exact starting position are not present in the current data source.</p>
    </template>
  </section>
</template>

<script setup lang="ts">
import type { CatcherDescriptiveDetailResponse, CatcherStrategyBridgeResponse } from '~/types/api'
const props = defineProps<{ year: number; playerId: number }>()
const api = useApi()
const detail = ref<CatcherDescriptiveDetailResponse | null>(null)
const pending = ref(false)
const error = ref(false)
const strategyBridge = ref<CatcherStrategyBridgeResponse | null>(null)
const strategyError = ref('')
const strategyPending = ref(false)
let requestId = 0
watch(() => [props.year, props.playerId], async () => {
  const current = ++requestId
  pending.value = true
  error.value = false
  detail.value = null
  strategyBridge.value = null
  strategyError.value = ''
  strategyPending.value = true
  void api.catcherDescriptiveStrategyBridge({ year: props.year, catcherId: props.playerId }).then(result => {
    if (current === requestId) strategyBridge.value = result
  }).catch(() => {
    if (current === requestId) strategyError.value = 'Unable to load strategy diagnostics for this catcher season.'
  }).finally(() => {
    if (current === requestId) strategyPending.value = false
  })
  try {
    const result = await api.catcherDescriptiveDetail({ year: props.year, catcherId: props.playerId })
    if (current === requestId) detail.value = result
  } catch {
    if (current === requestId) error.value = true
  } finally {
    if (current === requestId) pending.value = false
  }
}, { immediate: true })
</script>

<style scoped>
.defense-panel { display: grid; gap: 16px; padding: 20px; border: 1px solid var(--color-border); }
header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
h2, p { margin: 0; }
p { color: var(--color-muted-text); line-height: 1.5; }
a { color: var(--color-primary); }
</style>
