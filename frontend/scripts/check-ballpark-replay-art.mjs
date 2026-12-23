// Source-only kinematics. Read the GLB skeleton and vertex weights without textures or a renderer.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import ts from 'typescript'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
globalThis.ProgressEvent ??= class extends Event { constructor(type,init){super(type);Object.assign(this,init)} }
const read = name => fs.readFileSync(new URL('../'+name,import.meta.url))
function moduleUrl(path,deps={}){
  const js=ts.transpileModule(read(path+'.ts').toString(),{compilerOptions:{
    target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ES2022
  }}).outputText.replace(/from ['"]([^'"]+)['"]/g,(_,name)=>'from '+JSON.stringify(deps[name]??import.meta.resolve(name)))
  return 'data:text/javascript;base64,'+Buffer.from(js).toString('base64')
}
const base='components/charts/replay3d/'
const contract=moduleUrl(base+'replayContract')
const deliveryModule=moduleUrl(base+'pitchDelivery',{'./replayContract':contract})
const {createPitchDelivery}=await import(deliveryModule)
const {makeParkPitcher,makeParkPlayer}=await import(moduleUrl(base+'parkPitcher'))
const bytes=read('assets/ballpark/characters3d/park-person-v1.glb')
const n=bytes.readUInt32LE(12), json=JSON.parse(bytes.subarray(20,20+n))
const bin=bytes.subarray(28+n)
json.buffers=[{byteLength:bin.length,uri:'data:application/octet-stream;base64,'+bin.toString('base64')}]
delete json.images
delete json.textures
for(const m of json.materials)delete m.pbrMetallicRoughness.baseColorTexture
const {scene}=await new GLTFLoader().parseAsync(JSON.stringify(json),'')
const actor=makeParkPitcher(scene)
const plaza='components/ballpark/runtime/plaza/'
const look=moduleUrl(plaza+'look')
const {initialLook}=await import(look)
const {createPersonRig}=await import(moduleUrl(plaza+'personRig'))
const {createShirt}=await import(moduleUrl(plaza+'uniform'))
const {createAppearance}=await import(moduleUrl(plaza+'appearance',{
  './look':look,'./headwear':moduleUrl(plaza+'headwear'),'./uniform':moduleUrl(plaza+'uniform')
}))
const dress=createAppearance(actor.model,createPersonRig(scene).thighSides)
dress({...initialLook(),primary:'#182040',accent:'#cf443c'})
const {pose}=createPitchDelivery(actor)
const pos=name=>actor.bones.get(name).getWorldPosition(new T.Vector3())
const point=(hand,x=1.85,y=54.3,z=6.1)=>({x_ft:hand==='R'?-x:x,y_ft:y,z_ft:z,progress:0,time_seconds:0})
const input=(hand,heightM,release=point(hand))=>({pitcherActor:{heightM,hand},points:[release],armAngleDeg:40})
const {moundSurface,RUBBER_Y_FT,FT_TO_METRES,RUBBER_TOP}=await import(contract)

const settings=moduleUrl(base+'artSettings')
const shadows=moduleUrl(base+'contactShadows',{'./replayContract':contract})
const materials=moduleUrl(base+'replayMaterials',{'./artSettings':settings,'./replaySurfaceShaders':moduleUrl(base+'replaySurfaceShaders')})
const fieldMaterials=moduleUrl(base+'replayFieldMaterials',{'./replayContract':contract})
const {createReplayArt}=await import(moduleUrl(base+'replayArt',{'./replayContract':contract,'./contactShadows':shadows,'./artSettings':settings,
  './replayMaterials':materials,'./replayFieldMaterials':fieldMaterials}))
const {dayArt,originalArt,artPreset,qualityOptions,qualityArt,artQuality}=await import(settings)
const {buildReplayWorld}=await import(moduleUrl(base+'buildReplayWorld',{'./replayContract':contract,'./parkGeometry':moduleUrl(base+'parkGeometry',{'./replayContract':contract})}))
const world=buildReplayWorld()
const actors=new T.Group(),stage=new T.Scene()
stage.add(world.root,actors)
actors.add(actor.root)
const fill=new T.HemisphereLight(0xddefff,0x655340,1.85),sun=new T.DirectionalLight(0xffebca,2.15)
sun.position.set(-12,20,8)
const rim=new T.DirectionalLight(0xc8e6ff,1.05),fog=new T.Fog(0x58758a,64,206)
const output={toneMapping:T.NoToneMapping,toneMappingExposure:1}
// Both replay entries mount the display on the centre-field frame.
const {PARK_BOARD}=await import(contract)
const schedule=new T.Texture()
const board=new T.Mesh(new T.PlaneGeometry(PARK_BOARD.width,PARK_BOARD.height),new T.MeshBasicMaterial({map:schedule,fog:false}))
board.name='stadium-schedule'
world.boardFrame.add(board)
const art=createReplayArt(stage,output,world.field,world.ball,fog,fill,sun,rim,board)
let shirt
actor.model.traverse(node=>{if(node.material?.name==='uniform_jersey')shirt=node})
// Register the real print hook with an inert source, without drawing or reading pixels.
createShirt(shirt,{getContext:()=>({})})
const jersey=shirt.material,print=jersey.map,printKey=jersey.customProgramCacheKey()
const field=world.field.getObjectByName('ground').material
const original=()=>JSON.stringify([output,fill.color,fill.intensity,fill.groundColor,sun.position,sun.color,
  sun.intensity,rim.color,rim.intensity,fog.color,fog.near,fog.far,field.color,field.roughness,jersey.roughness])
const baseline=original(),eye=new T.Vector3(0,1.6,3)
const named=name=>actor.root.getObjectByName(name).material
let skin,pants
actor.root.traverse(o=>{
  if(o.material?.name==='skin')skin=o.material
  if(o.material?.name==='uniform_pants')pants=o.material
})
const beforeHook=skin.onBeforeCompile,beforeKey=skin.customProgramCacheKey()
const shaderOf=mat=>{
  const shader={...(mat.isMeshBasicMaterial?T.ShaderLib.basic:T.ShaderLib.standard),uniforms:{}}
  mat.onBeforeCompile(shader)
  return shader
}
const patternOf=mat=>mat.customProgramCacheKey().split('|park-surface-v1:')[1]
const stripes=world.field.getObjectByName('mowing-stripes')
const fieldMeshes=[...world.field.children.filter(o=>o.isMesh),board]
const snapshot=()=>fieldMeshes.map(o=>[o.geometry.uuid,o.position.toArray(),o.quaternion.toArray(),
  o.material.uuid,o.material.color.getHex(),o.material.roughness,o.material.customProgramCacheKey(),o.material.onBeforeCompile,o.visible])
const previousField=snapshot()
art.apply({...originalArt,field:true})
assert.notEqual(field.color.getHex(),0x306044)
assert.equal(output.toneMapping,T.NoToneMapping)
assert.equal(stripes.visible,false)
const fieldPatterns=new Set()
for(const mesh of fieldMeshes){
  const mat=mesh.material
  const pattern=mat.customProgramCacheKey().split('|park-field-v1:')[1]
  if(!pattern)continue
  const shader=shaderOf(mat)
  assert.equal(shader.vertexShader.split('vFieldLocal=position;').length,2)
  assert.equal(shader.fragmentShader.split('vec3 p=vFieldPoint;').length,2)
  assert.doesNotMatch(shader.fragmentShader,/undefined|NaN|\$\{/)
  if(mesh===board){
    assert.equal(mat.map,schedule)
    assert.doesNotMatch(shader.fragmentShader,/roughnessFactor/)
    assert.ok(shader.fragmentShader.indexOf('float diode=')>shader.fragmentShader.indexOf('#include <map_fragment>'))
  }
  if(mesh.isInstancedMesh)assert.match(shader.vertexShader,/instanceMatrix\*fieldVertex/)
  fieldPatterns.add(pattern)
}
assert.deepEqual(fieldPatterns,new Set(['turf','home','infield','mound','track','rubber','base','seating','concourse','trim','pads','display']))
const fieldVersion=field.version
art.apply(dayArt)
assert.equal(field.version,fieldVersion,'non-field changes do not rebuild the field')
art.apply({...dayArt,field:false})
assert.deepEqual(snapshot(),previousField)
art.apply(dayArt)
art.attach(actors)
world.ball.visible=false
const batch=stage.getObjectByName('replay-contact-shadows')
function sample(hand,t,quality){
  const pitch=input(hand,hand==='L'?1.79:1.91)
  const before=JSON.stringify(pitch)
  pose(pitch,t)
  const ankle=pos('foot_l')
  art.apply({...dayArt,shadows:quality})
  art.frame(eye)
  assert.deepEqual(pos('foot_l'),ankle)
  assert.equal(JSON.stringify(pitch),before)
  assert.equal(jersey.roughness,.74)
  assert.equal(output.toneMapping,T.NeutralToneMapping)
  const g=batch.geometry,p=g.attributes.position
  let size=0
  for(let i=0;i<g.drawRange.count;i++){
    const j=g.index.getX(i)
    size=Math.max(size,j+1)
    const x=p.getX(j),y=p.getY(j),z=p.getZ(j)
    const rubber=Math.abs(x)<FT_TO_METRES && Math.abs(z+RUBBER_Y_FT*FT_TO_METRES)<FT_TO_METRES/4
    const floor=rubber?RUBBER_TOP:moundSurface(x,z)
    assert.ok(Math.abs(y-floor-.004)<1e-5 && Math.abs(x)<4 && z<-13 && z>-22,'shadow stays on mound')
  }
  return p.array.slice(0,size*3)
}
for(const hand of ['L','R']){
  const lift=sample(hand,-.78,'low'),plant=sample(hand,-.228,'low')
  assert.ok(plant.length>lift.length,'raised shoe loses contact patch')
  const full=sample(hand,0,'high')
  assert.ok(full.length>plant.length)
  assert.deepEqual(sample(hand,-.78,'low'),lift,'deterministic on rewind')
}
assert.match(shaderOf(skin).fragmentShader,/beardStyle/)
assert.match(shaderOf(skin).fragmentShader,/float sweat/)
assert.match(shaderOf(pants).fragmentShader,/stripeColor/)
assert.match(shaderOf(jersey).fragmentShader,/texture2D\(map, kitUV\)/)
assert.match(shaderOf(jersey).fragmentShader,/float stitch/)
assert.equal(jersey.map,print)
assert.equal(patternOf(named('glove-leather')),'leather')
assert.equal(patternOf(named('cleat-upper-r')),'leather')
assert.equal(patternOf(world.ball.material),'baseball')
assert.equal(patternOf(actor.ball.material),'baseball')
const {createBattingSwing}=await import(moduleUrl(base+'battingSwing',{'./replayContract':contract,'./pitchDelivery':deliveryModule}))
const batter=makeParkPlayer(scene,'batter')
createBattingSwing(batter)
actors.add(batter.root)
art.frame(eye)
const bat=batter.root.getObjectByName('park-bat')
assert.equal(patternOf(bat.material),'wood')
assert.equal(patternOf(bat.children[0].material),'wrap')
const hair=named('hair-base')
assert.equal(patternOf(hair),'hair')
dress({...initialLook(),primary:'#814632',accent:'#f0c218',tone:5})
art.frame(eye)
assert.notEqual(named('hair-base'),hair)
assert.equal(patternOf(named('hair-base')),'hair')
const tone=skin.color.clone()
const patterns=new Set()
stage.traverse(o=>{
  if(!o.material || !patternOf(o.material))return
  const shader=shaderOf(o.material)
  assert.equal(shader.vertexShader.split('vParkLocal=position;').length,2)
  assert.equal(shader.fragmentShader.split('float relief=0.0;').length,2)
  assert.doesNotMatch(shader.fragmentShader,/undefined|\$\{/)
  patterns.add(patternOf(o.material))
})
assert.equal(patterns.size,9)
for(const toggle of ['players','gear','uniform']){
  const custom={...dayArt,[toggle]:false}
  assert.equal(artPreset(custom),'custom')
  art.apply(custom)
  assert.equal(!!patternOf(skin),custom.players)
  assert.equal(!!patternOf(jersey),custom.uniform)
  assert.equal(!!patternOf(world.ball.material),custom.gear)
}
const teamColor=new T.Color(0x183524)
jersey.color.copy(teamColor)
actors.visible=false
world.ball.visible=true
world.ball.position.set(1,.045,-1)
art.frame(eye)
assert.ok(batch.visible && batch.geometry.drawRange.count>0,'ball alone on low')
world.ball.position.y=8
art.frame(eye)
assert.equal(batch.visible,false)
art.apply(originalArt)
assert.equal(original(),baseline)
assert.deepEqual(jersey.color,teamColor)
assert.equal(skin.onBeforeCompile,beforeHook)
assert.equal(skin.customProgramCacheKey(),beforeKey)
assert.equal(jersey.customProgramCacheKey(),printKey)
assert.equal(jersey.map,print)
assert.deepEqual(skin.color,tone)
assert.equal(patternOf(world.ball.material),undefined)
const rimBefore=rim.position.clone()
for(const level of qualityOptions){
  const night=qualityArt(level,'night')
  assert.equal(artQuality(night),level)
  art.apply(night)
  art.frame(eye)
  assert.equal(stage.getObjectByName('night-sky').visible,true)
  assert.equal(world.field.getObjectByName('roof-floodlights').count,288)
  assert.equal(stage.getObjectByName('roof-floodlights').visible,true)
  assert.equal(board.material.map,schedule)
  assert.ok(board.material.color.r<1)
  assert.equal(output.toneMappingExposure,.86)
  art.apply({...night,lighting:'day'})
  assert.deepEqual(rim.position,rimBefore)
  assert.equal(stage.getObjectByName('roof-floodlights').visible,false)
  assert.equal(board.material.color.r,1)
}
art.apply(dayArt)
art.dispose()
assert.equal(stage.getObjectByName('roof-floodlights'),undefined)
assert.equal(stage.getObjectByName('daylight-sky'),undefined)
assert.equal(original(),baseline)
assert.deepEqual(snapshot(),previousField)
assert.equal(board.material.map,schedule)
const personal=createReplayArt(stage,output,world.field,world.ball,fog,fill,sun,rim,board)
personal.apply({...originalArt,field:true})
assert.ok(field.customProgramCacheKey().endsWith('|park-field-v1:turf'))
assert.ok(board.material.customProgramCacheKey().endsWith('|park-field-v1:display'))
personal.dispose()
assert.ok(!board.material.customProgramCacheKey().includes('park-field-v1'))
assert.deepEqual(snapshot(),previousField)
// No 2D texture context: the frame remains in the field without a display.
board.removeFromParent()
const noDisplay=createReplayArt(stage,output,world.field,world.ball,fog,fill,sun,rim)
noDisplay.apply({...originalArt,field:true})
assert.ok(!board.material.customProgramCacheKey().includes('park-field-v1'))
noDisplay.dispose()
world.boardFrame.add(board)
assert.equal(stage.children.length,2)
world.dispose()
schedule.dispose()
print.dispose()
console.log('Ballpark art B1–B12 numeric and shader source checks passed. No renderer or visual acceptance.')
