// Source-only numerical/reactivity/SFC tests. Never opens a browser or creates DOM.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const read=p=>fs.readFileSync(new URL('../'+p,import.meta.url),'utf8')
const transpile=s=>ts.transpileModule(s,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const names=['manualPath','manualPitchNames','freshManualPitch','defaultManualDraft','defaultManualView','manualErrors','manualRequest','parseManualQuery','manualShareQuery','changeManualUnits','manualPointer','toInches','fromInches']
const utility=transpile(read('utils/similarityManual.ts')).replace(/^export /gm,'')
const u=new Function(`${utility};return {${names.join(',')}}`)()
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,`${a} != ${b}`)
const d=u.defaultManualDraft();d.pitches[0].extension=6;d.pitches[0].spin_direction=359
for(let i=0;i<10;i++){u.changeManualUnits(d,'length_unit','cm');u.changeManualUnits(d,'speed_unit','kmh');u.changeManualUnits(d,'extension_unit','cm');u.changeManualUnits(d,'spin_convention','statcast_axis');u.changeManualUnits(d,'length_unit','in');u.changeManualUnits(d,'speed_unit','mph');u.changeManualUnits(d,'extension_unit','ft');u.changeManualUnits(d,'spin_convention','savant')}
near(d.pitches[0].hb,8);near(d.pitches[0].velocity,94);near(d.pitches[0].extension,6);near(d.pitches[0].spin_direction,359)
for(const speed of [20,120]){const edge=u.defaultManualDraft();edge.pitches[0].hb=60;edge.pitches[0].ivb=-60;edge.pitches[0].velocity=speed;edge.pitches[0].extension=12;u.changeManualUnits(edge,'length_unit','cm');u.changeManualUnits(edge,'speed_unit','kmh');u.changeManualUnits(edge,'extension_unit','cm');assert.deepEqual(u.manualErrors(edge),[])}
const view={...u.defaultManualView(),candidateId:2,team:'X',topN:25}
assert.deepEqual(u.parseManualQuery(u.manualShareQuery(d,view)),{draft:d,view,error:''})
assert.ok(u.parseManualQuery({manual:'{bad'}).error)
assert.ok(u.parseManualQuery({manual:'x'.repeat(12001)}).error)
assert.ok(u.parseManualQuery({manual:JSON.stringify({...u.defaultManualDraft(),player_id:1})}).error)
const invalid=u.defaultManualDraft();invalid.pitches[0].hb=null;assert.ok(u.manualErrors(invalid).length)
const zero=u.defaultManualDraft();zero.pitches[0].hb=0;zero.pitches[0].ivb=0;assert.deepEqual(u.manualErrors(zero),[])
zero.feature_set='spin';assert.ok(u.manualErrors(zero).some(e=>e.includes('rpm')))
const weights=u.defaultManualDraft();weights.usage_mode='explicit';weights.pitches[0].usage_pct=99;assert.ok(u.manualErrors(weights).some(e=>e.includes('100%')))
const point=u.manualPointer(315,195,{left:0,top:0,width:600,height:430},30);near(point.hb,0);near(point.ivb,0)
const boxed=u.manualPointer(420,373.3333333333333,{left:0,top:0,width:800,height:800},30);near(boxed.hb,0);near(boxed.ivb,0)
assert.equal(u.manualPointer(0,0,{left:0,top:0,width:0,height:0},30),null)
for(const file of ['pages/pitcher-similarity-manual.vue','components/similarity/SimilarityManualEditor.vue','components/similarity/SimilarityManualComparison.vue','components/similarity/SimilarityPairPlot.vue']){
 const {descriptor,errors}=parse(read(file));assert.deepEqual(errors,[])
 assert.deepEqual(compileTemplate({source:descriptor.template.content,filename:file,id:'manual-source',compilerOptions:{expressionPlugins:['typescript']}}).errors,[])
 for(const style of descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename:file,id:'manual-source',scoped:true}).errors,[])
}
const route=vue.reactive({path:u.manualPath,query:{year:'2026'}}),requests=[],details=[],geometries=[],writes=[]
let mount,leave,unmount,exported,nextTimer=0;const timers=new Map()
const defer=(list,q,signal)=>new Promise(resolve=>list.push({q,signal,resolve}))
const players=[1,2,3].map(player_id=>({player_id,name:`P${player_id}`,teams:['X'],role:'SP',starts:10,games:20}))
const api={similarityManualSearch:(q,s)=>defer(requests,q,s),similarityManualComparison:(q,id,version,s)=>defer(details,{body:q,id,version},s),similarityConversionOptions:async()=>({model_available:false}),similarityGeometry:(q,s)=>defer(geometries,q,s)}
const code=transpile(read('composables/useSimilarityManual.ts')).replace(/^import .*$/gm,'').replace(/^export /gm,'')
const scope=vue.effectScope()
const w=scope.run(()=>new Function('env',`with(env){${code};return useSimilarityManual()}`)({...vue,...u,useApi:()=>api,useRoute:()=>route,useRouter:()=>({replace:async q=>{writes.push(q);route.query=q.query}}),onMounted:fn=>mount=fn,onBeforeRouteLeave:fn=>leave=fn,onBeforeUnmount:fn=>unmount=fn,researchError:(_e,f)=>f,exportResearch:data=>exported=data,setTimeout:fn=>{timers.set(++nextTimer,fn);return nextTimer},clearTimeout:id=>timers.delete(id)}))
const flush=async()=>{for(let i=0;i<5;i++){await vue.nextTick();await Promise.resolve()}}
const fire=async()=>{const pending=[...timers.values()];timers.clear();pending.forEach(fn=>fn());await flush()}
const answer=q=>({result_version:`${q.year}:${q.pitches[0].hb}`,candidates:players,reference:{reference_id:'fixed'},query_identity:{kind:'synthetic'},canonical_query:{usage_mode:q.usage_mode}})
mount();await flush();assert.equal(requests.length,1)
w.draft.pitches[0].hb=9;await flush();assert.equal(requests[0].signal.aborted,true);assert.equal(requests.length,1,'Editing is debounced')
requests[0].resolve(answer(requests[0].q));await flush();assert.equal(w.result,null,'Late result must be rejected during debounce too')
const beforeDragWrites=writes.length
w.dragging=true;w.draft.pitches[0].hb=10;w.draft.pitches[0].hb=11;await flush();await fire();assert.equal(requests.length,1,'Dragging does not issue requests');assert.equal(writes.length,beforeDragWrites,'Dragging does not rewrite the route on every frame')
w.dragging=false;await flush();await fire();assert.equal(requests.length,2,'Release coalesces the drag into one request')
requests[1].resolve(answer(requests[1].q));await flush();assert.equal(details.length,1)
w.view.candidateId=2;await flush();assert.equal(details.length,2)
details[1].resolve({result_version:w.result.result_version,candidate:players[1]});await flush();assert.equal(w.detail.candidate.player_id,2)
details[0].resolve({result_version:w.result.result_version,candidate:players[0]});await flush();assert.equal(w.detail.candidate.player_id,2)
w.view.team='Y';w.view.role='RP';w.view.search='none';w.view.topN=25;await flush();assert.equal(requests.length,2);assert.equal(w.candidates.length,0)
w.exportResult();assert.equal(exported.request.pitches[0].hb,11);assert.equal(exported.comparison.candidate.player_id,2)
const calc=w.calculateGeometry();w.addPitch();await flush();geometries[0].resolve({kind:'synthetic_geometry',direction_deviation:20});await calc;assert.equal(w.geometry,null,'Changing selected pitch discards old geometry')
w.usage('explicit');near(w.draft.pitches.reduce((s,p)=>s+p.usage_pct,0),100);w.usage('equal');assert.ok(w.draft.pitches.every(p=>p.usage_pct===null))
const restored=u.defaultManualDraft(2024);restored.pitches[0].hb=-5;route.query=u.manualShareQuery(restored,{...u.defaultManualView(),candidateId:3});await flush();await fire();assert.equal(requests.at(-1).q.year,2024);assert.equal(w.view.candidateId,3)
const latest=requests.at(-1);const before=writes.length;leave();route.path='/pitcher-personal';route.query={year:'2024',pitcher_id:'3'};latest.resolve(answer(latest.q));await flush();assert.equal(w.result,null);assert.equal(writes.length,before);assert.equal(latest.signal.aborted,true)
unmount();scope.stop()
console.log('Manual unit/angle roundtrips, input validation, share URL, pointer mapping, drag/debounce, candidate/geometry/request races, display filters, export and route cleanup passed (source only).')
