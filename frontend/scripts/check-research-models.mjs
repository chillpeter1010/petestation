// Source-only Vue setup/contract checks. Never renders DOM or drives a browser.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import {parse,compileTemplate,compileStyle} from '@vue/compiler-sfc'
const read=path=>fs.readFileSync(new URL('../'+path,import.meta.url),'utf8')
const transpile=source=>ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const files=['components/research/ResearchModelPanel.vue','components/research/MLExperimentWorkbench.vue','components/research/ModelDiagnosticsPlot.vue','components/research/RegressionWorkbench.vue','pages/lab/pitcher-metrics.vue','pages/lab/pitcher-ml.vue','pages/batters/lab/ml.vue','pages/batters/lab/regression.vue','pages/lab/index.vue','pages/batters/lab/index.vue']
for(const file of files){
 const {descriptor,errors}=parse(read(file));assert.deepEqual(errors,[])
 assert.deepEqual(compileTemplate({source:descriptor.template.content,filename:file,id:'eg-source',compilerOptions:{expressionPlugins:['typescript']}}).errors,[])
 for(const style of descriptor.styles)assert.deepEqual(compileStyle({source:style.content,filename:file,id:'eg-source',scoped:true}).errors,[])
}
const AsyncFunction=Object.getPrototypeOf(async function(){}).constructor
function setup(file,expose){const script=transpile(parse(read(file)).descriptor.scriptSetup.content).replace(/^import .*$/gm,'').replace(/^export \{\};?$/gm,'');return new AsyncFunction('env',`with(env){${script};return {${expose}}}`)}
const keys=['avg_ev','whiff_rate','woba','so','pa',...Array.from({length:10},(_,i)=>'x'+i)]
const dataset={dataset_version:'a'.repeat(64),scope:{role:'pitcher',season:2026},metrics:keys.map(key=>({key,label:key,kind:['so','pa'].includes(key)?'count':'rate',unit:'native',category:'test'})),rows:[1,2].map(player_id=>({observation_id:'pitcher:'+player_id,player_id,values:Object.fromEntries(keys.map(key=>[key,{value:1,status:'available'}]))}))}
let cleanup,resolveFit,fitRequest;const scope=vue.effectScope()
const model=await scope.run(()=>setup('components/research/ResearchModelPanel.vue','opened,features,target,method,trials,featureOptions,result,run,toggle')({...vue,defineProps:()=>({dataset}),useApi:()=>({researchMethods:async()=>({methods:[{key:'ols',label:'OLS'}],count_pairs:{so:'pa'}}),researchFit:request=>{fitRequest=request;return new Promise(r=>resolveFit=r)}}),onBeforeUnmount:fn=>cleanup=fn,exportResearch:()=>{},researchError:()=>''}))
model.opened.value=true;await vue.nextTick();await vue.nextTick()
assert.equal(model.target.value,'woba')
for(let i=0;i<10;i++)model.toggle('x'+i)
assert.ok(model.features.value.length<=8)
model.features.value=['avg_ev'];const running=model.run();assert.equal(fitRequest.role,'pitcher');assert.equal(fitRequest.dataset_version,dataset.dataset_version)
assert.ok(!('rows' in fitRequest),'Only server-validated identities/keys are submitted')
model.features.value=['x1'];resolveFit({fit_id:'late'});await running;assert.equal(model.result.value,null,'Late result cannot replace changed specification')
model.method.value='binomial';await vue.nextTick();assert.equal(model.target.value,'so');assert.equal(model.trials.value,'pa');assert.ok(model.features.value.every(k=>!['so','pa'].includes(k)))
cleanup();scope.stop()
let dispose;let submissions=0,reads=0;const timers=[]
const job={id:'1'.repeat(32),status:'running',created:1,updated:1,error:null,progress:null,request:{role:'batter',feature_keys:['avg_ev'],task:'next_season_woba'}}
const mlScope=vue.effectScope()
const ml=await mlScope.run(()=>setup('components/research/MLExperimentWorkbench.vue','load,features,toggle,submit,jobs,selectedId,loadPlot,plotRows')({...vue,defineProps:()=>({role:'batter'}),onMounted:()=>{},onBeforeUnmount:fn=>dispose=fn,setTimeout:(fn,ms)=>{timers.push({fn,ms});return timers.length},clearTimeout:()=>{},useApi:()=>({researchTask:async()=>({default_features:['avg_ev'],features:[{key:'avg_ev',available:true},{key:'pull_pct',available:false}],warnings:[]}),researchJobs:async()=>{reads++;return submissions?[job]:[]},researchSubmitJob:async()=>{submissions++;return job}}),researchError:()=>'',exportResearch:()=>{}}))
await ml.load();assert.equal(reads,1)
ml.toggle('avg_ev');ml.toggle('avg_ev');assert.equal(submissions,0,'Editing features never trains')
await ml.submit();assert.equal(submissions,1);assert.equal(ml.selectedId.value,job.id);assert.ok(timers.some(t=>t.ms===1500),'Poll only live jobs')
dispose();mlScope.stop()
assert.ok(read('pages/lab/pitcher-metrics.vue').includes('<RegressionWorkbench'))
assert.ok(!read('pages/lab/pitcher-metrics.vue').includes('linearRegression('),'No second pitcher math implementation')
assert.ok(read('components/research/RegressionWorkbench.vue').includes("!Object.keys(dataset.scope.filters).length"),'Legacy conditional adapters are not submitted as season fits')
console.log('E-G source checks passed: SFC/CSS compile, shared pitcher owner, bounded X selection, server identity request, stale-fit invalidation, GLM count pair, no training on edit, job polling/unmount. UI pending user.')
