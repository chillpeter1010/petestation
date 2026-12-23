// Source-only kinematics. Read the GLB skeleton and vertex weights without textures or a renderer.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import ts from 'typescript'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
globalThis.ProgressEvent ??= class extends Event { constructor(type,init){super(type);Object.assign(this,init)} }
const read = name => fs.readFileSync(new URL('../'+name,import.meta.url))
function moduleUrl(path,deps={}){
  const js=ts.transpileModule(read(path+'.ts').toString().replace(/^import actorUrl from .*$/m,"const actorUrl=''"),{compilerOptions:{
    target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022
  }}).outputText.replace(/from ['"]([^'"]+)['"]/g,(_,name)=>'from '+JSON.stringify(deps[name]??import.meta.resolve(name)))
  return 'data:text/javascript;base64,'+Buffer.from(js).toString('base64')
}
const base='components/charts/replay3d/', park='components/ballpark/runtime/plaza/'
const contract=moduleUrl(base+'replayContract')
const {worldPoint,DELIVERY_LEAD_SECONDS,deliveryProgress,replayMotionFrame}=await import(contract)
const deliveryModule=moduleUrl(base+'pitchDelivery',{'./replayContract':contract})
const {createPitchDelivery}=await import(deliveryModule)
const {createBattingSwing}=await import(moduleUrl(base+'battingSwing',{'./replayContract':contract,'./pitchDelivery':deliveryModule}))
const {disposeObjects}=await import(moduleUrl(base+'createReplayActors'))
const {makeParkPitcher,makeParkPlayer}=await import(moduleUrl(base+'parkPitcher'))
const {createPersonRig}=await import(moduleUrl(park+'personRig'))
const uniform=moduleUrl(park+'uniform')
const {fitHeels}=await import(uniform)
const look=moduleUrl(park+'look')
const {initialLook}=await import(look)
const {createAppearance}=await import(moduleUrl(park+'appearance',{
  './look':look,'./headwear':moduleUrl(park+'headwear'),'./uniform':uniform
}))
const bytes=read('assets/ballpark/characters3d/park-person-v1.glb')
const n=bytes.readUInt32LE(12), json=JSON.parse(bytes.subarray(20,20+n))
const bin=bytes.subarray(28+n)
json.buffers=[{byteLength:bin.length,uri:'data:application/octet-stream;base64,'+bin.toString('base64')}]
delete json.images
delete json.textures
for(const m of json.materials)delete m.pbrMetallicRoughness.baseColorTexture
const {scene}=await new GLTFLoader().parseAsync(JSON.stringify(json),'')
const rig=createPersonRig(scene)
const actor=makeParkPitcher(scene)
const batter=makeParkPlayer(scene,'batter')
createAppearance(batter.model,rig.thighSides)({...initialLook(),primary:'#242638',accent:'#f8b352'})
const batting=createBattingSwing(batter)
const meshes=[]
scene.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o)})
const fitted=[]
actor.model.traverse(o=>{if(o.isSkinnedMesh)fitted.push(o)})
const dress=createAppearance(actor.model,rig.thighSides)
dress({...initialLook(),primary:'#182040',accent:'#cf443c'})
assert.ok(actor.model.getObjectByName('park-headwear').children.length)
assert.equal(actor.model.getObjectByName('fielding-glove'),undefined)
const pants=list=>list.find(m=>m.material.name==='uniform_pants').geometry.attributes
const cloth=pants(fitted), reference=pants(meshes)
assert.notEqual(cloth.position,reference.position)
assert.notEqual(cloth.skinWeight,reference.skinWeight)
const seam=Array.from({length:cloth.position.count},(_,i)=>i).filter(i=>
  Math.abs(cloth.position.getX(i))<.01&&cloth.position.getY(i)>.82&&cloth.position.getY(i)<.87)
assert.ok(seam.length>0)
const gusset=actor.model.getObjectByName('pitcher-pants-gusset')
assert.equal(gusset,undefined,'no rigid inset between the trouser legs')
assert.equal(batter.model.getObjectByName('pitcher-pants-gusset'),undefined)
const innerLeg=[...new Set(fitted.find(m=>m.material.name==='uniform_pants').geometry.index.array)]
  .filter(i=>Math.abs(reference.position.getX(i))<.01 && reference.position.getY(i)>.76 && reference.position.getY(i)<.83)
assert.ok(innerLeg.length>=4)
for(const i of innerLeg){
  const side=-Math.sign(reference.normal.getX(i))
  assert.ok(side*cloth.position.getX(i)>.01,'inner leg crosses centre plane')
  assert.ok(side*(cloth.skinWeight.getZ(i)-cloth.skinWeight.getW(i))>.25,'wrong trouser leg')
  const total=[0,1,2,3].reduce((sum,j)=>sum+cloth.skinWeight.getComponent(i,j),0)
  assert.ok(Math.abs(total-1)<1e-5)
}
for(const i of seam)assert.ok(cloth.skinWeight.getX(i)>reference.skinWeight.getX(i)+.35,'inner seam must follow pelvis')
fitHeels(meshes)
assert.equal(actor.bones.size,65)
const {pose}=createPitchDelivery(actor)
const pos=name=>actor.bones.get(name).getWorldPosition(new T.Vector3())
const point=(hand,x=1.85,y=54.3,z=6.1)=>({x_ft:hand==='R'?-x:x,y_ft:y,z_ft:z,progress:0,time_seconds:0})
const input=(hand,heightM,release=point(hand))=>({pitcherActor:{heightM,hand},points:[release],armAngleDeg:40})
const {moundSurface,RUBBER_Y_FT,FT_TO_METRES,RUBBER_TOP}=await import(contract)
const shoes=[]
actor.model.traverse(mesh=>{
  if(mesh.isSkinnedMesh && /^cleat-(outsole|stud)-/.test(mesh.name))shoes.push(mesh)
})
assert.equal(shoes.length,18)
function soleGap(side) {
  let gap=Infinity
  for(const mesh of shoes) {
    if(!mesh.name.split('-').includes(side))continue
    for(let i=0;i<mesh.geometry.attributes.position.count;i++){
      const v=mesh.localToWorld(mesh.getVertexPosition(i,new T.Vector3()))
      const rubber=Math.abs(v.x)<FT_TO_METRES && Math.abs(v.z+RUBBER_Y_FT*FT_TO_METRES)<FT_TO_METRES*.25
      const ground=rubber?RUBBER_TOP:moundSurface(v.x,v.z)
      gap=Math.min(gap,v.y-ground)
    }
  }
  return gap
}
const held=actor.model.getObjectByName('pitcher-held-ball')
const landmarks=['pelvis','Head','foot_l','foot_r','hand_l','hand_r']
const snapshot=()=>landmarks.map(pos)
const close=(a,b,tolerance=1e-5)=>assert.ok(a.distanceTo(b)<tolerance,JSON.stringify([a,b]))
const sampleHeights=[1.60,1.83,2.06]
// Ballpark art A5: compare actual hand and equipment transforms in metres.
const anchorMax={ball:0,plant:0,bat:0,bunt:0,batterSole:0}
const batterShoes=[]
batter.model.traverse(m=>{if(m.isSkinnedMesh && /^cleat-(outsole|stud)-/.test(m.name))batterShoes.push(m)})
assert.equal(batterShoes.length,18)
function checkBatterSoles(){
  for(const side of ['l','r']){
    let low=Infinity
    for(const m of batterShoes){
      if(!m.name.split('-').includes(side))continue
      for(let i=0;i<m.geometry.attributes.position.count;i++){
        low=Math.min(low,m.localToWorld(m.getVertexPosition(i,new T.Vector3())).y)
      }
    }
    assert.ok(Math.abs(low)<.001,'planted batter shoe '+side+' '+low)
    anchorMax.batterSole=Math.max(anchorMax.batterSole,Math.abs(low))
  }
}
const handed=[]
let samples=0
for(const hand of ['L','R'])for(const height of sampleHeights){
  const data=input(hand,height),original=JSON.stringify(data)
  const start=pose(data,-DELIVERY_LEAD_SECONDS)
  const throwingSign=hand==='R'?1:-1
  assert.equal(start.rear,hand.toLowerCase())
  assert.equal(actor.glove.scale.x,-throwingSign)
  assert.equal(actor.glove.rotation.y,throwingSign*Math.PI/2)
  close(actor.releaseSockets[start.rear].position,new T.Vector3(-throwingSign*(.022+.037*1.8/height),.116,.027))
  assert.ok(Math.abs(held.getWorldScale(new T.Vector3()).x*held.geometry.parameters.radius-.037)<1e-6)
  assert.equal(actor.glove.parent,actor.bones.get('hand_'+start.lead))
  for(const s of ['l','r']){
    const sign=s===start.lead?1:-1
    assert.ok(sign*pos('lowerarm_'+s).sub(pos('spine_03')).z>.1*height,'set elbow crosses the chest')
  }
  const support=pos('foot_'+start.rear)
  const travel=pos('pelvis').z
  const lift=pose(data,-.78)
  assert.ok(pos('pelvis').z<travel-.08 && pos('Head').z<pos('pelvis').z,'load over the back leg')
  assert.ok(lift.frontFoot.y-lift.rearFoot.y>.34)
  close(support,lift.rearFoot)
  const knee=pos('calf_'+lift.lead)
  const ankle=pos('foot_'+lift.lead)
  assert.ok(Math.abs(knee.y-pos('thigh_'+lift.lead).y)<height*.06,'lift thigh is not level')
  assert.ok(knee.y-ankle.y>height*.20,'lift shank is not hanging below knee')
  assert.ok(ankle.y>pos('ball_'+lift.lead).y,'raised toe should hang down')
  for(const f of ['thumb','index','middle','ring','pinky']){
    const distance=pos(f+'_04_leaf_'+lift.rear).distanceTo(lift.socket)
    if(f==='ring'||f==='pinky')assert.ok(distance>.047,'outside fingers should fold clear')
    else assert.ok(distance>.039&&distance<.046,'grip should follow ball surface')
  }
  // During the stride the elbow stays out as the forearm rises. A low
  // elbow with an already vertical forearm creates an early folded pose.
  const armAt=t=>{
    const {rear}=pose(data,t)
    const elbow=pos('lowerarm_'+rear)
    const upper=elbow.clone().sub(pos('upperarm_'+rear))
    const fore=pos('hand_'+rear).sub(elbow)
    return {upper,fore,opening:Math.PI-upper.angleTo(fore)}
  }
  const extended=armAt(-.40)
  assert.ok(extended.fore.z<-.085*height && extended.opening>2.1,'reach back before cocking')
  for(let i=-39;i<=-25;i++){
    const {upper,opening}=armAt(i/100)
    assert.ok(upper.y>-.035*height && upper.z<-.105*height,'elbow dropped or pulled in at '+i)
    assert.ok(opening>1.7,'arm folds too soon at '+i)
  }
  const landing=pose(data,-.228)
  const planted=pos('foot_'+landing.lead)
  assert.ok(pos('pelvis').z>travel+.45)
  assert.ok(Math.abs(landing.strideM-height*.85)<1e-6)
  const elbowAtPlant=pos('lowerarm_'+landing.rear)
  assert.ok(pos('hand_'+landing.rear).y-elbowAtPlant.y>height*.11,'forearm rises by foot strike')
  pose(data,-.14)
  const elbow=pos('lowerarm_'+landing.rear)
  const forearm=pos('hand_'+landing.rear).sub(elbow)
  const bend=elbow.clone().sub(pos('upperarm_'+landing.rear)).angleTo(forearm)
  assert.ok(bend>1.25 && bend<1.8 && forearm.z<-.09*height,'wrist must trail a bent elbow')
  assert.ok(elbow.z>elbowAtPlant.z+.12*height,'elbow leads the throw')
  pose(data,-.10)
  assert.ok(pos('hand_'+landing.rear).z-pos('lowerarm_'+landing.rear).z<-.075*height,'early extension')
  const shoulderGap=()=>pos('upperarm_'+landing.lead).y-pos('upperarm_'+landing.rear).y
  const pitchOf=(end,start)=>{
    const delta=pos(end).sub(pos(start))
    return Math.atan2(delta.z,delta.y)
  }
  const follow=pose(data,.22)
  assert.ok(Math.abs(shoulderGap())<.09*height,'glove shoulder rises too far')
  assert.ok(Math.abs(pitchOf('spine_02','spine_01')-pitchOf('spine_01','pelvis'))<.39,'abrupt bend at waist')
  assert.ok(pos('Head').z-pos('pelvis').z>height*.235,'follow through over lead leg')
  assert.ok(follow.rearFoot.y>height*.48)
  const atRelease=pose(data,0)
  assert.ok(pos('upperarm_'+landing.lead).y-pos('lowerarm_'+landing.lead).y>.07*height,'glove elbow flares at release')
  close(atRelease.source,new T.Vector3(...worldPoint(data.points[0])))
  if(height===1.83) {
    assert.ok(atRelease.source.distanceTo(atRelease.socket)<.005)
    handed.push(snapshot())
  }
  const releasePose=snapshot()
  const sameSource=pose(data,-.63)
  pose(data,.3)
  close(pose(data,-.63).socket,sameSource.socket)
  const previous=new Map()
  for(let i=-120;i<=80;i++){
    const time=i/100, frame=pose(data,time)
    samples++
    for(const s of ['l','r']){
      const forearm=pos('hand_'+s).sub(pos('lowerarm_'+s))
      const palm=new T.Vector3(0,1,0).applyQuaternion(actor.bones.get('hand_'+s).getWorldQuaternion(new T.Quaternion()))
      assert.ok(forearm.angleTo(palm)<.36,'wrist folds away from forearm')
    }
    assert.equal(held.visible,time<0)
    if(time<0)anchorMax.ball=Math.max(anchorMax.ball,held.getWorldPosition(new T.Vector3()).distanceTo(frame.socket))
    if(time<-.4)close(pos('foot_'+frame.rear),support)
    if(time>=-.228)close(pos('foot_'+frame.lead),planted)
    close(frame.frontFoot,pos('foot_'+frame.lead))
    close(frame.rearFoot,pos('foot_'+frame.rear))
    if(i%10===0){
      if(time<=0 || time>=.76)assert.ok(Math.abs(soleGap(frame.rear))<.001)
      if(time>=-.228){
        const gap=Math.abs(soleGap(frame.lead))
        assert.ok(gap<.001)
        anchorMax.plant=Math.max(anchorMax.plant,gap)
      }
    }
    for(const entry of actor.rest){
      const b=entry.bone
      assert.ok(b.matrixWorld.elements.every(Number.isFinite))
      if(b.name!=='pelvis')close(b.position,entry.position)
      if(!/^(thigh|calf|foot|clavicle|upperarm|lowerarm|hand|spine|pelvis)/.test(b.name))continue
      const orientation=b.getWorldQuaternion(new T.Quaternion())
      const last=previous.get(b.name)
      if(last)assert.ok(last.angleTo(orientation)<.23,b.name+' angular discontinuity at '+time)
      previous.set(b.name,orientation)
    }
  }
  // Changing only the source cannot move the foot plant or stretch the arm.
  const far=pose(input(hand,height,point(hand,5,48,2)),0)
  close(far.frontFoot,atRelease.frontFoot)
  assert.ok(far.source.distanceTo(far.socket)>.037)
  pose(input(hand==='L'?'R':'L',height),-.46)
  const repeated=pose(data,0)
  close(repeated.socket,atRelease.socket)
  snapshot().forEach((v,i)=>close(v,releasePose[i]))
  assert.equal(JSON.stringify(data),original)
}
for(const [a,b] of [[0,0],[1,1],[2,3],[3,2],[4,5],[5,4]]){
  const v=handed[0][a].clone()
  v.x=-v.x
  close(v,handed[1][b],.002)
}
// AZ @ SD 823246, PA 45 P1. Check both anatomical sides using a
// mirrored fixture as well as the recorded left-handed release.
for(const side of ['L','R']){
  const data={...input(side,1.9304,point(side,1.36,54.95,5.7)),armAngleDeg:18.2}
  const foot=pose(data,-.228).frontFoot
  const captured=pose(data,0)
  close(captured.source,new T.Vector3(...worldPoint(data.points[0])))
  close(captured.socket,captured.source,.005)
  let previous, previousArm
  for(let i=-20;i<=20;i++){
    const f=pose(data,i/100)
    close(f.frontFoot,foot)
    const shoulder=pos('upperarm_'+f.rear), elbow=pos('lowerarm_'+f.rear)
    const arm=elbow.clone().sub(shoulder)
    const rotation=actor.bones.get('upperarm_'+f.rear).getWorldQuaternion(new T.Quaternion())
    if(i===-14)assert.ok(pos('hand_'+f.rear).z<elbow.z-.18,'low slot loses layback')
    if(previousArm && i<=0)assert.ok(rotation.angleTo(previousArm)<.23,'low slot arm snap at '+i)
    previousArm=rotation
    if(i>=-1 && i<=0){
      assert.ok(arm.x*(side==='L'?1:-1)>.19,'throwing elbow tucked inside shoulder')
      assert.ok(arm.y>-.05 && arm.angleTo(pos('hand_'+f.rear).sub(elbow))<1,'folded throwing arm')
    }
    if(previous)assert.ok(elbow.distanceTo(previous)<.08,'elbow jump at '+i)
    previous=elbow
  }
  pose(input(side,1.8288,point(side,1.19,55.29,6.64)),.12)
  close(pose(data,0).socket,captured.socket)
}
const highSlot=pose({...input('R',1.8288,point('R',1.19,55.29,6.64)),armAngleDeg:49.3},0)
close(highSlot.socket,highSlot.source,.005)
// PA 46 P1 and its mirror. Measure the wrist relative to the pelvis to
// isolate arm timing from the pitcher's travel down the mound.
for(const side of ['L','R']){
  const data={...input(side,1.9304,point(side,1.45,54.95,5.68)),armAngleDeg:18.4}
  const wrist=t=>{
    const {rear}=pose(data,t)
    return pos('hand_'+rear).sub(pos('pelvis'))
  }
  const speed=t=>wrist(t+.005).distanceTo(wrist(t-.005))/.01
  const release=speed(0)
  assert.ok(speed(-.04)>speed(-.08) && speed(-.02)>speed(-.04))
  assert.ok(release>speed(-.02) && release>speed(.02) && release>speed(.105))
  const f=pose(data,0)
  close(f.socket,f.source,.005)
}
// R2 and S1–S2. Numeric-only checks with the same fitted skeleton as the park.
{
  const {scoreboard}=await import(moduleUrl(base+'playResult'))
  const play={events:'double',home_score:3,away_score:1,outs_when_up:0,bases_before:[true,true,false],
    play_result:{home:4,away:1,outs:0,bases:[false,true,true],description:'Runner scores.'}}
  assert.equal(scoreboard(play,false).home,3)
  assert.equal(scoreboard(play,false).description,'')
  assert.equal(scoreboard(play,true).runs,1)
  assert.equal(scoreboard(play,true).status,'二、三壘有人')
  assert.equal(scoreboard({...play,events:null},true).after,false)
  assert.equal(scoreboard({...play,events:'walk'},true).title,'四壞球保送')
  assert.equal(scoreboard({...play,events:'strikeout',description:'called_strike'},true).title,'見逃三振')
  assert.equal(scoreboard({...play,play_result:null},true).bases,null)
  const defenseUrl=moduleUrl(base+'defense',{'./replayContract':contract})
  const {defensiveLineup,defensePose}=await import(defenseUrl)
  const {planHit,hitAt}=await import(moduleUrl(base+'battedFlight',{'./replayContract':contract}))
  const row={description:'hit_into_play',events:'field_out',des:'Jase Bowen lines out to second baseman Ketel Marte.',
    bb_type:'line_drive',launch_speed:75.9,launch_angle:10,spray_state:'official_feet',
    spray_x_ft:28.2,spray_y_ft:101.3,stand:'R',defense_ft:{4:[34.82,143.14]}}
  const path=planHit(row,[{x_ft:-.71,y_ft:17/12,z_ft:1.805}]).flight
  const players=defensiveLineup(row,path),runner=players.find(p=>p.pos===4)
  assert.equal(players.filter(p=>p.route).length,1)
  assert.ok(runner.route.reachable)
  const normal=defensiveLineup(row)[2]
  assert.ok(Math.abs(normal.x-34.82*.3048)<1e-6)
  assert.ok(defensiveLineup({...row,if_fielding_alignment:'Infield shade'})[2].x<normal.x)
  assert.equal(defensiveLineup({...row,events:'double'},null).some(p=>p.route),false)
  const geometry=moduleUrl(base+'parkGeometry',{'./replayContract':contract})
  const contact=moduleUrl(base+'parkContact',{'./replayContract':contract,'./parkGeometry':geometry})
  const diamondUrl=moduleUrl(base+'diamond',{'./replayContract':contract,'./defense':defenseUrl,'./parkContact':contact})
  const {createDefense}=await import(moduleUrl(base+'parkDefense',{
    '../../ballpark/runtime/plaza/personRig':moduleUrl(park+'personRig'),
    '../../ballpark/runtime/plaza/locomotion':moduleUrl(park+'locomotion'),
    '../../ballpark/runtime/plaza/playerMotion':moduleUrl(park+'playerMotion'),
    '../../ballpark/runtime/plaza/uniform':uniform,'../../ballpark/runtime/plaza/look':look,
    '../../ballpark/runtime/plaza/headwear':moduleUrl(park+'headwear'),
    './parkPitcher':moduleUrl(base+'parkPitcher'),'./pitchDelivery':deliveryModule,'./defense':defenseUrl,'./diamond':diamondUrl
  }))
  const root=new T.Group(),update=createDefense(scene,rig.thighSides,root)
  const lineup={players,team:'AZ',home:false,showCatcher:true}
  const second=root.getObjectByName('fielder-4')
  function at(t){
    update(lineup,hitAt(path,t,true))
    assert.ok(defensePose(runner,t).speed<=7.50001)
    root.updateMatrixWorld(true)
    return second.getObjectByName('hand_l').localToWorld(new T.Vector3(.06,.135,.015))
  }
  const mid=at(.52)
  for(let i=0;i<=65;i++)assert.ok(at(i/60).toArray().every(Number.isFinite))
  const gap=at(path.duration).distanceTo(new T.Vector3(...path.nodes.at(-1).xyz))
  console.log('Bowen glove-to-ball gap (m)',gap)
  assert.ok(gap<.045)
  close(at(.52),mid)
  // PA 49 P3: third out, to RF. Seek from after the catch back to contact.
  const fly=planHit({...row,stand:'L',des:'Dustin Harris flies out to right fielder Corbin Carroll.',
    bb_type:'fly_ball',launch_speed:80.7,launch_angle:32,spray_x_ft:118.6,spray_y_ft:276.9},
    [{x_ft:.364,y_ft:17/12,z_ft:2.032}]).flight
  const outfield={...lineup,players:defensiveLineup({stand:'L',defense_ft:{9:[129.03,260.83]}},fly)}
  assert.equal(fly.catchPosition,9)
  const rightFielder=outfield.players.find(p=>p.pos===9)
  const ready=defensePose(rightFielder,fly.duration-.45)
  const received=defensePose(rightFielder,fly.duration)
  assert.equal(ready.speed,0)
  assert.equal(ready.catching,0)
  assert.equal(received.catching,1)
  assert.equal(ready.x,received.x)
  assert.equal(ready.z,received.z)
  assert.ok(defensePose(rightFielder,.5).speed>0)
  assert.deepEqual(defensePose(rightFielder,fly.duration-.45),ready)
  console.log('RF arrival / catch seconds',.13+rightFielder.route.runSeconds,fly.duration)
  update(outfield,hitAt(fly,fly.duration+1,true))
  const rf=root.getObjectByName('fielder-9')
  const catchPoint=rf.getObjectByName('hand_l').localToWorld(new T.Vector3(.06,.135,.015))
  assert.ok(catchPoint.distanceTo(new T.Vector3(...fly.nodes.at(-1).xyz))<.045)
  update(outfield,hitAt(fly,0,true))
  assert.ok(Math.abs(rf.position.x-129.03*.3048)<1e-6)
  assert.equal(scoreboard({...row,play_result:{outs:3,bases:[false,false,false]}},true).status,'半局結束')
  const {buildPlay,samplePlay,runnerPose,jobPose,coveringPitcher}=await import(diamondUrl)
  const move=(start,end,out,order,...positions)=>({start,end,out,order,credits:positions.map((position,i)=>({
    position,type:!out?'f_fielded_ball':i===positions.length-1?'f_putout':'f_assist'}))})
  // A subsequent throw must use the same approach and early stop.
  const relay=buildPlay({events:'double_play',play_result:{movements:[move(0,1,true,1,9),move(1,1,true,2,9,3)]}},
    fly,fly.nodes.at(-1).xyz,outfield.players,fly.nodes[0].xyz)
  const waiting=jobPose(rightFielder,samplePlay(relay,fly.duration-.45))
  assert.deepEqual([waiting.x,waiting.z,waiting.speed],[ready.x,ready.z,0])
  // 823246 PA 2 P1. The spray chart extends beyond this generic park.
  const marte={...row,stand:'L',des:'Ketel Marte flies out sharply to center fielder Jase Bowen.',
    bb_type:'fly_ball',launch_speed:102.9,launch_angle:33,spray_x_ft:1,spray_y_ft:397.1,
    defense_ft:{8:[-2.98,330.84]},play_result:{movements:[move(0,1,true,2,8)]}}
  const plate=[{x_ft:-.1256,y_ft:17/12,z_ft:2.7535}]
  const {flight:deepFly,point:raw}=planHit(marte,plate)
  assert.equal(planHit({...marte,play_result:null},plate).flight.catchPosition,8)
  assert.equal(planHit({...marte,des:null},plate).flight.catchPosition,8)
  assert.equal(raw[2],-397.1*FT_TO_METRES)
  const cfTeam={...lineup,players:defensiveLineup(marte,deepFly)}
  const cf=cfTeam.players.find(p=>p.pos===8)
  assert.ok(cf.route.reachable && cf.route.distance>15)
  for(let t=0;t<=deepFly.duration;t+=1/60)assert.ok(defensePose(cf,t).speed<=7.50001)
  const deepGoal=deepFly.nodes.at(-1).xyz
  assert.ok(deepGoal[2]>-120 && deepGoal[2]<-115)
  update(cfTeam,hitAt(deepFly,deepFly.duration,true))
  const pocket=root.getObjectByName('fielder-8').getObjectByName('hand_l').localToWorld(new T.Vector3(.06,.135,.015))
  assert.ok(pocket.distanceTo(new T.Vector3(...deepGoal))<.045)
  function groundPlay(event,ev,angle,x,y,px,pz,movements,extra={}){
    const source={...row,events:event,des:'',bb_type:'ground_ball',launch_speed:ev,launch_angle:angle,
      spray_x_ft:x,spray_y_ft:y,play_result:{movements}}
    source.defense_ft={4:[38.44,143.92],5:[-55.67,104.12],6:[-27.03,145.59]}
    if(event==='grounded_into_double_play'){source.stand='L';source.if_fielding_alignment='Infield shade'}
    Object.assign(source,extra)
    const {flight,point}=planHit(source,[{x_ft:px,y_ft:17/12,z_ft:pz}])
    const team={...lineup,players:defensiveLineup(source,flight)}
    const plan=buildPlay(source,flight,point,team.players,flight.nodes[0].xyz)
    assert.ok(plan.keys.every((k,i)=>k.xyz.every(Number.isFinite)&&k.xyz[1]>=.03699&&(!i||k.t>=plan.keys[i-1].t)))
    assert.ok(plan.keys.some(k=>k.label==='反彈'))
    assert.ok(plan.finish>=plan.keys.at(-1).t)
    for(const j of plan.jobs){
      const p=j.pos===1?coveringPitcher:team.players.find(p=>p.pos===j.pos)
      const action=samplePlay(plan,j.arrive)
      const pose=jobPose(p,action)
      update(team,hitAt(flight,j.arrive,true),undefined,action)
      root.updateMatrixWorld(true)
      const glove=root.getObjectByName('fielder-'+j.pos).getObjectByName('hand_l').localToWorld(new T.Vector3(.06,.135,.015))
      const gap=glove.distanceTo(new T.Vector3(...j.goal))
      console.log(event,j.pos,j.arrive.toFixed(2),'glove',gap.toFixed(3),'m')
      assert.ok(gap<.045)
      assert.ok(pose.speed<=7.5001)
    }
    return plan
  }
  // PA 4 P3 and PA 53 P6: measure horizontal speed before the glove,
  // ignoring the same-time catch label and the subsequent throw.
  const arenado=groundPlay('field_out',71.4,-7,-86.8,96.4,-.8413,2.7539,[move(0,1,true,3,5,3)],
    {if_fielding_alignment:'Strategic',defense_ft:{3:[69.97,94.43],5:[-58.11,105.27]},bases_before:[true,false,false]})
  const tawa=groundPlay('single',100,0,35.2,150.8,.7932,2.505,[move(0,1,false,null,8),move(2,4,false)],
    {defense_ft:{8:[-2.98,330.84]},bases_before:[false,true,false]})
  // 823246 PA 19 P3 (bunt) and 824948 PA 28 P7 (high chopper).
  const buntPlay=groundPlay('sac_bunt',31.9,-51,2.4,59.6,-.3788,1.9307,[move(0,1,true,1,1,3),move(1,2,false)],
    {if_fielding_alignment:'Strategic',defense_ft:{3:[66.04,90.71]},bases_before:[true,false,false]})
  const chopper=groundPlay('single',81.5,-36,-76.7,97.6,-.4052,2.7921,[move(0,1,false,null,5)],
    {stand:'L',if_fielding_alignment:'Infield shade',defense_ft:{5:[-56.31,98.39]}})
  assert.deepEqual(buntPlay.jobs.map(j=>j.pos),[1,3])
  assert.equal(chopper.jobs[0].pos,5)
  assert.ok(chopper.keys.some(k=>k.label==='反彈' && k.xyz[1]>2))
  for(const plan of [buntPlay,chopper])assert.ok(plan.keys[1].t>plan.keys[0].t)
  assert.deepEqual(arenado.jobs.map(j=>j.pos),[5,3])
  assert.ok(arenado.jobs[0].arrive>1.3 && arenado.jobs[0].arrive<2)
  assert.equal(tawa.jobs[0].pos,8)
  assert.ok(-tawa.jobs[0].goal[2]>70 && tawa.jobs[0].arrive<5)
  for(const plan of [arenado,tawa]){
    const keys=plan.keys.slice(0,plan.keys.findIndex(k=>k.label==='接球'))
    assert.equal(keys.at(-1).t,plan.jobs[0].arrive)
    const peaks=keys.filter((k,i)=>k.xyz[1]>keys[i-1]?.xyz[1] && k.xyz[1]>keys[i+1]?.xyz[1])
    assert.ok(peaks.length>=2 && peaks[0].xyz[1]>peaks[1].xyz[1])
    for(let i=1;i<keys.length;i++){
      const a=keys[i-1],b=keys[i]
      const step=Math.hypot(b.xyz[0]-a.xyz[0],b.xyz[2]-a.xyz[2])
      assert.ok(b.t>a.t && step/(b.t-a.t)>10,'grounder stopped before pickup')
    }
    const mid=samplePlay(plan,1)
    samplePlay(plan,plan.duration)
    assert.deepEqual(samplePlay(plan,1),mid)
  }
  const force=groundPlay('force_out',89,5,-72.5,93.9,.455,2.267,[move(1,2,true,1,5,4),move(2,3,false),move(0,1,false)])
  assert.deepEqual(force.jobs.map(j=>j.pos),[5,4])
  const dp=groundPlay('grounded_into_double_play',105.3,1,3.3,150.2,-.3035,2.373,[move(1,2,true,1,6),move(0,1,true,2,6,3)])
  assert.deepEqual(dp.jobs.map(j=>j.pos),[6,6,3])
  assert.equal(samplePlay(dp,dp.jobs[1].arrive).label,'封殺')
  assert.equal(samplePlay(dp,dp.duration).review,1)
  assert.equal(runnerPose(dp.runs[1],dp.jobs[1].arrive+.4,false),undefined)
  assert.equal(runnerPose(dp.runs[1],-.2,false).speed,0)
  // 823248: one airborne appeal, a carry, a routine 4-3 and a 6-4-3.
  // Sample the fitted hands, not just the abstract ball keys.
  for(const [pa,ev,angle,x,y,px,pz,outs,expected] of [
    [20,98.5,9,31.8,141.4,.1134,1.9223,[move(0,1,true,2,4),move(1,1,true,3,4,3)],[4,3]],
    [10,64.9,12,-15,130.6,1.5736,2.0157,[move(1,2,true,1,6),move(0,1,true,2,6,3)],[6,6,3]],
    [36,86.1,-3,40.5,140.2,.5504,2.8731,[move(0,1,true,1,4,3)],[4,3]],
    [38,75.2,9,-68.6,128.1,.9311,1.6779,[move(1,2,true,2,6,4),move(0,1,true,3,4,3)],[6,4,3]]
  ]){
    const source={...row,des:'',events:pa===20?'double_play':pa===36?'field_out':'grounded_into_double_play',
      stand:pa===36?'L':'R',bb_type:pa===20?'line_drive':'ground_ball',bases_before:[pa!==36,pa===10,false],
      launch_speed:ev,launch_angle:angle,spray_x_ft:x,spray_y_ft:y,defense_ft:{3:[66.04,90.71],4:[34.82,143.14],6:[-27.6,145.9]},
      play_result:{movements:outs}}
    const {flight,point}=planHit(source,[{x_ft:px,y_ft:17/12,z_ft:pz}])
    const team={...lineup,players:defensiveLineup(source,flight)}
    const plan=buildPlay(source,flight,point,team.players,flight.nodes[0].xyz)
    assert.deepEqual(plan.jobs.map(j=>j.pos),expected)
    if(pa===20){
      assert.equal(flight.end,'catch')
      assert.equal(samplePlay(plan,flight.duration+.05).label,'接殺')
      assert.equal(samplePlay(plan,plan.jobs[1].arrive).label,'回壘出局')
      assert.equal(scoreboard(source,true,flight.catchLabel).title,'二壘接殺 · 雙殺')
      const missing={...source,play_result:{movements:[outs[0]]}}
      assert.equal(buildPlay(missing,flight,point,team.players,point).jobs.length,0)
    }
    for(const j of plan.jobs){
      const fielder=root.getObjectByName('fielder-'+j.pos)
      const glove=()=>fielder.getObjectByName('hand_l').localToWorld(new T.Vector3(.06,.135,.015))
      const hand=()=>fielder.getObjectByName('hand_r').localToWorld(new T.Vector3(-.059,.116,.027))
      function frame(t){
        const action=samplePlay(plan,t)
        const held=update(team,hitAt(flight,t,true),undefined,action)
        if(action.holder){
          assert.equal(action.holder.pos,j.pos)
          close(held,action.holder.right?hand():glove())
          close(held,new T.Vector3(...action.ball),.02)
        }
        return action
      }
      const start=j.carry?j.from:j.arrive
      for(let t=start;t<j.until;t+=1/60)assert.ok(frame(t).holder)
      if(j.throwTo){
        const exchange=plan.keys.find(k=>k.label==='換手' && k.t>=j.arrive).t
        assert.ok(frame(exchange).holder.right)
        close(hand(),glove(),.01)
        frame(j.until-.13)
        const cock=hand(),front=new T.Vector3(...j.throwTo).sub(fielder.position).normalize()
        assert.ok(cock.y>1.6 && cock.clone().sub(fielder.position).dot(front)<0)
        const released=frame(j.until)
        assert.equal(released.holder,undefined)
        close(hand(),new T.Vector3(...released.ball),.01)
        assert.ok(hand().sub(fielder.position).dot(front)>.4)
        frame(j.until+.2)
        assert.ok(hand().y<1.4)
      }
      frame(j.arrive)
      close(glove(),new T.Vector3(...j.goal),.02)
      if(j.bag)close(fielder.position,new T.Vector3(...j.bag),.01)
    }
  }
  const walk=buildPlay({description:'ball',events:'walk',bases_before:[true,false,false],
    play_result:{movements:[move(0,1,false),move(1,2,false)]}},null,null,players,[.4,.7,-.43])
  assert.equal(walk.call,'壞球')
  assert.deepEqual(walk.runs.map(r=>r.end),[1,2])
  assert.equal(samplePlay(walk,-.01).running,false)
  assert.equal(samplePlay(walk,.5).running,true)
  assert.equal(samplePlay(dp,-.1).ball,undefined)
  const before=samplePlay(dp,1.23)
  samplePlay(dp,dp.duration)
  assert.deepEqual(samplePlay(dp,1.23),before)
  const double={...row,events:'double',des:'',launch_speed:94.4,launch_angle:9,spray_x_ft:-78.4,spray_y_ft:84.3,
    play_result:{movements:[move(1,3,false),move(2,4,false),move(0,2,false,null,7)]}}
  const report=planHit(double,[{x_ft:0,y_ft:17/12,z_ft:2.3}])
  const advance=buildPlay(double,report.flight,report.point,players,[0,.8,0])
  assert.deepEqual(advance.runs.map(r=>r.end),[2,3,4])
  assert.equal(samplePlay(advance,advance.duration).label,'得分')
  assert.equal(runnerPose(advance.runs[0],-.2,false),undefined)
  assert.ok(Math.abs(runnerPose(advance.runs[0],advance.finish,false).z+38.795)<.01)
  const take=buildPlay({description:'called_strike',events:'strikeout',bases_before:[true,false,false]},null,null,players,[0,.7,-.43])
  update(lineup,undefined,undefined,samplePlay(take,.43))
  assert.ok(root.getObjectByName('plate-umpire').visible)
  assert.ok(root.getObjectByName('runner-1').visible)
  assert.ok(!root.getObjectByName('runner-0').visible)
  assert.equal(samplePlay(take,.43).call,1)
  const wallPath={...path,end:'ground',direction:[0,-1],nodes:[{t:2,xyz:[0,.21,-119]},{t:2.05,xyz:[0,.037,-119.8]}],duration:2.05}
  const wall=buildPlay({events:'double'},wallPath,[0,0,-121],players,[0,.8,0])
  assert.equal(wall.wall,'撞牆反彈')
  assert.ok(wall.keys.at(-1).xyz[2]>-119)
  const shortField={name:'test',radii:Array(361).fill(104)}
  const shortWall=buildPlay({events:'double'},{...wallPath,venue:shortField,
    nodes:[{t:2,xyz:[0,.21,-103]},{t:2.05,xyz:[0,.037,-103.8]}]},[0,0,-105],players,[0,.8,0])
  assert.equal(shortWall.wall,'撞牆反彈')
  assert.ok(shortWall.keys.every(k=>k.xyz[2]>=-104))
  const homer=buildPlay({events:'home_run'},wallPath,[0,0,-121],players,[0,.8,0])
  assert.equal(homer.wall,'撞牆反彈')
  assert.match(homer.difference,/保留官方全壘打/)
  assert.equal(homer.jobs.length,0)
  const deep={...row,events:'home_run',des:'',bb_type:'fly_ball',launch_speed:105.9,launch_angle:24,spray_x_ft:72.7,spray_y_ft:416.5}
  const {flight:hr,point:deepPoint}=planHit(deep,[{x_ft:-.674,y_ft:17/12,z_ft:3.537}])
  const lap=buildPlay({...deep,play_result:{movements:[move(0,4,false)]}},hr,deepPoint,players,hr.nodes[0].xyz)
  assert.equal(lap.wall,'越牆 · 全壘打')
  assert.equal(lap.runs[0].end,4)
  assert.ok(lap.duration>hr.duration)
  update({...lineup,showCatcher:false})
  assert.equal(root.getObjectByName('fielder-2').visible,false)
  update()
  assert.equal(root.getObjectByName('estimated-defense').visible,false)
  disposeObjects(root)
}
// Batting checks, metres and seconds. No renderer or DOM.
const batterPos=name=>batter.bones.get(name).getWorldPosition(new T.Vector3())
let swingSamples=0
// AZ @ SD PA 19 P2/P3 and PA 30 P2. The contact reference stays in field coordinates.
for(const [stand,description,x_ft,z_ft] of [
  ['R','hit_into_play',-.33108,1.8232],['R','foul_bunt',-.88027,3.2731],
  ['L','foul_bunt',.83972,2.92388],['L','hit_into_play',.33108,1.8232],['L','missed_bunt',0,3]
]){
  const motion=replayMotionFrame(2/3,.4,description,null,0,{events:description==='hit_into_play'?'sac_bunt':null})
  assert.equal(motion.batterAction,'bunt')
  const end={x_ft,y_ft:17/12,z_ft,progress:1,time_seconds:.4}
  const data={...input('R',1.83),stand,batterHeightM:1.83,points:[end],motion,batting:{enabled:true,stride:true,trace:true}}
  const ready=batting.pose(data,-.85),contact=batting.pose(data,0)
  const plate=new T.Vector3(...worldPoint(end))
  const span=T.MathUtils.clamp(plate.clone().sub(contact.centre).dot(contact.axis),0,.735)
  const gap=plate.distanceTo(contact.centre.clone().addScaledVector(contact.axis,span))
  let grip=0,step=0,last=ready
  for(let i=-84;i<=64;i++){
    const f=batting.pose(data,i/100)
    step=Math.max(step,f.barrel.distanceTo(last.barrel))
    last=f
    for(const s of ['l','r']){
      const {hand,socket}=batting.arms[s]
      const anchor=hand.localToWorld(socket.clone())
      const along=anchor.clone().sub(f.centre).dot(f.axis)
      close(socket,new T.Vector3(s==='l'?.035:-.035,.086,0))
      close(anchor,batting.bat.localToWorld(new T.Vector3(0,along,0)),.003)
      grip=Math.max(grip,anchor.distanceTo(f.centre.clone().addScaledVector(f.axis,along)))
      if(!i)assert.ok(Math.abs(along-(s===f.lead?-.045:.309))<.01)
    }
  }
  assert.ok(grip<.003 && step<.07,'bunt hands stay on the bat without a barrel jump')
  anchorMax.bunt=Math.max(anchorMax.bunt,grip)
  checkBatterSoles()
  assert.ok(Math.abs(contact.axis.y)<.12 && Math.abs(contact.axis.x)>.95)
  assert.ok(description==='missed_bunt'?gap>.09:gap<.055,'bunt plate gap '+gap)
  close(ready.front,contact.front)
  assert.ok(contact.axis.angleTo(batting.pose(data,.12).axis)<.08)
  close(batting.pose(data,0).barrel,contact.barrel)
  batting.update(data)
  assert.equal(batting.path.visible,false)
}
assert.equal(replayMotionFrame(.5,.4,'hit_into_play',null,0,{events:'sac_fly'}).batterAction,'swing')
assert.equal(replayMotionFrame(.5,.4,'ball',null,0,{events:'sac_bunt'}).batterAction,'take')
const outcomes={called_strike:'take',ball:'take',swinging_strike:'miss',swinging_strike_blocked:'miss',
  foul:'contact',foul_tip:'contact',hit_into_play:'contact',foul_bunt:'contact',missed_bunt:'miss',bunt_foul_tip:'contact',other:'unknown'}
for(const [description,result] of Object.entries(outcomes)){
  assert.equal(replayMotionFrame(.5,.4,description,null).swingResult,result)
}
for(const stand of ['R','L'])for(const height of sampleHeights)for(const stride of [false,true]){
  for(const [description,result] of [['hit_into_play','contact'],['swinging_strike','miss'],['ball','take'],['other','unknown']]){
    const sign=stand==='R'?1:-1
    const pitch=input(stride?'L':'R',1.83)
    const end={x_ft:sign*(stride ? .47 : 0),y_ft:17/12,z_ft:stride?2.38:2.97,time_seconds:.4,progress:1}
    const data={...pitch,stand,batterHeightM:height,points:[pitch.points[0],end],selectedKey:description,
      motion:replayMotionFrame(2/3,.4,description,45),
      batting:{enabled:true,trace:true,stride,attackAngle:stride?16:null,tilt:stride?34:null}}
    const original=JSON.stringify(data)
    const ready=batting.pose(data,-.85)
    const toe=()=>batterPos('ball_'+ready.rear).sub(batterPos('foot_'+ready.rear))
    const flat=toe()
    assert.equal(ready.lead,stand==='R'?'l':'r')
    const load=batting.pose(data,-.32)
    if(stride&&result!=='unknown')assert.ok(load.front.y>ready.front.y+.08)
    else close(load.front,ready.front)
    const plant=batting.pose(data,-.15)
    const hit=batting.pose(data,0)
    const plate=new T.Vector3(...worldPoint(end))
    const span=plate.clone().sub(hit.centre).dot(hit.axis)
    const separation=plate.distanceTo(hit.centre.clone().addScaledVector(hit.axis,Math.min(.735,span)))
    if(result==='contact')assert.ok(separation<.11,'sample plate reference '+separation)
    if(result==='miss')assert.ok(separation>.07,'sample whiff '+separation)
    if(result==='take'||result==='unknown')assert.ok(hit.axis.y>.7)
    const previous=new Map()
    for(let i=-85;i<=70;i++){
      const t=i/100, f=batting.pose(data,t)
      swingSamples++
      if(i===70){
        if(result==='take'||result==='unknown')close(toe(),flat)
        else assert.ok(toe().y<flat.y-.03,'swing should finish with heel raised')
      }
      if(i>=-15)close(f.front,plant.front)
      if(i===-85 || i===0 || i===70)checkBatterSoles()
      if(result==='unknown')close(f.barrel,ready.barrel)
      if(result==='take')assert.ok(f.axis.y>.7)
      close(batterPos('foot_'+f.lead),f.front)
      close(batterPos('foot_'+f.rear),f.back)
      close(batting.bat.localToWorld(new T.Vector3(0,.735,0)),f.barrel)
      for(const s of ['l','r']){
        const {hand,elbow,socket}=batting.arms[s]
        const anchor=hand.localToWorld(socket.clone())
        const grip=batting.bat.localToWorld(new T.Vector3(0,s===f.lead?-.045:.045,0))
        close(anchor,f.centre.clone().addScaledVector(f.axis,s===f.lead?-.045:.045),.002)
        close(grip,f.centre.clone().addScaledVector(f.axis,s===f.lead?-.045:.045))
        anchorMax.bat=Math.max(anchorMax.bat,anchor.distanceTo(grip))
        const forearm=batterPos(hand.name).sub(batterPos(elbow.name))
        const direction=new T.Vector3(0,1,0).applyQuaternion(hand.getWorldQuaternion(new T.Quaternion()))
        assert.ok(forearm.angleTo(direction)<.72)
        for(const joint of ['hand','lowerarm','upperarm','thigh','calf','foot']){
          const name=joint+'_'+s
          const rot=batter.bones.get(name).getWorldQuaternion(new T.Quaternion())
          if(previous.has(name))assert.ok(previous.get(name).angleTo(rot)<.96,name+' jump at '+t)
          previous.set(name,rot)
        }
      }
    }
    batting.update(data)
    assert.equal(batting.path.visible,result==='contact'||result==='miss')
    if(batting.path.visible){
      const points=batting.path.geometry.getAttribute('position')
      close(batting.path.localToWorld(new T.Vector3().fromBufferAttribute(points,28)),hit.barrel)
    }
    close(batting.pose(data,0).barrel,hit.barrel)
    assert.equal(JSON.stringify(data),original)
    batting.update({...data,batting:{...data.batting,enabled:false}})
    assert.equal(batting.path.visible,false)
    close(batting.bat.localToWorld(new T.Vector3(0,.735,0)),ready.barrel)
  }
}
console.log('Ballpark art A5 max gaps in metres',anchorMax)
assert.ok(anchorMax.ball<1e-5 && anchorMax.plant<.001 && anchorMax.bat<.002)
console.log('In game J1–K3:',swingSamples,'batter poses, step and no-step, contact/miss/take/unknown.')
assert.equal(replayMotionFrame(DELIVERY_LEAD_SECONDS/(DELIVERY_LEAD_SECONDS+.4+.8),.4,'ball',45).timeSeconds,0)
// Rates change wall time only. At release the same frame can contain both rates.
const duration=2.4
const motionAt=p=>replayMotionFrame(p,.4,'ball',45)
for(const windup of [.25,.5,.75,1,1.25,1.5,2]){
  for(const speed of [.25,.5,1,2]){
    const releaseAt=DELIVERY_LEAD_SECONDS/windup
    const position=t=>deliveryProgress(0,t,duration,windup,speed)
    assert.equal(motionAt(position(releaseAt)).timeSeconds,0)
    assert.ok(Math.abs(motionAt(position(releaseAt+.2/speed)).ballProgress-.5)<1e-8)
    assert.equal(motionAt(position(releaseAt+.4/speed)).phase,'plate')
    assert.equal(position(releaseAt+2/speed),1)
    const mid=position(releaseAt*.6)
    assert.equal(deliveryProgress(mid,0,duration,2,speed),mid)
    assert.ok(Math.abs(deliveryProgress(mid,.24,duration,2,speed)-.5)<1e-8)
    const after=position(releaseAt+.1/speed)
    assert.ok(Math.abs(motionAt(deliveryProgress(after,.1/speed,duration,2,speed)).ballProgress-.5)<1e-8)
  }
}
// In game L1–L2. Reconcile the two actors, the rendered ball sample and
// the source clock across non-round flight durations and arbitrary seeks.
const {replayPath,seekReplay,switchReplayMode,replayStops,sampleReplay,nextPlayablePitch}=await import(contract)
const makeRow=(pitch,flight=.41327)=>({
  game_pk:12,pitcher:13,at_bat_number:14,pitch_number:pitch,trajectory_status:'supported',
  trajectory_points:[0,.23,.81,1].map(progress=>({
    progress,time_seconds:+(flight*progress).toFixed(5),x_ft:-1.85*(1-progress),
    y_ft:54.3*(1-progress)+17/12*progress,z_ft:6.1-3.18*progress
  }))
})
const first=makeRow(1), second=makeRow(2), third=makeRow(3)
second.trajectory_points[1].x_ft=null
const fourth={...makeRow(4),at_bat_number:15}
const sequence=[first,second,third,fourth]
assert.equal(nextPlayablePitch(sequence,first,'pitch',false),null)
assert.equal(nextPlayablePitch(sequence,first,'pitch',true),third)
assert.equal(nextPlayablePitch(sequence,first,'pa',false),third)
assert.equal(nextPlayablePitch(sequence,third,'pa',true),null)
assert.equal(nextPlayablePitch(sequence,third,'game',false),fourth)
for(const field of ['game_pk','pitcher'])assert.equal(nextPlayablePitch([first,{...third,[field]:77}],first,'game',false),null)
assert.equal(replayPath(second).length,0)
for(const bad of [null,[],[first.trajectory_points[0]],first.trajectory_points.slice(1),first.trajectory_points.slice(0,-1)]){
  assert.equal(replayPath({trajectory_points:bad}).length,0)
}
for(const [key,value] of [['x_ft',''],['progress',0],['time_seconds',-1],['time_seconds',.22],['z_ft',Infinity]]){
  const row=makeRow(5)
  row.trajectory_points[1][key]=value
  assert.equal(replayPath(row).length,0)
}
for(const flight of [.31781,.41327,.52613]){
  const row=makeRow(1,flight)
  const original=JSON.stringify(row)
  const points=replayPath(row)
  assert.equal(points.length,4)
  const stops=replayStops(flight,true,true,true)
  assert.deepEqual(stops.map(stop=>stop.time),stops.map(stop=>stop.time).sort((a,b)=>a-b))
  assert.deepEqual(replayStops(flight,false,false,false).map(stop=>stop.time),[0,flight])
  for(const fraction of [.01,.23,.46,.81,.995]){
    const t=switchReplayMode(fraction,flight,true)
    assert.ok(Math.abs(switchReplayMode(t,flight,false)-fraction)<1e-8)
    const frame=replayMotionFrame(t,flight,'hit_into_play',0)
    assert.ok(Math.abs(sampleReplay(points,frame.ballProgress).time_seconds-frame.timeSeconds)<.00001)
  }
  for(const hand of ['L','R'])for(const stand of ['L','R']){
    const frames=new Map()
    for(const seconds of [-1.2,-.13,0,.17,flight,flight+.58,flight+.8,flight,.17,0,-.13,-1.2]){
      const motion=replayMotionFrame(seekReplay(seconds,flight),flight,'hit_into_play',40)
      const data={...input(hand,1.83),stand,points,motion,batterHeightM:1.83,batting:{enabled:true,stride:true,trace:false}}
      const pitcher=pose(data,motion.timeSeconds)
      batting.update(data)
      const barrel=batting.bat.localToWorld(new T.Vector3(0,.735,0))
      const ball=new T.Vector3(...worldPoint(sampleReplay(points,motion.ballProgress)))
      assert.equal(held.visible,seconds<0)
      if(seconds===0){close(ball,pitcher.source);assert.equal(motion.phase,'release')}
      if(seconds===flight){
        assert.equal(motion.batterSeconds,0)
        close(ball,new T.Vector3(...worldPoint(points.at(-1))))
        close(barrel,batting.pose(data,0).barrel)
      }
      if(frames.has(seconds)){
        const last=frames.get(seconds)
        close(last.socket,pitcher.socket)
        close(last.barrel,barrel)
        close(last.ball,ball)
      }
      frames.set(seconds,{socket:pitcher.socket,barrel,ball})
    }
  }
  assert.equal(JSON.stringify(row),original)
}
console.log('In game L1–L2 source checks passed: 3 flights, 4 handedness pairings, seek, mode conversion, path fallback, sequence boundaries.')
const holder=new T.Group()
holder.add(scene,actor.root,batter.root)
disposeObjects(holder)
console.log('Park G–I numeric source checks passed:',samples,'poses, both hands, 3 heights. No visual acceptance.')
