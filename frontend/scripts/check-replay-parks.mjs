// B16–B18. CPU geometry and event math only. No renderer or DOM.
// Run from the repository root with the local 2026 venue snapshot.
import {execFileSync} from 'node:child_process'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import fs from 'node:fs'
import ts from 'typescript'
import assert from 'node:assert/strict'
import * as THREE from 'three'
const root=fileURLToPath(new URL('../../',import.meta.url))
const python=process.env.PETEHUB_PYTHON||path.join(root,'backend','.venv',process.platform==='win32'?'Scripts/python.exe':'bin/python')
const payload=execFileSync(python,['-B','-c',`import sys,json
sys.path.insert(0,"backend")
from app.services.replay_venue import replay_venue,load_sources
games=load_sources()["years"]["2026"]["games"].values()
cases={}
for row in games:
 cases.setdefault(row["venue_id"],row["game_pk"])
print(json.dumps([dict(replay_venue(2026,g),case=g) for g in cases.values()]))`],{cwd:root,encoding:'utf8',timeout:25000})
const cache={}
function load(id){
 if(id==='three')return THREE
 if(cache[id])return cache[id]
 const src=fs.readFileSync(path.resolve(root,'frontend/components/charts/replay3d',id+'.ts'),'utf8')
 const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.CommonJS}}).outputText
 const out=cache[id]={}
 new Function('exports','require',js)(out,load)
 return out
}
const {planHit}=load('./battedFlight'),{buildPlay,samplePlay}=load('./diamond')
const {parseVenue,fenceGap}=load('./replayContract'),{wallHit,standHit}=load('./parkContact')
const {feature,landmarks,boardBlock,parkPoint}=load('./parkGeometry')
const {defensiveLineup}=load('./defense')
const {buildReplayWorld}=load('./buildReplayWorld')
const venues=JSON.parse(payload).map(v=>({...v,venue:parseVenue(v)}))

assert.equal(venues.length,34)
assert.equal(venues.filter(o=>o.venue).length,33)
const get=id=>venues.find(o=>o.venue_id===id).venue
const world=buildReplayWorld()
const scene=world.field.getObjectByName('park-landmarks')
const input={selectedKey:'test',points:[],progress:0,color:'#fff',paths:[],zoneBottom:1.5,zoneTop:3.5,stand:'R',heatmap:[]}
world.update(input)
const costs=[]
for(const {venue:v,case:game,name} of venues){
 const start=performance.now()
 world.update({...input,venue:v,selectedKey:String(game)})
 const sceneMs=performance.now()-start
 const objects=scene.children.slice()
 assert.equal(scene.children.length,feature(v)?2:0)
 world.setDetail(false)
 assert.equal(scene.children.filter(n=>n.visible).length,feature(v)?1:0)
 world.setDetail(true)
 assert.ok(scene.children.every(n=>n.visible))
 world.update({...input,venue:v,progress:.5})
 assert.ok(objects.every((o,i)=>scene.children[i]===o))
 const board=boardBlock(v),[x,y,z]=board.center
 const time=performance.now()
 assert.equal(standHit(v,[x,y,z+1],[x,y,z-1])?.surface,'看板')
 const standsMs=performance.now()-time
 const wallStart=performance.now()
 wallHit(v,[0,1,0],[0,1,-1])
 const wallMs=performance.now()-wallStart
 costs.push([name,game,feature(v)??(v?'standard':'fallback'),sceneMs.toFixed(2),wallMs.toFixed(2),standsMs.toFixed(2)])
 for(let c=-180;c<=180;c++){
   const {x,z}=parkPoint(v,c)
   const ray=(k,h)=>[x*k,h,z*k]
   const low=wallHit(v,ray(.98,.037),ray(1.02,.037))
   const high=wallHit(v,ray(.98,25),ray(1.02,25))
   assert.equal(low?.kind,'撞牆反彈',name+' '+c)
   assert.equal(high?.kind,'越牆',name+' '+c)
   assert.ok(low.fraction<high.fraction && Math.abs(high.fraction-.5)<(v ? .001 : .012))
   assert.ok(Math.abs(Math.hypot(low.nx,low.nz)-1)<1e-6)
   assert.equal(wallHit(v,ray(.90,1),ray(.93,1)),undefined)
 }
}
assert.deepEqual(landmarks({...get(2680),year:2025}),[])
assert.deepEqual(landmarks({...get(3),heights:undefined}),[])
world.update({...input,venue:get(2680)})
let disposed=false
scene.children[0].geometry.addEventListener('dispose',()=>{disposed=true})
world.update(input)
assert.ok(disposed && !scene.children.length)
const v=get(3)
const runner=defensiveLineup({defense_ft:{7:[-300,320]}},null,v).find(o=>o.pos===7)
assert.ok(fenceGap(v,runner.x,runner.z)<-.64)
assert.equal(wallHit(undefined,[0,3.48,-119],[0,3.48,-121]).kind,'擦牆頂')
function shot(venue,c,h,event='home_run'){
 const {x,z}=parkPoint(venue,c),d=Math.hypot(x,z)
 const path={nodes:[{xyz:[x*.98,h+.95,z*.98],t:4},{xyz:[x*1.02,h-.95,z*1.02],t:4.2}],venue,direction:[x/d,z/d],duration:4.2,end:'range'}
 const row={events:event,play_result:{movements:[{start:0,end:4,out:false,credits:[]}]}}
 const play=buildPlay(row,path,[x,0,z],[],[0,1,0])
 assert.ok(play.keys.every((k,i)=>Number.isFinite(k.t)&&k.xyz.every(Number.isFinite)&&(!i||play.keys[i-1].t<=k.t)))
 assert.ok(play.duration>play.runs[0].finish)
 const rewind=samplePlay(play,4.13)
 samplePlay(play,play.finish)
 assert.deepEqual(samplePlay(play,4.13),rewind)
 return play
}
const mismatch=shot(v,-35,8)
assert.equal(mismatch.wall,'撞牆反彈')
assert.match(mismatch.difference,/保留官方全壘打/)
assert.ok(mismatch.keys.every(k=>fenceGap(v,k.xyz[0],k.xyz[2])<.001))
assert.ok(shot(v,-33,8,'double').difference.includes('保留官方場內結果'))
for(const [id,c,h,label] of [[2680,-179,2.5,'碰到倉庫'],[2680,-179,5,'碰到陽台'],[2680,-179,18,'碰到屋頂'],
 [3,-170,14,'碰到座席'],[15,52,2.5,'碰到池畔'],[15,61,4,'落入泳池']]){
 const p=shot(get(id),c,h)
 assert.equal(p.landing?.label,label)
 assert.equal(p.keys.at(-1),p.landing)
 assert.ok(p.landing.t<p.finish && p.landing.t>=p.contact.t)
 if(label==='落入泳池'){
   const ripple=world.field.getObjectByName('pool-ripple')
   for(const offset of [.12,-.1,.8,.12]){
     world.update({...input,venue:get(id),action:samplePlay(p,p.landing.t+offset)})
     assert.equal(ripple.visible,offset===.12)
   }
 }
}
world.dispose()
// Pin the estimated event independently of the official result. Include a
// recorded HR where the model only grazes the top and returns to the field.
for(const [venueId,game,pa,events,launch_speed,launch_angle,spray_x_ft,spray_y_ft,x_ft,z_ft,expected] of [
  [2680,823246,26,'home_run',105.9,24,72.7,416.5,-.6873,3.5847,'碰到座席'],
  [2680,823248,24,'home_run',101.3,31,-246.5,296.2,-.0476,2.5689,'碰到倉庫'],
  [2680,823250,10,'home_run',103.3,32,-247.6,321.6,-1.3216,2.6164,'碰到屋頂'],
  [2680,823256,20,'home_run',108.6,26,13.3,444.3,-.174,2.6979,'碰到看板'],
  [2680,823270,38,'home_run',103.2,27,-83,394.9,.125,2.3654,'擦牆頂'],
  [3,824786,32,'triple',95.9,25,11.8,355.6,.5291,1.8963,'撞牆反彈'],
  [3,824786,35,'double',101.7,24,-67.6,382.3,.1697,2.3497,'撞牆反彈'],
  [3,824786,44,'home_run',108.7,32,-107.6,409,.0623,2.7009,'碰到座席'],
  [3,824786,47,'home_run',97,31,183,338.7,.6124,2.2142,'碰到看台'],
  [15,825063,35,'home_run',108.6,26,120.2,399.8,-.0826,2.9965,'落入泳池'],
  [15,825108,20,'home_run',107.8,37,177.1,362.4,.4082,1.9578,'碰到座席'],
  [15,825108,24,'double',104.9,32,-41.8,413.9,.0191,1.9918,'撞牆反彈'],
  [15,825108,70,'home_run',108.9,21,-113.9,415.5,.4628,2.4525,'碰到座席']
]){
  const v=get(venueId)
  const row=Object.freeze({events,launch_speed,launch_angle,spray_x_ft,spray_y_ft,description:'hit_into_play',spray_state:'official_feet',bb_type:'fly_ball'})
  const points=[{x_ft,y_ft:17/12,z_ft}]
  const {flight:f,point}=planHit(row,points,v)
  assert.ok(f)
  const p=buildPlay(row,f,point,defensiveLineup(row,f),f.nodes[0].xyz)
  assert.equal(p.landing?.label??p.contact?.label,expected)
  if(game===823270)assert.match(p.difference,/保留官方全壘打/)
  if(game===823246){
    const other=planHit({...row,events:'double'},points,v)
    assert.deepEqual(other.flight.nodes,f.nodes)
    const short=planHit({...row,spray_x_ft:spray_x_ft*1.25,spray_y_ft:spray_y_ft*1.25},points,v)
    assert.equal(short.flight.carryAdjusted,false)
    assert.deepEqual(short.flight.nodes.map(k=>k.xyz[1]),f.nodes.map(k=>k.xyz[1]))
  }
  console.log(v.name,game,pa,p.contact.label,p.landing?.label??'')
}
if(process.argv.includes('--costs'))console.log(JSON.stringify(costs))
console.log('B16–B18 source checks: 34 parks × 361 bearings, low/high paths, landmarks, rewind and venue changes.')
