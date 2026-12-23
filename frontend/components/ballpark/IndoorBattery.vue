<template>
  <section class="battery">
    <div class="filters">
      <label>捕手
        <select v-model="catcher" :disabled="!options.length">
          <option value="">選擇捕手</option>
          <option v-for="p in options" :key="p.value" :value="String(p.value)">{{ p.label }}</option>
        </select>
      </label>
      <label v-if="sequence">搭配投手
        <select v-model="pitcher" :disabled="!pairs.length">
          <option value="">選擇投手</option>
          <option value="All">全部搭配投手</option>
          <option v-for="p in pairs" :key="p.value" :value="String(p.value)">{{ p.label }}</option>
        </select>
      </label>
      <span>{{ year }} · 聯盟資料</span>
    </div>
    <p v-if="loading" role="status">讀取資料中…</p>
    <p v-else-if="error" role="alert">{{ error }} <button type="button" @click="retry++">重試</button></p>
    <p v-else-if="notice" role="status">{{ notice }}</p>
    <template v-if="detail">
      <h3>{{ detail.catcher.catcher_name }} · {{ detail.catcher.team }}</h3>
      <LazyCatcherResearchDetail :year="year" :detail="detail" :strategy-bridge="bridge"
        :strategy-error="strategyError" :strategy-pending="bridgePending" />
    </template>
    <template v-if="result">
      <p>{{ total }} 球 · 依球數查看球種分布</p>
      <LazySequenceOutcomeTree v-if="mix.length" :rows="mix" :source-rows="rows(result.charts.pitch_location_scatter)"
        @select-branch="branch = $event" />
      <p v-if="branch" role="status">已選 {{ branch.count }} · {{ branch.pitch }}</p>
      <DataTable v-if="result.tables.paired_pitchers" title="搭配投手" :table="result.tables.paired_pitchers" />
    </template>
  </section>
</template>

<script setup lang="ts">
import type { AnalysisResponse, CatcherDescriptiveDetailResponse, CatcherStrategyBridgeResponse, OptionItem } from '~/types/api'
const props = defineProps<{ year: number; sequence?: boolean; player?: number }>()
const api = useApi()
const options = shallowRef<OptionItem[]>([]), pairs = shallowRef<OptionItem[]>([])
const catcher = ref(''), pitcher = ref('')
const retry = ref(0), loading = ref(false), bridgePending = ref(false)
const notice = ref(''), error = ref(''), strategyError = ref('')
const detail = shallowRef<CatcherDescriptiveDetailResponse>()
const bridge = shallowRef<CatcherStrategyBridgeResponse | null>(null)
const result = shallowRef<AnalysisResponse>()
const branch = ref<{ count: string; pitch: string }>()
const rows = (value: unknown) => Array.isArray(value) ? value.filter((r): r is Record<string, unknown> =>
  !!r && typeof r === 'object' && !Array.isArray(r)) : []
const mix = computed(() => rows(result.value?.charts.count_pitch_mix))
const total = computed(() => Number((result.value?.charts.filter_snapshot as { pitches?: number })?.pitches || 0))
let version = 0
onBeforeUnmount(() => { version++ })
function reset() {
  detail.value = result.value = branch.value = undefined
  bridge.value = null
  bridgePending.value = loading.value = false
  notice.value = error.value = strategyError.value = ''
  return ++version
}
watch([() => props.year, () => props.player, retry], async () => {
  options.value = []
  catcher.value = ''
  const current = reset(), year = props.year
  loading.value = true
  try {
    const choices = props.sequence ? await api.catcherOptions(year)
      : (await api.catcherDescriptiveLeaderboard({ year })).rows.filter(p => p.season === year)
        .map(p => ({ value:p.catcher_id, label:p.catcher_name + ' · ' + p.team, meta:{} }))
    if (version !== current) return
    options.value = choices
    if (!choices.length) notice.value = '這個年度沒有捕手資料。'
    else if (props.player) {
      if (choices.some(p => Number(p.value) === props.player)) catcher.value = String(props.player)
      else notice.value = '這位球員沒有該年捕手資料，請另選捕手。'
    }
  } catch { if (version === current) error.value = '無法讀取捕手名單。' }
  finally { if (version === current) loading.value = false }
}, { immediate:true })

watch(catcher, async value => {
  pairs.value = []
  pitcher.value = ''
  const current = reset(), year = props.year
  if (!value) return
  loading.value = true
  try {
    if (props.sequence) {
      const list = await api.catcherPitchers({ year, catcherId:value })
      if (version !== current) return
      pairs.value = list.filter(p => Number(p.value) > 0)
      if (!pairs.value.length) notice.value = '該年度沒有可查詢的搭配投手。'
      return
    }
    const catcherId = Number(value)
    const data = await api.catcherDescriptiveDetail({ year, catcherId })
    if (version !== current) return
    if (data.year !== year || data.catcher.catcher_id !== catcherId) throw new Error()
    detail.value = data
    loading.value = false
    bridgePending.value = true
    try {
      const strategy = await api.catcherDescriptiveStrategyBridge({ year, catcherId })
      if (version !== current) return
      if (strategy.year !== year || strategy.catcher_id !== catcherId) throw new Error()
      bridge.value = strategy
    } catch { if (version === current) strategyError.value = '此年度策略資料暫時無法使用。' }
  } catch { if (version === current) error.value = props.sequence ? '無法讀取搭配投手。' : '無法讀取捕手研究資料。' }
  finally { if (version === current) loading.value = bridgePending.value = false }
}, { flush:'sync' })

watch(pitcher, async value => {
  if (!value) return
  const current = reset()
  if (!catcher.value || !pairs.value.length || (value !== 'All' && !pairs.value.some(p => String(p.value) === value))) return
  loading.value = true
  try {
    const data = await api.catcherSequence({ year:props.year, catcherId:catcher.value, pitcherId:value })
    if (current !== version) return
    result.value = data
    if (!total.value) { result.value = undefined; notice.value = '此投捕組合沒有逐球資料。' }
  } catch { if (current === version) error.value = '配球資料暫時無法讀取。' }
  finally { if (current === version) loading.value = false }
}, { flush:'sync' })
</script>

<style scoped>
.battery { margin-block:18px; }
.filters, label { display:flex; flex-wrap:wrap; align-items:center; gap:12px; }
.filters { border-top:1px solid #405054; padding-block:16px; }
.filters span { color:#edc785; }
select, button { padding:10px; max-width:100%; border-radius:7px; background:#0a1114; color:white; border:1px solid #69797c; }
</style>
