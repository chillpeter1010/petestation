<template>
  <section class="scout-report" aria-label="Scout">
    <header class="scout-header">
      <h2>Scout</h2>
      <div class="scout-controls">
        <label>登板角色
          <select v-model="role"><option value="">主要角色</option>
            <option v-for="item in roles" :key="item.role" :value="item.role">{{ roleLabel(item.role) }} · {{ item.pitches }} 球</option>
          </select>
        </label>
        <label>近況期間<select v-model="period">
          <option value="recent">最近五場同角色登板</option><option value="week">截止日所在週</option><option value="month">截止日所在月</option>
        </select></label>
        <label>資料截止日<input v-model="anchor" type="date" :min="`${year}-01-01`" :max="`${year}-12-31`" /></label>
        <button v-if="anchor" type="button" @click="anchor = ''">最新資料</button>
      </div>
    </header>
    <p v-if="pending" role="status">讀取逐球情蒐資料中…</p>
    <p v-else-if="error" role="alert">{{ error }} <button type="button" @click="retry++">重試</button></p>
    <template v-else-if="report">
      <section class="scout-panel">
        <h3>投手輪廓</h3>
        <p>{{ report.name }} · {{ handLabel(report.hand) }} · {{ roleLabel(report.role) }} · {{ report.games }} 場 · {{ report.pitches }} 球 · 截至 {{ report.through }}</p>
        <div v-if="report.tags.length" class="scout-tags">
          <div v-for="tag in report.tags" :key="tag.group">
            <small>{{ tag.group }}</small><strong>{{ tag.label }}</strong><span>{{ detail(tag) }}</span>
          </div>
        </div>
        <p v-else>目前樣本量或差異未達標籤門檻。</p>
        <details v-if="report.profiles.length"><summary>更多季內特徵</summary>
          <ul><li v-for="tag in report.profiles" :key="tag.label">{{ tag.label }} · {{ detail(tag) }}</li></ul>
        </details>
      </section>

      <section class="scout-panel">
        <h3>球種特徵</h3>
        <div class="scout-scroll"><table>
          <thead><tr><th>球種</th><th>球數</th><th>使用率</th><th>均速 mph</th><th>HB in</th><th>IVB in</th><th>揮空率</th></tr></thead>
          <tbody><tr v-for="pitch in report.repertoire" :key="pitch.pitch_type">
            <th scope="row">{{ pitch.label }}</th><td>{{ pitch.n }}</td>
            <td><span class="usage-cell"><meter min="0" max="100" :value="pitch.usage" />{{ numeric(pitch.usage, '%') }}</span></td>
            <td :title="`球速量測 ${pitch.velo.n} 球`">{{ numeric(pitch.velo.value) }}</td>
            <td :title="`水平位移量測 ${pitch.hb.n} 球`">{{ numeric(pitch.hb.value, '', 2) }}</td>
            <td :title="`垂直位移量測 ${pitch.ivb.n} 球`">{{ numeric(pitch.ivb.value, '', 2) }}</td>
            <td :title="`揮棒分母 ${pitch.whiff.n} 次`">{{ numeric(pitch.whiff.value, '%') }}</td>
          </tr></tbody>
        </table></div>
      </section>

      <section class="scout-panel">
        <h3>情境配球與近期變化</h3>
        <details v-for="tag in report.contexts" :key="tag.label">
          <summary><b>{{ tag.label }}</b> · {{ detail(tag) }}</summary>
          <ul><li v-for="evidence in tag.evidence" :key="key(evidence)">
            <NuxtLink :to="outing(evidence)" class="site-action-link">{{ evidenceLabel(evidence) }}</NuxtLink>
          </li></ul>
        </details>
        <p v-if="!report.contexts.length">目前沒有達門檻的情境用球差異。</p>
        <p>{{ report.recent.start || '所選期間' }} ～ {{ report.recent.through }} · {{ report.recent.games }} 場、{{ report.recent.pitches }} 球 · 期間前對照 {{ report.recent.baseline_pitches }} 球</p>
        <ul v-if="report.recent.changes.length"><li v-for="tag in report.recent.changes" :key="tag.label">{{ tag.label }} · {{ detail(tag) }}</li></ul>
        <p v-else>目前沒有達門檻的近期變化。</p>
        <details v-if="report.evidence.length"><summary>截至當日最近球次與登板報告</summary>
          <ul><li v-for="evidence in report.evidence" :key="key(evidence)">
            <NuxtLink :to="outing(evidence)" class="site-action-link">{{ evidenceLabel(evidence) }}</NuxtLink>
          </li></ul>
        </details>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import type { PitcherScoutReport, PitcherScoutTag, ScoutEvidence, ScoutPeriod, ScoutRole } from '~/types/pitcherScout'

const props = defineProps<{ year: number; pitcherId: number }>()
const api = useApi()
const role = ref<ScoutRole | ''>('')
const roles = shallowRef<PitcherScoutReport['available_roles']>([])
const period = ref<ScoutPeriod>('recent')
const anchor = ref('')
const retry = ref(0)
const pending = ref(false)
const error = ref('')
const report = shallowRef<PitcherScoutReport | null>(null)
watch([role, period, anchor, retry], load)
let controller: AbortController | undefined
onMounted(load)
onBeforeUnmount(() => controller?.abort())

async function load() {
  controller?.abort()
  controller = new AbortController()
  const { signal } = controller
  pending.value = true
  error.value = ''
  try {
    const data = await api.pitcherScout({ year: props.year, pitcher_id: props.pitcherId,
      role: role.value || undefined, period: period.value, anchor: anchor.value || undefined }, signal)
    if (signal.aborted) return
    roles.value = data.available_roles
    report.value = data
  } catch (failure) {
    if (signal.aborted) return
    const response = failure as { data?: { detail?: string } }
    error.value = response.data?.detail || '目前無法讀取投手情蒐。'
  } finally {
    if (!signal.aborted) pending.value = false
  }
}

const roleLabel = (value: ScoutRole) => value === 'RP' ? '後援' : '先發'
const handLabel = (value: string) => value === 'L' ? '左投' : value === 'R' ? '右投' : value === 'S' ? '雙手投球' : '手別不明'
function numeric(value: number | null, unit = '', digits = 1) {
  return value == null ? '—' : `${value.toFixed(digits)}${unit === 'mph' || unit === 'in' || unit === 'ft' ? ` ${unit}` : unit}`
}
function detail(tag: PitcherScoutTag) {
  const value = `${numeric(tag.value, tag.unit)}（n=${tag.n}）`
  if (tag.pr != null) return `${value} · PR ${Math.round(tag.pr)}（同組 ${tag.reference_n} 人）`
  if (tag.reference != null) return `${value} · 對照 ${numeric(tag.reference, tag.unit)}（n=${tag.baseline_n}）`
  return value
}
const key = (point: ScoutEvidence) => `${point.game_pk}-${point.at_bat_number}-${point.pitch_number}`
const evidenceLabel = (point: ScoutEvidence) => `${point.day} · ${point.pitch_label} · PA ${point.at_bat_number} 第 ${point.pitch_number} 球`
function outing(point: ScoutEvidence) {
  return { path: '/pitcher-personal', query: { year: props.year, pitcher_id: props.pitcherId, role: report.value?.role,
    tab: 'outing', game_pk: point.game_pk } }
}
</script>

<style scoped>
.scout-report { display: grid; gap: 12px; min-width: 0; }
.scout-header, .scout-panel { padding: 14px; border: 1px solid var(--color-border); background: var(--color-surface); }
.scout-header h2, h3 { margin: 0 0 8px; }
.scout-controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: end; }
label, .scout-tags div { display: grid; gap: 5px; }
select, input, button { font: inherit; color: inherit; padding: 7px; background: var(--color-background); border: 1px solid var(--color-border); color-scheme: dark; }
.scout-tags { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 175px), 1fr)); gap: 8px; }
.scout-tags div { border: 1px solid var(--color-border); padding: 8px; }
p, small, .scout-tags span { color: var(--color-muted-text); }
.scout-scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; text-align: right; font-variant-numeric: tabular-nums; }
th, td { padding: 7px; border-bottom: 1px solid var(--color-border); white-space: nowrap; }
tr > :first-child { text-align: left; }
.usage-cell { display: inline-flex; gap: 8px; align-items: center; }
meter { width: clamp(2rem, 10vw, 9rem); }
details, li { margin-top: 7px; }
summary, button { cursor: pointer; }
</style>
