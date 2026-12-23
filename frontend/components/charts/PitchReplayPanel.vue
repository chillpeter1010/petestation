<template>
  <section class="pitch-replay-panel" :aria-label="`${pitcherName} ${title}`" :aria-busy="loading">
    <template v-if="park">
      <nav class="park-rail" aria-label="情蒐平板">
        <button type="button" :aria-expanded="park.drawer==='filters'" @click="park.toggle('filters')">篩選{{ activeFilters||'' }}</button>
        <button v-for="tab in tabletTabs" :key="tab[0]" type="button"
          :aria-pressed="tablet && park.tab===tab[0]" @click="showTablet(tab[0])">{{ tab[1] }}</button>
      </nav>
    </template>
    <header v-else class="analysis-header">
      <div><span>{{ title }}</span><h3>{{ pitcherName }}</h3></div>
      <div class="panel-actions"><small>{{ rows[0]?.game_date || year }} · #{{ gamePk }} · {{ filteredRows.length }} / {{ rows.length }} 球</small><button type="button" :aria-expanded="controlsOpen" @click="controlsOpen=!controlsOpen">{{ controlsOpen ? '收合篩選' : '展開篩選' }} · {{ activeFilters }}</button></div>
    </header>
    <p v-if="errorMessage" class="state-message error" role="alert">{{ errorMessage }} <button type="button" @click="loadPanel(true)">Retry</button></p>
    <p v-else-if="loading && !analysis" class="state-message" role="status">Loading pitches…</p>
    <template v-else-if="analysis">
      <p v-if="loading" class="state-message" role="status">接續下一位投手…</p>
      <div v-show="controlsOpen" class="analysis-filters" :class="{'park-sheet':park}" :aria-label="`${title} filters`">
        <label>Batter Side<CheckboxDropdown v-model="filters.stand" :options="standOptions" /></label>
        <label>Count<CheckboxDropdown v-model="filters.count" :options="countOptions" /></label>
        <label>Pitch<CheckboxDropdown v-model="filters.pitch" :options="pitchOptions" /></label>
        <label>Pitch Result<CheckboxDropdown v-model="filters.pitchResult" :options="pitchResultOptions" /></label>
        <label>In Play Result<CheckboxDropdown v-model="filters.inPlayResult" :options="['Out', 'Hit', 'Error', 'Sacrifice']" /></label>
        <label>PA Result<CheckboxDropdown v-model="filters.paResult" :options="['Strikeout', 'Walk', 'Hit', 'Out', 'Error', 'Sacrifice']" /></label>
        <label>Paired Catcher<CheckboxDropdown v-model="filters.catcher" :options="catcherOptions" /></label>
        <button v-if="park" type="button" @click="park.close()">完成 · {{ filteredRows.length }} / {{ rows.length }} 球</button>
        <button type="button" class="clear-button" @click="clearFilters">Clear filters</button>
      </div>
      <div v-if="filteredRows.length" class="replay-layout" :inert="loading">
        <div class="replay-main">
          <PitchReplayChart :key="park ? gamePk : `${year}:${gamePk}:${pitcherId}`" @warm-pitcher="warmPitcher" :title="title" :year="year" :rows="filteredRows" :all-rows="rows"
            :venue="analysis?.charts.replay_venue" :identity="identity" :load-ms="loadMs" :request-start="requestStart" @select-pitch="selectedPitch = $event" />
        </div>
        <aside v-show="!park || tablet" class="analysis-summary" :class="{'park-sheet':park}" :data-tab="park?.tab">
          <header v-if="park"><strong>情蒐平板</strong>
            <button type="button" :aria-pressed="park.pinned" @click="park.pinned=!park.pinned;park.drawer=park.pinned?null:'tablet'">{{ park.pinned?'取消釘選':'釘選' }}</button>
            <button type="button" @click="park.pinned=false;park.close()">收起</button>
          </header>
          <details class="sample-note">
            <summary>{{ year }} · 樣本與計算範圍</summary>
            <p>播放與比較限本場篩選內的球。This PA 只比較本打席先前球路，This game 比較同場其他球，球路依 Statcast 等加速度重建。</p>
            <p>投打卡依整季相同球數與對手手別統計。N 為球數，AVG 與強擊率的樣本另見 AB 與 BBE。</p>
            <p>Sequence 使用同打席緊鄰的前一球，即使該球被篩掉也保留。熱圖採整季逐球，至少需 8 筆有效落點。</p>
            <p>整季統計可能包含本場後的資料。Pitch scout 僅使用比賽日前的紀錄，顯示歷史頻率。</p>
          </details>
          <p v-if="selectedPitch && !validCount" class="sample-note">缺少打者或有效球數，無法提供投打卡。</p>
          <InGameMatchupCards v-if="selectedPitch && validCount" class="sidebar-matchup" @identity="updateIdentity" :year="year" :pitcher-id="pitcherId" :batter-id="Number(selectedPitch.batter)" :pitcher-name="pitcherName" :batter-name="String(selectedPitch.batter_name||'')" :batter-side="String(selectedPitch.stand||'')" :pitcher-hand="String(selectedPitch.p_throws||'')" :balls="Number(selectedPitch.balls)" :strikes="Number(selectedPitch.strikes)" />
          <InGameSequence v-if="selectedPitch" :year="year" :pitcher-id="pitcherId" :rows="rows" :selected="selectedPitch" />
        </aside>
      </div>
      <p v-else class="state-message">{{ rows.length ? 'No pitches match these filters.' : 'No eligible pitch data is available for this pitcher and game.' }}</p>
    </template>
  </section>
</template>

<script setup lang="ts">
import { stadiumKey } from './replay3d/stadium'
import InGameSequence from './InGameSequence.vue'
import type { AnalysisResponse } from '~/types/api'
import { matchesInGameFilters, type InGameFilters, type InGameRow } from '~/utils/pitcherInGame'

const props = withDefaults(defineProps<{ year: number; gamePk: number; pitcherId: number; pitcherName: string; title?: string }>(), { title: 'Pitch Replay' })
const park=inject(stadiumKey,null)
const tabletTabs=[['pitcher','投手'],['batter','打者'],['sequence','配球']] as const
const tablet=computed(()=>!!park && (park.pinned || park.drawer==='tablet'))
function showTablet(tab:typeof tabletTabs[number][0]){
  if(!park)return
  if(park.pinned)park.close()
  else if(park.tab===tab)park.toggle('tablet')
  else park.drawer='tablet'
  park.tab=tab
}
const api = useApi()
const analysis = ref<AnalysisResponse | null>(null)
const loading = ref(false)
const errorMessage = ref('')
const selectedPitch = ref<InGameRow | null>(null)
const identity = ref<{pitcherId:number;batterId:number;pitcherName:string;batterName:string}>()
function updateIdentity(names: {pitcherName:string;batterName:string}){
  if(selectedPitch.value) identity.value = {...names,pitcherId:props.pitcherId,batterId:Number(selectedPitch.value.batter)}
}
const controlsOpen=ref(false)
if(park)watch(()=>park.drawer,drawer=>{controlsOpen.value=drawer==='filters'},{immediate:true})
const filters = reactive<InGameFilters>({ stand: 'All', count: 'All', pitch: 'All', pitchResult: 'All', inPlayResult: 'All', paResult: 'All', catcher: 'All' })
const activeFilters = computed(() => Object.values(filters).filter(value => value && value !== 'All').length)
let requestVersion = 0
const standOptions = [{ value: 'L', label: 'LHH' }, { value: 'R', label: 'RHH' }]
const countOptions = ['0-0', '0-1', '0-2', '1-0', '1-1', '1-2', '2-0', '2-1', '2-2', '3-0', '3-1', '3-2', 'Pitcher Ahead', 'Hitter Ahead', 'Two Strikes']
const pitchResultOptions = ['Called Strike', 'Whiff', 'Foul', 'In Play', 'Ball']
const rows = computed<InGameRow[]>(() => Array.isArray(analysis.value?.charts.pitch_replay) ? analysis.value!.charts.pitch_replay as InGameRow[] : [])
const filteredRows = computed(() => rows.value.filter(row => matchesInGameFilters(row, filters)))
const pitchOptions = computed(() => [...new Set(rows.value.map(row => String(row.pitch_name || '')).filter(Boolean))].sort())
const catcherOptions = computed(() => [...new Set([
  ...(Array.isArray(analysis.value?.charts.catcher_options) ? analysis.value!.charts.catcher_options as string[] : []),
  ...rows.value.map(row => String(row.catcher_name || '')).filter(Boolean)
])].sort())
const validCount=computed(()=>{
  const row=selectedPitch.value
  if(!row || !Number.isSafeInteger(Number(row.batter)) || Number(row.batter)<=0) return false
  return /^[0-3]$/.test(String(row.balls)) && /^[0-2]$/.test(String(row.strikes))
})
function clearFilters() { for (const key of Object.keys(filters) as Array<keyof InGameFilters>) filters[key] = 'All' }
const loadMs = ref<number>()
const requestStart = ref(0)
let replayRequest: AbortController | undefined
let warmRequest: AbortController | undefined
function warmPitcher(pitcherId:number){
  if(!park || !pitcherId || pitcherId===props.pitcherId)return
  warmRequest?.abort()
  warmRequest=new AbortController()
  // Use the same validated, game-scoped cache as loadPanel. A miss retries on demand.
  void api.gamePitcherReplay({year:props.year,gamePk:props.gamePk,pitcherId},warmRequest.signal).catch(()=>{})
}
onBeforeUnmount(() => warmRequest?.abort())
async function loadPanel(force = false) {
  replayRequest?.abort()
  replayRequest = new AbortController()
  const start = performance.now()
  requestStart.value = start
  loadMs.value = undefined
  const version = ++requestVersion
  // Keep the old field mounted until the next pitcher's complete set can
  // replace it atomically. The stadium parent is keyed by season and game.
  if(!park)analysis.value = null
  identity.value = undefined
  selectedPitch.value = null
  errorMessage.value = ''
  loading.value = true
  try {
    const result = await api.gamePitcherReplay({ year: props.year, gamePk: props.gamePk, pitcherId: props.pitcherId }, replayRequest.signal, force)
    if (version === requestVersion) { analysis.value = result; loadMs.value = Math.round(performance.now() - start) }
  } catch (error) {
    if (version === requestVersion) errorMessage.value = error instanceof Error ? error.message : 'Pitch data request failed'
  } finally {
    if (version === requestVersion) loading.value = false
  }
}
watch(() => [props.year, props.gamePk, props.pitcherId], () => { clearFilters(); void loadPanel() }, { immediate: true })
if(park)watch(()=>park.target,t=>{if(t && t.pitcher===props.pitcherId)clearFilters()})
watch(filteredRows, rows => { if (selectedPitch.value && !rows.includes(selectedPitch.value)) selectedPitch.value = null })
onBeforeUnmount(() => { requestVersion += 1; replayRequest?.abort() })
</script>

<style scoped>
.pitch-replay-panel { display:grid; grid-template-columns:minmax(0,1fr) minmax(290px,340px); grid-template-rows:auto auto 1fr; column-gap:12px; align-items:start; min-width:0; padding:10px; background:color-mix(in srgb,var(--color-surface) 86%,var(--color-background)); }
.analysis-header { padding-bottom:8px; flex-wrap:wrap; grid-column:1; grid-row:1; display:flex; align-items:end; justify-content:space-between; gap:12px; }
.analysis-header span { color:var(--color-primary); font-size:11px; font-weight:900; text-transform:uppercase; }
.analysis-header h3 { margin:2px 0 0; }
.panel-actions{display:flex;align-items:center;justify-content:end;gap:8px;flex-wrap:wrap}.panel-actions button{font-size:12px;min-height:30px;padding:5px 9px}
.analysis-header small,.sample-note,.selected-pitch p { color:var(--color-muted-text); }
.analysis-filters { padding-bottom:10px; grid-column:1; grid-row:2; min-width:0; display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:10px; }
.analysis-filters label { display:grid; gap:5px; color:var(--color-muted-text); font-size:10px; font-weight:900; text-transform:uppercase; }
button { min-height:38px; border:1px solid var(--color-primary); border-radius:8px; padding:8px 12px; color:var(--color-on-primary); background:var(--color-primary); font:inherit; font-weight:850; cursor:pointer; }
button:focus-visible { outline:2px solid var(--color-primary); outline-offset:3px; }
.clear-button { align-self:end; }
.sample-note { margin:0; border-left:3px solid var(--color-primary); padding:8px 10px; font-size:12px; }
.replay-layout { display:contents; }
.replay-main { grid-column:1; grid-row:3; min-width:0; }
.analysis-summary { grid-column:2; grid-row:1 / span 3; display:grid; grid-template-columns:minmax(0,1fr); gap:12px; min-width:0; }
.sample-note summary { cursor:pointer; font-weight:800; color:var(--color-foreground); }
.sample-note p { margin:6px 0 0; line-height:1.6; }
.state-message { grid-column:1/-1; margin:0; border:1px dashed var(--color-border); border-radius:8px; padding:12px; color:var(--color-muted-text); }
.error { border-color:#ef4444; color:#ef4444; }
@media(max-width:980px) { .pitch-replay-panel { grid-template-columns:minmax(0,1fr); } .analysis-filters { grid-template-columns:repeat(2,minmax(0,1fr)); } .analysis-summary { margin-top:10px; grid-column:1; grid-row:4; } }
@media(max-width:640px) { .analysis-header { align-items:start; flex-direction:column; } .analysis-filters { grid-template-columns:1fr; } .pitch-replay-panel { padding:12px; } }
</style>
