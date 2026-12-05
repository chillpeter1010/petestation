<template>
  <section v-show="active" class="pitch-workspace" :aria-label="view === 'zone' ? '進壘區域分析' : '打擊紀律分析'">
    <p v-if="loading && !dataset" class="state" role="status">正在載入此球員年度逐球資料…</p>
    <p v-if="error" class="state" role="alert">{{ dataset ? '更新失敗，保留先前資料。' : '逐球資料載入失敗。' }}<button type="button" @click="load(true)">重試</button></p>
    <template v-if="dataset">
      <header class="workspace-header"><div><h2>{{ view === 'zone' ? '進壘區域 Zone' : '打擊紀律 Discipline' }}</h2><p>每組條件獨立保存 · 資料截至 {{ dataset.data_through || '—' }}{{ loading ? ' · 更新中…' : '' }}</p></div><div class="workspace-actions" :class="{'filters-collapsed':state.filtersCollapsed}"><button type="button" class="filter-toggle" :aria-expanded="!state.filtersCollapsed" :aria-controls="'pitch-filters-'+view" :aria-label="state.filtersCollapsed?'展開篩選條件':'收起篩選條件'" :title="state.filtersCollapsed?'展開篩選條件':'收起篩選條件'" @click="state.filtersCollapsed=!state.filtersCollapsed"><span aria-hidden="true">{{ state.filtersCollapsed?'◀':'▶' }}</span></button><button type="button" @click="toggleComparison">{{ state.comparing ? '關閉 A／B 比較' : '開啟 A／B 比較' }}</button></div></header>
      <div class="workspace-grid" :class="{'filters-collapsed':state.filtersCollapsed}">
        <div class="workspace-main">
          <HeatmapBlendControl v-model="state.blend" />
          <div class="analysis-grid" :class="{comparing:state.comparing,'zone-comparison':state.comparing && view === 'zone'}">
            <section v-for="side in visibleSides" :key="side" class="condition">
              <h3 v-if="state.comparing">條件 {{ side }}</h3>
              <div class="summary-context"><div v-if="view==='zone'" class="context-caption" aria-live="polite"><span>{{ selectionLabel(side) }} · {{ contextRows[side].length }}/{{ filtered[side].length }} 球</span><button v-if="zoneSelection[side].key!==null" type="button" @click="zoneSelection[side].key=null">清除區塊選取</button></div><SummaryCards :metrics="summaries[side]" /><p v-if="view==='zone'&&!metricKeys.length" class="note">請從Treemap下方選取資訊欄，最多六項。</p></div>
              <template v-if="view === 'zone'">
                <BatterZoneHeatmap :points="filtered[side]" :highlighted-rows="highlighted[side]" :heatmap-blend="state.blend" :selected-key="selectedKey" @select-point="emit('select-point',$event)" />
                <PitchCountTreemap :rows="filtered[side]" v-model:pitch-hands="zoneSelection[side].hands" :dimension="zoneSelection[side].dimension" :selected-key="zoneSelection[side].key" @update:dimension="setDimension(side,$event)" @select="zoneSelection[side].key=$event"><ZoneContextMetrics :context="contextStats[side]" :selected-keys="metricKeys" :title="selectionLabel(side)" @toggle="toggleMetric" @reset="metricKeys=[...defaultZoneMetrics]" @clear="metricKeys=[]" /></PitchCountTreemap>
              </template>
              <template v-else>
                <DisciplinePanelBoard :heatmap-blend="state.blend" :initial-group="panelGroup"
                  :pitch-result-panels="panels[side].pitch_result" :pa-result-panels="panels[side].pa_result" :batted-ball-panels="panels[side].batted_ball"
                  :count-situation-panels="panels[side].count_situation" :count-swing-panels="panels[side].count_swing" :exact-count-panels="panels[side].exact_count"
                  @update:group="panelGroup=$event" @select-point="emit('select-point',$event)" />
                <details class="detail-tables" @toggle="tablesOpen[side]=($event.target as HTMLDetailsElement).open"><summary>明細表格</summary><div v-if="tablesOpen[side]" class="tables"><DataTable v-for="item in tableDefinitions" :key="item.key" :title="item.label" :table="tables[side][item.key]" :max-rows="200" /></div></details>
              </template>
            </section>
          </div>
          <p v-if="state.comparing" class="note">A 與 B 可有重疊樣本；此處為描述性比較，不代表因果效果。</p>
        </div>
        <aside v-show="!state.filtersCollapsed" :id="'pitch-filters-'+view" class="workspace-filters">
          <div v-if="state.comparing" class="condition-switch" role="group" aria-label="編輯比較條件"><button v-for="side in sides" :key="side" type="button" :class="{selected:state.editing===side}" @click="state.editing=side">編輯條件 {{ side }}</button></div>
          <p v-if="state.comparing" class="note">目前編輯 {{ state.editing }}；可調整任意群組，左側同時呈現 A／B。</p>
          <DisciplineFiltersBar v-model:filters="editingFilters" :groups="groups" :total="rows.length" :filtered-total="filtered[state.editing].length" :focus-group="focusGroup" @compare="compareGroup" />
        </aside>
      </div>
    </template>
  </section>
</template>

<script setup lang="ts">
import DisciplineFiltersBar from '~/components/discipline/DisciplineFiltersBar.vue'
import DisciplinePanelBoard from '~/components/discipline/DisciplinePanelBoard.vue'
import BatterZoneHeatmap from './BatterZoneHeatmap.vue'
import PitchCountTreemap from '~/components/charts/PitchCountTreemap.vue'
import ZoneContextMetrics from './ZoneContextMetrics.vue'
import {selectTreemapRows,treemapLabel,filterTreemapHands,type TreemapDimension} from '~/utils/pitchTreemap'
import {buildZoneContext,zoneSummary,sanitizeZoneMetrics,defaultZoneMetrics} from '~/utils/zoneContext'
import { buildPitchFilterGroups,decodePitchDataset,emptyPitchFilters,filterPitchRows,pitchSummary,pitchPanels,pitchDetailTable,
  pitchLabels,type PitchDataset,type PitchRow,type PitchFilters,type FilterKey } from '~/utils/pitchFilterDataset'
const props=defineProps<{year:number;playerId:number;view:'zone'|'discipline';active:boolean;selectedKey?:string|null}>()
const emit=defineEmits<{'select-point':[point:PitchRow]}>()
const api=useApi()
type Side='A'|'B'
const sides:Side[]=['A','B']
const makeSelection=()=>({dimension:'pitch' as TreemapDimension,key:null as string|null,hands:['R','L','Unknown']})
const zoneSelection=reactive({A:makeSelection(),B:makeSelection()})
const metricKeys=ref<string[]>([...defaultZoneMetrics])
let preferencesReady=false
onMounted(()=>{try{const saved=localStorage.getItem('petehub.zone.metrics.v1');if(saved!==null)metricKeys.value=sanitizeZoneMetrics(JSON.parse(saved))}catch{}preferencesReady=true})
watch(metricKeys,keys=>{if(preferencesReady)try{localStorage.setItem('petehub.zone.metrics.v1',JSON.stringify(sanitizeZoneMetrics(keys)))}catch{}},{deep:true})
const makeState=()=>({A:emptyPitchFilters(),B:emptyPitchFilters(),comparing:false,initialized:false,editing:'A' as Side,blend:0,filtersCollapsed:false})
const states=reactive({zone:makeState(),discipline:makeState()})
const state=computed(()=>states[props.view])
const editingFilters=computed({get:()=>state.value[state.value.editing],set:(filters:PitchFilters)=>{state.value[state.value.editing]=filters}})
const dataset=shallowRef<PitchDataset|null>(null)
const rows=shallowRef<PitchRow[]>([])
const loading=ref(false),error=ref(false)
const focusGroup=ref<FilterKey|null>(null)
const panelGroup=ref<'result'|'discipline'|'situation'>('result')
const tablesOpen=reactive({A:false,B:false})
const visibleSides=computed<Side[]>(()=>state.value.comparing?sides:['A'])
const groups=computed(()=>buildPitchFilterGroups(rows.value))
const filtered=computed(()=>({A:filterPitchRows(rows.value,state.value.A),B:state.value.comparing?filterPitchRows(rows.value,state.value.B):[]}))
const treemapRows=computed(()=>({A:filterTreemapHands(filtered.value.A,zoneSelection.A.hands),B:filterTreemapHands(filtered.value.B,zoneSelection.B.hands)}))
const contextRows=computed(()=>Object.fromEntries(sides.map(side=>[side,selectTreemapRows(treemapRows.value[side],zoneSelection[side].dimension,zoneSelection[side].key)])) as Record<Side,PitchRow[]>)
const contextStats=computed(()=>({A:buildZoneContext(contextRows.value.A),B:buildZoneContext(contextRows.value.B)}))
const highlighted=computed(()=>({A:zoneSelection.A.key===null&&treemapRows.value.A.length===filtered.value.A.length?null:new Set(contextRows.value.A),B:zoneSelection.B.key===null&&treemapRows.value.B.length===filtered.value.B.length?null:new Set(contextRows.value.B)}))
const summaries=computed(()=>props.view==='zone'?{A:zoneSummary(contextStats.value.A,metricKeys.value),B:state.value.comparing?zoneSummary(contextStats.value.B,metricKeys.value):[]}:{A:pitchSummary(filtered.value.A),B:state.value.comparing?pitchSummary(filtered.value.B):[]})
watch(treemapRows,()=>{for(const side of visibleSides.value){const choice=zoneSelection[side];if(choice.key!==null&&!selectTreemapRows(treemapRows.value[side],choice.dimension,choice.key).length)choice.key=null}})
const panels=computed(()=>Object.fromEntries(sides.map(side=>[side,Object.fromEntries([
  ['result','pitch_result'],['result','pa_result'],['result','batted_ball'],['discipline','count_situation'],['discipline','count_swing'],['situation','exact_count']
].map(([group,section])=>[section!,props.active&&props.view==='discipline'&&group===panelGroup.value&&(side==='A'||state.value.comparing)?pitchPanels(filtered.value[side],dataset.value,group!,section!):[]]))])) as Record<Side,Record<string,ReturnType<typeof pitchPanels>>>)
const tableDefinitions=[{key:'discipline_summary',label:'紀律摘要'},{key:'stand_split',label:'打擊側分組'},{key:'count_split',label:'球數分組'},{key:'pitcher_hand_split',label:'左右投分組'},{key:'pitchers_faced',label:'對戰投手'},{key:'pitch_mix',label:'球種分布'},{key:'pitch_results',label:'逐球判決'},{key:'batted_ball',label:'擊球型態'}]
const tables=computed(()=>Object.fromEntries(sides.map(side=>[side,Object.fromEntries(tableDefinitions.map(item=>[item.key,props.active&&props.view==='discipline'&&tablesOpen[side]&&(side==='A'||state.value.comparing)?pitchDetailTable(filtered.value[side],item.key):{columns:[],rows:[]}]))])) as Record<Side,Record<string,ReturnType<typeof pitchDetailTable>>>)
let generation=0,controller:AbortController|null=null
watch(()=>[props.year,props.playerId] as const,()=>{
  ++generation;controller?.abort();dataset.value=null;rows.value=[];loading.value=false;error.value=false
  states.zone=makeState();states.discipline=makeState();focusGroup.value=null
  zoneSelection.A=makeSelection();zoneSelection.B=makeSelection()
  if(props.active)void load()
},{immediate:true})
watch(()=>props.active,active=>{if(active&&!dataset.value&&!loading.value)void load()})
watch(()=>props.view,()=>{focusGroup.value=null})
useAutoRefresh(async()=>{if(props.active)await load(true)})
onBeforeUnmount(()=>{++generation;controller?.abort()})
async function load(force=false){
  if(!props.active||!props.playerId||(!force&&(loading.value||dataset.value)))return
  const request=++generation;controller?.abort();controller=new AbortController();loading.value=true;error.value=false
  try{
    const next=await api.batterPitchDataset({year:props.year,batterId:props.playerId,signal:controller.signal})
    if(request!==generation)return
    if(next.version!=='batter-pitch-filter-v1')throw new Error('Unsupported pitch dataset')
    if(dataset.value?.source_version!==next.source_version){dataset.value=next;rows.value=decodePitchDataset(next)}
  }catch{if(request===generation)error.value=true}
  finally{if(request===generation)loading.value=false}
}
function beginComparison(){if(!state.value.initialized){state.value.B=JSON.parse(JSON.stringify(state.value.A));if(props.view==='zone')zoneSelection.B={...zoneSelection.A,hands:[...zoneSelection.A.hands]};state.value.initialized=true}state.value.comparing=true}
function toggleComparison(){if(state.value.comparing){state.value.comparing=false;state.value.editing='A'}else{beginComparison();state.value.editing='B'}}
async function compareGroup(key:FilterKey){beginComparison();state.value.editing='B';focusGroup.value=null;await nextTick();focusGroup.value=key}
function setDimension(side:Side,dimension:TreemapDimension){if(zoneSelection[side].dimension!==dimension){zoneSelection[side].dimension=dimension;zoneSelection[side].key=null}}
function selectionLabel(side:Side){const choice=zoneSelection[side];const hand=choice.hands.length===3?'':choice.hands.map(h=>({R:'右投 RHP',L:'左投 LHP',Unknown:'手別缺值'} as Record<string,string>)[h]).join('／')||'未選投手手別';const label=choice.key===null?'目前篩選全部投球':choice.dimension==='pitch'?(pitchLabels[choice.key]||treemapLabel(choice.key,choice.dimension)):treemapLabel(choice.key,choice.dimension);return hand?`${label} · ${hand}`:label}
function toggleMetric(key:string){if(metricKeys.value.includes(key))metricKeys.value=metricKeys.value.filter(k=>k!==key);else if(metricKeys.value.length<6)metricKeys.value=sanitizeZoneMetrics([...metricKeys.value,key])}
</script>

<style scoped>
.pitch-workspace,.workspace-main,.workspace-filters,.condition,.summary-context,.analysis-grid{grid-template-columns:minmax(0,1fr);max-width:100%;box-sizing:border-box}
.workspace-grid.filters-collapsed{grid-template-columns:minmax(0,1fr)}
.workspace-actions{display:flex;align-items:center;justify-content:space-between;gap:12px;width:370px;max-width:100%;flex-shrink:0}
.workspace-actions.filters-collapsed{width:auto}.workspace-header .filter-toggle{display:grid;place-items:center;min-width:40px;min-height:40px;padding:8px;color:var(--color-primary)}
.context-caption > span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.context-caption button{flex-shrink:0}
/* Share tracks across A/B, including the nested chart's header, plot and legend.
   Different legend wrapping must not stretch earlier rows independently. */
.summary-context{min-width:0;display:grid;align-content:start;gap:7px}.context-caption{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:34px;color:var(--color-muted-text);font-size:12px}.context-caption button{background:transparent;color:var(--color-primary);border:1px solid var(--color-border);padding:5px;cursor:pointer;font-size:12px}
.pitch-workspace .condition :deep(.summary-grid) { grid-template-columns:repeat(6,minmax(90px,1fr));gap:8px;overflow-x:auto; }
.pitch-workspace .condition :deep(.summary-card) { min-width:0;min-height:78px;box-sizing:border-box;padding:10px 9px; }
.pitch-workspace .condition :deep(.summary-card strong) { font-size:20px; }
.analysis-grid.zone-comparison {
  grid-template-rows: repeat(8, auto);
}
.zone-comparison > .condition {
  grid-row: span 8;
  grid-template-rows: subgrid;
}
.zone-comparison :deep(.batter-zone-heatmap) {
  display: grid;
  grid-row: 3 / span 5;
  grid-template-rows: subgrid;
  row-gap: 0;
}
.zone-comparison :deep(.batter-zone-heatmap > header) { grid-row: 1; }
.zone-comparison :deep(.zone-chart) {
  display: grid;
  grid-row: 2 / span 3;
  grid-template-rows: subgrid;
  row-gap: 0;
}
.zone-comparison :deep(.chart-header) { grid-row: 1; }
.zone-comparison :deep(.plot-wrap) { grid-row: 2; }
.zone-comparison :deep(.zone-chart svg) { min-width: 0; }
.zone-comparison :deep(.legend) { grid-row: 3; align-content: start; }
.zone-comparison :deep(.batter-zone-heatmap > footer) { grid-row: 5; }
.zone-comparison :deep(.pitch-treemap) { grid-row: 8;align-self:start; }
@media (max-width: 1200px) {
  .analysis-grid.zone-comparison { grid-template-rows: none; }
  .zone-comparison > .condition {
    grid-row: auto;
    grid-template-rows: auto auto auto auto;
    align-content: start;
  }
  .zone-comparison :deep(.batter-zone-heatmap),
  .zone-comparison :deep(.zone-chart) {
    display: block;
    grid-row: auto;
  }
  .zone-comparison :deep(.pitch-treemap) { grid-row:auto; }
}
.pitch-workspace{display:grid;gap:16px;border:1px solid var(--color-border);padding:18px;min-width:0}.workspace-header{display:flex;justify-content:space-between;align-items:center;gap:12px}.workspace-header h2{margin:0;font-size:20px}.workspace-header p,.note{color:var(--color-muted-text);font-size:12px;line-height:1.6}.workspace-header button,.condition-switch button,.state button{border:1px solid var(--color-border-strong);border-radius:6px;padding:9px 12px;background:var(--color-surface);color:var(--color-text);cursor:pointer}.workspace-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(300px,370px);gap:20px;align-items:start}.workspace-main,.workspace-filters,.condition{min-width:0;display:grid;gap:14px}.workspace-filters{align-content:start}.analysis-grid{display:grid;gap:18px}.analysis-grid.comparing{grid-template-columns:repeat(2,minmax(0,1fr))}.condition h3{margin:0;font-size:16px;color:var(--color-primary)}.condition :deep(.summary-grid){grid-template-columns:repeat(3,minmax(0,1fr))}.condition-switch{display:flex;gap:8px}.condition-switch .selected{background:var(--color-primary);color:#111}.detail-tables{border-top:1px solid var(--color-border);padding-top:14px}.detail-tables>summary{cursor:pointer;font-weight:700}.tables{display:grid;gap:14px;margin-top:14px;min-width:0}.state{margin:0;padding:12px}.state button{margin-left:12px}@media(max-width:1200px){.analysis-grid.comparing{grid-template-columns:1fr}}@media(max-width:850px){.workspace-grid{grid-template-columns:1fr}.workspace-filters{grid-row:1}.workspace-header{flex-wrap:wrap}}
</style>
