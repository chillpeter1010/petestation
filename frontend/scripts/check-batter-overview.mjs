// Source-only checks; no DOM, browser, screenshots or playback verification.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const base=new URL('../components/batter/',import.meta.url)
const read=name=>fs.readFileSync(new URL(name+'.vue',base),'utf8')
const overview=read('BatterOverviewTab')
assert.ok(overview.indexOf('<BatterTimingFingerprint')<overview.indexOf('<BatterStandardTable'))
assert.ok(overview.indexOf('<BatterTrendChart')<overview.indexOf('<BatterStandardTable'))
assert.ok(overview.indexOf('<BatterPercentileProfile')<overview.indexOf('<BatterSprayPanel'))
assert.ok(overview.includes('grid-template-columns:repeat(3,minmax(0,1fr))'))
for(const name of ['BatterOverviewTab','BatterStandardTable','BatterSprayPanel','BatterTrendChart','BatterPersonalHero','BatterTimingFingerprint','BatterPitchWorkspace']){
 const filename=name+'.vue',sfc=parse(read(name),{filename})
 assert.deepEqual(sfc.errors,[])
 const template=compileTemplate({source:sfc.descriptor.template.content,filename,id:'source-check',compilerOptions:{expressionPlugins:['typescript']}})
 assert.deepEqual(template.errors,[])
 for(const style of sfc.descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename,id:'source-check',scoped:true}).errors,[])
}
const compile=source=>ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const utils=await import('data:text/javascript;base64,'+Buffer.from(compile(fs.readFileSync(new URL('../utils/sprayChart.ts',import.meta.url),'utf8'))).toString('base64'))
const create=(source,result)=>new (Object.getPrototypeOf(async function(){}).constructor)('env',`with(env){${compile(parse(source).descriptor.scriptSetup.content).replace(/^import .*$/gm,'').replace(/^export \{\};?$/gm,'')};return {${result}}}`)
const point={selected_key:'1-2-3',venue_id:31,game_date:'2026-06-01',events:'single',stand:'R',p_throws:'R',bb_type:'line_drive',x_ft:-40,y_ft:200,video_url:'https://baseballsavant.mlb.com/sporty-videos?playId=real-event',play_id:'real-event'}
const dataset={rows:[point],pilot:{enabled:true,dimensions:null},coverage:{official_player_snapshot:true}}
let calls=0,cleanup
const scope=vue.effectScope()
const state=await scope.run(()=>create(read('BatterSprayPanel'),'select,videoOpen,videoPoint,selectedKey,filters')({...vue,...utils,
 defineProps:()=>({year:2026,playerId:680779,compact:true}),useApi:()=>({batterSpray:async()=>{calls++;return dataset}}),useAutoRefresh:()=>{},onBeforeUnmount:fn=>cleanup=fn}))
await vue.nextTick();await vue.nextTick()
assert.equal(state.videoOpen.value,false,'No video opens on initial dataset load')
state.select(point);assert.equal(state.videoOpen.value,true);assert.equal(state.videoPoint.value,point);assert.equal(state.selectedKey.value,point.selected_key)
assert.equal(calls,1,'Click opens shared dialog without refetching the dataset')
state.videoOpen.value=false;state.select({...point,selected_key:'missing',video_url:null});assert.equal(state.videoOpen.value,false)
cleanup();scope.stop()
// Compact chart changes only geometry; cumulative and rolling values stay equal.
const trendProps=vue.reactive({rows:[{Date:'2026-06-01','Game WPA':.1,wOBA:.3,PA:4},{Date:'2026-06-02','Game WPA':-.04,wOBA:.5,PA:2}],compact:false})
const trend=await create(read('BatterTrendChart'),'values,metric,plot')({...vue,defineProps:()=>trendProps})
const original=[...trend.values.value];trendProps.compact=true;assert.deepEqual(trend.values.value,original);assert.equal(trend.plot.value.width,560)
trend.metric.value='rolling_woba';const compactRolling=[...trend.values.value];trendProps.compact=false;assert.deepEqual(trend.values.value,compactRolling)
console.log('Overview source PASS: table placement, responsive style/template syntax, direct event video selection, no eager video opening, and compact trend data parity. Visual acceptance pending.')
