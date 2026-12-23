import * as T from 'three'
import { distance, seatsFor, type Seat, type Spot } from './npcPaths'
import { lockerZ, nearbyStation, type Interior, type Station } from './interiorPlan'
import type { PlazaPhysics, PlazaSolid } from './plazaPhysics'
import type { createCrew } from './parkCrew'
import type { createPlazaWalk } from './plazaWalk'
import type { courtProps } from './courtProps'
import type { createPersonRig } from './personRig'

type Walk = ReturnType<typeof createPlazaWalk>
type Crew = ReturnType<typeof createCrew>
type Rig = ReturnType<typeof createPersonRig>
type Hand = 'l'|'r'
type Target = Spot & {yaw:number}
type Task = 'sit'|'rise'|'take'|'put'|'operate'|'drink'|'smoke'|'extinguish'
type Fixture = NonNullable<PlazaSolid['fixture']>
const { smoothstep } = T.MathUtils
const angle = (r:number)=>Math.atan2(Math.sin(r),Math.cos(r))

// Test the actual segment to an approach point. This also works with moving door descriptors.
function clear(p:Spot,q:Spot,solids:PlazaSolid[]) {
  for(const b of solids) {
    if(b.y+b.h/2<1.14 || b.y-b.h/2>1.14) continue
    const dx=q.x-p.x || 1e-9, dz=q.z-p.z || 1e-9
    const cx=(b.x-p.x)/dx, cz=(b.z-p.z)/dz
    const rx=b.w*.5/Math.abs(dx), rz=b.d*.5/Math.abs(dz)
    if(Math.max(.001,cx-rx,cz-rz)<Math.min(.999,cx+rx,cz+rz)) return false
  }
  return true
}

export function createPlayerActions(walk:Walk, physics:PlazaPhysics, solids:PlazaSolid[],
  stations:Station[], throwingHand:Hand, room?:Interior, ball?:T.Group, props?:ReturnType<typeof courtProps>) {
  const seats=seatsFor(room)
  const fixtures=new Map<string,Fixture>()
  for(const {fixture} of solids) if(fixture) fixtures.set(fixture.key,fixture)
  const home=ball?.position.clone()
  const palm=new T.Vector3()
  const feet=walk.feet
  let seat:Seat|undefined, hand:Hand|undefined, task:Task|undefined
  let amount=0, sit=0, grip=0, reach=0
  let from:Target, to:Target
  let notice='', ttl=0
  let operating:Fixture|undefined
  let lean=0, leaning=false, lift=0, reducedMotion=false
  const resting=()=>task==='drink'||task==='smoke'||task==='extinguish'
  function cancel() {
    if(!resting()) return false
    props?.clear()
    task=undefined
    amount=grip=reach=lift=0
    return true
  }
  function say(text:string) { notice=text; ttl=1.5 }
  function reset() {
    cancel()
    leaning=false
    lean=0
    task=seat=hand=undefined
    operating=undefined
    ttl=amount=sit=grip=reach=0
    if(ball && home) ball.position.copy(home)
    for(const f of fixtures.values()) f.open=false
  }
  function score(q:Spot) {
    const d=distance(feet,q)
    if(d<.16) return d
    const facing=(Math.sin(walk.yaw)*(q.x-feet.x)+Math.cos(walk.yaw)*(q.z-feet.z))/d
    return d+.43*(1-facing)
  }
  function pick(crew?:Crew) {
    let station=room ? nearbyStation(stations,feet) : undefined
    let fixture:Fixture|undefined
    let best=Infinity, chair:Seat|undefined, occupied=false
    let take=false
    if(!task && !seat) {
      if(station) {
        const locker=station.locker
        const q=locker===undefined ? {x:-station.center[0],z:-station.center[2]}
          : {x:locker<16?10.25:-10.25,z:-lockerZ(locker)}
        if(!clear(feet,q,solids)) station=undefined
        else {
          best=score(q)-.22
          fixture=fixtures.get(locker===undefined?station.key:'locker-'+locker)
        }
      }
      for(const s of seats) {
        if(distance(feet,s)>1.22) continue
        const cost=score(s)
        if(cost>=best || !clear(feet,s,solids)) continue
        const busy=!!crew?.occupied(s)
        if(busy && (chair || station)) continue
        best=cost+(busy ? .72 : 0)
        occupied=busy
        chair=s
      }
      if(home) {
        const q={x:-home.x,z:-1.32}
        take=distance(feet,q)<1.08 && score(q)<best && clear(feet,q,solids)
      }
    }
    if(take || chair || seat || task) station=fixture=undefined
    const guide=!station && !task && !seat && !take && (!chair || occupied) ? crew?.near(feet,walk.yaw) : undefined
    const primary=task==='smoke'?'熄菸 · Esc 取消':task==='drink'?'停止喝水':task?'':seat?'起身 · Space':take?(hand?'放回棒球':'拿球'):
      chair && !guide ? (occupied?'座位使用中':'坐下 · '+chair.name):''
    const extra=props && seat && !task ? (leaning?'坐直':'靠背') :fixture?(fixture.open?'關閉':'打開')+(fixture.travel?'抽屜':'櫃門'):''
    return {station,guide,chair,occupied,take,fixture,primary,extra,message:ttl>0?notice:'',
      held:!!hand && grip>0}
  }

  // Reserve only a short, unobstructed alignment. Never snap from the far side of a desk.
  function begin(kind:Task,dest:Target,crew?:Crew) {
    const count=Math.ceil(distance(feet,dest)/.09)
    for(let i=1;i<=count;i++) {
      const x=T.MathUtils.lerp(feet.x,dest.x,i/count),z=T.MathUtils.lerp(feet.z,dest.z,i/count)
      if(!physics.safe({feet:[x,feet.y,z],yaw:dest.yaw}) || crew?.occupied({x,z})) {
        say('請靠近正面再試')
        return false
      }
    }
    from={x:feet.x,z:feet.z,yaw:walk.yaw}
    to=dest
    task=kind
    amount=ttl=0
    walk.release()
    return true
  }
  function use(key:'E'|'F'|'G'|'Space',crew?:Crew) {
    const target=pick(crew)
    if(task) {
      if(key==='E'||key==='Space') {
        if(task==='smoke' && amount>=.5) { task='extinguish'; amount=0 }
        else if(task==='extinguish') return true
        else cancel()
      }
      return true
    }
    if(key==='G' && hand && !target.take) {
      grip=0
      hand=undefined
      if(ball && home) ball.position.copy(home)
      say('棒球已歸位')
      return true
    }
    if(seat) {
      if(key==='F' && props) leaning=!leaning
      if(key==='E'||key==='Space') { leaning=false; begin('rise',seat) }
      return true
    }
    if(key==='Space') return true
    if(target.take && home) {
      const next=hand ?? throwingHand
      if(key==='E' || (key==='G' && hand)) {
        // Corresponds to the full-reach palm anchor in personRig, mirrored for the left hand.
        const x=-home.x+(next==='r' ? .226 : -.226)
        if(begin(hand?'put':'take',{x,z:-home.z-.57,yaw:0},crew)) hand=next
      }
      return true
    }
    if(key==='F' && target.fixture && target.station) {
      const f=target.fixture
      if(f.progress>0 && f.progress<1) return true
      const s=target.station
      const side=hand==='r'?-1:1
      const dest:Target=s.locker===undefined
        ? {x:-s.center[0]+.226*side,z:-s.center[2]+.14,yaw:0}
        : {x:s.locker<16?9.99:-9.99,z:-lockerZ(s.locker)+(s.locker<16?-1:1)*.226*side,
           yaw:s.locker<16?Math.PI/2:-Math.PI/2}
      if (distance(feet,dest)>1.04) say('請靠近櫃體')
      else if(begin('operate',dest,crew)) operating=f
      return true
    }
    if(key!=='E') return true
    const station=target.station
    if(props && station && (station.key==='drink'||station.key==='smoke')) {
      const [x,,z]=station.center
      begin(station.key,{x:-x+(throwingHand==='r' ? .226:-.226),z:-z,yaw:0})
      return true
    }
    if(target.chair && !target.guide) {
      if(target.occupied) say('座位使用中')
      else if(begin('sit',target.chair,crew)) seat=target.chair
      return true
    }
    return false
  }
  function update(dt:number,reduced:boolean,crew?:Crew) {
    ttl=Math.max(0,ttl-dt)
    reducedMotion=reduced
    lean=T.MathUtils.clamp(lean+(leaning?1:-1)*(reduced?1:dt*3),0,1)
    reach=0
    if(seat || hand || task) walk.interruptIdle()
    if(!task) return
    if(resting()) {
      amount+=dt
      if(task==='extinguish') {
        lift=reduced ? 0 : Math.max(0,lift-dt*4)
        reach=reduced?1:smoothstep(amount,.14,.64)
        if(amount>=.82) { cancel(); say('已熄菸') }
        return
      }
      const align=reduced?1:smoothstep(amount,0,.42)
      walk.align(T.MathUtils.lerp(from.x,to.x,align),T.MathUtils.lerp(from.z,to.z,align),
        from.yaw+angle(to.yaw-from.yaw)*align)
      const water=task==='drink', t=water ? amount : (amount%4)
      grip=align
      lift=reduced?1:smoothstep(t,.58,1.3)*(1-smoothstep(t,2,2.76))
      if(water && amount>3) cancel()
      if(!water && amount>12) { task='extinguish'; amount=0 }
      return
    }
    const duration=task==='rise' ? .48 : task==='operate' ? .92 : .8
    amount=reduced?1:Math.min(1,amount+dt/duration)
    const align=smoothstep(amount,0,task==='rise'?1:.4)
    if(operating && amount>=.53) {
      operating.open=!operating.open
      operating=undefined
    }
    if(task==='sit' && amount<.5 && crew?.occupied(to)) {
      sit=0
      task=seat=undefined
      say('座位使用中')
      return
    }
    walk.align(T.MathUtils.lerp(from.x,to.x,align),T.MathUtils.lerp(from.z,to.z,align),
      from.yaw+angle(to.yaw-from.yaw)*align)
    if(task==='sit') sit=smoothstep(amount,.36,1)
    else if(task==='rise') sit=1-smoothstep(amount,0,1)
    else {
      reach=smoothstep(amount,.26,.56)*(1-smoothstep(amount,.66,1))
      if(task==='take') grip=smoothstep(amount,.56,.66)
      if(task==='put') grip=1-smoothstep(amount,.56,.66)
    }
    if(amount===1) {
      if(task==='rise') seat=undefined
      if(task==='put') hand=undefined
      task=undefined
    }
  }
  function pose() {
    if(!hand && !seat && !task) return
    // The empty hand operates the cabinet if the other hand is carrying the ball.
    return {sit,lean,lift,seatHeight:(seat?.seat??.54)-feet.y,stretch:0,glance:0,
      hand:resting()?throwingHand:hand ?? 'r' as Hand,grip,reach:hand && task==='operate'?0:reach,
      freeReach:hand && task==='operate'?reach:0}
  }
  function placeProps(rig:Rig) {
    if(props && resting() && grip>.1) {
      props.place(rig,throwingHand,task==='drink',lift,amount,reach,reducedMotion)
    }
    if(!ball || !home || !ball.parent) return
    if(!hand || !grip) { ball.position.copy(home);return }
    rig.gripPoint(hand,palm)
    ball.parent.worldToLocal(palm)
    ball.position.lerpVectors(home,palm,grip)
  }
  return {reset,cancel,update,pick,use,pose,placeProps,
    get locked() { return !!seat || !!task },
    get aligning() { return !!task },
    get animating() { return !!task || ttl>0 }}
}
