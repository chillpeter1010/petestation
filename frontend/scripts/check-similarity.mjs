// Source-only: Vue reactivity, query ownership, request races and SFC compilation. No DOM/browser.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const read=p=>fs.readFileSync(new URL('../'+p,import.meta.url),'utf8')
const transpile=s=>ts.transpileModule(s,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const utilsCode=transpile(read('utils/similarity.ts')).replace(/^export /gm,'')
const utils=new Function(`${utilsCode};return {parseSimilarityQuery,similarityQuery,similarityPath,similarityPlayerLink,similarityNumber}`)()
const invalid=utils.parseSimilarityQuery({year:2020,pitcher_id:-1,candidate_id:'bad',feature_set:'ml_spin',top_n:999,offset:-9,role:'bad'})
assert.equal(invalid.year,2026);assert.equal(invalid.pitcherId,null);assert.equal(invalid.featureSet,'core');assert.equal(invalid.offset,0)
const p=utils.parseSimilarityQuery({year:2024,pitcher_id:1,candidate_id:3,feature_set:'spin_pose',hand_mode:'arm_side',tab:'subtypes',subtype_hand:'L',offset:100})
assert.deepEqual(utils.parseSimilarityQuery(utils.similarityQuery(p)),p)
assert.equal(utils.similarityNumber(null),'—');assert.equal(utils.similarityNumber(0),'0.0')
assert.equal(utils.similarityPlayerLink({player_id:3,role:'RP'},2024).query.pitcher_id,3)
for(const file of ['pages/pitcher-similarity.vue','components/similarity/SimilarityWorkbench.vue','components/similarity/SimilarityPairPlot.vue']){
  const {descriptor,errors}=parse(read(file));assert.deepEqual(errors,[])
  assert.deepEqual(compileTemplate({source:descriptor.template.content,filename:file,id:'similarity-source',compilerOptions:{expressionPlugins:['typescript']}}).errors,[])
  for(const style of descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename:file,id:'similarity-source',scoped:true}).errors,[])
}
const players=[1,2,3].map(player_id=>({player_id,name:`Player ${player_id}`,teams:['X'],role:'SP',starts:20,games:25,feature_sets:['core']}))
const version='fixture',route=vue.reactive({path:utils.similarityPath,query:{year:'2026',pitcher_id:'1'}})
let mount,leave,unmount,exported;const replacements=[],requests=[],details=[]
const defer=(list,q,signal)=>new Promise(resolve=>list.push({q,signal,resolve}))
const api={similarityOptions:async year=>({year,players,dataset_version:version}),similaritySearch:(q,signal)=>defer(requests,q,signal),similarityComparison:(q,signal)=>defer(details,q,signal),similaritySubtypes:async()=>({rows:[],total:0})}
const code=transpile(read('composables/useSimilarityWorkspace.ts')).replace(/^import .*$/gm,'').replace(/^export /gm,'')
const scope=vue.effectScope()
const w=scope.run(()=>new Function('env',`with(env){${code};return useSimilarityWorkspace()}`)({...vue,...utils,useApi:()=>api,useRoute:()=>route,useRouter:()=>({replace:async to=>{replacements.push(to);route.query=to.query}}),onMounted:fn=>mount=fn,onBeforeRouteLeave:fn=>leave=fn,onBeforeUnmount:fn=>unmount=fn,researchError:(_e,f)=>f,exportResearch:data=>exported=data}))
const flush=async()=>{for(let i=0;i<5;i++){await vue.nextTick();await Promise.resolve()}}
const result=q=>({year:q.year,query_player:players.find(p=>p.player_id===q.pitcher_id),feature_set:q.feature_set,match_mode:q.match_mode,hand_mode:q.hand_mode,dataset_version:version,result_version:`${q.year}:${q.pitcher_id}:${q.feature_set}`,state:'available',candidates:players.filter(p=>p.player_id!==q.pitcher_id),reference:{reference_id:'fixed'},total_candidates:2})
mount();await flush();assert.equal(requests.length,1)
w.params.pitcherId=2;w.scopeChanged();await flush();assert.equal(requests.length,2);assert.equal(requests[0].signal.aborted,true)
requests[1].resolve(result(requests[1].q));await flush();assert.equal(w.result.query_player.player_id,2);assert.equal(details.length,1)
requests[0].resolve(result(requests[0].q));await flush();assert.equal(w.result.query_player.player_id,2,'Late query response cannot overwrite current query')
w.selectCandidate(3);await flush();assert.equal(details.length,2);assert.equal(details[0].signal.aborted,true)
details[1].resolve({result_version:w.result.result_version,candidate:players[2]});await flush();assert.equal(w.detail.candidate.player_id,3)
details[0].resolve({result_version:w.result.result_version,candidate:players[0]});await flush();assert.equal(w.detail.candidate.player_id,3,'Late candidate response cannot overwrite selection')
w.params.team='Y';w.params.role='RP';w.params.search='missing';w.params.topN=25;await flush();assert.equal(requests.length,2,'Display filters must not fetch again');assert.equal(w.visibleCandidates.length,0)
w.exportResult();assert.equal(exported.query.candidate_id,'3');assert.equal(exported.comparison.candidate.player_id,3)
route.query={year:'2024',pitcher_id:'3',candidate_id:'2',feature_set:'pose',hand_mode:'arm_side'};await flush()
assert.equal(w.params.year,2024);assert.equal(w.params.pitcherId,3);assert.equal(requests.length,3);assert.equal(requests[2].q.feature_set,'pose')
requests[2].resolve(result(requests[2].q));await flush();const latest=details.at(-1);assert.equal(latest.q.candidate_id,2)
const before=replacements.length;leave();route.path='/pitcher-personal';route.query={year:'2024',pitcher_id:'2'};await flush()
latest.resolve({result_version:'late',candidate:players[1]});await flush();assert.equal(w.detail,null);assert.equal(replacements.length,before,'Leaving cannot rewrite destination player URL')
assert.ok(requests.every(r=>r.q.limit===1000));unmount();scope.stop()
assert.ok(!read('composables/useSimilarityWorkspace.ts').includes('useAnalysisFilters'),'Workspace must not change global Personal identity')
console.log('Similarity query validation, fixed display filters, candidate/query races, export identity, route ownership, leave cleanup and SFC compilation passed (source only).')
