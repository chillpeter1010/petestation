import { FT_TO_METRES as FT, insideFence, type ReplayVenue } from './replayContract'
import type { HitFlight } from './battedFlight'

type Row=Record<string,unknown>
type Route={dx:number;dz:number;distance:number;duration:number;runSeconds:number;faceHome:boolean;reachable:boolean}
export type Defender={venue?:ReplayVenue;pos:number;x:number;z:number;route?:Route}
export type Defense={players:Defender[];team:string;home:boolean|null;showCatcher:boolean}
const defaults:Record<number,[number,number]>={
  2:[0,-4.8],3:[65,91],4:[34,139],5:[-65,94],6:[-33,140],
  7:[-133,261],8:[0,319],9:[133,261]
}
const reaction=.13, maxSpeed=7.5, gloveReach=.48
const smooth=(v:number)=>{const u=Math.max(0,Math.min(1,v));return u*u*(3-2*u)}

export function defensiveLineup(row:Row,path?:HitFlight|null,venue=path?.venue):Defender[]{
  const averages=row.defense_ft as Record<string,unknown>|undefined
  const pull=row.stand==='L'?1:row.stand==='R'?-1:0
  const inside=String(row.if_fielding_alignment??'')
  const outside=String(row.of_fielding_alignment??'')
  return [2,3,4,5,6,7,8,9].map(pos=>{
    const sample=averages?.[pos]
    const feet=Array.isArray(sample)&&sample.length===2&&sample.every(Number.isFinite)?sample:defaults[pos]
    let x=feet[0]*FT,z=-feet[1]*FT
    if(pos>=3 && pos<=6){
      const middle=pos===4||pos===6
      const shift=inside==='Infield shade'?2.2:inside==='Strategic'?3.2:/shift/i.test(inside)?4.2:0
      x+=pull*shift*(middle?1:.28)
      if(inside==='Strategic')z+=middle?1.4:2
      if(pos===3 && Array.isArray(row.bases_before) && row.bases_before[0]){
        x+=(18.6-x)*.8;z+=(-20.3-z)*.8
      }
    }else if(pos>=7 && outside==='Strategic')x+=pull*4.5
    const start=insideFence(venue,x,z)
    x=start.x;z=start.z
    const player:Defender={pos,x,z,venue}
    if(path?.end!=='catch'||path.catchPosition!==pos||pos===2)return player
    const [tx,,tz]=path.nodes[path.nodes.length-1].xyz
    const duration=Math.max(.01,path.duration-reaction)
    // With time to spare, get behind the ball, brake and square up to home.
    // Leave the bounded pursuit for long runs and low liners unchanged.
    const depth=Math.hypot(tx,tz)||1
    const behindX=tx+gloveReach*tx/depth-x,behindZ=tz+gloveReach*tz/depth-z
    const toStand=Math.hypot(behindX,behindZ)
    const settleRun=Math.max(.42,toStand/4.8)
    if(pos>=7 && settleRun+.45<=duration){
      player.route={dx:behindX/(toStand||1),dz:behindZ/(toStand||1),distance:toStand,
        duration,runSeconds:settleRun,faceHome:true,reachable:true}
      return player
    }
    const dx=tx-x,dz=tz-z,length=Math.hypot(dx,dz),norm=length||1
    // Integrate a trapezoidal velocity profile with smooth start and stop.
    // For a known catch allow a bounded adjustment of the estimated starting
    // position. Never move an implausibly distant player straight to the ball.
    const budget=duration*maxSpeed*.8
    const adjustment=Math.min(pos>=7?12:8,Math.max(0,length-gloveReach-budget))
    player.x+=dx/norm*adjustment
    player.z+=dz/norm*adjustment
    const travel=Math.max(0,length-adjustment-gloveReach)
    player.route={dx:dx/norm,dz:dz/norm,duration,runSeconds:duration,faceHome:false,
      distance:Math.min(travel,budget),reachable:travel<=budget+1e-6}
    return player
  })
}

// Absolute time and distance keep both the route and the step cycle seekable.
export function defensePose(p:Defender,elapsed:number){
  const yaw=p.pos===2?Math.PI:Math.atan2(-p.x,-p.z)
  const route=p.route
  if(!route)return {...insideFence(p.venue,p.x,p.z),yaw,speed:0,travel:0,catching:0}
  const u=Math.max(0,Math.min(1,(elapsed-reaction)/route.runSeconds))
  const edge=Math.min(u,1-u)
  const ramp=edge<.2?edge*edge/.4:edge-.1
  const travel=route.distance*(u<=.5?ramp:.8-ramp)/.8
  const speed=route.distance/(route.runSeconds*.8)*Math.min(1,edge/.2)
  const delta=Math.atan2(route.dx,route.dz)-yaw
  // Shuffle for tiny corrections instead of spinning to run a single step.
  const turn=smooth(u/.25)*(route.faceHome?smooth(route.distance/1.75):1)
  const {x,z}=insideFence(p.venue,p.x+route.dx*travel,p.z+route.dz*travel)
  let facing=yaw+Math.atan2(Math.sin(delta),Math.cos(delta))*turn
  if(route.faceHome){
    const back=Math.atan2(-x,-z)-facing
    const settle=smooth((elapsed-reaction-route.runSeconds+.13)/.4)
    facing+=Math.atan2(Math.sin(back),Math.cos(back))*settle
  }
  const reach=route.faceHome?smooth(1+(elapsed-reaction-route.duration)/.42):smooth((u-.68)/.32)
  return {x,z,travel,speed,yaw:facing,catching:route.reachable?reach:0}
}
