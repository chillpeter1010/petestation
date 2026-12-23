import * as T from 'three'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { createPersonRig } from '../../ballpark/runtime/plaza/personRig'
import { createLocomotion } from '../../ballpark/runtime/plaza/locomotion'
import { createPlayerMotion } from '../../ballpark/runtime/plaza/playerMotion'
import { dressKit, kitColors } from '../../ballpark/runtime/plaza/uniform'
import { initialLook, hairColors } from '../../ballpark/runtime/plaza/look'
import { replaceHeadwear } from '../../ballpark/runtime/plaza/headwear'
import { pitchingGlove } from './parkPitcher'
import { chain, createGrip, rotateWorld, throwingArm } from './pitchDelivery'
import { coveringPitcher, easeUnit, jobPose, runnerPose, type PlayFrame } from './diamond'
import { defensePose, type Defense } from './defense'
import type { HitFrame } from './battedFlight'

const pocket=new T.Vector3(.06,.135,.015), gripSocket=new T.Vector3(-.059,.116,.027)
const up=new T.Vector3(0,1,0)

export function createDefense(source:T.Group, sides:Int8Array, parent:T.Group){
  const group=new T.Group()
  group.name='estimated-defense'
  parent.add(group)
  const kits=new Map<number,Map<T.Material,T.Material>>()
  const glove=pitchingGlove()
  const cycle=createLocomotion(), motion=createPlayerMotion()
  const members=Array.from({length:14},(_,i)=>{
    const model=clone(source) as T.Group
    const kitIndex=i<8||i===13?0:i<12?8:12
    if(!kits.has(kitIndex))kits.set(kitIndex,new Map())
    const materials=kits.get(kitIndex)!
    model.name=i===13?'fielder-1':i<8?'fielder-'+(i+2):i<12?'runner-'+(i-8):'plate-umpire'
    model.visible=true
    group.add(model)
    const meshes:T.SkinnedMesh[]=[]
    model.traverse(node=>{
      if(!(node instanceof T.SkinnedMesh))return
      if(meshes.length && node.skeleton!==meshes[0].skeleton){
        node.skeleton.dispose()
        node.skeleton=meshes[0].skeleton
      }
      if(!materials.has(node.material))materials.set(node.material,node.material.clone())
      node.material=materials.get(node.material)!
      meshes.push(node)
    })
    const rig=createPersonRig(model,sides)
    const cap=new T.Group()
    model.add(cap)
    model.getObjectByName('Head')!.attach(cap)
    const bones=['upperarm_l','lowerarm_l','hand_l'].map(n=>model.getObjectByName(n) as T.Bone)
    const arm=chain(bones[0],bones[1],bones[2],false)
    if(i<8 || i===13){
      const mitt=i?glove.clone():glove
      mitt.rotation.y=Math.PI/2
      mitt.scale.x=-1
      bones[2].add(mitt)
    }
    const right=['upperarm_r','lowerarm_r','hand_r'].map(n=>model.getObjectByName(n) as T.Bone)
    const skeleton=new Map<string,T.Bone>()
    model.traverse(node=>{if(node instanceof T.Bone)skeleton.set(node.name,node)})
    const throwArm={bones:right,...throwingArm(right[0],right[1],right[2]),grip:createGrip({bones:skeleton},'r')}
    return {model,rig,cap,meshes,bones,arm,throwArm,last:''}
  })
  let kit=''
  type Pair=[string,string]
  type Member=typeof members[number]
  function outfit(first:number,last:number,colors:Pair,away:boolean){
    const [primary,accent]=colors
    const look={...initialLook(),primary,accent,away,cap:true}
    dressKit(members[first].meshes,look)
    for(const mat of kits.get(first)!.values()){
      if(mat.name==='uniform_jersey')(mat as T.MeshStandardMaterial).color.set(first===12?'#233449':kitColors(look).cloth)
    }
    const group=members.slice(first,last)
    if(!first)group.push(members[13])
    for(const member of group)replaceHeadwear(member.cap,look,hairColors[look.hairColor],accent)
  }
  type Pose={x:number;z:number;yaw:number;speed:number;travel:number}
  function move(member:Member,p:Pose,catching=0,bend=0,signal=0,drive=0){
    const {x,z,yaw,speed,travel}=p
    member.model.position.set(x,0,z)
    cycle.reset()
    motion.reset()
    const gait=motion.advance(1/60,Math.min(6,speed),0,0,speed>0,false,true)
    gait.cycles=travel/3.36
    const frame=cycle.step(0,'idle',speed,gait)
    frame.yaw=yaw
    frame.left.z+=.26*drive
    frame.right.z-=.09*drive
    const catcher=member===members[0] && !bend,ump=member===members[12]
    if(!catcher)frame.drop+=(ump ? .17*(1-signal) : .07)*(1-frame.weight)*(1-catching)
    member.rig.animate(frame,false,{sit:catcher?1:bend,lean:-1.7*bend,seatHeight:catcher ? .51 : .21,stretch:0,glance:0,
      hand:ump?'r':'l',lift:signal,grip:ump?0:1-frame.weight,
      reach:catcher ? .5 : Math.max(bend,.32*(1-frame.weight)*(1-catching),.46*drive)})
  }
  function reach(member:Member,yaw:number,target:number[],weight:number,right=false){
    if(!weight)return
    const {arm,bones}=right?member.throwArm:member
    const before=bones.map(b=>b.quaternion.clone())
    const pole=new T.Vector3(right?-1:1,right?1:-1,0).applyAxisAngle(new T.Vector3(0,1,0),yaw)
    const hand=arm.solve(new T.Vector3(...target),pole,1,right?gripSocket:pocket)
    rotateWorld(bones[2],hand)
    bones.forEach((bone,j)=>bone.quaternion.slerp(before[j],1-weight))
    member.model.updateMatrixWorld(true)
  }
  function update(defense?:Defense,hit?:HitFrame,palette?:Pair,action?:PlayFrame,batting?:Pair,stand?:string){
    group.visible=!!defense
    if(!defense)return
    const key=[defense.team,defense.home,batting].join('/')
    if(kit!==key){
      kit=key
      outfit(0,8,palette??['#26465c','#ecb455'],defense.home===false)
      outfit(8,12,batting??['#8a3627','#f1d398'],defense.home===true)
      outfit(12,13,['#162333','#516071'],false)
    }
    const cover=action && action.t>=.09 && action.plan.jobs.some(j=>j.pos===1)
    members[13].model.visible=!!cover
    let held:T.Vector3|undefined
    for(const p of cover?[...defense.players,coveringPitcher]:defense.players){
      const member=members[p.pos===1?13:p.pos-2]
      const catcher=p.pos===2
      member.model.visible=!catcher || defense.showCatcher || !!(action && action.t>=0 && action.plan.jobs.some(j=>j.pos===2))
      if(!member.model.visible)continue
      const job=action && jobPose(p,action)
      const pose=job??defensePose(p,hit?.elapsed??0)
      const receiving=catcher&&action?.plan.call?easeUnit((action.t+.24)/.28):0
      const catching=Math.max(receiving,pose.catching)
      const target=receiving?action!.plan.keys.at(-1)?.xyz:job?.glove??hit?.path.nodes.at(-1)?.xyz
      const stamp=[job?.bend,pose.x,pose.z,pose.yaw,pose.speed,pose.travel,catching,job?.throwing,catching?target:null,job?.hand].join('/')
      if(stamp!==member.last){
        member.last=stamp
        move(member,pose,catching,job?.bend,0,job?job.drive*job.throwing:0)
        if(target)reach(member,pose.yaw,target,catching)
        if(job?.throwing){
          const {bones,reach:aim,grip}=member.throwArm
          const before=bones.map(b=>b.quaternion.clone())
          const pole=new T.Vector3(-1,-.78+.61*job.load-.62*job.follow,-.55).applyAxisAngle(up,pose.yaw)
          aim(new T.Vector3(...job.hand),pole,1,gripSocket,.13-.37*job.load+.24*job.drive+.29*job.follow,
            .15+.46*job.load-.74*job.follow)
          bones.forEach((bone,j)=>bone.quaternion.slerp(before[j],1-job.throwing))
          grip(job.throwing*(1-easeUnit(job.follow/.2)),1)
          member.model.updateMatrixWorld(true)
        }
      }
      if(action?.holder?.pos===p.pos){
        const right=action.holder.right
        const wrist=(right?member.throwArm:member).bones[2]
        held=wrist.localToWorld((right?gripSocket:pocket).clone())
      }
    }
    for(let i=0;i<4;i++){
      const runner=members[8+i]
      const run=action?.plan.runs.find(r=>r.start===i)
      const pose=run&&action&&runnerPose(run,action.t,stand==='L')
      runner.model.visible=!!pose
      if(pose)move(runner,pose)
    }
    const ump=members[12]
    ump.model.visible=defense.showCatcher && !!action
    if(ump.model.visible && action){
      const signal=action.plan.call==='壞球'?0:action.call
      const x=stand==='L'? .32 : -.32
      move(ump,{x,z:2.45,yaw:Math.PI,travel:0,speed:0},0,0,signal)
      if(signal)reach(ump,Math.PI,[x+.54,action.plan.call==='三振'?1.94:1.61,2.09],signal,true)
    }
    return held
  }
  return update
}
