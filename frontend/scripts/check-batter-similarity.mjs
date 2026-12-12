// Source-only. No browser, DOM, login fixture or screenshots.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const read=p=>fs.readFileSync(new URL('../'+p,import.meta.url),'utf8')
const transpile=s=>ts.transpileModule(s,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const codeUtils=transpile(read('utils/batterSimilarity.ts')).replace(/^export /gm,'')
const u=new Function(`${codeUtils};return {batterSimilarityPath,batterSimilarityModes,parseBatterSimilarityQuery,batterSimilarityQuery,batterSimilarityPlayerLink}`)()
const p=u.parseBatterSimilarityQuery({year:2024,batter_id:1,candidate_id:2,mode:'timing',minimum_pa:200,side:'L',top_n:25})
assert.deepEqual(u.parseBatterSimilarityQuery(u.batterSimilarityQuery(p)),p)
assert.equal(u.parseBatterSimilarityQuery({mode:'constructor'}).mode,'discipline')
assert.equal(u.parseBatterSimilarityQuery({batter_id:-1}).batterId,null)
assert.equal(u.batterSimilarityPlayerLink({player_id:2},2024).query.batter_id,2)
assert.equal(u.batterSimilarityPlayerLink({player_id:2},2024).path,'/batter-personal')
for(const file of ['pages/batters/lab/similarity.vue','pages/batters/lab/index.vue','pages/lab/index.vue','components/similarity/SimilarityResultTable.vue','components/similarity/SimilarityMetricComparison.vue','components/similarity/SimilarityWorkbench.vue']){
 const {descriptor,errors}=parse(read(file));assert.deepEqual(errors,[])
 assert.deepEqual(compileTemplate({source:descriptor.template.content,filename:file,id:'batter-similarity-source',compilerOptions:{expressionPlugins:['typescript']}}).errors,[])
 for(const style of descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename:file,id:'batter-similarity-source',scoped:true}).errors,[])
}
const route=vue.reactive({path:u.batterSimilarityPath,query:{year:'2026',batter_id:'1'}}),requests=[],details=[],writes=[]
const players=[1,2,3].map(player_id=>({player_id,name:`Batter ${player_id}`,teams:['X'],bat_side:player_id===1?'S':'L',pa:500,bbe:200,available_modes:['discipline','contact','trajectory','timing']}))
const defer=(list,q,signal)=>new Promise(resolve=>list.push({q,signal,resolve}))
let mount,leave,unmount,exported,optionsReads=0
const api={batterSimilarityOptions:async(year,minimum_pa)=>{optionsReads++;return{year,minimum_pa,dataset_version:`data:${year}`,players}},batterSimilaritySearch:(q,s)=>defer(requests,q,s),batterSimilarityComparison:(q,s)=>defer(details,q,s)}
const code=transpile(read('composables/useBatterSimilarity.ts')).replace(/^import .*$/gm,'').replace(/^export /gm,'')
const scope=vue.effectScope()
const w=scope.run(()=>new Function('env',`with(env){${code};return useBatterSimilarity()}`)({...vue,...u,useApi:()=>api,useRoute:()=>route,useRouter:()=>({replace:async q=>{writes.push(q);route.query=q.query}}),onMounted:fn=>mount=fn,onBeforeRouteLeave:fn=>leave=fn,onBeforeUnmount:fn=>unmount=fn,researchError:(_e,f)=>f,exportResearch:data=>exported=data}))
const flush=async()=>{for(let i=0;i<5;i++){await vue.nextTick();await Promise.resolve()}}
const answer=q=>({year:q.year,minimum_pa:q.minimum_pa,mode:q.mode,kind:'scalar',query_player:players.find(p=>p.player_id===q.batter_id),dataset_version:`data:${q.year}`,result_version:`${q.year}:${q.batter_id}:${q.mode}:${q.minimum_pa}`,state:'available',candidates:players.filter(p=>p.player_id!==q.batter_id),reference:{reference_id:'fixed'}})
mount();await flush();assert.equal(requests.length,1)
w.params.batterId=2;w.scopeChanged();await flush();assert.equal(requests.length,2);assert.equal(requests[0].signal.aborted,true)
requests[1].resolve(answer(requests[1].q));await flush();assert.equal(w.result.query_player.player_id,2);assert.equal(details.length,1)
requests[0].resolve(answer(requests[0].q));await flush();assert.equal(w.result.query_player.player_id,2)
w.params.candidateId=3;await flush();assert.equal(details[0].signal.aborted,true)
details[1].resolve({result_version:w.result.result_version,candidate:players[2]});await flush();assert.equal(w.detail.candidate.player_id,3)
details[0].resolve({result_version:w.result.result_version,candidate:players[0]});await flush();assert.equal(w.detail.candidate.player_id,3)
w.params.team='Y';w.params.side='R';w.params.search='none';w.params.topN=25;await flush();assert.equal(requests.length,2);assert.equal(optionsReads,1);assert.equal(w.candidates.length,0)
w.exportResult();assert.equal(exported.query.batter_id,'2');assert.equal(exported.comparison.candidate.player_id,3)
w.params.minimumPA=200;w.scopeChanged();await flush();assert.equal(optionsReads,2);assert.equal(requests.at(-1).q.minimum_pa,200)
w.params.minimumPA=10;await flush();assert.ok(w.error.includes('50'));assert.equal(requests.length,3,'Invalid sample threshold does not fetch')
route.query={year:'2024',batter_id:'3',candidate_id:'2',mode:'timing',minimum_pa:'100'};await flush();assert.equal(w.params.batterId,3);assert.equal(w.params.year,2024);assert.equal(requests.at(-1).q.mode,'timing')
requests.at(-1).resolve(answer(requests.at(-1).q));await flush();assert.equal(details.at(-1).q.candidate_id,2)
const latest=details.at(-1),before=writes.length;leave();route.path='/batter-personal';route.query={year:'2024',batter_id:'2'};latest.resolve({result_version:'late',candidate:players[1]});await flush();assert.equal(w.detail,null);assert.equal(writes.length,before);assert.equal(latest.signal.aborted,true)
unmount();scope.stop()
// The shared ranking wrapper preserves the existing DataTable avatar/link and row identity contract.
const wrapper=read('components/similarity/SimilarityResultTable.vue');assert.ok(wrapper.includes('headshot-column="name"'));assert.ok(wrapper.includes('row-key="player_id"'))
assert.ok(!read('composables/useBatterSimilarity.ts').includes('useAnalysisFilters'))
console.log('Batter URL/identity, candidate/query/minimum-PA races, local display filters, export/leave guards, shared ranking and SFC checks passed (source only).')
