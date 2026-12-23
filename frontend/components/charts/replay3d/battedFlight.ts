import { FT_TO_METRES as FT, fenceGap, worldPoint, type ReplayPoint, type ReplayVenue } from './replayContract'

type XYZ=[number,number,number]
type Node={t:number;xyz:XYZ}
type FlightEnd='ground'|'landing'|'catch'|'range'|'limit'
export type HitFlight={
  venue?:ReplayVenue
  carryAdjusted?:boolean
  catchLabel:string|null;catchPosition:number|null;nodes:Node[];duration:number;apex:number;end:FlightEnd
  bearing:number;metres:number;direction:[number,number]
}
export type HitFrame={path:HitFlight;resultTime:number|null;elapsed:number;hold:number;xyz:XYZ;index:number;follow:boolean}
type Report={
  state:'flight'|'foul'|'no-direction'|'no-pitch'|'point-only'|'invalid'
  point:XYZ|null;flight:HitFlight|null
}

// Presentation time only. A spray point gives neither catch time nor height.
export const CATCH_REVIEW_SECONDS=2
function recordedCatch(row:Record<string,unknown>){
  if(!['field_out','sac_fly','double_play','sac_fly_double_play','triple_play'].includes(String(row.events)))return null
  const result=row.play_result as {movements?:{start:number;out:boolean;credits?:{position:number;type:string}[]}[];description?:string}|undefined
  const match=String(row.des||result?.description||'').match(/\b(?:(?:(?:flies|lines|pops) out|hits a sacrifice fly)(?: (?:sharply|softly))? to|(?:flies|lines|pops) into a (?:double|triple) play,) (right fielder|center fielder|left fielder|first baseman|second baseman|third baseman|shortstop|pitcher|catcher)\b/i)
  const positions:Record<string,[number,string]>={
    'right fielder':[9,'右外野'],'center fielder':[8,'中外野'],'left fielder':[7,'左外野'],
    'first baseman':[3,'一壘'],'second baseman':[4,'二壘'],'third baseman':[5,'三壘'],
    shortstop:[6,'游擊'],pitcher:[1,'投手'],catcher:[2,'捕手']
  }
  // Only the batter's direct airborne putout identifies the catcher.
  // A relay/force on a runner must not redirect the fly ball.
  const credits=result?.movements?.find(m=>m.start===0 && m.out)?.credits
  const direct=credits?.length===1 && credits[0].type==='f_putout'
    && ['fly_ball','line_drive','popup'].includes(String(row.bb_type))
      ? Object.values(positions).find(([pos])=>pos===credits[0].position) : undefined
  const recipient=direct??(match && positions[match[1].toLowerCase()])
  if(!recipient)return null
  const [pos,name]=recipient
  return {pos,label:name+'接殺'}
}
export function hitPlaybackSeconds(path?:HitFlight|null){
  if(!path)return 0
  const review=path.end==='catch' ? CATCH_REVIEW_SECONDS : path.end==='landing' ? .95 : 0
  return path.duration+review
}

function numberOf(value:unknown){
  return typeof value==='number' && Number.isFinite(value)?value:null
}

// Official full_spray feet constrain XY only. Height and timing are estimates.
export function planHit(row:Record<string,unknown>|null|undefined,points:ReplayPoint[],venue?:ReplayVenue):Report|null{
  const event=String(row?.description??'').trim().toLowerCase()
  if(!row)return null
  if(/^(foul|foul_tip|foul_bunt|bunt_foul_tip)$/.test(event))return {state:'foul',point:null,flight:null}
  if(!/^hit_into_play(?:_no_out|_score)?$/.test(event))return null
  const x=numberOf(row.spray_x_ft),y=numberOf(row.spray_y_ft)
  if(row.spray_state!=='official_feet'||x===null||y===null)return {state:'no-direction',point:null,flight:null}
  const point:XYZ=[x*FT,0,-y*FT]
  const plate=points.at(-1)
  if(!plate)return {state:'no-pitch',point,flight:null}
  const ev=numberOf(row.launch_speed),la=numberOf(row.launch_angle)
  if(ev===null||la===null)return {state:'point-only',point,flight:null}
  if(Math.hypot(x,y)<.5)return {state:'invalid',point,flight:null}
  const origin=worldPoint(plate)
  const dx=point[0]-origin[0],dz=point[2]-origin[2],range=Math.hypot(dx,dz)
  if(!(ev>0 && ev<=150 && Math.abs(la)<=90 && origin[1]>.037 && range>.15 && range<200)){
    return {state:'invalid',point,flight:null}
  }
  // Integrate in the vertical plane with gravity, quadratic drag, and a
  // generic lift term for airborne balls. No spin, wind or park-specific fit.
  const caught=recordedCatch(row)
  const catchLabel=caught?.label??null
  const landing=['single','double','triple'].includes(String(row.events))
    && ['line_drive','fly_ball','popup'].includes(String(row.bb_type))
  // A caught ball ends above the marked point. Hits meet the turf there.
  // Never treat a grounder's fielding coordinate as its first bounce.
  // A chart point beyond the boundary is not a measured clearance or landing.
  const wall=fenceGap(venue,point[0],point[2])
  const anchor=catchLabel ? 1.45 : landing && wall<0 ? .037 : null
  const direction:[number,number]=[dx/range,dz/range]
  // Keep the raw chart point intact. Bound only the estimated catch.
  let boundRange=range
  if(caught && wall> -1.5){
    let lo=0,hi=range
    for(let i=0;i<28;i++){
      const mid=(lo+hi)*.5
      if(fenceGap(venue,origin[0]+mid*direction[0],origin[2]+mid*direction[1])> -1.5)hi=mid
      else lo=mid
    }
    boundRange=lo
  }
  const grounder=row.bb_type==='ground_ball'||row.bb_type==='bunt_grounder'
  const nodes:Node[]=[{t:0,xyz:origin}]
  const speed=ev*.44704,rad=la*Math.PI/180
  const lift=la>0 && !grounder ? .00155 : 0
  let vx=speed*Math.cos(rad),vy=speed*Math.sin(rad)
  let firstGround=-1
  let distance=0,h=origin[1],apex=0,peak=h,end:FlightEnd='limit'
  const dt=1/120
  for(let i=1;i<=1200;i++){
    const v=Math.hypot(vx,vy)
    const ax=-v*(.0055*vx+lift*vy)
    const ay=-9.80665+v*(lift*vx-.0055*vy)
    const ds=Math.max(0,(vx+.5*ax*dt)*dt),dh=(vy+.5*ay*dt)*dt
    const ground=dh<0?(h-.037)/-dh:Infinity
    const bound=ds>0 && !grounder && (anchor!==null || (wall<0 && row.events!=='home_run'))?(boundRange-distance)/ds:Infinity
    if(ground<=1 && firstGround<0)firstGround=i
    const f=Math.min(1,anchor===null?ground:Infinity,bound)
    distance+=ds*f
    h+=dh*f
    vx=Math.max(0,vx+ax*dt)
    vy+=ay*dt
    const t=(i-1+f)*dt
    nodes.push({t,xyz:[origin[0]+direction[0]*distance,h,origin[2]+direction[1]*distance]})
    if(h>peak){peak=h;apex=t}
    if(bound<=1 || (anchor===null && ground<=1)){
      end=anchor===null && ground<=bound?'ground':'range'
      break
    }
    // Inconsistent source (e.g. a near-vertical launch with a distant point).
    if(firstGround>0 && i-firstGround>180)return {state:'invalid',point,flight:null}
  }
  const duration=nodes[nodes.length-1].t
  if(end==='ground')nodes[nodes.length-1].xyz[1]=.037
  // A verified chart point outside the park constrains horizontal carry,
  // regardless of the official outcome. If the uncalibrated ball falls short,
  // solve dx/dt = v0/(1+k*v0*t) for the weakest change consistent with XY.
  // Reject large corrections, acceleration, or any change to height or time.
  const horizontal=speed*Math.cos(rad)
  let carryAdjusted=false
  if(end==='ground' && !grounder && wall>0 && la>0 && distance<range &&
      range<=distance*1.15 && range<horizontal*duration){
    const carry=(k:number,t:number)=>Math.log1p(k*horizontal*t)/k
    let lo=0,hi=.02
    for(let i=0;i<32;i++){
      const mid=(lo+hi)/2
      if(carry(mid,duration)>range)lo=mid
      else hi=mid
    }
    for(const n of nodes){
      const d=carry(hi,n.t)
      n.xyz[0]=origin[0]+direction[0]*d
      n.xyz[2]=origin[2]+direction[1]*d
    }
    carryAdjusted=true
    distance=range
  }
  if(anchor!==null){
    if(end!=='range')return {state:'invalid',point,flight:null}
    // Fit a constant vertical acceleration correction at the chart XY.
    // Its value and first derivative at contact are zero. Preserve initial EV/LA.
    const diff=anchor-nodes[nodes.length-1].xyz[1]
    const residual=diff
    peak=origin[1];apex=0
    for(const n of nodes){
      n.xyz[1]+=residual*(n.t/duration)**2
      if(n.xyz[1]<.037-1e-6)return {state:'invalid',point,flight:null}
      if(n.xyz[1]>peak){peak=n.xyz[1];apex=n.t}
    }
    nodes[nodes.length-1].xyz=boundRange===range?[point[0],anchor,point[2]]:
      [origin[0]+direction[0]*distance,anchor,origin[2]+direction[1]*distance]
    end=catchLabel?'catch':'landing'
  }
  const bearing=Math.atan2(x,y)*180/Math.PI
  return {state:'flight',point,flight:{venue,carryAdjusted,catchLabel,catchPosition:caught?.pos??null,nodes,duration,apex,end,bearing,metres:distance,direction}}
}

export function hitAt(path:HitFlight,elapsed:number,follow:boolean):HitFrame{
  const t=Math.max(0,Math.min(path.duration,elapsed))
  const index=Math.min(path.nodes.length-2,Math.floor(t*120))
  const a=path.nodes[index],b=path.nodes[index+1]
  const f=Math.max(0,Math.min(1,(t-a.t)/(b.t-a.t)))
  const xyz=a.xyz.map((v,k)=>v+(b.xyz[k]-v)*f) as XYZ
  const resultTime=path.catchLabel && elapsed>=path.duration-1e-8
    ? Math.max(0,Math.min(CATCH_REVIEW_SECONDS,elapsed-path.duration)) : null
  return {path,resultTime,elapsed:t,hold:Math.max(0,elapsed-t),index:t>=b.t?index+1:index,xyz,follow}
}

// Evaluate from the preset and absolute time, never the last rendered frame.
// Orbit the focus to avoid travelling through the ball from a pitcher view.
export function chasePose(frame:HitFrame,eye:XYZ,focus:XYZ,fov:number){
  const {path,elapsed,xyz}=frame
  const [ux,uz]=path.direction
  const origin=path.nodes[0].xyz
  const t=Math.min(1,elapsed/Math.min(.54,path.duration))
  const w=t*t*(3-2*t)
  const mix=(a:number,b:number)=>a+(b-a)*w
  // Acquire the ball independently of the slower camera swing. Keep a
  // manually framed pitcher or batter from offsetting the shot downfield.
  const lock=Math.min(1,elapsed/Math.min(.15,path.duration))
  const weight=lock*lock*(3-2*lock)
  const target=xyz.map((v,i)=>v+(focus[i]-origin[i])*(1-weight)) as XYZ
  const dx=eye[0]-focus[0],dz=eye[2]-focus[2]
  const start=Math.atan2(dx,dz)
  const diff=Math.atan2(-ux,-uz)+.16-start
  const yaw=start+w*Math.atan2(Math.sin(diff),Math.cos(diff))
  const u=(frame.resultTime??0)/CATCH_REVIEW_SECONDS
  const pullback=u*u*(3-2*u)
  const r=mix(Math.hypot(dx,dz),9)+7*pullback
  const position:XYZ=[target[0]+r*Math.sin(yaw),Math.max(.2,target[1]+mix(eye[1]-focus[1],3.6)+9*pullback),target[2]+r*Math.cos(yaw)]
  return {position,target,fov:mix(fov,50)}
}
