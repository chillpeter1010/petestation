<template>
  <section class="report-pitches">
    <header v-if="!movement" class="pitch-heading">
      <h3>進壘落點</h3>
      <small>左右投同尺度 · ft</small>
    </header>
    <div class="pitch-figures">
      <div v-for="side in sides" :key="side.key" class="pitch-figure">
        <MovementChart v-if="movement" mode="scatter" scatter-only
          :scatter-rows="side.pitches" :summary-rows="[]" :title="side.label"
          :selected-key="selectedKey" :highlighted-keys="highlightedKeys" :scatter-domain="movementDomain"
          :point-identity="reportPitchKey" :point-label="pointLabel"
          @point-preview="(row, event) => previewPlot(side.key, row, event)" @select-point="selectPlot" />
        <StrikeZoneScatter v-else
          :points="side.pitches" :title="side.label" :total-pitches="side.pitches.length"
          :selected-key="selectedKey" :highlighted-rows="highlightedRows"
          :coordinate-domain="domain" :point-identity="reportPitchKey" :point-label="pointLabel"
          compact external-preview raw-plate-x
          @point-preview="(row, event) => previewPlot(side.key, row, event)" @select-point="selectPlot" />
        <div v-if="hovered && activeFigure === side.key" class="pitch-tooltip" :class="{ 'tooltip-start': tooltipAtStart }" aria-hidden="true">
          <strong>{{ hovered.pitch_name || hovered.pitch_type || '球種不明' }} · {{ speed(hovered.release_speed) }}</strong>
          <span>{{ reportPitchText(hovered) }}</span>
          <span v-if="hasMovement(hovered)">HB {{ breakInches(hovered.h_break) }} · IVB {{ breakInches(hovered.v_break) }}</span>
          <span v-if="reportCoordinate(hovered.bat_speed)">棒速 {{ speed(hovered.bat_speed) }}</span>
          <span v-if="reportCoordinate(hovered.launch_speed)">初速 {{ speed(hovered.launch_speed) }}</span>
          <span v-if="reportCoordinate(hovered.launch_angle)">擊球角度 {{ hovered.launch_angle.toFixed(1) }}°</span>
          <span v-if="!reportPitchVideo(hovered)">這球未提供影片</span>
        </div>
      </div>
    </div>
    <details v-if="!movement" class="pitch-list" @toggle="setListOpen">
      <summary>逐球列表（{{ pitches.length }} 球，{{ missingCoordinates }} 球缺座標{{ unknownHand ? `，${unknownHand} 球手別不明` : '' }}）</summary>
      <ul v-if="listOpen">
        <li v-for="pitch in pitches" :key="pitch.selected_key">
          <button type="button" :aria-pressed="selectedKey === pitch.selected_key"
            @click="selectFromList(pitch)">
            {{ reportPitchText(pitch) }} · {{ speed(pitch.release_speed) }}
            {{ !hasLocation(pitch) ? ' · 缺座標' : '' }}{{ !reportPitchVideo(pitch) ? ' · 無影片' : '' }}
          </button>
        </li>
      </ul>
    </details>
    <PitchVideoDialog v-model:open="videoOpen" preserve-scroll
      :url="selectedPitch ? reportPitchVideo(selectedPitch) : ''" title="逐球影片"
      :description="selectedPitch ? pointLabel(selectedPitch) : ''">
      <template v-if="nearby.length > 1" #selection>
        <label class="pitch-overlap">
          同一區域有 {{ nearby.length }} 球
          <select v-model="selectedKey">
            <option v-for="pitch in nearby" :key="pitch.selected_key" :value="pitch.selected_key">{{ reportPitchText(pitch) }}</option>
          </select>
        </label>
      </template>
    </PitchVideoDialog>
  </section>
</template>

<script setup lang="ts">
import type { BatterReport } from '~/types/batterReport'
import StrikeZoneScatter from '~/components/charts/StrikeZoneScatter.vue'
import MovementChart from '~/components/charts/MovementChart.vue'
import PitchVideoDialog from '~/components/charts/PitchVideoDialog.vue'
import { reportCoordinate, reportPitchKey, reportPitchText, reportPitchVideo } from '~/utils/batterReportPresentation'

type Pitch = BatterReport['pitches'][number]
const props = defineProps<{ pitches: Pitch[]; evidenceKeys: string[] | null; movement?: boolean }>()
const selectedKey = ref('')
const hovered = shallowRef<Record<string, unknown> | null>(null)
const activeFigure = ref('')
const tooltipAtStart = ref(false)
const videoOpen = ref(false)
const listOpen = ref(false)
const nearby = shallowRef<Pitch[]>([])
const byKey = computed(() => new Map(props.pitches.map(pitch => [pitch.selected_key, pitch])))
const selectedPitch = computed(() => byKey.value.get(selectedKey.value))
const missingCoordinates = computed(() => props.pitches.filter(pitch => !hasLocation(pitch)).length)
const unknownHand = computed(() => props.pitches.filter(pitch => !['L', 'R'].includes(String(pitch.p_throws))).length)
const sides = computed(() => [{ key: 'L', label: '面對左投' }, { key: 'R', label: '面對右投' }]
  .map(side => ({ ...side, pitches: props.pitches.filter(pitch => pitch.p_throws === side.key) })))
const highlightedRows = computed(() => props.evidenceKeys === null ? null :
  new Set(props.evidenceKeys.flatMap(key => byKey.value.get(key) ?? [])))
const highlightedKeys = computed(() => props.evidenceKeys === null ? null : new Set(props.evidenceKeys))
const domain = computed(() => {
  let xMin = -3, xMax = 3, zMin = 0, zMax = 5
  for (const pitch of props.pitches) {
    if (!reportCoordinate(pitch.plate_x) || !reportCoordinate(pitch.plate_z)) continue
    xMin = Math.min(xMin, Math.floor(pitch.plate_x - .15))
    xMax = Math.max(xMax, Math.ceil(pitch.plate_x + .15))
    zMin = Math.min(zMin, Math.floor(pitch.plate_z - .15))
    zMax = Math.max(zMax, Math.ceil(pitch.plate_z + .15))
  }
  return { x: [xMin, xMax] as [number, number], z: [zMin, zMax] as [number, number] }
})
const movementDomain = computed(() => {
  let xMin = -25, xMax = 25, yMin = -20, yMax = 25
  for (const { h_break: hb, v_break: ivb } of props.pitches) {
    if (!reportCoordinate(hb) || !reportCoordinate(ivb)) continue
    xMin = Math.min(xMin, Math.floor((hb - 1) / 5) * 5)
    xMax = Math.max(xMax, Math.ceil((hb + 1) / 5) * 5)
    yMin = Math.min(yMin, Math.floor((ivb - 1) / 5) * 5)
    yMax = Math.max(yMax, Math.ceil((ivb + 1) / 5) * 5)
  }
  return { x: [xMin, xMax], y: [yMin, yMax] } as const
})

function hasLocation(pitch: Record<string, unknown>) {
  return reportCoordinate(pitch.plate_x) && reportCoordinate(pitch.plate_z)
}
function hasMovement(pitch: Record<string, unknown>) {
  return reportCoordinate(pitch.h_break) && reportCoordinate(pitch.v_break)
}
function breakInches(value: unknown) {
  return reportCoordinate(value) ? `${value.toFixed(2)} in` : '—'
}
function speed(value: unknown) {
  return reportCoordinate(value) ? `${value.toFixed(1)} mph` : '—'
}
function pointLabel(row: Record<string, unknown>) {
  return `${reportPitchText(row)} · ${speed(row.release_speed)}`
}
function preview(row: Record<string, unknown> | null) {
  activeFigure.value = ''
  hovered.value = row
}
function previewPlot(side: string, row: Record<string, unknown> | null, event?: Event) {
  preview(row)
  if (!row || !(event?.currentTarget instanceof Element)) return
  const target = event.currentTarget
  const figure = target.closest('.pitch-figure')?.getBoundingClientRect()
  const point = target.getBoundingClientRect()
  tooltipAtStart.value = Boolean(figure && point.left + point.width / 2 > figure.left + figure.width / 2)
  activeFigure.value = side
}
function openVideo(row: Record<string, unknown>) {
  const pitch = byKey.value.get(reportPitchKey(row))
  if (!pitch) return
  selectedKey.value = pitch.selected_key
  hovered.value = null
  videoOpen.value = true
}
function selectPlot(row: Record<string, unknown>) {
  const pitch = byKey.value.get(reportPitchKey(row))
  if (!pitch) return
  selectedKey.value = pitch.selected_key
  hovered.value = null
  const x = props.movement ? 'h_break' : 'plate_x'
  const y = props.movement ? 'v_break' : 'plate_z'
  const xDomain = props.movement ? movementDomain.value.x : domain.value.x
  const yDomain = props.movement ? movementDomain.value.y : domain.value.z
  const xRadius = (xDomain[1] - xDomain[0]) * (props.movement ? 6 / 400 : 10 / 436)
  const yRadius = (yDomain[1] - yDomain[0]) * (props.movement ? 6 / 360 : 10 / 476)
  nearby.value = props.pitches.filter(candidate => candidate.p_throws === pitch.p_throws &&
    reportCoordinate(candidate[x]) && reportCoordinate(candidate[y]) &&
    Math.hypot((candidate[x] - Number(pitch[x])) / xRadius, (candidate[y] - Number(pitch[y])) / yRadius) <= 1)
  openVideo(pitch)
}
function selectFromList(pitch: Pitch) {
  nearby.value = []
  openVideo(pitch)
}
function setListOpen(event: Event) {
  listOpen.value = (event.currentTarget as HTMLDetailsElement).open
}
watch(() => props.pitches, () => {
  selectedKey.value = ''
  hovered.value = null
  nearby.value = []
  videoOpen.value = false
})
</script>

<style scoped>
.report-pitches { display: grid; gap: 14px; min-width: 0; }
.pitch-heading h3 { margin: 0; }
.pitch-heading { display: flex; gap: 6px; align-items: baseline; justify-content: space-between; }
.pitch-heading small { color: var(--color-muted-text); }
.pitch-figures { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.pitch-figure { min-width: 0; position: relative; }
.pitch-tooltip { position: absolute; z-index: 2; inset-block-start: 62px; inset-inline-end: 8px; display: grid; gap: 3px;
  max-width: min(18rem, calc(100% - 16px)); padding: 8px 10px; border: 1px solid var(--color-border-strong);
  background: var(--color-background); border-radius: 5px; font-size: .82rem; overflow-wrap: anywhere; pointer-events: none; }
.pitch-tooltip.tooltip-start { inset-inline-start: 8px; inset-inline-end: auto; }
.pitch-overlap, .pitch-list { border: 1px solid var(--color-border); padding: 12px; display: grid; gap: 8px; min-width: 0; }
button, select { font: inherit; color: inherit; background: var(--color-background); border: 1px solid var(--color-border); border-radius: 5px; padding: 7px 10px; }
select { width: 100%; min-width: 0; margin-top: 6px; }
button { justify-self: start; cursor: pointer; }
.pitch-list summary { cursor: pointer; }
.pitch-list ul { padding: 0; margin: 8px 0 0; max-height: 320px; overflow: auto; list-style: none; }
.pitch-list li + li { margin-top: 4px; }
.pitch-list li button { width: 100%; text-align: left; }
.pitch-list button[aria-pressed="true"] { border-color: var(--color-primary); }
.pitch-figures :deep(.legend) { display: flex; }
@media (max-width: 720px) { .pitch-figures { grid-template-columns: minmax(0, 1fr); } }
</style>
