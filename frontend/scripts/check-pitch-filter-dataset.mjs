// Source/data-only parity and filter tests. No browser, DOM, account, or HTTP.
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {performance} from 'node:perf_hooks'
import ts from 'typescript'
import * as vue from 'vue'
import {parse} from '@vue/compiler-sfc'
const root=path.resolve(import.meta.dirname,'../..')
const source=fs.readFileSync(path.join(root,'frontend/utils/pitchFilterDataset.ts'),'utf8')
const js=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText
const lib=await import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`)
const loadUtility=async(name,replace)=>{let code=ts.transpileModule(fs.readFileSync(path.join(root,'frontend/utils/'+name+'.ts'),'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText;if(replace)code=replace(code);return import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'))}
const tree=await loadUtility('pitchTreemap')
const context=await loadUtility('zoneContext',code=>code.replace("'./pitchFilterDataset'",JSON.stringify('data:text/javascript;base64,'+Buffer.from(js).toString('base64'))))
const python=String.raw`
import sys,json,time
import pandas as pd
sys.path.insert(0,'backend')
from app.services.batter_pitch_dataset_service import get_batter_pitch_dataset
from app.services.batter_service import get_batter_personal_discipline,_apply_batter_filters
cases=[{}, {'pitcher_hand':'R','stand':'R','count':'1-1,2-2'}, {'batted_ball':'PU'}, {'batted_ball':'Pull AIR'}, {'start_date':'2026-06-01','end_date':'2026-06-30'}, {'pitch_result':'called_strike,foul'}, {'start_date':'2099-01-01'}]
t=time.perf_counter();dataset=get_batter_pitch_dataset(2026,680779);cold=time.perf_counter()-t
t=time.perf_counter();copy=get_batter_pitch_dataset(2026,680779);warm=time.perf_counter()-t
copy['rows'].clear();assert len(get_batter_pitch_dataset(2026,680779)['rows'])==1121
df=pd.DataFrame(dataset['rows'],columns=dataset['columns']);output=[]
for c in cases:
 args=dict(stand='All',count='All',pitch='All',pitch_result='All',start_date=None,end_date=None);args.update(c)
 selected=_apply_batter_filters(df,**args)
 means={key:float(part.launch_speed.mean()) for key,part in selected[selected.bb_type.ne('')].groupby('bb_type')}
 output.append(dict(filters=c,response=get_batter_personal_discipline(2026,680779,**c).model_dump(mode='json'),ev_means=means))
print(json.dumps(dict(dataset=dataset,cold=cold,warm=warm,cases=output),ensure_ascii=False))
`
const result=spawnSync(path.join(root,'backend/.venv/Scripts/python.exe'),['-c',python],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'},timeout:55000,maxBuffer:20*1024*1024})
assert.equal(result.status,0,result.stderr||String(result.error))
const fixture=JSON.parse(result.stdout),dataset=fixture.dataset,rows=lib.decodePitchDataset(dataset)
assert.equal(rows.length,1121);assert.equal(new Set(rows.map(r=>r.selected_key)).size,rows.length)
assert.equal(dataset.availability.venue_id,true)
const translate={pitcher_hand:'hand',stand:'stand',count:'count',pitch_result:'call',pitch:'pitch'}
const close=(a,b,label)=>{if(a===null||b===null)assert.equal(a,b,label);else if(typeof a==='number'&&typeof b==='number')assert.ok(Math.abs(a-b)<0.000001,`${label}: ${a} != ${b}`);else assert.equal(a,b,label)}
let parity=0,meanRoundingBoundaries=0
for(const {filters,response,ev_means} of fixture.cases){
  const state=lib.emptyPitchFilters()
  for(const [key,value] of Object.entries(filters)){
    if(key==='start_date')state.startDate=value
    else if(key==='end_date')state.endDate=value
    else if(key==='batted_ball'){
      const type=['GB','AIR','FB','LD','PU'].includes(value)?'batted':value.includes(' ')?'cross':'direction'
      state.selections[type]=value.split(',')
    }else state.selections[translate[key]]=value.split(',')
  }
  const selected=lib.filterPitchRows(rows,state)
  lib.pitchSummary(selected).forEach((metric,i)=>close(metric.value,response.summary[i].value,`summary ${JSON.stringify(filters)} ${metric.key}`))
  for(const [group,sections] of Object.entries(response.charts.panel_groups))for(const [section,expected] of Object.entries(sections)){
    const actual=lib.pitchPanels(selected,dataset,group,section)
    actual.forEach((panel,i)=>{
      const old=expected[i];assert.equal(panel.pitches,old.pitches)
      panel.metrics.forEach((metric,j)=>close(metric.value,old.metrics[j].value,`panel ${panel.key} ${metric.label}`))
      const keys=panel.rows.filter(r=>r.plate_x!==null&&r.plate_z!==null).map(r=>r.selected_key).sort()
      assert.deepEqual(keys,old.rows.map(r=>r.selected_key.split('-').map(Number).join('-')).sort())
    })
  }
  for(const key of ['discipline_summary','stand_split','count_split','pitcher_hand_split','pitchers_faced','pitch_mix','pitch_results','batted_ball']){
    const actual=lib.pitchDetailTable(selected,key),expected=response.tables[key]
    assert.equal(actual.rows.length,expected.rows.length,`${key} count`)
    const name=expected.columns[0]?.key
    const map=new Map(actual.rows.map(row=>[row[name],row]))
    for(const old of expected.rows)for(const {key:col} of expected.columns){
      const value=map.get(old[name])?.[col]
      if(key==='batted_ball'&&col==='AVG EV'&&value!==old[col]){
        const mean=ev_means[old[name]],local=lib.pitchMeanEv(selected.filter(r=>r.bb_type===old[name]))
        close(local,mean,'unrounded EV mean')
        assert.ok(Math.abs(mean*10-Math.floor(mean*10)-0.5)<1e-9,'Only allow display difference at a binary rounding boundary')
        assert.ok(Math.abs(value-old[col])<0.100001);meanRoundingBoundaries++
      }else close(value,old[col],`${key}.${old[name]}.${col}`)
    }
  }
  parity++
}
// New filters: same-group OR, across-group AND, missing quality, base=0,
// known null runner IDs versus unavailable source, dates and empty intersections.
const state=lib.emptyPitchFilters();state.selections={base:['0'],hand:['R'],quality:['6']}
assert.deepEqual(lib.filterPitchRows(rows,state),rows.filter(r=>r.base_state===0&&r.p_throws==='R'&&r.launch_speed_angle===6))
state.selections={direction:['Pull','Straight'],batted:['AIR']}
assert.deepEqual(lib.filterPitchRows(rows,state),rows.filter(r=>r.is_in_play&&['Pull','Straight'].includes(r.batted_direction)&&['fly_ball','line_drive','popup'].includes(r.bb_type)))
const noCoords={...rows[0],plate_x:null,plate_z:null};assert.equal(lib.pitchSummary([noCoords])[0].value,1)
const blank=lib.emptyPitchFilters();blank.startDate='2099-12-31';blank.endDate='2000-01-01';assert.equal(lib.filterPitchRows(rows,blank).length,0)
assert.ok(lib.buildPitchFilterGroups(rows).find(g=>g.key==='venue').options.length>0)
const A=lib.emptyPitchFilters(),B=lib.emptyPitchFilters();B.selections.hand=['L'];assert.deepEqual(A.selections,{})
const t=performance.now();for(let i=0;i<200;i++)lib.pitchSummary(lib.filterPitchRows(rows,state));const local=(performance.now()-t)/200
const page=fs.readFileSync(path.join(root,'frontend/pages/batter-personal.vue'),'utf8')
assert.ok(!page.includes('api.batterPersonalDiscipline('));assert.ok(page.includes("activeTab === 'zone'"))
const workspace=fs.readFileSync(path.join(root,'frontend/components/batter/BatterPitchWorkspace.vue'),'utf8')
assert.ok(workspace.includes('states.zone=makeState();states.discipline=makeState()'))
assert.ok(workspace.includes('controller?.abort()'));assert.ok(workspace.includes('request!==generation'))
// Exercise the actual workspace setup in memory: retained independent filters,
// one request for both tabs/A/B, and stale/cancelled response exclusion.
const script=parse(workspace).descriptor.scriptSetup.content
const setupJs=ts.transpileModule(script,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022}}).outputText.replace(/^import .*$/gm,'').replace(/^export \{\};?$/gm,'')
const create=new (Object.getPrototypeOf(async function(){}).constructor)('env',`with(env){${setupJs};return {states,state,filtered,load,compareGroup,toggleComparison,dataset}}`)
const props=vue.reactive({year:2026,playerId:680779,view:'zone',active:true}),requests=[]
let cleanup,delayed=false
const scope=vue.effectScope()
const instance=await scope.run(()=>create({...vue,...lib,...tree,...context,defineProps:()=>props,defineEmits:()=>()=>{},
  useAutoRefresh:()=>{},onMounted:()=>{},onBeforeUnmount:fn=>cleanup=fn,
  useApi:()=>({batterPitchDataset:params=>{
    let resolve
    const promise=new Promise(r=>resolve=r);requests.push({params,resolve})
    if(!delayed)resolve(dataset)
    return promise
  }})}))
await vue.nextTick();assert.equal(requests.length,1)
instance.states.zone.A.selections.hand=['R'];await vue.nextTick()
assert.equal(instance.filtered.value.A.length,rows.filter(r=>r.p_throws==='R').length)
props.view='discipline';await vue.nextTick();assert.deepEqual(instance.state.value.A.selections,{})
props.view='zone';await vue.nextTick();assert.deepEqual(instance.state.value.A.selections.hand,['R'])
await instance.compareGroup('hand');instance.states.zone.B.selections.hand=['L'];await vue.nextTick()
assert.deepEqual(instance.states.zone.A.selections.hand,['R']);assert.equal(requests.length,1)
instance.toggleComparison();instance.toggleComparison();assert.deepEqual(instance.states.zone.B.selections.hand,['L'])
delayed=true;const old=instance.load(true);assert.equal(requests.length,2)
props.playerId=999;await vue.nextTick();assert.equal(requests.length,3);assert.equal(requests[1].params.signal.aborted,true)
requests[1].resolve(dataset);await old;assert.equal(instance.dataset.value,null)
requests[2].resolve({...dataset,batter_id:999});await vue.nextTick();await vue.nextTick();assert.equal(instance.dataset.value.batter_id,999)
const closing=instance.load(true);cleanup();requests[3].resolve({...dataset,batter_id:680779});await closing
assert.equal(instance.dataset.value.batter_id,999);scope.stop()
console.log(JSON.stringify({status:'passed',parity_cases:parity,pitches:rows.length,dataset_bytes:Buffer.byteLength(JSON.stringify(dataset)),cold_s:fixture.cold,warm_s:fixture.warm,local_filter_summary_mean_ms:local,ev_display_rounding_boundaries:meanRoundingBoundaries,note:'Node/source-only; not browser paint or interaction acceptance. Unrounded EV means agree; binary mean reduction can round half-tenths differently.'},null,2))
