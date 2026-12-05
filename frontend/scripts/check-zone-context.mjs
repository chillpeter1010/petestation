// Node/source/data checks only. No browser, DOM or visual acceptance.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {performance} from 'node:perf_hooks'
import {fileURLToPath} from 'node:url'
import ts from 'typescript'
import * as vue from 'vue'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const read=p=>fs.readFileSync(new URL('../'+p,import.meta.url),'utf8')
const compile=s=>ts.transpileModule(s,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const url=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64')
const filterUrl=url(compile(read('utils/pitchFilterDataset.ts'))),lib=await import(filterUrl)
const tree=await import(url(compile(read('utils/pitchTreemap.ts'))))
const context=await import(url(compile(read('utils/zoneContext.ts')).replace("'./pitchFilterDataset'",JSON.stringify(filterUrl))))
const {buildZoneContext,sanitizeZoneMetrics,defaultZoneMetrics,zoneMetrics,zoneSummary}=context
assert.equal(zoneMetrics.length,35)
assert.deepEqual(sanitizeZoneMetrics(['avg','avg','bad',...zoneMetrics.map(m=>m.key)]).length,6)
assert.deepEqual(sanitizeZoneMetrics(null),defaultZoneMetrics)
assert.deepEqual(sanitizeZoneMetrics([]),[])
assert.equal(zoneSummary(buildZoneContext([]),['avg','zone_pct'])[1].unit,undefined)
const end=(id,events,flags={})=>({game_pk:1,at_bat_number:id,pitch_number:3,events,...flags})
const sample=[
 end(1,'single',{is_ab:true,is_hit:true,is_in_play:true,bb_type:'ground_ball',launch_speed:100,is_hard_hit:true,launch_speed_angle:2,batted_direction:'Pull'}),
 end(2,'home_run',{is_ab:true,is_hit:true,is_in_play:true,bb_type:'fly_ball',launch_speed:105,is_hard_hit:true,launch_speed_angle:6,batted_direction:'Oppo'}),
 end(3,'strikeout',{is_ab:true,is_strikeout:true}),end(4,'walk',{is_walk:true}),end(5,'hit_by_pitch'),end(6,'sac_fly'),end(7,'sac_bunt'),
 {events:null},{events:'truncated_pa'}]
const stats=buildZoneContext(sample).values
assert.equal(stats.pa,7);assert.equal(stats.ab,3);assert.equal(stats.hits,2)
assert.equal(stats.avg,2/3);assert.equal(stats.obp,4/6);assert.equal(stats.slg,5/3);assert.equal(stats.ops,4/6+5/3)
assert.ok(Math.abs(stats.bb_pct-100/7)<1e-12);assert.ok(Math.abs(stats.k_pct-100/7)<1e-12)
assert.equal(stats.ground_ball_pct,50);assert.equal(stats.quality_6_pct,50);assert.equal(stats.hard_hit_pct,100)
assert.equal(buildZoneContext([{is_in_play:true,launch_speed:null}]).values.hard_hit_pct,null)
assert.equal(buildZoneContext([{_is_swing:true}]).values.chase_pct,null,'Missing location cannot become out-zone')
assert.equal(buildZoneContext([sample[0],sample[0]]).values.pa,1,'Deduplicate terminal PA')
for(const dim of tree.treemapDimensions.map(v=>v.key)){
 const tiles=tree.buildPitchTreemap(sample,dim),eligible=['quality','batted_direction'].includes(dim)?2:sample.length
 assert.equal(tiles.reduce((n,t)=>n+t.count,0),eligible)
 for(const tile of tiles){assert.ok(Math.abs(tile.width*tile.height/280000-tile.count/eligible)<1e-9);assert.equal(tree.selectTreemapRows(sample,dim,tile.key).length,tile.count)}
 assert.equal(tree.selectTreemapRows(sample,dim,null),sample)
}
assert.equal(tree.treemapGroup({count:'3-2'},'count'),'3-2')
assert.equal(tree.treemapGroup({count:'4-2'},'count'),'Unknown')
assert.equal(tree.treemapGroup({is_in_play:true,bb_type:'line_drive'},'batted_direction'),'Unknown')
const result=spawnSync(fileURLToPath(new URL('../../backend/.venv/Scripts/python.exe',import.meta.url)),['-c',"import sys,json;sys.path.insert(0,'backend');from app.services.batter_pitch_dataset_service import get_batter_pitch_dataset;print(json.dumps(get_batter_pitch_dataset(2026,680779)))"],{cwd:new URL('../../',import.meta.url),encoding:'utf8',timeout:55000,maxBuffer:16*1024*1024,env:{...process.env,PYTHONUTF8:'1'}})
assert.equal(result.status,0,result.stderr||String(result.error))
const dataset=JSON.parse(result.stdout),rows=lib.decodePitchDataset(dataset)
const actual=buildZoneContext(rows)
for(const m of lib.pitchSummary(rows))assert.equal(actual.values[m.key],m.value,`Existing summary parity ${m.key}`)
assert.equal(rows.length,1121)
for(const dim of tree.treemapDimensions.map(v=>v.key)){
 const eligible=['quality','batted_direction'].includes(dim)?rows.filter(r=>r.is_in_play).length:rows.length
 assert.equal(tree.buildPitchTreemap(rows,dim).reduce((n,t)=>n+t.count,0),eligible)
}
const AsyncFunction=Object.getPrototypeOf(async function(){}).constructor
const script=compile(parse(read('components/batter/BatterPitchWorkspace.vue')).descriptor.scriptSetup.content).replace(/^import .*$/gm,'').replace(/^export \{\};?$/gm,'')
const create=new AsyncFunction('env',`with(env){${script};return {states,state,zoneSelection,metricKeys,filtered,contextRows,contextStats,highlighted,summaries,setDimension,toggleMetric,toggleComparison}}`)
const props=vue.reactive({year:2026,playerId:680779,view:'zone',active:true}),saved=new Map()
let requests=0,mounted;const scope=vue.effectScope()
const instance=await scope.run(()=>create({...vue,...lib,...tree,...context,defineProps:()=>props,defineEmits:()=>()=>{},useAutoRefresh:()=>{},onBeforeUnmount:()=>{},onMounted:fn=>mounted=fn,localStorage:{getItem:k=>saved.get(k)??null,setItem:(k,v)=>saved.set(k,v)},useApi:()=>({batterPitchDataset:async()=>{requests++;return dataset}})}))
mounted();await vue.nextTick();await vue.nextTick()
instance.zoneSelection.A.key='Changeup';await vue.nextTick()
assert.equal(instance.contextRows.value.A.length,rows.filter(r=>r.pitch_name==='Changeup').length)
assert.equal(instance.filtered.value.A.length,1121,'Selection highlights rather than removes base pitches')
assert.equal(instance.highlighted.value.A.size,instance.contextRows.value.A.length)
assert.ok([...instance.highlighted.value.A].every(row=>instance.filtered.value.A.includes(row)))
instance.toggleComparison();await vue.nextTick()
assert.equal(instance.zoneSelection.B.key,'Changeup')
instance.zoneSelection.B.key='Slider';await vue.nextTick();assert.equal(instance.zoneSelection.A.key,'Changeup')
instance.zoneSelection.A.hands=['L'];await vue.nextTick()
assert.equal(instance.contextRows.value.A.length,rows.filter(r=>r.pitch_name==='Changeup'&&r.p_throws==='L').length)
assert.deepEqual(instance.zoneSelection.B.hands,['R','L','Unknown'],'A/B hand selection independent')
instance.zoneSelection.A.hands=[];await vue.nextTick();assert.equal(instance.contextRows.value.A.length,0);assert.equal(instance.contextStats.value.A.pitches,0)
instance.zoneSelection.A.hands=['R','L','Unknown'];await vue.nextTick()
assert.equal(tree.filterTreemapHands([{p_throws:null},{p_throws:'R'}],['L']).length,0,'Unknown not assigned to left hand')
instance.setDimension('A','count');await vue.nextTick();assert.equal(instance.zoneSelection.A.key,null)
instance.zoneSelection.A.key='0-0';await vue.nextTick()
instance.states.zone.A.selections.count=['3-2'];await vue.nextTick();assert.equal(instance.zoneSelection.A.key,null,'Invalid selected bin cleared')
instance.toggleMetric('ops');assert.equal(instance.metricKeys.value.length,6,'Six cap')
instance.toggleMetric('avg');instance.toggleMetric('ops');await vue.nextTick()
assert.ok(instance.metricKeys.value.includes('ops'));assert.equal(JSON.parse(saved.get('petehub.zone.metrics.v1')).length,6)
props.view='discipline';await vue.nextTick();assert.deepEqual(instance.state.value.A.selections,{})
assert.equal(requests,1,'No fetch on group/filter/A-B/metric/tab updates')
scope.stop()
const paletteUrl=url(compile(read('utils/heatmapPalette.ts')))
const heatmap=await import(url(compile(read('utils/pitchLocationHeatmap.ts')).replace("'./heatmapPalette'",JSON.stringify(paletteUrl))))
const scatterScript=compile(parse(read('components/charts/StrikeZoneScatter.vue')).descriptor.scriptSetup.content).replace(/^import .*$/gm,'').replace(/^export \{\};?$/gm,'')
const plotProps=vue.shallowReactive({points:[{plate_x:0,plate_z:2,pitch_name:'Changeup'},{plate_x:1,plate_z:3,pitch_name:'Slider'},{plate_x:null,plate_z:null}],heatmapBlend:0.5})
const scatter=await new AsyncFunction('env',`with(env){${scatterScript};return {plottedPoints,displayedPoints,heatmapCells,xDomain,yDomain}}`)({...vue,...heatmap,defineProps:()=>plotProps,withDefaults:p=>p,defineEmits:()=>()=>{}})
assert.equal(scatter.plottedPoints.value.length,2,'Null coordinates excluded, real zero retained')
const domains=[scatter.xDomain.value,scatter.yDomain.value],basePoints=scatter.plottedPoints.value
plotProps.highlightedRows=new Set([plotProps.points[0]])
assert.equal(scatter.displayedPoints.value.at(-1).raw,plotProps.points[0],'Bright dots drawn last; raw video row identity unchanged')
assert.deepEqual([scatter.xDomain.value,scatter.yDomain.value],domains)
assert.deepEqual(scatter.heatmapCells.value,heatmap.buildPitchHeatmap(basePoints.slice(0,1),{blend:.5,mode:'density',xDomain:domains[0],zDomain:domains[1],metricDomain:undefined}))
plotProps.points=Array.from({length:20},(_,i)=>({plate_x:(i-10)/20,plate_z:2+i/40,pitch_name:i<10?'Changeup':'Slider'}))
plotProps.highlightedRows=new Set(plotProps.points.slice(0,10))
assert.ok(scatter.heatmapCells.value.length>0)
assert.deepEqual(scatter.heatmapCells.value,heatmap.buildPitchHeatmap(scatter.plottedPoints.value.slice(0,10),{blend:.5,mode:'density',xDomain:domains[0],zDomain:domains[1],metricDomain:undefined}))
plotProps.highlightedRows=null
assert.equal(scatter.displayedPoints.value,scatter.plottedPoints.value,'No focus preserves shared Scatter behavior')
for(const file of ['components/charts/PitchCountTreemap.vue','components/batter/ZoneContextMetrics.vue','components/batter/BatterPitchWorkspace.vue','components/batter/BatterZoneHeatmap.vue','components/charts/StrikeZoneScatter.vue']){
 const {descriptor,errors}=parse(read(file));assert.deepEqual(errors,[])
 assert.deepEqual(compileTemplate({source:descriptor.template.content,filename:file,id:'zone-source',compilerOptions:{expressionPlugins:['typescript']}}).errors,[])
 for(const style of descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename:file,id:'zone-source',scoped:true}).errors,[])
}
const start=performance.now();for(let i=0;i<100;i++)buildZoneContext(tree.selectTreemapRows(rows,'pitch','Changeup'))
console.log(JSON.stringify({status:'passed',pitches:rows.length,bbe:actual.bbe,metrics:zoneMetrics.length,context_compute_mean_ms:(performance.now()-start)/100,note:'Node computation only; not browser paint/interaction acceptance.'}))
