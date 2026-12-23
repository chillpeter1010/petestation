import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import personUrl from '~/assets/ballpark/characters3d/park-person-v1.glb?url'
import { ballparkTeamPalette } from '~/config/ballparkUniform'
import { createPersonRig } from '../../ballpark/runtime/plaza/personRig'
import { initialLook } from '../../ballpark/runtime/plaza/look'
import { fitHeels } from '../../ballpark/runtime/plaza/uniform'
import { createAppearance } from '../../ballpark/runtime/plaza/appearance'
import { createDefense } from './parkDefense'
import { makeParkPitcher, makeParkPlayer } from './parkPitcher'
import { createBattingSwing } from './battingSwing'
import { disposeObjects } from './createReplayActors'
import { createPitchDelivery, deliveryHeight } from './pitchDelivery'
import { moundSurface, RUBBER_Y_FT, FT_TO_METRES, type DeliveryReport, type Replay3DInput, type ReplayActorIdentity } from './replayContract'

function meshesOf(root:T.Object3D) {
  const meshes:T.SkinnedMesh[]=[]
  root.traverse(o=>{if(o instanceof T.SkinnedMesh) meshes.push(o)})
  return meshes
}

function uniform(model:T.Group,thighSides:Int8Array) {
  const appearance=createAppearance(model,thighSides,document.createElement('canvas'))
  let kitKey=''
  return (identity?:ReplayActorIdentity)=>{
    const key=[identity?.team,identity?.home].join('/')
    if(kitKey===key)return
    const [primary,accent]=ballparkTeamPalette(identity?.team)??['#26465c','#ecb455']
    appearance({...initialLook(),primary,accent,away:identity?.home===false})
    kitKey=key
  }
}

function jointGuide(actor:ReturnType<typeof makeParkPitcher>) {
  // Follow the fitted rig, including the segmented spine, clavicles and
  // fingertips. The root is a scene transform, not an anatomical landmark.
  const joints:T.Bone[]=[]
  for(const joint of actor.bones.values()){
    if(joint.parent instanceof T.Bone && joint.parent!==actor.bones.get('root')){
      joints.push(joint.parent,joint)
    }
  }
  const points=new T.BufferAttribute(new Float32Array((joints.length+4)*3),3)
  const colors=new T.BufferAttribute(new Float32Array(points.count*3),3)
  let throwingSide=''
  function colorGuide(rear:string){
    if(rear===throwingSide)return
    throwingSide=rear
    for(let i=0;i<points.count;i+=2){
      const child=joints[i+1]?.name
      const throwing=child?.endsWith('_'+rear) && /^(clavicle|upperarm|lowerarm|hand)_/.test(child)
      const color=new T.Color(i===joints.length?0xffcb56:i>joints.length?0xff6949:throwing?0xff99de:0x6dfce5)
      for(const j of [i,i+1])colors.setXYZ(j,color.r,color.g,color.b)
    }
    colors.needsUpdate=true
  }
  const geometry=new T.BufferGeometry().setAttribute('position',points).setAttribute('color',colors)
  const lines=new T.LineSegments(geometry,new T.LineBasicMaterial({vertexColors:true,depthTest:false,depthWrite:false,transparent:true}))
  lines.frustumCulled=false
  lines.renderOrder=15
  const v=new T.Vector3()
  function update(plant:T.Vector3,source:T.Vector3,socket:T.Vector3,rear:string) {
    colorGuide(rear)
    const n=joints.length
    joints.forEach((b,i)=>{v.setFromMatrixPosition(b.matrixWorld);points.setXYZ(i,v.x,v.y,v.z)})
    const ground=moundSurface(plant.x,plant.z)
    points.setXYZ(n,plant.x,ground,plant.z)
    points.setXYZ(n+1,plant.x,ground+.17,plant.z)
    points.setXYZ(n+2,source.x,source.y,source.z)
    points.setXYZ(n+3,socket.x,socket.y,socket.z)
    points.needsUpdate=true
  }
  return {lines,update}
}

export async function createReplayActors(signal:AbortSignal,onReport:(r:DeliveryReport|null)=>void) {
  const response=await fetch(personUrl,{signal})
  if(!response.ok)throw new Error('Park person unavailable')
  const {scene:source}=await new GLTFLoader().parseAsync(await response.arrayBuffer(),'')
  const root=new T.Group()
  root.name='park-replay-actors'
  root.add(source)
  try{
    signal.throwIfAborted()
    const rig=createPersonRig(source)
    const pitcher=makeParkPitcher(source)
    root.add(pitcher.root)
    const batter=makeParkPlayer(source,'batter')
    root.add(batter.root)
    const dressPitcher=uniform(pitcher.model,rig.thighSides)
    const dressBatter=uniform(batter.model,rig.thighSides)
    fitHeels(meshesOf(source))
    const batting=createBattingSwing(batter)
    const delivery=createPitchDelivery(pitcher)
    const guide=jointGuide(pitcher)
    root.add(guide.lines)
    let fielders:ReturnType<typeof createDefense>|undefined
    let heldBall:T.Vector3|undefined
    let pitcherKey=''
    let release:ReturnType<typeof delivery.pose>|undefined
    function update(input:Replay3DInput) {
      root.visible=input.showActors!==false && !input.previewOnly
      source.visible=false
      guide.lines.visible=false
      batter.root.visible=(!input.defense || !input.action?.running) && (input.stand==='L'||input.stand==='R')
      const identity=input.pitcherActor
      pitcher.root.visible=!!input.motion && !!input.points.length && (identity?.hand==='L'||identity?.hand==='R')
      heldBall=undefined
      if(!root.visible)return
      if(input.defense && !fielders)fielders=createDefense(source,rig.thighSides,root)
      heldBall=fielders?.(input.defense,input.hit,ballparkTeamPalette(input.defense?.team),input.action,ballparkTeamPalette(input.batterActor?.team),input.stand)
      if(batter.root.visible){
        dressBatter(input.batterActor)
        batting.update(input)
      }
      if(!pitcher.root.visible || !input.motion){
        if(release)onReport(null)
        release=undefined
        return
      }
      const {x_ft,y_ft,z_ft}=input.points[0]
      const frameKey=[input.selectedKey,x_ft,y_ft,z_ft,input.armAngleDeg,identity?.heightM,identity?.team,identity?.home,identity?.hand].join('|')
      if(!release || frameKey!==pitcherKey){
        dressPitcher(identity)
        release=delivery.pose(input,0)
        const gapM=release.source.distanceTo(release.socket)
        const height=deliveryHeight(identity?.heightM)
        onReport({gapM,strideM:release.strideM,heightM:height??1.83,estimatedHeight:height===null,limited:gapM>.037})
        pitcherKey=frameKey
      }
      if(input.defense && input.action && input.action.t>=.09 && input.action.plan.jobs.some(j=>j.pos===1)){
        pitcher.root.visible=false
        return
      }
      delivery.pose(input,input.motion.timeSeconds)
      if(input.deliveryGuide){
        guide.lines.visible=true
        guide.update(release.plant,release.source,release.socket,release.rear)
      }
      // The neutral park bind pose is only shown for an explicit proportion check.
      if(input.comparePose){
        const side=input.comparePose==='side'
        source.visible=true
        source.rotation.y=0
        const x=side?0:1.15,z=-RUBBER_Y_FT*FT_TO_METRES+(side?2.4:.3)
        source.position.set(x,moundSurface(x,z),z)
      }
    }
    return {root,update,get heldBall(){return heldBall},dispose(){disposeObjects(root);root.clear()}}
  }catch(error){
    disposeObjects(root)
    throw error
  }
}
