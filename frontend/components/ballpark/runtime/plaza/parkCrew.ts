import * as T from 'three'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { createPersonRig } from './personRig'
import { createLocomotion } from './locomotion'
import { initialLook, hairColors } from './look'
import { dressKit, fitHeels, kitColors } from './uniform'
import { replaceHeadwear } from './headwear'
import type { HomeColors } from './surfaces'
import type { Interior, Station } from './interiorPlan'
import type { PlazaSolid } from './plazaPhysics'
import { crewFor } from './crewPlan'
import { navigation, workArea, officeSeats, ground, distance, type Spot, type Stop } from './npcPaths'

const { clamp, smoothstep } = T.MathUtils
const delta = (angle:number) => Math.atan2(Math.sin(angle),Math.cos(angle))
const face = (from:Spot,to:Spot) => Math.atan2(to.x-from.x,to.z-from.z)

// The NPC group owns a single decoded copy, separate from editable player geometry.
// SkeletonUtils clones each primitive's skeleton. Reunite primitives on the same cloned bones.
function body(model:T.Group,index:number, staff:boolean, fitted?:Int8Array) {
  const meshes:T.SkinnedMesh[]=[]
  model.traverse(node=>{
    if(!(node instanceof T.SkinnedMesh)) return
    if(meshes.length && node.skeleton!==meshes[0].skeleton) {
      node.skeleton.dispose()
      node.skeleton=meshes[0].skeleton
    }
    if(index) node.material=node.material.clone()
    meshes.push(node)
  })
  const rig=createPersonRig(model,fitted)
  if(!index) fitHeels(meshes)
  const headwear=new T.Group()
  model.add(headwear)
  model.getObjectByName('Head')!.attach(headwear)
  const colors = (home?:HomeColors) => {
    const look={...initialLook(),primary:home?.primary??'#184946',accent:home?.accent??'#e3b761',
      away:index%2===1, hair:[2,1,3,4][index],cap:!staff && index!==1,longPants:staff || index===1}
    dressKit(meshes,look)
    for(const mesh of meshes) {
      const mat=mesh.material as T.MeshStandardMaterial
      if(mat.name==='uniform_jersey') mat.color.set(kitColors(look).cloth)
      if(staff) {
        if(['uniform_cuff','uniform_jersey'].includes(mat.name)) mat.color.set(index?'#b6c5cc':'#31485a')
        if(['uniform_pants','socks','cleats','cleat_laces','cleat_outsole'].includes(mat.name)) mat.color.set('#262832')
      }
      if(mat.name==='skin') mat.color.setScalar([1,1.4,.68,1.16][index])
    }
    replaceHeadwear(headwear,look,hairColors[index],look.accent)
  }
  return {rig,model,colors,cycle:createLocomotion()}
}

export function createCrew(group:T.Group, source:T.Group, room:Interior|undefined, solids:PlazaSolid[],
  stations:Station[], player:Spot, home?:HomeColors) {
  const staff=room==='team-office'
  const nav=staff?undefined:navigation(room,solids,stations)
  const sites=nav?.sites??officeSeats
  const roles=crewFor(room)
  // Clone the unmodified rig before attaching individual caps or deforming the shared seams.
  const models=roles.map((_,i)=>{
    const copy=i ? clone(source) : source
    if (!(copy instanceof T.Group)) throw new Error('Unexpected crew model root')
    return copy
  })
  group.add(...models)
  const members:ReturnType<typeof body>[]=[]
  const occupied=new Set<Stop>()
  const agents=roles.map((guide,i)=>{
    const allowed=workArea(room,i)
    const vacant=sites.filter(s=>allowed(s) && !occupied.has(s))
    const start=staff ? officeSeats[i] : vacant.find(s=>distance(s,player)>1.4) ?? vacant.find(s=>distance(s,player)>.76)
    if(!start) throw new Error('No crew anchor')
    occupied.add(start)
    const member=body(models[i],i,staff,members[0]?.rig.thighSides)
    members.push(member)
    member.colors(home)
    return {...member,guide,allowed,x:start.x,z:start.z,yaw:start.yaw,goal:start,route:[] as Spot[],
      dwell:start.seat?8:1+i*1.3,blocked:0,speed:0,sit:start.seat?1:0,rest:0,
      elapsed:i*1.1,glance:0,cursor:sites.indexOf(start),age:0}
  })
  type Agent=typeof agents[number]
  function plan(a:Agent,player:Spot,retry=false) {
    if(!nav) return
    const avoid=[player,...agents.filter(b=>a!==b)]
    for(let k=retry?0:1;k<sites.length;k++) {
      const index=(a.cursor+k)%sites.length
      const goal=sites[index]
      if(!a.allowed(goal) || agents.some(b=>b!==a && b.goal===goal) || distance(a,goal)<.05) continue
      const route=nav.route(a,goal,avoid,a.allowed)
      if(!route.length) continue
      a.cursor=index
      a.goal=goal
      a.route=route
      a.blocked=0
      return
    }
    a.route=[]
    a.dwell=.9
    a.blocked=0
  }
  function update(a:Agent,dt:number,player:Spot) {
    a.elapsed+=dt
    if(staff) {
      a.glance=.14*Math.sin(a.elapsed*.84)
      return
    }
    const close=distance(a,player)<1.55
    const moving=!!a.route.length
    const arrived=!moving && distance(a,a.goal)<.05
    const greeting=close && !moving && !a.goal.seat && a.dwell>0
    const target=moving?face(a,a.route[0]):greeting?face(a,player):a.goal.yaw
    const turn=delta(target-a.yaw)
    a.yaw+=clamp(turn,-dt*4,dt*4)
    a.dwell=Math.max(0,a.dwell-dt)
    const relax=arrived && a.dwell>0 && Math.abs(turn)<.12 && a.speed<.02
    const seated=relax && !!a.goal.seat
    a.sit=clamp(a.sit+dt*(seated?1.1:-1.4),0,1)
    a.rest=clamp(a.rest+dt*(relax && a.goal.activity==='rest' && !close?1:-2),0,1)
    const look=close?clamp(delta(face(a,player)-a.yaw),-.9,.9):.16*Math.sin(a.elapsed)
    a.glance+=(look-a.glance)*Math.min(1,dt*5)
    if(!moving && !a.sit && !a.rest && !a.dwell) plan(a,player)
    const node=a.route[0]
    if(!node || !moving || dt===0) {
      a.speed=Math.max(0,a.speed-dt*6)
      return
    }
    const length=distance(a,node)
    const goalSpeed=Math.min(1.26,distance(a,a.goal)*3+.18)*Math.max(0,Math.cos(turn))
    a.speed+=clamp(goalSpeed-a.speed,-dt*5,dt*3)
    const travel=Math.min(a.speed*dt,length)
    const f=travel/Math.max(.0001,length)
    const next={x:a.x+(node.x-a.x)*f,z:a.z+(node.z-a.z)*f}
    const closesOn=(other:Spot,r:number)=>distance(other,next)<r && distance(other,next)<distance(a,other)
    if(closesOn(player,1.02) || agents.some(b=>b!==a && closesOn(b,.82))) {
      a.speed=0
      a.blocked+=dt
      if(a.blocked>.55) plan(a,player,true)
      return
    }
    a.blocked=0
    a.x=next.x
    a.z=next.z
    if(length-travel<.001) {
      a.route.shift()
      if(!a.route.length) a.dwell=a.goal.seat?10:a.goal.activity==='rest'?5:3
    }
  }
  function pose(a:Agent,dt:number,focus?:Spot) {
    const y=ground(a,room)
    a.model.position.set(a.x,y,a.z)
    const sample=a.cycle.step(dt,'idle',a.speed)
    sample.yaw=a.yaw
    a.rig.animate(sample,false,{sit:smoothstep(a.sit,0,1),seatHeight:(a.goal.seat??.55)-y,
      stretch:a.rest*(.72+.28*Math.sin(a.elapsed*1.7)),
      glance:focus?clamp(delta(face(a,focus)-a.yaw),-1,1):a.glance})
  }
  function nearest(p:Spot,yaw?:number) {
    let best:Agent|undefined
    let range=Infinity
    for(const a of agents) {
      const d=distance(p,a)
      const score=yaw===undefined?d:d+.4*(1-Math.cos(face(p,a)-yaw))
      if(d<1.85 && score<range && Math.abs(ground(p,room)-ground(a,room))<.35) {
        const n=Math.ceil(d/.18)
        // Check actual partitions, not the protected ring around a station.
        const blocked=solids.some(b=>{
          if(b.y+b.h/2<1.05 || b.y-b.h/2>1.5) return false
          for(let i=1;i<n;i++) if(Math.abs(b.x-p.x-(a.x-p.x)*i/n)<b.w/2+.09 &&
            Math.abs(b.z-p.z-(a.z-p.z)*i/n)<b.d/2+.09) return true
          return false
        })
        if(!blocked) {best=a;range=score}
      }
    }
    return best
  }
  // Crowd members never become static colliders. Clip only approaching movement so the player can slide away.
  function slide(p:Spot,dx:number,dz:number) {
    for(const a of agents) {
      const d=distance(a,p)
      if(d<.001 || d>.68+Math.hypot(dx,dz)) continue
      const nx=(p.x-a.x)/d,nz=(p.z-a.z)/d
      const into=Math.min(0,dx*nx+dz*nz+Math.max(0,d-.64))
      dx-=nx*into
      dz-=nz*into
      if(!staff && into<0 && !a.route.length) a.dwell=0
    }
    return {dx,dz}
  }
  function tick(dt:number,p:Spot,low:boolean) {
    for(const a of agents) {
      const range=distance(a,p)
      if(dt) update(a,dt,p)
      a.age+=dt
      a.model.visible=range<(low?18:36)
      if(a.model.visible && (!dt || range<6 || a.age>=(low ? .12 : .065))) {
        pose(a,Math.min(.14,a.age))
        a.age=0
      }
    }
  }
  tick(0,player,false)
  return { tick,slide,near:(p:Spot,yaw?:number)=>nearest(p,yaw)?.guide,
    occupied(p:Spot) {
      return agents.some(a=>distance(a,p)<.91 || (!!a.goal.seat && distance(a.goal,p)<.88))
    },
    focus(p:Spot,yaw?:number) {const a=nearest(p,yaw); if(a) pose(a,0,p)},
    setHome(value?:HomeColors) {for(const a of agents) a.colors(value)} }
}
