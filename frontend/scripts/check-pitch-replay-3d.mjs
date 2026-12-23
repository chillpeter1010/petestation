// Numeric/source checks only. Never creates a renderer, browser, DOM or screenshot.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
const read=path=>fs.readFileSync(new URL(`../${path}`,import.meta.url),'utf8')
const moduleUrl=source=>'data:text/javascript;base64,'+Buffer.from(ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ES2022,target:ts.ScriptTarget.ES2022}}).outputText).toString('base64')
const contractUrl=moduleUrl(read('components/charts/replay3d/replayContract.ts'))
const contract=await import(contractUrl)
const stadiumSource=read('components/charts/replay3d/stadium.ts').replace("'vue'","'"+import.meta.resolve('vue')+"'")
const {findStadiumPitch,createStadium,gameOrder,nextInGame}=await import(moduleUrl(stadiumSource))
const order=gameOrder({teams:[{pitchers:[{pitcher_id:10},{pitcher_id:20}]}],
  plays:[{pitcher_id:10,at_bat_number:4},{pitcher_id:20,at_bat_number:3},{pitcher_id:10,at_bat_number:2},{pitcher_id:10,at_bat_number:1}]})
const opener={game_pk:52,pitcher:10,at_bat_number:1}
const secondPA={...opener,at_bat_number:2}
assert.equal(nextInGame(order,[secondPA],opener,()=>true),secondPA)
const swap=nextInGame(order,[secondPA],opener,()=>false)
assert.deepEqual(swap,{game_pk:52,pitcher:20,at_bat_number:3})
assert.equal(nextInGame(order,[],swap,()=>true).pitcher,10)
assert.equal(nextInGame(order,[],{...opener,at_bat_number:4},()=>true),null)
const visit=createStadium()
assert.equal(visit.view,'broadcast')
assert.equal(visit.drawer,null)
visit.toggle('board')
visit.toggle('roster')
assert.equal(visit.drawer,'roster')
visit.toggle('roster')
assert.equal(visit.drawer,null)
const selected={game:824948,pitcher:814490,pa:28}
const pitch={game_pk:824948,pitcher:814490,at_bat_number:28,pitch_number:1}
const sequence=[{...pitch,game_pk:11},{...pitch,pitcher:11},{...pitch,at_bat_number:27},pitch,{...pitch,pitch_number:6}]
assert.equal(findStadiumPitch(sequence,selected),pitch)
const returning={...pitch,at_bat_number:45,pitch_number:1}
const returnPA={...selected,pa:45}
const nextInning=[...sequence,returning,{...returning,pitch_number:2}]
assert.equal(findStadiumPitch(nextInning,returnPA,()=>true),returning)
assert.equal(findStadiumPitch(nextInning,returnPA,r=>r.pitch_number>1),nextInning.at(-1))
assert.equal(findStadiumPitch(nextInning,returnPA,()=>false),undefined)
assert.equal(contract.replayMotionFrame(0,.4,'ball',null).timeSeconds,-contract.DELIVERY_LEAD_SECONDS)
assert.equal(findStadiumPitch(sequence,{...selected,pitch:6}),sequence.at(-1))
assert.equal(findStadiumPitch(sequence,{...selected,pa:4}),undefined)
assert.equal(findStadiumPitch(sequence,{...selected,pitch:4}),undefined)
assert.ok(contract.REPLAY_CAMERAS.first.position[0]>0 && contract.REPLAY_CAMERAS.third.position[0]<0)
assert.ok(contract.REPLAY_CAMERAS.outfield.position[2]<contract.REPLAY_CAMERAS.pitcher.position[2])
assert.ok(read('components/ballpark/stadium.css').includes('.stadium-watch'))
console.log('Stadium source checks passed for visit isolation, drawer state, pitch identity and seat directions.')
const geometryUrl=moduleUrl(read('components/charts/replay3d/parkGeometry.ts').replace("'./replayContract'",JSON.stringify(contractUrl)))
const worldUrl=moduleUrl(read('components/charts/replay3d/buildReplayWorld.ts').replace("'./parkGeometry'",JSON.stringify(geometryUrl)).replace("'three'",`'${import.meta.resolve('three')}'`).replace("'./replayContract'",`'${contractUrl}'`))
const {buildReplayWorld}=await import(worldUrl)
const {FT_TO_METRES:FT,PLATE_FRONT_Y_FT,RUBBER_Y_FT,worldPoint,sampleReplay,REPLAY_CAMERAS}=contract
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-6,`${a} != ${b}`)
assert.deepEqual(worldPoint({x_ft:1,y_ft:2,z_ft:3}),[FT,3*FT,-2*FT])
near(Math.hypot(...worldPoint({x_ft:0,y_ft:RUBBER_Y_FT,z_ft:0})),18.4404)
const points=[{progress:0,time_seconds:0,x_ft:-1.8,y_ft:54.2,z_ft:6.1},{progress:.25,time_seconds:.1,x_ft:-1.2,y_ft:40,z_ft:5},{progress:1,time_seconds:.4,x_ft:.3,y_ft:PLATE_FRONT_Y_FT,z_ft:2.2}]
const before=JSON.stringify(points),half=sampleReplay(points,.5)
near(half.y_ft,40+(PLATE_FRONT_Y_FT-40)/3)
assert.deepEqual(sampleReplay(points,-1),points[0]);assert.deepEqual(sampleReplay(points,2),points[2]);assert.equal(sampleReplay([],0),null)
const world=buildReplayWorld(),heatmap=[{id:'centre',bounds:[0,0,1,1],color:'#ff142d',opacity:.8}]
const input={selectedKey:'selected-pitch',points,progress:0,color:'#f5a623',paths:[{key:'other-pitch',label:'other',color:'#00aaff',points}],zoneBottom:1.5,zoneTop:3.5,stand:'R',heatmap}
world.update(input)
{
  const {parseVenue,fenceGap}=contract
  assert.equal(parseVenue({state:'generic',radii_ft:[]}),undefined)
  assert.equal(parseVenue({name:'bad',state:'estimated',radii_ft:Array(361).fill(null)}),undefined)
  const radii_ft=Array.from({length:361},(_,i)=>395-65*((i-180)/180)**2+i/90)
  const venue=parseVenue({state:'estimated',name:'test',radii_ft})
  const wall=world.field.getObjectByName('padded-wall')
  function checkBoard(){
    const frame=world.field.getObjectByName('batters-eye')
    const {width,height,depth}=frame.geometry.parameters
    const pos=wall.geometry.attributes.position
    let deepestZ=Infinity
    for(let i=0;i<pos.count;i+=3){
      if(Math.abs(pos.getX(i))<=width/2)deepestZ=Math.min(deepestZ,pos.getZ(i)+wall.position.z)
    }
    const gap=deepestZ-(frame.position.z+depth/2+.02)
    assert.ok(gap>.45 && gap<4,`display should sit behind the centre field wall, gap=${gap}`)
    const posts=world.field.children.filter(o=>o.name==='board-post')
    assert.equal(posts.length,2)
    for(const post of posts){
      near(post.position.z,frame.position.z)
      near(post.position.y+post.scale.y/2,frame.position.y-height/2)
    }
  }
  checkBoard()
  world.update({...input,venue})
  checkBoard()
  const geometry=wall.geometry,pos=geometry.attributes.position
  for(let i=0;i<=360;i++){
    const j=(540-i)*3,x=pos.getX(j),z=pos.getZ(j)+wall.position.z
    assert.ok(Math.abs(Math.hypot(x,z)-radii_ft[i]*FT)<.00002)
    assert.ok(Math.abs(fenceGap(venue,x,z))<.00003)
  }
  world.update({...input,venue,progress:.75})
  assert.equal(geometry,wall.geometry)
  const heights_ft=Array.from({length:91},(_,i)=>i<37?37.31:8)
  const sample={name:'stepped',state:'sampled',radii_ft,heights_ft}
  assert.equal(parseVenue({...sample,heights_ft:heights_ft.slice(1)}),undefined)
  assert.equal(parseVenue({...sample,heights_ft:[NaN,...heights_ft.slice(1)]}),undefined)
  const stepped=parseVenue(sample)
  near(contract.fenceHeight(stepped,-34.01),37.31*FT)
  near(contract.fenceHeight(stepped,-33.99),8*FT)
  near(contract.fenceHeight(stepped,-360),3.4)
  world.update({...input,venue:stepped})
  checkBoard()
  const surface=wall.geometry.attributes.position
  const cap=world.field.getObjectByName('wall-cap').geometry.attributes.position
  const track=world.field.getObjectByName('warning-track').geometry.attributes.position
  const stands=world.field.getObjectByName('concourse').geometry.attributes.position
  const anchors=new Set()
  for(let i=0;i<surface.count/3;i++){
    const x=surface.getX(3*i),z=surface.getZ(3*i),h=surface.getY(3*i+1)
    near(track.getX(2*i+1),x)
    near(track.getZ(2*i+1),z)
    near(stands.getY(8*i),h)
    near(cap.getY(3*i+1),h+.08)
    const angle=Math.atan2(x,-z-wall.position.z)*180/Math.PI
    const degree=Math.round(angle)
    if(Math.abs(angle-degree)<.0001 && Math.abs(degree)<=45){
      near(h,heights_ft[degree+45]*FT)
      anchors.add(degree)
    }
  }
  assert.equal(anchors.size,91)
  world.update(input)
  assert.equal(wall.geometry.attributes.position.count,129*3)
  assert.notEqual(geometry,wall.geometry)
  checkBoard()
  near(fenceGap(undefined,0,-120),0)
}
assert.deepEqual(world.release.position.toArray(),worldPoint(points[0]))
assert.deepEqual(world.ball.position.toArray(),worldPoint(points[0]))
assert.deepEqual(world.candidates.filter(item=>item.isLine).map(item=>item.userData.pitchKey),['other-pitch','selected-pitch'])
const dots=world.candidates.filter(item=>item.name==='pitch-location')
assert.deepEqual(dots.map(item=>item.userData.pitchKey),['other-pitch'])
assert.deepEqual(dots[0].position.toArray(),worldPoint(points.at(-1)))
assert.equal(world.field.getObjectByName('stepped-seating').isInstancedMesh,true)
assert.ok(REPLAY_CAMERAS.broadcast.position[2] < -RUBBER_Y_FT*FT)
near(world.field.getObjectByName('pitching-rubber').position.z,-RUBBER_Y_FT*FT)
assert.equal(world.field.getObjectByName('mound').geometry.type,'LatheGeometry','mound must be one continuous slope')
assert.equal(world.field.children.filter(o=>o.name==='dirt').length,1,'no second flat dirt disc under mound')
assert.notEqual(world.release.position.z,world.field.getObjectByName('pitching-rubber').position.z)
const frame=world.zone.getObjectByName('true-zone-17-inch').geometry.getAttribute('position')
near(Math.abs(frame.getX(1)-frame.getX(0)),17/12*FT)
near(frame.getY(2)-frame.getY(0),2*FT)
for(const side of [-1,1]){
  const box=world.field.getObjectByName(`batter-box-${side}`).geometry.getAttribute('position')
  near(Math.abs(box.getX(1)-box.getX(0)),4*FT);near(Math.abs(box.getZ(2)-box.getZ(1)),6*FT)
}
const geometry=world.pitches.getObjectByName('selected-source-path').geometry
const marker=world.pitches.getObjectByName('selected-pitch-location')
assert.equal(marker.visible,false)
assert.ok(!world.candidates.includes(marker))
world.update({...input,progress:1,action:{t:.65,ball:[.08,.72,.97],plan:{keys:[{t:.04}],call:'好球'}}})
assert.equal(marker.visible,true)
assert.equal(marker.userData.pitchKey,input.selectedKey)
assert.deepEqual(marker.position.toArray(),worldPoint(points.at(-1)))
assert.notDeepEqual(marker.position.toArray(),world.ball.position.toArray())
assert.equal(marker.material.color.getHexString(),'f5a623')
assert.ok(world.candidates.includes(marker))
world.update({...input,progress:.995})
assert.equal(marker.visible,false)
assert.ok(!world.candidates.includes(marker))
world.update({...input,batterHeightM:2.0066})
near(world.root.getObjectByName('generic-height-guide-not-player-model').scale.y*1.65,2.0066)
world.update({...input,batterHeightM:null})
near(world.root.getObjectByName('generic-height-guide-not-player-model').scale.y*1.65,1.65)
for(let i=0;i<100;i++)world.update({...input,progress:i/99})
assert.equal(world.pitches.getObjectByName('selected-source-path').geometry,geometry,'timeline must not rebuild static paths every frame')
assert.equal(world.candidates.filter(item=>item===marker).length,1)
let released=0
for(const resource of [geometry,marker.geometry])resource.addEventListener('dispose',()=>released++)
world.update({...input,selectedKey:'next-pitch',paths:[...input.paths,{key:input.selectedKey,color:input.color,points}]})
assert.equal(released,2)
assert.ok(!world.candidates.includes(marker))
assert.equal(world.pitches.getObjectByName('selected-pitch-location').visible,false)
assert.equal(world.candidates.filter(o=>o.name==='pitch-location' && o.userData.pitchKey===input.selectedKey).length,1)
world.update({...input,points:[],progress:1})
assert.equal(world.pitches.getObjectByName('selected-pitch-location'),undefined)
world.update({...input,stand:'L',progress:1})
assert.deepEqual(world.release.position.toArray(),worldPoint(points[0]));assert.deepEqual(world.ball.position.toArray(),worldPoint(points[2]))
world.update({...input,motion:contract.replayMotionFrame(0,.4,'called_strike',55),progress:0})
assert.equal(world.ball.visible,false,'during pre-pitch the actor-held ball owns presentation')
world.update({...input,motion:contract.replayMotionFrame(1.2/2.4,.4,'called_strike',55),progress:0})
assert.equal(world.ball.visible,true);assert.deepEqual(world.ball.position.toArray(),worldPoint(points[0]))
assert.equal(JSON.stringify(points),before,'rendering must not modify source coordinates/times')
for(const preset of Object.values(REPLAY_CAMERAS)){assert.ok(preset.position[1]>0);assert.ok(preset.target[1]>0)}
const source=read('components/charts/replay3d/battedFlight.ts').replace("'./replayContract'","'"+contractUrl+"'")
const {planHit,hitAt,chasePose,hitPlaybackSeconds}=await import(moduleUrl(source))
const hitRow={description:'hit_into_play',launch_speed:98,launch_angle:27,bb_type:'fly_ball',
  spray_state:'official_feet',spray_x_ft:-105,spray_y_ft:330,hit_distance_sc:200}
const plan=planHit(hitRow,points),flight=plan.flight
assert.equal(plan.state,'flight')
assert.deepEqual(plan.point,[-105*FT,0,-330*FT])
assert.ok(flight.duration>2 && flight.apex>0 && flight.apex<flight.duration)
assert.ok(flight.bearing<0 && flight.metres>200*FT)
assert.deepEqual(hitAt(flight,0,true).xyz,worldPoint(points.at(-1)))
assert.deepEqual(planHit({...hitRow,hit_distance_sc:null},points),plan)
for(const description of ['swinging_strike','called_strike','ball'])assert.equal(planHit({...hitRow,description},points),null)
for(const description of ['foul','foul_tip','foul_bunt']){
  const foul=planHit({...hitRow,description},points)
  assert.equal(foul.flight,null)
  assert.equal(foul.point,null)
}
assert.equal(planHit(hitRow,[]).state,'no-pitch')
for(const field of ['spray_state','spray_x_ft','spray_y_ft','launch_speed','launch_angle'])
  assert.equal(planHit({...hitRow,[field]:null},points).flight,null)
assert.equal(planHit({...hitRow,launch_speed:0},points).state,'invalid')
// Game 824948, PA 39 pitch 3. Only the recorded outcome can identify a catch.
const flyOut={...hitRow,events:'field_out',des:'Joshua Kuroda-Grauer flies out to right fielder Cam Smith.',
  launch_speed:87.3,launch_angle:51,spray_x_ft:67.6,spray_y_ft:225}
const caught=planHit(flyOut,points).flight
assert.equal(caught.catchLabel,'右外野接殺')
assert.equal(caught.end,'catch')
// AZ @ SD 823246, PA 46 P1 and 48 P1. Chart XY and hit distance differ.
for(const [events,des,ev,la,x,y,px,pz,kind] of [
  ['double','Freddy Fermin doubles on a line drive.',94.4,9,-78.4,84.3,-.706,2.255,'landing'],
  ['field_out','Jase Bowen lines out to second baseman Ketel Marte.',75.9,10,28.2,101.3,-.711,1.805,'catch']
]){
  const row={...hitRow,events,des,bb_type:'line_drive',launch_speed:ev,launch_angle:la,spray_x_ft:x,spray_y_ft:y}
  const path=planHit(row,[{...points.at(-1),x_ft:px,z_ft:pz}]).flight
  assert.equal(path.end,kind)
  const end=hitAt(path,hitPlaybackSeconds(path),true)
  assert.ok(end.hold>.9)
  near(end.xyz[0],x*FT);near(end.xyz[2],-y*FT)
  near(end.xyz[1],kind==='landing' ? .037 : 1.45)
  assert.ok(path.nodes.every(n=>n.xyz[1]>=.037-1e-6))
  assert.ok(path.apex>0 && path.apex<path.duration)
  const close=hitAt(path,path.duration-.02,true)
  assert.deepEqual(chasePose(close,[2,3,6],[0,1,-12],42).target,close.xyz)
  console.log(kind,path.duration.toFixed(3),end.xyz)
}
assert.equal(world.field.children.filter(child=>child.name==='base-path').length,2)
assert.equal(world.field.children.filter(child=>child.name==='infield-dirt').length,1)
assert.equal(world.field.children.filter(child=>child.name==='base').length,3)
near(hitPlaybackSeconds(caught),caught.duration+2)
assert.equal(planHit({...flyOut,events:'sac_fly',des:'Batter hits a sacrifice fly to center fielder.'},points).flight.catchLabel,'中外野接殺')
assert.equal(planHit({...flyOut,launch_angle:90},points).flight,null)
near(hitPlaybackSeconds(flight),flight.duration)
for(const row of [{...flyOut,events:'single'},{...flyOut,des:null},{...flyOut,des:'Batter grounds out to first baseman.'}]){
  assert.equal(planHit(row,points).flight.catchLabel,null)
}
const tail=hitAt(caught,caught.duration+2,true)
assert.equal(tail.resultTime,2)
assert.deepEqual(tail.xyz,caught.nodes.at(-1).xyz)
const cameraAt=t=>chasePose(hitAt(caught,caught.duration+t,true),[0,2,4],[0,1,-5],52)
const viewDistance=({position,target})=>Math.hypot(...position.map((v,i)=>v-target[i]))
assert.ok(viewDistance(cameraAt(2))>viewDistance(cameraAt(0))+10)
near(cameraAt(2).target[1],1.45)
assert.ok(viewDistance(cameraAt(2))<36)
world.update({...input,progress:1,hit:tail})
assert.equal(world.ball.visible,true)
world.update({...input,progress:1,hit:hitAt(caught,caught.duration-.1,true)})
assert.equal(world.ball.visible,true)
const ground=planHit({...hitRow,spray_x_ft:100,bb_type:'ground_ball',launch_angle:-12},points).flight
assert.equal(ground.end,'ground')
near(ground.nodes.at(-1).xyz[1],.037)
assert.ok(ground.duration<.2 && ground.bearing>0 && ground.nodes.at(-1).xyz[0]>0)
const liner=planHit({...hitRow,spray_x_ft:0,spray_y_ft:20,bb_type:'line_drive',launch_angle:0},points).flight
assert.equal(liner.end,'range')
near(liner.nodes.at(-1).xyz[2],-20*FT)
assert.ok(liner.nodes.at(-1).xyz[1]>.037)
for(const path of [ground,liner,flight]){
  const t=.4+.5*path.duration
  const progress=contract.seekReplay(t,.4,true,path.duration)
  const clock=contract.replayMotionFrame(progress,.4,hitRow.description,40,path.duration)
  near(clock.timeSeconds,t)
  near(clock.ballProgress,1)
  const solo=contract.switchReplayMode(progress,.4,false,path.duration)
  near(solo*(.4+path.duration),t)
  near(contract.switchReplayMode(solo,.4,true,path.duration),progress)
  const stops=contract.replayStops(.4,true,true,true,path.duration)
  near(stops.at(-1).time,.4+Math.max(.8,path.duration))
  const mid=hitAt(path,t-.4,true),end=hitAt(path,20,true)
  world.update({...input,progress:1,hit:mid,spray:plan.point})
  const marker=world.root.getObjectByName('official-spray-reference')
  const midway=marker.scale.x
  assert.ok(midway>.28 && midway<.92)
  const arc=world.root.getObjectByName('estimated-airborne-path')
  const buffer=arc.geometry
  world.update({...input,progress:1,hit:end,spray:plan.point})
  near(marker.scale.x,.28)
  assert.equal(buffer.drawRange.count,0)
  world.update({...input,progress:1,hit:mid,spray:plan.point})
  near(marker.scale.x,midway)
  assert.equal(arc.geometry,buffer)
  assert.ok(buffer.drawRange.count>1 && buffer.drawRange.count<=38)
  const col=buffer.getAttribute('color')
  assert.ok(col.getW(0)<col.getW(buffer.drawRange.count-1))
  near(col.getW(buffer.drawRange.count-1),1)
  assert.equal(world.ball.geometry.type,'SphereGeometry')
  assert.deepEqual(world.ball.position.toArray(),mid.xyz)
  assert.ok(world.root.getObjectByName('official-spray-reference').visible)
  world.update(input)
  assert.equal(arc.visible,false)
  assert.equal(world.root.getObjectByName('official-spray-reference').visible,false)
  assert.deepEqual(world.ball.position.toArray(),worldPoint(points[0]))
}
for(const {position,target,fov} of Object.values(REPLAY_CAMERAS)){
  const pose=t=>chasePose(hitAt(flight,t,true),position,target,fov)
  pose(0).position.forEach((v,i)=>near(v,position[i]))
  pose(0).target.forEach((v,i)=>near(v,target[i]))
  const middle=pose(.34)
  assert.deepEqual(pose(1).target,hitAt(flight,1,true).xyz)
  assert.deepEqual(pose(.34),middle)
  for(let i=0;i<=72;i++)assert.ok(pose(i/100).position[1]>=.2)
}
assert.equal(JSON.stringify(points),before)
console.log('In game P1–Q2 source checks passed for estimates, missing data, trajectory joins, clocks, camera positions and seeking.')
let disposed=0
world.pitches.getObjectByName('selected-source-path').geometry.addEventListener('dispose',()=>disposed++)
world.dispose();assert.equal(disposed,1);assert.equal(world.root.children.length,0)
const chart=read('components/charts/PitchReplayChart.vue'),runtime=read('components/charts/replay3d/createReplayScene.ts'),component=read('components/charts/PitchReplayScene3D.client.vue')
assert.doesNotMatch(chart,/catcher-batters-v\d|catcher-stadium-v\d|translate\(-30 80\)/)
assert.match(chart,/defineAsyncComponent\(\(\) => import\('\.\/PitchReplayScene3D.client.vue'\)\)/)
assert.match(component,/await import\('\.\/replay3d\/createReplayScene'\)/)
assert.match(runtime,/controls.enablePan=false/)
assert.match(runtime,/controls.zoomToCursor=true/)
assert.match(chart,/v-model="park.markers"/)
assert.match(read('components/charts/replay3d/stadium.ts'),/markers:false/)
for(const token of ['observer.disconnect()','controls.dispose()','world.dispose()','renderer.dispose()','renderer.forceContextLoss()','canvas.remove()','cancelAnimationFrame'])assert.ok(runtime.includes(token),token)
assert.match(component,/if\(disposed\|\|!host.value\)return/)
console.log('F2.1/F2.2 numeric/source PASS: axis/unit map, source release and plate, 17-inch zone, ground boxes, timeline interpolation, source immutability/handedness, stable geometry, disposal and lazy import boundaries. No renderer or visual acceptance.')
