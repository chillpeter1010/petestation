<template>
  <PitchFilterPanel v-if="groups" v-model="filters" :groups="groups" :filtered-total="filteredTotal || 0" :total="total" :focus-group="focusGroup" @compare="emit('compare',$event)" />
  <section v-else class="discipline-filters-bar wide-panel" aria-label="逐球篩選器">
    <label>
      <span>打擊側</span>
      <CheckboxDropdown v-model="stand" :options="standOptions" />
    </label>
    <label>
      <span>球數（壞球－好球）</span>
      <CheckboxDropdown v-model="count" :options="countOptions" />
    </label>
    <label>
      <span>球種</span>
      <CheckboxDropdown v-model="pitch" :options="pitchOptions" />
    </label>
    <label v-if="secondaryLabel">
      <span>{{ secondaryLabel }}</span>
      <CheckboxDropdown v-model="secondary" :options="secondaryOptions" />
    </label>
    <slot name="extra-filters" />
    <label v-if="showDates" class="date-filter">
      <span>開始日期</span>
      <input v-model="startDate" type="date">
    </label>
    <label v-if="showDates" class="date-filter">
      <span>結束日期</span>
      <input v-model="endDate" type="date">
    </label>
    <button v-if="showDates" class="clear-dates" type="button" @click="clearDates">清除日期</button>
    <span class="filter-status">{{ loading ? '更新中…' : `篩選 ${(filteredTotal || 0).toLocaleString()} 球` }}</span>
    <HeatmapBlendControl v-if="showHeatmap" v-model="heatmapBlend" class="heatmap-control" />
  </section>
</template>

<script setup lang="ts">
import PitchFilterPanel from './PitchFilterPanel.vue'
import { emptyPitchFilters, type FilterGroup, type FilterKey, type PitchFilters } from '~/utils/pitchFilterDataset'
const filters=defineModel<PitchFilters>('filters',{default:()=>emptyPitchFilters()})
const emit=defineEmits<{'compare':[key:FilterKey]}>()
type FilterOption = string | { value: string; label: string }

const stand = defineModel<string>('stand', { default: 'All' })
const count = defineModel<string>('count', { default: 'All' })
const pitch = defineModel<string>('pitch', { default: 'All' })
const secondary = defineModel<string>('secondary', { default: 'All' })
const startDate = defineModel<string>('startDate', { default: '' })
const endDate = defineModel<string>('endDate', { default: '' })
const heatmapBlend = defineModel<number>('heatmapBlend', { default: 0 })

withDefaults(defineProps<{
  standOptions?: FilterOption[]
  countOptions?: FilterOption[]
  pitchOptions?: FilterOption[]
  groups?: FilterGroup[]
  total?: number
  focusGroup?: FilterKey|null
  secondaryLabel?: string
  secondaryOptions?: FilterOption[]
  showDates?: boolean
  showHeatmap?: boolean
  loading?: boolean
  filteredTotal?: number | null
}>(), {
  secondaryLabel: '',
  secondaryOptions: () => ['All'],
  showDates: false,
  showHeatmap: true,
  loading: false,
  filteredTotal: 0,
  total: 0,
  standOptions:()=>['All'],
  countOptions:()=>['All'],
  pitchOptions:()=>['All']
})

function clearDates() {
  startDate.value = ''
  endDate.value = ''
}
</script>

<style scoped>
.discipline-filters-bar {
  display: grid;
  grid-template-columns: repeat(4, minmax(150px, 1fr)) repeat(2, minmax(145px, .85fr)) auto;
  align-items: end;
  gap: 12px;
  border: 1px solid var(--color-border);
  border-radius: 0;
  padding: 14px;
  background: color-mix(in srgb, var(--color-surface) 86%, transparent);
  box-shadow: var(--shadow-sm);
}

label {
  min-width: 0;
  display: grid;
  gap: 6px;
}

label > span {
  color: var(--color-muted-text);
  font-size: 12px;
  font-weight: 750;
  letter-spacing: .04em;
  text-transform: uppercase;
}

.date-filter input {
  width: 100%;
  min-height: 38px;
  border: 1px solid var(--color-border-strong);
  border-radius: 0;
  padding: 7px 10px;
  color: var(--color-text);
  background: var(--color-plot-bg);
}

.clear-dates {
  min-height: 38px;
  border: 1px solid var(--color-border-strong);
  border-radius: 0;
  padding: 7px 11px;
  color: var(--color-text);
  background: var(--color-muted);
  cursor: pointer;
  font-weight: 750;
}

.filter-status {
  align-self: center;
  color: var(--color-muted-text);
  font-size: 12px;
  font-weight: 650;
  white-space: nowrap;
}

.heatmap-control { grid-column: 1 / -1; }

@media (max-width: 1260px) {
  .discipline-filters-bar { grid-template-columns: repeat(3, minmax(150px, 1fr)); }
}

@media (max-width: 760px) {
  .discipline-filters-bar { grid-template-columns: 1fr; }
}
</style>
