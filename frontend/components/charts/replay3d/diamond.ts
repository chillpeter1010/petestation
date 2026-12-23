import { DELIVERY_TAIL_SECONDS, FT_TO_METRES as FT, insideFence } from './replayContract'
import { wallHit, standHit } from './parkContact'
import type { HitFlight } from './battedFlight'
import { defensePose, type Defender } from './defense'

type XYZ=[number,number,number]
type Row=Record<string,unknown>
type Credit={position:number;type:string}
type Move={start:number;end:number;out:boolean;order?:number;credits:Credit[]}
export const coveringPitcher:Defender={pos:1,x:0,z:-16.65}
type Key={t:number;xyz:XYZ;label:string}
type Run={start:number;end:number;out:boolean;begin:number;finish:number;turnBack?:boolean}
type Job={pos:number;player:Defender;from:number;arrive:number;until:number;goal:XYZ;throwTo?:XYZ;ground:boolean
  bag?:XYZ;carry?:{x:number;z:number;yaw:number}}
export type Play={keys:Key[];jobs:Job[];runs:Run[];finish:number;duration:number;call:string;wall:string;flightTime:number;landing?:Key;cleared?:boolean;difference?:string;contact?:Key}
export type PlayFrame={plan:Play;t:number;ball?:XYZ;holder?:{pos:number;right:boolean};label:string;call:number;review:number;running:boolean}
const side=90*FT/Math.SQRT2
const plate:XYZ=[0,0,0]
const bags:XYZ[]=[plate,[side,0,-side],[0,0,-2*side],[-side,0,-side],plate]
const radius=.037
const reaction=.09,runRate=6
const setupLimit=(pos:number)=>pos<=2?0:pos>=7?12:8
const gloveReach=(height:number,ground:boolean)=>ground && height<.65 ? .20 : .39
const distance=(a:XYZ,b:XYZ)=>Math.hypot(b[0]-a[0],b[2]-a[2])
export const saturate=(v:number)=>Math.max(0,Math.min(1,v))
export const easeUnit=(v:number)=>{const s=saturate(v);return s*s*(3-2*s)}
export const mixPoint=(a:XYZ,b:XYZ,s:number):XYZ=>[a[0]+s*(b[0]-a[0]),a[1]+s*(b[1]-a[1]),a[2]+s*(b[2]-a[2])]
function dirt([x,,z]:XYZ){
  const depth=-z,lateral=Math.abs(x)
  return Math.hypot(x,z)<11*FT || Math.hypot(x,z+59*FT)<9*FT ||
    (Math.abs(lateral-depth)<1.3 && depth<side) ||
    (lateral+depth>2*side-4 && Math.hypot(x,z+59*FT)<95*FT && lateral<depth+2)
}

// The historical row is immutable. Replace only the presentation timeline
// from the first contact onward, even when the official result differs.
function continueBall(play:Play,path:HitFlight,homeRun:boolean){
  if(path.end==='catch')return
  const keys=play.keys,step=1/120,gravity=9.80665
  let start=path.nodes.at(-1)!,before=path.nodes.at(-2)!
  let contact:ReturnType<typeof wallHit>
  for(let i=1;i<path.nodes.length;i++){
    const a=path.nodes[i-1],b=path.nodes[i]
    contact=wallHit(path.venue,a.xyz,b.xyz)
    if(!contact)continue
    const f=contact.fraction
    start={xyz:mixPoint(a.xyz,b.xyz,f),t:a.t+f*(b.t-a.t)}
    before=a
    if(f<1e-6 && i>1)before=path.nodes[i-2]
    break
  }
  if(!contact && (path.end==='limit'||path.end==='range'))return
  const dt=Math.max(.000001,start.t-before.t)
  let speed=distance(start.xyz,before.xyz)/dt
  let vy=(start.xyz[1]-before.xyz[1])/dt
  let [ux,uz]=path.direction
  let [x,h,z]=start.xyz,t=start.t
  // Rim speed (radius * angular velocity), positive for topspin. No
  // measured spin is available, so start neutral and carry it between hops.
  let rim=0
  function resolve(hit:NonNullable<typeof contact>){
    const {nx,nz,kind}=hit
    const key={t,xyz:[x,h,z] as XYZ,label:kind}
    play.contact??=key
    keys.push(key)
    if(kind==='越牆'){
      play.cleared=true
      play.wall=homeRun?'越牆 · 全壘打':'推估越牆'
      return
    }
    play.wall=kind
    const normal=ux*nx+uz*nz
    // A padded wall damps the normal component more than the tangential one.
    const dx=.78*(ux-normal*nx)-.49*normal*nx
    const dz=.78*(uz-normal*nz)-.49*normal*nz
    const ratio=Math.hypot(dx,dz)||1
    ux=dx/ratio;uz=dz/ratio;speed*=ratio;rim=0
    vy=kind==='擦牆頂'?Math.max(1.1,Math.abs(vy)*.42):vy*.74
    x-=nx*.0001;z-=nz*.0001
  }
  if(contact)resolve(contact)
  else keys.push({t,xyz:[x,h,z],label:'落地'})
  for(let i=0;i<1200;i++){
    const previous:XYZ=[x,h,z],now=t
    const onDirt=dirt([x,h,z])
    const friction=onDirt ? .40 : .36
    if(h<=radius && vy<0){
      // Oblique impact: normal impulse limits the change in tangential
      // speed. Stop slipping at v = Rω (I = 0.4 m R²), never tax a tiny
      // hop the same as the first impact. Surface values are estimates.
      const normal=-vy,restitution=onDirt ? .54 : .44
      const impulse=Math.min(Math.max(0,speed-rim)/3.5,friction*(1+restitution)*normal)
      speed-=impulse
      rim+=2.5*impulse
      vy=normal*restitution
      if(vy<.32)vy=0
    }
    const oldSpeed=speed,oldVy=vy
    const rolling=h<=radius && vy===0
    // Split the final step of each hop exactly at the surface.
    const impact=rolling?Infinity:(vy+Math.sqrt(vy*vy+2*gravity*(h-radius)))/gravity
    const delta=Math.min(step,impact)
    const slip=rolling?Math.min(Math.max(0,speed-rim)/3.5,friction*gravity*delta):0
    const drag=.0055*Math.hypot(speed,vy)
    const resistance=rolling?(onDirt?1.05:1.65):0
    const next=Math.max(0,speed-slip-(resistance+drag*speed)*delta)
    const advance=(speed+next)*.5*delta
    x+=ux*advance;z+=uz*advance;t+=delta
    speed=next
    rim=Math.min(speed,rim+2.5*slip)
    if(!rolling){
      h=impact<=step?radius:h+vy*delta-.5*gravity*delta*delta
      vy-=(gravity+drag*vy)*delta
    }
    const nextPoint:XYZ=[x,h,z]
    if(play.cleared){
      const hit=standHit(path.venue,previous,nextPoint)
      if(hit || h<=radius || i===1199){
        const f=hit?.fraction??1
        const label=hit?.surface==='水面'?'落入泳池':hit?'碰到'+hit.surface:'越牆後超出場景'
        play.landing={t:now+delta*f,xyz:mixPoint(previous,nextPoint,f),label}
        keys.push(play.landing)
        break
      }
      keys.push({t,xyz:nextPoint,label:'越牆後飛行'})
      continue
    }
    const hit=wallHit(path.venue,previous,nextPoint)
    if(hit){
      const f=hit.fraction
      ;[x,h,z]=mixPoint(previous,nextPoint,f)
      t=now+delta*f
      speed=oldSpeed+(speed-oldSpeed)*f
      vy=oldVy+(vy-oldVy)*f
      resolve(hit)
      continue
    }
    keys.push({t,xyz:nextPoint,label:rolling?(slip>0?'滑行':'滾動'):'反彈'})
    if(rolling&&speed<.05)break
  }
  if(homeRun && !play.cleared){
    play.difference='未推估到越牆，保留官方全壘打'
    if(!play.wall)play.wall='全壘打 · 官方結果'
  }else if(!homeRun && play.cleared)play.difference='推估越牆，保留官方場內結果'
}


function pickup(play:Play,actor:Defender,ground:boolean,point:XYZ){
  const keys=play.keys
  // An infield chart point can lie well short of the credited outfielder.
  // Search the moving ball's timeline; never freeze it at the chart point.
  const infield=ground && actor.pos<7
  let best=-1,cost=Infinity
  for(let i=0;i<keys.length;i++){
    const {xyz,t}=keys[i]
    if(xyz[1]>1.55)continue
    const travel=Math.hypot(xyz[0]-actor.x,xyz[2]-actor.z)-gloveReach(xyz[1],true)
    const setup=Math.max(0,travel-Math.max(0,t-reaction)*runRate)
    if(setup>setupLimit(actor.pos))continue
    const score=infield?distance(xyz,point):t+setup/runRate
    if(score<cost){best=i;cost=score}
    if(!infield && !setup)break
  }
  if(best<0)return
  keys.length=best+1
  if(play.contact && play.contact.t>keys[best].t){play.wall='';play.contact=undefined}
  return keys[best]
}

// Only terminal-pitch credits can authorize a throw or a putout at a base.
function field(play:Play,moves:Move[],path:HitFlight,players:Defender[],ground:boolean,point:XYZ){
  if(play.cleared)return
  const caught=path.end==='catch'
  const sorted=[...moves].sort((a,b)=>(a.order??99)-(b.order??99))
  const outs=sorted.filter(m=>m.out && (!caught || m.start>0) && m.credits.some(c=>c.type==='f_putout'))
  if(caught && !outs.length)return
  const player=(pos?:number|null)=>pos===1?coveringPitcher:players.find(p=>p.pos===pos)
  const actor=player(caught?path.catchPosition:sorted.flatMap(m=>m.credits)[0]?.position)
  if(!actor || (caught && !actor.route?.reachable))return
  const end=caught?path.nodes.at(-1):pickup(play,actor,ground,point)
  if(!end)return
  const keys=play.keys,start=end.xyz
  let t=end.t
  let job:Job={pos:actor.pos,player:actor,from:0,arrive:t,until:t+.45,goal:start,ground:!caught}
  play.jobs.push(job)
  const add=(xyz:XYZ,label:string)=>keys.push({t,xyz,label})
  add(start,caught?'接殺':'接球')
  let ball:XYZ=[start[0],1.12,start[2]]
  t+=caught ? .45 : .31
  add(ball,caught?'收球':'起身')
  for(const runner of outs){
    const receiver=runner.credits.find(c=>c.type==='f_putout')?.position
    const cover=player(receiver)
    if(!receiver || !cover || runner.end<runner.start || (runner.end===runner.start && !caught))continue
    if(caught && receiver!==job.pos && !runner.credits.some(c=>c.type==='f_assist' && c.position===job.pos))continue
    const base=bags[runner.end]
    const target:XYZ=[base[0],1.22,base[2]]
    const same=job.pos===receiver
    if(same){
      job.until=t
      const {x,z,yaw,glove}=poseAt(job,t)
      const carry={x,z,yaw}
      const begin=t
      t+=reaction+Math.max(.18,Math.hypot(carry.x-base[0],carry.z-base[2])/runRate)
      job={pos:receiver,player:cover,carry,bag:base,from:begin,arrive:t,until:t+.4,goal:target,ground:false}
      job.goal=poseAt(job,t).glove
      play.jobs.push(job)
      keys.push({t:begin,xyz:glove,label:'持球跑壘'})
    }else{
      job.throwTo=base
      const duration=Math.max(.28,distance(ball,target)/31)
      const ready=Math.hypot(cover.x-base[0],cover.z-base[2])/runRate+.16
      t=Math.max(t+.36,ready-duration)
      job.until=t
      keys.push({t:t-exchange,xyz:poseAt(job,t-exchange).glove,label:'換手'})
      const release=poseAt(job,t).hand
      // Cover the bag with the feet, present the pocket towards the throw.
      const dir=Math.atan2(release[0]-base[0],release[2]-base[2])
      target[0]+=.42*Math.sin(dir);target[2]+=.42*Math.cos(dir)
      add(release,'傳球')
      const begin=t
      for(let i=1;i<=36;i++){
        const s=i/36,xyz=mixPoint(release,target,s)
        xyz[1]+=4.9033*duration*duration*s*(1-s)
        t=begin+duration*s
        add(xyz,'傳球')
      }
      job={pos:receiver,player:cover,bag:base,from:0,arrive:t,until:t+.4,goal:target,ground:false}
      play.jobs.push(job)
    }
    ball=job.goal
    const label=runner.start===runner.end?'回壘出局':'封殺'
    add(ball,label)
    const run=play.runs.find(r=>r.start===runner.start)
    if(run)run.finish=t+.15
    t+=.15;add(ball,label)
  }
}

export function buildPlay(row:Row,path:HitFlight|null|undefined,point:XYZ|null|undefined,players:Defender[],platePoint:XYZ):Play{
  const event=String(row.events||'')
  const result=row.play_result as {movements?:Move[]}|undefined
  const moves=(result?.movements??[]).filter(m=>Number.isInteger(m.start)&&m.start>=0&&m.start<=3&&
    Number.isInteger(m.end)&&m.end>0&&m.end<=4&&Array.isArray(m.credits))
  const description=String(row.description)
  const inPlay=!!path || description.startsWith('hit_into_play')
  const call=inPlay||/foul|hit_by_pitch|in_play/.test(description)?'':
    event==='strikeout'?'三振':/strike|missed_bunt/.test(description)?'好球':/ball|pitchout/.test(description)?'壞球':''
  const play:Play={keys:[],jobs:[],runs:[],duration:0,finish:0,call,wall:'',flightTime:path?.duration??0}
  const hr=event==='home_run'
  const occupied=Array.isArray(row.bases_before)?row.bases_before:[]
  for(let start=0;start<=3;start++){
    const move=moves.find(m=>m.start===start)
    if(!start && !inPlay && (!move || move.out))continue
    if(start && !occupied[start-1]&&!move)continue
    const end=move?.end??start
    const turnBack=!!start && end===start
    const out=move?.out??(!start && path?.end==='catch')
    const begin=(path?.end==='catch' && start && !turnBack?path.duration:0)+(start ? .12 : .32)
    // A batter on a caught fly breaks towards first, then leaves the play.
    let finish=begin+Math.max(0,end-start)*(hr?4.9:inPlay?3.95:5.3)
    if(turnBack)finish=inPlay?(path?.duration??0)+.65:.65
    if(!start && path?.end==='catch')finish=path.duration
    if(!start && !move && !out)continue
    play.runs.push({start,end,begin,finish,out,turnBack})
  }
  if(path && point){
    const ground=row.bb_type==='ground_ball'||row.bb_type==='bunt_grounder'
    continueBall(play,path,hr)
    if(!hr)field(play,moves,path,players,ground,point)
  }else if(call){
    const [x,y]=platePoint
    play.keys.push({t:0,xyz:platePoint,label:'到壘'},{t:.04,xyz:[x,Math.max(.12,y-.10),.97],label:'捕手接球'})
  }
  const lastBall=play.keys.at(-1)?.t
  if(play.contact)play.flightTime=play.contact.t
  play.finish=Math.max(call ? .53 : .2,lastBall??0,play.flightTime,...play.runs.map(r=>r.finish))
  play.duration=Math.max(DELIVERY_TAIL_SECONDS,play.finish+(path?.end==='catch'?2:event?1.1:.28))
  return play
}

export function samplePlay(plan:Play,t:number):PlayFrame{
  const {keys,finish}=plan
  let ball:XYZ|undefined,label=''
  if(keys.length && t>=keys[0].t){
    let lo=0,hi=keys.length
    while(hi-lo>1){
      const mid=(lo+hi)>>1
      if(keys[mid].t<=t)lo=mid
      else hi=mid
    }
    const a=keys[lo],b=keys[hi]
    ball=b?mixPoint(a.xyz,b.xyz,(t-a.t)/(b.t-a.t)):a.xyz
    label=a.label
  }
  const active=plan.jobs.filter(j=>t>=(j.carry?j.from:j.arrive)).at(-1)
  let holder:PlayFrame['holder']
  if(active && (!active.throwTo || t<active.until)){
    const pose=poseAt(active,t)
    const right=!!active.throwTo && t>=active.until-exchange
    holder={pos:active.pos,right}
    ball=right?pose.hand:pose.glove
  }
  if(plan.call && t>.18)label=plan.call
  const running=plan.runs.some(r=>!r.start && t>=r.begin)
  const scores=plan.runs.some(r=>r.end===4 && !r.out)
  if(t>=(keys.at(-1)?.t??Infinity)+.2 && t<finish && running)label='跑壘'
  if(t>=finish && scores)label='得分'
  if(plan.wall && t>=finish)label=plan.wall
  const firstScore=Math.min(...plan.runs.filter(r=>r.end===4&&!r.out).map(r=>r.finish))
  const review=scores?easeUnit((t-firstScore+1.15)/.93):
    plan.runs.some(r=>r.out)||plan.call==='三振'?easeUnit((t-finish+.25)/.83):0
  if(plan.landing && t>=plan.landing.t && t<finish)
    label=t<plan.landing.t+.65?plan.landing.label:running?'繞壘':plan.wall
  return {plan,t,ball,holder,label,call:plan.call?easeUnit((t-.11)/.18)*(1-easeUnit((t-.59)/.38)):0,review,running}
}

export function runnerPose(run:Run,t:number,left:boolean){
  const {start,end,finish,begin,turnBack,out}=run
  if((!start && t<begin) || ((out||end===4) && t>finish+.16))return
  const origin:XYZ=start?bags[start]:[left ? .91 : -.91,0,.05]
  const steps=Math.max(1,end-start)
  const duration=Math.max(.01,finish-begin)
  const lead=start ? .072 : 0
  const u=saturate((t-begin)/duration)
  let progress=lead+(steps-lead)*u
  let speed=u>0&&u<1?(steps-lead)*90*FT/duration:0
  if(turnBack && out){
    // A doubled-off runner is still short of the bag when the throw arrives.
    const retreat=Math.min(.96,duration*.52)
    const turn=finish-retreat
    const extra=Math.min(.14,Math.max(0,turn-begin)*.16)
    progress=(lead+extra*easeUnit((t-begin)/(turn-begin)))*(1-easeUnit((t-turn)/retreat))
    speed=t>begin&&t<finish?(t<turn?3.5:5.8):0
  }else if(turnBack){
    const extra=.06*easeUnit(t/.4)*easeUnit((finish-.65)/.4)
    progress=(lead+extra)*(1-easeUnit((t-finish+.55)/.55))
    speed=t>0&&(t>finish-.55||t<.4)&&t<finish?4:0
  }else if(out && duration<3.9){
    progress=lead+(1-lead)*saturate((t-begin)/3.95)
    speed=t>begin&&t<finish?6.94:0
  }
  const leg=Math.min(steps-1,Math.floor(progress)),a=leg?bags[start+leg]:origin,b=bags[start+leg+1]
  const [x,,z]=mixPoint(a,b,progress-leg)
  // Ease the turn around each bag while still touching the base.
  const corner=Math.round(progress)
  const rounding=corner>0&&corner<steps ? easeUnit((progress-corner+.09)/.18) : 0
  const heading=corner>0&&corner<steps ? Math.PI*(.75+.5*(corner-1+rounding)) : Math.atan2(b[0]-a[0],b[2]-a[2])
  const returning=turnBack && t>=finish-(out?Math.min(.96,duration*.52):.55)
  const yaw=speed?heading+(returning?Math.PI:0):Math.atan2(-x,-18-z)
  return {x,z,yaw,speed,travel:Math.abs(progress-lead)*90*FT}
}

const exchange=.31
const turnAngle=(angle:number)=>Math.atan2(Math.sin(angle),Math.cos(angle))

function routeAt(job:Job,t:number){
  const p=job.player,prior=job.carry
  if(!job.ground && !job.bag && p.route?.faceHome)return defensePose(p,t)
  const a:XYZ=prior?[prior.x,0,prior.z]:[p.x,0,p.z],b=job.bag??job.goal
  const duration=Math.max(.05,job.arrive-job.from-reaction)
  const u=saturate((t-job.from-reaction)/duration)
  const len=distance(a,b)||.001
  const stride=Math.max(0,len-(job.bag?0:gloveReach(b[1],job.ground)))
  const travel=Math.min(stride,duration*runRate)
  const adjustment=prior?0:Math.min(setupLimit(p.pos),stride-travel)
  const edge=Math.min(u,1-u),ramp=edge<.2?edge*edge/.4:edge-.1
  const moved=travel*(u<=.5?ramp:.8-ramp)/.8
  const [px,,pz]=mixPoint(a,b,(adjustment+moved)/len)
  const {x,z}=insideFence(p.venue,px,pz)
  const speed=travel*Math.min(1,edge/.2)/(.8*duration)
  const heading=Math.atan2(b[0]-a[0],b[2]-a[2])
  const initial=prior?.yaw??(p.pos===2?Math.PI:Math.atan2(-p.x,-p.z))
  let yaw=initial+easeUnit(u/.22)*turnAngle(heading-initial)
  if(job.bag && !prior){
    const face=Math.atan2(job.goal[0]-b[0],job.goal[2]-b[2])
    yaw+=easeUnit((u-.66)/.34)*turnAngle(face-yaw)
  }
  return {x,z,yaw,speed,travel:moved}
}

// Evaluate the ball sockets and the route on the same absolute clock. The
// planner samples this at release too, so a seek never needs a previous pose.
function poseAt(job:Job,t:number){
  const prior=job.carry,b=job.bag??job.goal
  const {x,z,yaw:facing,speed,travel}=routeAt(job,t)
  let yaw=facing
  const age=t-job.arrive
  const gatherTime=age-(!job.ground&&!job.bag ? .14 : 0)
  const dt=job.throwTo?t-job.until:-Infinity
  const load=easeUnit((dt+exchange)/.18)
  const drive=easeUnit((dt+.13)/.15)
  const follow=easeUnit(dt/.25)
  if(job.throwTo){
    const aim=Math.atan2(job.throwTo[0]-x,job.throwTo[2]-z)
    yaw+=easeUnit(gatherTime/(job.bag ? .19 : .29))*turnAngle(aim-yaw)-.68*load*(1-drive)+.24*follow
  }
  const local=(l:number,h:number,f:number):XYZ=>[x+Math.cos(yaw)*l+Math.sin(yaw)*f,h,z-Math.sin(yaw)*l+Math.cos(yaw)*f]
  const gather=easeUnit(gatherTime/(job.bag ? .14 : .29))
  const reach=prior?1:easeUnit((age+.32)/.32)
  const catching=reach*(1-easeUnit((dt+.08)/.37))
  const throwing=easeUnit((dt+exchange+.14)/.14)*(1-easeUnit((dt-.22)/.22))
  const chest=local(.035,1.23,.36)
  const glove=prior?chest:mixPoint(job.goal,chest,gather)
  const guide=local(.24,1.39,.54)
  const mitt=mixPoint(mixPoint(glove,guide,load),local(.19,1.14,.28),drive)
  // Separate from the pocket, cock behind the shoulder, then lead with
  // the elbow and accelerate over it. The wrist crosses the torso after release.
  const cock=local(-.45,1.76,-.24)
  const high=local(-.44,1.91,.06)
  const release=local(-.30,1.69,.54)
  const arc=4*load*(1-load)
  const hand=dt<-.13?local(.035-.485*load-.22*arc,1.23+.53*load,.36-.6*load+.21*arc):
    dt<-.065?mixPoint(cock,high,(dt+.13)/.065):
    dt<0?mixPoint(high,release,(dt+.065)/.065):mixPoint(release,local(.18,.99,.35),follow)
  return {x,z,yaw,speed,travel,glove:mitt,hand,catching,throwing,load,drive,follow,
    bend:job.ground?saturate((1.13-b[1])/.96)*reach*(1-gather):0}
}

export function jobPose(p:Defender,action:PlayFrame){
  const job=action.plan.jobs.filter(j=>j.pos===p.pos && j.from<=action.t).at(-1)
    ??action.plan.jobs.find(j=>j.pos===p.pos)
  return job && poseAt(job,action.t)
}
