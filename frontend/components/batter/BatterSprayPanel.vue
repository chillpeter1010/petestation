<template>
  <section class="spray-panel" :class="{compact}">
    <header><h2>逐球擊球分布</h2><p>官方圖點、逐球資訊與影片；圖點不等同精確物理落地位置。</p></header>
    <p v-if="loading" role="status">正在載入逐球擊球資料…</p>
    <p v-if="error" role="alert">{{ error }} <button type="button" @click="load">重試</button></p>
    <template v-if="data">
      <div class="filters">
        <label>場地模式<select v-model="venueChoice"><option value="generic">整季 · 通用參考圖</option><option v-for="venue in venueOptions" :key="venue.venue_id" :value="String(venue.venue_id)">{{ venue.name }} · {{ venue.enabled ? '實際場次' : venue.reference ? '官方示意' : '通用參考圖' }}</option></select></label>
        <label>擊球範圍<select v-model="filters.hitsOnly"><option :value="false">全部 BBE（含出局）</option><option :value="true">僅安打</option></select></label>
        <label v-if="!compact">投手手別<select v-model="filters.hand"><option value="All">不限</option><option value="R">右投 RHP</option><option value="L">左投 LHP</option></select></label>
        <label v-if="!compact">打擊側<select v-model="filters.stand"><option value="All">不限</option><option value="R">右打</option><option value="L">左打</option></select></label>
        <label v-if="!compact">官方方向<select v-model="filters.direction"><option value="All">不限</option><option value="Pull">拉打 Pull</option><option value="Straight">中間 Straight</option><option value="Oppo">反方向 Oppo</option></select></label>
        <label v-if="!compact">擊球型態<select v-model="filters.type"><option value="All">不限</option><option value="GB">滾地球 GB</option><option value="AIR">空中球 AIR</option><option value="FB">飛球 FB</option><option value="LD">平飛球 LD</option><option value="PU">內野高飛球 PU</option></select></label>
      </div>
      <div v-if="!compact" class="guide-controls"><label><input v-model="showGuides" type="checkbox">方向參考線</label><label>參考打擊側<select v-model="referenceStand"><option value="R">右打</option><option value="L">左打</option></select></label></div>
      <p v-if="!compact" class="coverage">此條件 {{ filtered.length }} 顆 BBE · 可繪製 {{ plottedCount }} 顆 · 缺官方圖點 {{ filtered.length-plottedCount }} 顆 · 資料截至 {{ data.data_through || '—' }}</p>
      <p v-if="!data.coverage.official_player_snapshot" class="notice">此球員尚未收集官方英尺圖點；逐球資訊仍可查詢，暫不以未校準的原始座標替代。</p>
      <p v-if="usingReference" class="notice">官方示意輪廓，未精準校準，年份版本未認證。{{ referenceErrorText }}<template v-if="year!==activeGeometry?.geometry_year"> 此為現行示意，未驗證 {{ year }} 年牆線。</template></p>
      <p v-else-if="filters.mode!=='generic' && !activeGeometry?.enabled" class="notice">所選球場／年份缺少可用輪廓來源，使用通用參考圖；只顯示該球場的擊球。</p>
      <p v-if="data.source_state?.venues==='stale' || data.source_state?.points==='stale'" class="notice">來源更新失敗，保留上次成功快照。</p>
      <div class="spray-layout">
        <BattedBallSprayChart :minimal="compact" :field-name="fieldName" :points="filtered" :outline="activeGeometry?.enabled ? activeGeometry.outline_path : activeGeometry?.reference_outline_path || null" :dimensions="activeGeometry?.enabled ? activeGeometry.dimensions : null" :selected-key="selectedKey" :show-guides="showGuides" :reference-stand="referenceStand" @select="select" @preview="preview=$event" />
        <aside v-if="current || !compact" class="event-card" aria-label="逐球資訊">
          <template v-if="current"><h3>{{ playerName || `打者 #${playerId}` }} · {{ sprayEventLabels[current.events] || current.events }}</h3><p>{{ current.des || `${current.game_date} · ${current.pitch_name || current.pitch_type || '—'}` }}</p>
            <dl><div v-for="item in displayedInfo(current)" :key="item.label"><dt>{{ item.label }}</dt><dd>{{ item.value }}</dd></div></dl>
            <button type="button" class="video-button" :disabled="!current.video_url" @click="openVideo(current)">{{ current.video_url ? '播放這一球影片' : '此球沒有影片來源' }}</button>
          </template>
          <p v-else>移到圖點上查看資訊，或點選／以鍵盤選取一球。缺圖點的球也可由下方明細選取。</p>
        </aside>
      </div>
      <details v-if="!compact" class="events"><summary>每球明細（{{ filtered.length }} 球，含缺圖點）</summary><div class="event-list"><button v-for="row in filtered" :key="row.selected_key" type="button" :class="{selected:row.selected_key===selectedKey}" @click="select(row)">{{ row.game_date }} · {{ sprayEventLabels[row.events] || row.events }} · {{ row.venue_name || '球場缺值' }}<span>{{ hasSprayPoint(row) ? '有圖點' : '缺官方圖點' }}</span></button></div></details>
      <details v-if="!compact"><summary>來源、覆蓋率與校準</summary><p v-for="warning in data.warnings" :key="warning">{{ warning }}</p><p>全季 {{ data.coverage.bbe }} BBE；原始 hc 座標 {{ data.coverage.raw_xy }}、官方英尺圖點 {{ data.coverage.official_feet }}、實際球場 {{ data.coverage.actual_venue }}、影片識別 {{ data.coverage.video_identity }}。影片識別存在不等於保證片段可播放。</p>
        <p v-if="activeGeometry?.dimensions">所選球場 Savant 尺寸（英尺）：{{ dimensionSummary }}。這是來源量測值，與球場牆上標示距離可能不同；gap 標籤不強行放到未驗證的方位角。</p>
        <p>本壘（0,0）、壘距 90 ft；通過核對的輪廓與未精準校準的官方示意分開標示，畫面對位待人工確認。示意最大差只計LF／CF／RF三個錨點，不代表全牆誤差；歷史年份不因引用現行示意而視為配置已認證。缺示意來源才使用通用圖。</p>
        <p><a :href="data.sources.dimensions_url || undefined" target="_blank" rel="noopener noreferrer">Savant 球場尺寸</a> · <a :href="data.sources.schedule_url || undefined" target="_blank" rel="noopener noreferrer">MLB 逐場球場</a><template v-if="data.sources.official_spray"> · <a :href="data.sources.official_spray.url" target="_blank" rel="noopener noreferrer">官方圖點來源</a></template></p>
      </details>
    </template>
    <PitchVideoDialog v-model:open="videoOpen" :url="videoPoint?.video_url || ''" :title="`${playerName || 'Selected Batted Ball'} · ${videoPoint ? sprayEventLabels[videoPoint.events] || videoPoint.events : ''}`" :description="videoPoint ? `${videoPoint.game_date} · ${videoPoint.pitch_name || '—'}` : ''" />
  </section>
</template>
<script setup lang="ts">
import BattedBallSprayChart from '~/components/charts/BattedBallSprayChart.vue'
import PitchVideoDialog from '~/components/charts/PitchVideoDialog.vue'
import type {SprayDataset,SprayEvent} from '~/types/spray'
import {filterSprayEvents,hasSprayPoint,sprayEventLabels,type SprayFilters} from '~/utils/sprayChart'
const props=defineProps<{year:number;playerId:number;playerName?:string;compact?:boolean}>()
const api=useApi(),data=shallowRef<SprayDataset|null>(null),loading=ref(false),error=ref('')
const filters=reactive<SprayFilters>({mode:'generic',venueId:null,hitsOnly:false,hand:'All',stand:'All',direction:'All',type:'All'})
const venueChoice=computed({get:()=>filters.mode==='generic'?'generic':String(filters.mode==='pnc'?31:filters.venueId),set:(value:string)=>{filters.mode=value==='generic'?'generic':'venue';filters.venueId=value==='generic'?null:Number(value)}})
const venueOptions=computed(()=>(data.value?.venues || []).map(v=>{const g=data.value?.geometries?.find(g=>g.venue_id===v.venue_id);return {...v,enabled:!!g?.enabled,reference:!!g?.reference_outline_path}}))
const activeGeometry=computed(()=>filters.mode==='generic'?null:data.value?.geometries?.find(g=>g.venue_id===(filters.mode==='pnc'?31:filters.venueId)) || null)
const usingReference=computed(()=>filters.mode!=='generic'&&!activeGeometry.value?.enabled&&!!activeGeometry.value?.reference_outline_path)
const referenceErrorText=computed(()=>{const error=activeGeometry.value?.reference_max_anchor_error_ft;return error==null?'沒有年度尺寸可核對。':`三錨點最大差 ${error.toFixed(1)} ft（不代表全牆誤差）。`})
const fieldName=computed(()=>filters.mode==='generic'?'整季 · 通用參考場地':`${venueOptions.value.find(v=>v.venue_id===filters.venueId)?.name || '所選球場'} · ${activeGeometry.value?.enabled?`${props.year} 來源輪廓`:usingReference.value?'官方示意 · 未精準校準':'通用參考場地'}`)
const showGuides=ref(true),referenceStand=ref<'R'|'L'>('R')
const selectedKey=ref<string|null>(null),preview=shallowRef<SprayEvent|null>(null),videoPoint=shallowRef<SprayEvent|null>(null),videoOpen=ref(false)
const filtered=computed(()=>filterSprayEvents(data.value?.rows||[],filters)),plottedCount=computed(()=>filtered.value.filter(hasSprayPoint).length)
const current=computed(()=>preview.value||filtered.value.find(row=>row.selected_key===selectedKey.value)||null)
const dimensionSummary=computed(()=>['lf_line','lf_gap','cf','rf_gap','rf_line'].map((key,i)=>`${['LF','LF gap','CF','RF gap','RF'][i]} ${format(activeGeometry.value?.dimensions?.['distance_'+key],1)}`).join('／'))
let generation=0,controller:AbortController|null=null
async function load(){
  controller?.abort();controller=new AbortController();const id=++generation
  loading.value=true;error.value=''
  try{const result=await api.batterSpray(props.year,props.playerId,controller.signal);if(id!==generation)return
    if(data.value?.version===result.version)return
    const first=!data.value
    data.value=result
    selectedKey.value=null;preview.value=null;videoOpen.value=false;videoPoint.value=null
    if(first){Object.assign(filters,{mode:'generic',venueId:null,hitsOnly:false,hand:'All',stand:'All',direction:'All',type:'All'});if(result.default_venue_id){filters.mode='venue';filters.venueId=result.default_venue_id}}
    referenceStand.value=result.rows[0]?.stand==='L'?'L':'R'
  }catch{if(id===generation)error.value='逐球擊球資料載入失敗。'}finally{if(id===generation)loading.value=false}
}
watch(()=>[props.year,props.playerId],()=>{data.value=null;selectedKey.value=null;preview.value=null;videoOpen.value=false;videoPoint.value=null;void load()},{immediate:true})
useAutoRefresh(load)
watch(filtered,()=>{preview.value=null;if(!filtered.value.some(row=>row.selected_key===selectedKey.value))selectedKey.value=null;videoOpen.value=false;videoPoint.value=null})
watch(()=>filters.stand,stand=>{if(stand==='R'||stand==='L')referenceStand.value=stand})
onBeforeUnmount(()=>{generation++;controller?.abort();videoOpen.value=false})
function select(point:SprayEvent){selectedKey.value=point.selected_key;preview.value=null;if(point.video_url)openVideo(point)}
function openVideo(point:SprayEvent){videoPoint.value=point;videoOpen.value=true}
function format(value:unknown,digits=1){return value!==null&&value!==undefined&&value!==''&&Number.isFinite(Number(value))?Number(value).toFixed(digits):'—'}
function displayedInfo(row:SprayEvent){const items=info(row);return props.compact?[0,1,2,4,5,6].map(index=>items[index]!):items}
function info(row:SprayEvent){return [
  {label:'日期／局數',value:`${row.game_date} · ${row.inning ?? '—'} ${row.inning_topbot || ''}`},
  {label:'實際球場',value:row.venue_name||'—'},{label:'投手',value:String(row.player_name||`#${row.pitcher}`)},
  {label:'打擊側／投手手別',value:`${row.stand||'—'}／${row.p_throws||'—'}`},{label:'球數',value:`${row.balls ?? '—'}－${row.strikes ?? '—'}`},
  {label:'球種／球速',value:`${row.pitch_name||row.pitch_type||'—'} · ${format(row.release_speed)} mph`},
  {label:'EV／LA',value:`${format(row.launch_speed)} mph／${format(row.launch_angle)}°`},
  {label:'逐球棒速／出局數',value:`${format(row.bat_speed)} mph／${row.outs_when_up ?? '—'}`},
  {label:'預估擊球距離',value:`${format(row.hit_distance_sc,0)} ft（projected）`},
  {label:'逐BBE預期打擊率／wOBA',value:`${format(row.estimated_ba_using_speedangle,3)}／${format(row.estimated_woba_using_speedangle,3)}`},
  {label:'官方方向',value:row.batted_direction||'—'},
  {label:'官方圖點（英尺）',value:hasSprayPoint(row)?`${format(row.x_ft)}，${format(row.y_ft)}`:'缺值'},
  {label:'原始 hc 座標',value:`${format(row.hc_x,2)}，${format(row.hc_y,2)}`},
  {label:'事件識別',value:`${row.game_pk}／PA ${row.at_bat_number}／Pitch ${row.pitch_number}`}
]}
</script>
<style scoped>
.compact.spray-panel{padding:10px;gap:8px}.compact>header h2{font-size:16px}.compact>header p{display:none}.compact .filters{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.compact label{font-size:12px}.compact select,.compact button{min-height:30px;padding:5px 7px;font-size:12px}.compact .spray-layout{grid-template-columns:1fr;gap:10px}.spray-panel.compact :deep(.spray-chart>header){padding:8px;font-size:12px}.spray-panel.compact :deep(.spray-chart svg){max-width:420px;max-height:320px;margin-inline:auto}.spray-panel.compact :deep(.spray-chart footer){padding:8px;gap:6px 10px}.spray-panel.compact :deep(.spray-chart small){padding:6px 8px}.compact .event-card{padding:10px}.compact .event-card h3{font-size:14px}.compact .event-card p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:12px}.compact dl{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px 12px;margin:10px 0}.compact dl>div{display:block;font-size:12px}.compact dd{margin-top:2px}.compact .coverage{font-size:12px;margin:0}.compact .notice{padding:5px 8px;font-size:12px}
.spray-panel{display:grid;gap:14px;min-width:0;border:1px solid var(--color-border);padding:16px}h2,h3{margin:0;color:var(--color-text)}h2{font-size:22px}h3{font-size:17px}p{margin:6px 0;font-size:13px;line-height:1.65;color:var(--color-muted-text)}.filters{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}label{display:grid;gap:6px;font-size:13px}select,button{min-height:36px;padding:7px 10px;border:1px solid var(--color-border-strong);border-radius:6px;background:var(--color-surface);color:var(--color-text);font:inherit}button{cursor:pointer}button:disabled{opacity:.5;cursor:default}.guide-controls{display:flex;gap:18px;align-items:center;flex-wrap:wrap}.guide-controls label{display:flex;gap:8px;align-items:center}.coverage{font-variant-numeric:tabular-nums}.spray-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(250px,330px);gap:16px;align-items:start}.event-card{border:1px solid var(--color-border);padding:14px;min-width:0}dl{margin:14px 0;display:grid;gap:9px}dl>div{display:grid;grid-template-columns:minmax(100px,.8fr) minmax(0,1fr);gap:8px;font-size:12px}dt{color:var(--color-muted-text)}dd{margin:0;overflow-wrap:anywhere;color:var(--color-text)}.video-button{width:100%;background:var(--color-primary);color:#111;font-weight:750}summary{cursor:pointer;font-size:13px;font-weight:700}.event-list{max-height:340px;overflow:auto;display:grid;gap:6px;margin-top:10px}.event-list button{text-align:left;display:flex;justify-content:space-between;gap:8px;font-size:12px}.event-list span{color:var(--color-muted-text);white-space:nowrap}.event-list .selected{border-color:var(--color-primary)}.notice{border-left:3px solid var(--color-primary);padding:8px 12px}a{color:var(--color-primary)}@media(max-width:850px){.spray-layout{grid-template-columns:1fr}.filters{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:500px){.filters{grid-template-columns:1fr}}
</style>
