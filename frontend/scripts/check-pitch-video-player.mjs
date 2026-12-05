// In-memory URL and response-state tests only. No network, browser or video decoding.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import {parse} from '@vue/compiler-sfc'
const source=fs.readFileSync(new URL('../components/charts/PitchVideoPlayer.vue',import.meta.url),'utf8')
const script=parse(source).descriptor.scriptSetup.content
const js=ts.transpileModule(script,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText.replace(/^export \{\};?$/gm,'')
const setup=new (Object.getPrototypeOf(async function(){}).constructor)('env',`with(env){${js};return {resolve,directUrl,loading,failed,direct}}`)
const props={url:'https://baseballsavant.mlb.com/sporty-videos?playId=one'}
const titles=[]
let response={direct_video_url:'https://mlb-cuts-diamond.mlb.com/one.mp4',title:'First pitch'},pending,cleanup
const state=await setup({...vue,defineProps:()=>props,defineEmits:()=>((event,value)=>titles.push(value)),watch:()=>{},onBeforeUnmount:fn=>cleanup=fn,useApi:()=>({teamDirectVideo:async()=>pending?await pending:response})})
await state.resolve();assert.match(state.directUrl.value,/one\.mp4$/)
assert.equal(titles.at(-1),'First pitch')
assert.equal(state.direct('javascript:alert(1)'), '');assert.equal(state.direct('https://example.com/page.html'),'')
props.url='https://mlb-cuts-diamond.mlb.com/direct.mp4';await state.resolve();assert.match(state.directUrl.value,/direct\.mp4$/)
props.url='https://baseballsavant.mlb.com/sporty-videos?playId=bad';response={direct_video_url:null};await state.resolve();assert.equal(state.directUrl.value,'');assert.equal(state.loading.value,false)
let release;pending=new Promise(r=>release=r);const old=state.resolve();pending=null
props.url='https://mlb-cuts-diamond.mlb.com/latest.mp4';await state.resolve();release({direct_video_url:'https://mlb-cuts-diamond.mlb.com/old.mp4'});await old
assert.match(state.directUrl.value,/latest\.mp4$/)
pending=new Promise(r=>release=r);props.url='https://baseballsavant.mlb.com/sporty-videos?playId=closing'
const closing=state.resolve();cleanup();pending=null;release({direct_video_url:'https://mlb-cuts-diamond.mlb.com/closed.mp4',title:'Closed clip'});await closing
assert.equal(state.directUrl.value,'');assert.notEqual(titles.at(-1),'Closed clip')
assert.doesNotMatch(source,/<iframe/);assert.match(source,/<video/)
for(const file of ['../pages/batter-personal.vue','../pages/pitcher-personal.vue','../components/home/HomeRecommendedVideos.vue']){
 const consumer=fs.readFileSync(new URL(file,import.meta.url),'utf8')
 assert.match(consumer,/<PitchVideoDialog/)
 assert.doesNotMatch(consumer,/<iframe/)
}
const comparison=fs.readFileSync(new URL('../components/comparison/ComparisonPeriodVideos.vue',import.meta.url),'utf8')
assert.doesNotMatch(comparison,/h\(['"]iframe/)
const comparisonJs=ts.transpileModule(parse(comparison).descriptor.scriptSetup.content,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText.replace(/^import .*$/gm,'').replace(/^export \{\};?$/gm,'')
const comparisonSetup=new (Object.getPrototypeOf(async function(){}).constructor)('env',`with(env){${comparisonJs};return {resolveVideo,createVideoState}}`)
let releasePrevious
const previous=new Promise(resolve=>releasePrevious=resolve)
const compare=await comparisonSetup({...vue,PitchVideoPlayer:{},defineProps:()=>({left:{rows:[],total:0},right:{rows:[],total:0}}),watch:()=>{},
 useApi:()=>({comparisonDirectVideo:async id=>id==='previous'?await previous:{direct_video_url:'https://mlb-cuts-diamond.mlb.com/current.mp4'}})})
const videoState=compare.createVideoState()
const fields=id=>({playId:id,sourceUrl:`https://baseballsavant.mlb.com/sporty-videos?playId=${id}`,gamePk:'',atBatNumber:'',pitchNumber:''})
const delayed=compare.resolveVideo(videoState,{},fields('previous'))
await compare.resolveVideo(videoState,{},fields('current'));releasePrevious({direct_video_url:'https://mlb-cuts-diamond.mlb.com/previous.mp4'});await delayed
assert.match(videoState.directVideoUrl,/current\.mp4$/)
console.log('Video player source PASS: direct media only, metadata resolution, unavailable state and stale-response exclusion. No playback/visual acceptance.')
