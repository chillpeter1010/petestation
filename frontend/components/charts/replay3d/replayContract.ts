// Historical Statcast data remains in feet: X lateral, Y plate-to-mound, Z up.
// Three.js is right-handed, metres, Y up: (X, Z, -Y) * 0.3048.
export const REPLAY_SCENE_VERSION = 'historical_replay_scene_v1'
export const FT_TO_METRES = 0.3048
export const PARK_WALL={centreZ:-49,radius:71,height:3.4} as const
// Plate-centred distances at 0.25° intervals. Convert once at the API boundary.
export type ReplayVenue={name:string;year?:number;venueId?:number;radii:number[];heights?:number[]}
export function parseVenue(value:unknown):ReplayVenue|undefined{
  const v=value as {name?:string;year?:number;venue_id?:number;state?:string;radii_ft?:unknown[];heights_ft?:unknown[]}|undefined
  if((v?.state!=='estimated' && v?.state!=='sampled')||typeof v.name!=='string'||!v.name.trim()||!Array.isArray(v.radii_ft)
    ||v.radii_ft.length!==361||!v.radii_ft.every(r=>typeof r==='number' && r>200 && r<550))return
  const result:ReplayVenue={name:v.name,radii:v.radii_ft.map(r=>Number(r)*FT_TO_METRES)}
  if(v.state==='sampled'){
    if(!Array.isArray(v.heights_ft)||v.heights_ft.length!==91||
      !v.heights_ft.every(h=>typeof h==='number' && h>0 && h<70))return
    result.heights=v.heights_ft.map(h=>Number(h)*FT_TO_METRES)
    if(Number.isInteger(v.year) && Number.isInteger(v.venue_id)){
      result.year=v.year
      result.venueId=v.venue_id
    }
  }
  return result
}

// Heights are sampled every degree. A large change is a step whose exact
// location is unknown. Estimate it halfway between the two observations.
export function fenceHeight(v:ReplayVenue|undefined,column:number):number{
  if(!v?.heights)return PARK_WALL.height
  const u=Math.max(0,Math.min(90,column/4+45)),i=Math.min(89,Math.floor(u))
  const a=v.heights[i],delta=v.heights[i+1]-a
  const h=a+delta*(Math.abs(delta)>.3 ? Math.round(u-i) : u-i)
  const fade=Math.max(0,Math.min(1,(Math.abs(column)-180)/32))
  return h+(PARK_WALL.height-h)*fade
}

// A sloping deck can bridge a wall step without copying the vertical jump.
export function deckLift(v:ReplayVenue|undefined,column:number){
  if(!v?.heights)return 0
  let lift=0
  for(let c=Math.floor(column)-48;c<=column+48;c++){
    lift=Math.max(lift,fenceHeight(v,c)-PARK_WALL.height-Math.abs(column-c)*.22)
  }
  return Math.max(lift,fenceHeight(v,column)-PARK_WALL.height)
}

export const PARK_BOARD={width:16,height:8,trim:.2,thickness:.5} as const
export function boardPlacement(v?:ReplayVenue){
  // bowlPoint is local to the bowl. Like the wall mesh, translate it once
  // by centreZ before comparing it with any plate-centred position.
  const {centreZ,radius,height}=PARK_WALL
  const halfWidth=PARK_BOARD.width/2+PARK_BOARD.trim
  let deepestZ=Infinity
  const span=[]
  for(let c=-36;c<=36;c++){
    const a=c*Math.PI/720
    const p=v?bowlPoint(v,c,radius):{x:radius*Math.sin(a),z:-radius*Math.cos(a)}
    if(Math.abs(p.x)>halfWidth+1)continue
    const wallZ=centreZ+p.z
    span.push({wallZ,c})
    deepestZ=Math.min(deepestZ,wallZ)
  }
  // Set the entire frame behind the cap and above the sloping first rows.
  const z=deepestZ-1.2
  let bottom=0
  for(const {wallZ,c} of span){
    const rise=(wallZ-z+PARK_BOARD.thickness/2)*.53
    bottom=Math.max(bottom,height+deckLift(v,c)+rise)
  }
  return {y:bottom+PARK_BOARD.height/2+PARK_BOARD.trim,z}
}
// From each foul pole, ease back to the original bowl over the next 30°.
function sideArc(v:ReplayVenue,side:number){
  const x=v.radii[side<0?0:360]/Math.SQRT2
  const depth=x+PARK_WALL.centreZ
  return {angle:Math.atan2(x,depth),radius:Math.hypot(x,depth)}
}
function sideRadius(edge:ReturnType<typeof sideArc>,angle:number){
  const u=Math.max(0,Math.min(1,(angle-edge.angle)*6/Math.PI))
  return edge.radius+(PARK_WALL.radius-edge.radius)*u*u*(3-2*u)
}

// Signed columns -360..360, relative to centre field. +/-180 are the poles.
export function bowlPoint(v:ReplayVenue,column:number,radius:number){
  let angle:number,r:number
  if(Math.abs(column)<=180){
    const a=column*Math.PI/720
    const i=Math.min(359,Math.floor(column+180))
    const distance=v.radii[i]+(v.radii[i+1]-v.radii[i])*(column+180-i)
    const x=distance*Math.sin(a),depth=distance*Math.cos(a)+PARK_WALL.centreZ
    angle=Math.atan2(x,depth)
    r=Math.hypot(x,depth)
  }else{
    const side=Math.sign(column),edge=sideArc(v,side)
    const beta=edge.angle+(Math.PI-edge.angle)*(Math.abs(column)-180)/180
    r=sideRadius(edge,beta)
    angle=beta*side
  }
  // Offset along plate rays in fair territory, so a deep notch cannot
  // reverse the order of adjacent track edges. Blend back past the poles.
  const pole=Math.max(-180,Math.min(180,column))*Math.PI/720
  const blend=v.heights?Math.max(0,Math.min(1,(212-Math.abs(column))/32)):0
  const normal=angle+(pole-angle)*blend,offset=radius-PARK_WALL.radius
  return {x:r*Math.sin(angle)+offset*Math.sin(normal),z:-r*Math.cos(angle)-offset*Math.cos(normal)}
}

// Positive beyond the wall. Legacy circular stadium for unlocated games.
export function fenceGap(venue:ReplayVenue|undefined,x:number,z:number){
  if(venue && -z+1e-6>=Math.abs(x)){
    const u=Math.min(360,Math.max(0,180+Math.atan2(x,-z)*720/Math.PI))
    const i=Math.min(359,Math.floor(u)),a=venue.radii[i],b=venue.radii[i+1]
    const t=(u-i)*Math.PI/720,step=Math.PI/720
    // Intersect the same straight edge used by the mesh, including corners.
    return Math.hypot(x,z)-a*b*Math.sin(step)/(b*Math.sin(step-t)+a*Math.sin(t))
  }
  const depth=PARK_WALL.centreZ-z
  const r=Math.hypot(x,depth)
  if(venue && r>30){
    const edge=sideArc(venue,x)
    const angle=Math.atan2(Math.abs(x),depth)
    if(angle>=edge.angle)return r-sideRadius(edge,angle)
  }
  return r-PARK_WALL.radius
}
// Shared bevel vertices, including the two sides of abrupt changes in height.
export function wallColumns(v?:ReplayVenue){
  const cols:number[]=[]
  const n=v?720:128
  for(let i=0;i<=n;i++){
    const c=360-i*720/n
    if(Math.abs(fenceHeight(v,c+.005)-fenceHeight(v,c-.005))>.3)cols.push(c+.005,c-.005)
    else cols.push(c)
  }
  return cols
}

export function insideFence(v:ReplayVenue|undefined,x:number,z:number,margin=.65){
  if(fenceGap(v,x,z)<=-margin)return {x,z}
  let lo=0,hi=1
  for(let i=0;i<20;i++){
    const f=(lo+hi)/2
    if(fenceGap(v,x*f,z*f)>-margin)hi=f
    else lo=f
  }
  return {x:x*lo,z:z*lo}
}

export const PLATE_FRONT_Y_FT = 17 / 12
export const RUBBER_Y_FT = 60.5
export type ReplayPoint = { progress:number; time_seconds:number; x_ft:number; y_ft:number; z_ft:number }
export const MOUND_PROFILE = [[9*FT_TO_METRES,0],[2.2,.06],[1.7,.14],[1.15,.22],[.8,.254],[0,.254]] as const
export const MOUND_CENTER_Z = -59 * FT_TO_METRES
export const MOUND_BASE = .002
export const RUBBER_TOP = .267 + .025/2
export function moundSurface(x:number, z:number) {
  const radius = Math.hypot(x, z-MOUND_CENTER_Z)
  for (let i=1; i<MOUND_PROFILE.length; i++) {
    const [outer,low]=MOUND_PROFILE[i-1], [inner,high]=MOUND_PROFILE[i]
    if(radius >= inner) return MOUND_BASE + low + (high-low)*Math.max(0,(outer-radius)/(outer-inner))
  }
  return MOUND_BASE
}
export type DeliveryReport = { strideM:number; gapM:number; heightM:number; estimatedHeight:boolean; limited:boolean }
export type ReplayView = 'stands' | 'first' | 'third' | 'outfield' | 'dugout' | 'spray' | 'catcher' | 'pitcher' | 'broadcast' | 'side' | 'delivery-side' | 'delivery-front' | 'batter-side' | 'batter-detail' | 'pitcher-detail'
export type Replay3DPath = { key:string; label:string; color:string; points:ReplayPoint[]; source?:Record<string,unknown> }
export type Replay3DHeatBand = { id:string; bounds:[number,number,number,number]; color:string; opacity:number }
export type ReplayActorIdentity = {heightM?:number|null;weightKg?:number|null;hand?:string;team?:string;home?:boolean|null}
export type ReplayReferencePose={version:'motionbert_reference_points_v1';playerId:number;sourceId:string;sourceTime:number;hand:string;points:number[][]|null;baseline:number[][];legLengthUnits:number;bendAxes?:number[][]|null;kind?:'batter-swing';cameraYaw?:number}
export type ReplayVideoPoseClip={version:'video_pose_rig_pilot_v1';id:string;playerId:number;playerName:string;date:string;playId:string;sourceUrl:string;sourceStart:number;sourceEnd:number;boneNames:string[];frames:{sourceTime:number;rotations:number[];root:number[];uncertain:number[];filled:boolean}[];previewOnly:true}
export type SwingResult = 'contact'|'miss'|'take'|'unknown'
export type ReplayMotionFrame = {timeSeconds:number;batterSeconds:number;flightSeconds:number;durationSeconds:number;ballProgress:number;delivery:number;follow:number;phase:'pre-pitch'|'release'|'flight'|'plate'|'post-pitch';swingResult:SwingResult;batterAction:'take'|'swing'|'bunt'|'unknown';armAngleDeg:number|null}
export const DELIVERY_LEAD_SECONDS=1.2,DELIVERY_TAIL_SECONDS=.8
// Only accept complete release-to-plate paths. Never bridge a missing coordinate
// or coerce a null position to the centre of the plate.
export function replayPath(row?:Record<string,unknown>|null):ReplayPoint[]{
  const source=row?.trajectory_points
  if(row?.trajectory_status==='unavailable'||!Array.isArray(source)||source.length<2)return []
  const points:ReplayPoint[]=[]
  for(const p of source){
    if(!p||typeof p!=='object')return []
    const values=[p.progress,p.time_seconds,p.x_ft,p.y_ft,p.z_ft]
    if(values.some(v=>typeof v!=='number' && !(typeof v==='string' && v.trim())))return []
    const [progress,time_seconds,x_ft,y_ft,z_ft]=values.map(Number)
    const previous=points.at(-1)
    if(!values.every(v=>Number.isFinite(Number(v))) ||
       (previous && (progress<=previous.progress || time_seconds<=previous.time_seconds)))return []
    points.push({progress,time_seconds,x_ft,y_ft,z_ft})
  }
  const end=points[points.length-1]
  if(points[0].progress!==0 || points[0].time_seconds!==0 || end.progress!==1)return []
  // The API rounds progress to four decimals and times to five.
  if(points.some(p=>Math.abs(p.time_seconds-end.time_seconds*p.progress)>end.time_seconds*.00005+.000011))return []
  return points
}

// Rows already follow the panel's filters and pitch order. Never advance
// into a different game/pitcher or use a row without a complete path.
export function nextPlayablePitch<T extends Record<string,unknown>>(
  rows:T[], current:T, scope:'pitch'|'pa'|'game', clickToContinue:boolean
):T|null{
  if(scope==='pitch'&&!clickToContinue)return null
  const i=rows.indexOf(current)
  if(i<0)return null
  for(const row of rows.slice(i+1)){
    if(String(row.game_pk)!==String(current.game_pk) || String(row.pitcher)!==String(current.pitcher))return null
    if(scope==='pa' && String(row.at_bat_number)!==String(current.at_bat_number))return null
    if(replayPath(row).length)return row
  }
  return null
}

export function seekReplay(seconds:number,flight:number,actors=true,extra=0){
  const lead=actors?DELIVERY_LEAD_SECONDS:0
  const tail=Math.max(extra,actors?DELIVERY_TAIL_SECONDS:0)
  if(!(flight>0)||!Number.isFinite(seconds))return 0
  return Math.min(1,Math.max(0,(seconds+lead)/(lead+flight+tail)))
}

// Preserve the displayed pitch sample when a rig loads, fails or is disabled.
// Endpoints stay pinned so an idle scene never starts playing on its own.
export function switchReplayMode(progress:number,flight:number,enableActors:boolean,extra=0){
  if(progress<=0||progress>=1||!(flight>0))return progress
  if(enableActors)return seekReplay(progress*(flight+extra),flight,true,extra)
  const seconds=progress*(DELIVERY_LEAD_SECONDS+flight+Math.max(extra,DELIVERY_TAIL_SECONDS))-DELIVERY_LEAD_SECONDS
  return seekReplay(seconds,flight,false,extra)
}

export function replayStops(flight:number,actors:boolean,hasPitcher:boolean,hasBatter:boolean,extra=0){
  const stops=[{name:'出手',time:0},{name:'到壘',time:flight}]
  if(actors){
    stops.unshift({name:'準備',time:-DELIVERY_LEAD_SECONDS})
    if(hasPitcher)stops.push({name:'投手收勢',time:.76})
    if(hasBatter)stops.push({name:'打者回穩',time:flight+.58})
    if(extra<DELIVERY_TAIL_SECONDS)stops.push({name:'結束',time:flight+DELIVERY_TAIL_SECONDS})
  }
  if(extra>0)stops.push({name:'擊球初段末',time:flight+extra})
  return stops.sort((a,b)=>a.time-b.time)
}

// Rates are absolute playback speeds. Keep all seeking and landmarks in the
// original motion clock, even when one rendered frame straddles release.
export function deliveryProgress(start:number, elapsedSeconds:number, duration:number, windupRate:number, playbackRate:number) {
  const from = start * duration
  const lead = Math.max(0, DELIVERY_LEAD_SECONDS - from)
  const elapsed = Math.max(0, elapsedSeconds)
  const before = Math.min(elapsed, lead / windupRate)
  return Math.min(1, (from + before * windupRate + (elapsed - before) * playbackRate) / duration)
}
export function replayMotionFrame(progress:number,flightSeconds:number,description:unknown,armAngle:unknown,extra=0,row?:Record<string,unknown>|null):ReplayMotionFrame {
  const flight=Number.isFinite(flightSeconds)&&flightSeconds>0?flightSeconds:.4
  const duration=DELIVERY_LEAD_SECONDS+flight+Math.max(extra,DELIVERY_TAIL_SECONDS)
  const raw=-DELIVERY_LEAD_SECONDS+Math.min(1,Math.max(0,Number.isFinite(progress)?progress:1))*duration
  const time=Math.abs(raw)<1e-8?0:Math.abs(raw-flight)<1e-8?flight:raw
  const result=String(description||'').trim().toLowerCase()
  const bunt=/^(foul_bunt|missed_bunt|bunt_foul_tip)$/.test(result) ||
    (/^hit_into_play/.test(result) && (/^sac_bunt(?:_double_play)?$/.test(String(row?.events)) ||
      /\b(?:bunts|(?:sacrifice |on a )bunt)\b/i.test(String(row?.des))))
  const batterAction=bunt?'bunt':/^(swinging_strike(?:_blocked)?|foul(?:_tip)?|hit_into_play(?:_no_out|_score)?)$/.test(result)?'swing':/^(ball|blocked_ball|called_strike|hit_by_pitch|pitchout|automatic_ball|automatic_strike)$/.test(result)?'take':'unknown'
  const swingResult:SwingResult=batterAction==='bunt'?(result==='missed_bunt'?'miss':'contact'):batterAction==='swing'
    ? (result.startsWith('swinging_strike')?'miss':'contact') : batterAction
  const angle=armAngle==null||armAngle===''?NaN:Number(armAngle)
  return {timeSeconds:time,batterSeconds:time-flight,flightSeconds:flight,durationSeconds:duration,ballProgress:Math.min(1,Math.max(0,time/flight)),delivery:Math.min(1,Math.max(0,(time+DELIVERY_LEAD_SECONDS)/DELIVERY_LEAD_SECONDS)),follow:Math.min(1,Math.max(0,time/.65)),phase:Math.abs(time)<1e-7?'release':Math.abs(time-flight)<1e-7?'plate':time<0?'pre-pitch':time<flight?'flight':'post-pitch',batterAction,swingResult,armAngleDeg:Number.isFinite(angle)&&angle>=-90&&angle<=90?angle:null}
}
export type Replay3DInput = {
  venue?:ReplayVenue
  defense?:import('./defense').Defense
  action?:import('./diamond').PlayFrame
  hit?:import('./battedFlight').HitFrame
  spray?:[number,number,number]
  overview?:boolean
  selectedKey:string; points:ReplayPoint[]; progress:number; color:string; paths:Replay3DPath[]; zoneTop:number; zoneBottom:number; stand:string; heatmap:Replay3DHeatBand[]; scoutTarget?:{u:number;v:number}; batting?:{enabled:boolean;stride:boolean;trace:boolean;attackAngle:number|null;tilt:number|null};batterHeightM?:number|null; pitcherActor?:ReplayActorIdentity;batterActor?:ReplayActorIdentity;deliveryGuide?:boolean;comparePose?:'front'|'side';actorPose?:'delivery'|'ready'|'idle';motion?:ReplayMotionFrame;showActors?:boolean;releaseExtensionFt?:number|null;armAngleDeg?:number|null;previewOnly?:boolean;videoPose?:{clip:ReplayVideoPoseClip;playerId:number;progress:number};referencePose?:ReplayReferencePose;batterSwingReference?:ReplayReferencePose }
export function worldPoint(point: Pick<ReplayPoint,'x_ft'|'y_ft'|'z_ft'>): [number,number,number] {
  return [point.x_ft*FT_TO_METRES,point.z_ft*FT_TO_METRES,-point.y_ft*FT_TO_METRES]
}
export function sampleReplay(points:ReplayPoint[],progress:number): ReplayPoint | null {
  if (!points.length) return null
  const target = Math.min(1,Math.max(0,progress))
  if (target <= points[0].progress) return {...points[0]}
  if (target >= points[points.length-1].progress) return {...points[points.length-1]}
  const right = points.findIndex(point => point.progress >= target)
  if (right <= 0) return {...points[right===0?0:points.length-1]}
  const a=points[right-1],b=points[right],t=(target-a.progress)/(b.progress-a.progress||1)
  return {progress:target,time_seconds:a.time_seconds+(b.time_seconds-a.time_seconds)*t,x_ft:a.x_ft+(b.x_ft-a.x_ft)*t,y_ft:a.y_ft+(b.y_ft-a.y_ft)*t,z_ft:a.z_ft+(b.z_ft-a.z_ft)*t}
}
// Positions are viewer presets, not measured player eye positions.
export const REPLAY_CAMERAS: Record<ReplayView,{position:[number,number,number];target:[number,number,number];fov:number}> = {
  stands:{position:[0,12,19],target:[0,1,-12],fov:62},
  first:{position:[44,9,2],target:[0,1,-10],fov:39},
  third:{position:[-44,9,2],target:[0,1,-10],fov:39},
  outfield:{position:[14,13,-118],target:[0,1,-7],fov:14},
  dugout:{position:[16,1.6,-7],target:[0,1,-3],fov:54},
  spray:{position:[0,80,25],target:[0,1,-40],fov:50},
  catcher:{position:[0,1.03,3.07],target:[0,.9,-5],fov:40},
  pitcher:{position:[0,2.1,-20.8],target:[0,.8,-.6],fov:48},
  side:{position:[20,3.6,-9],target:[0,1,-9],fov:38},
  'delivery-side':{position:[5.6,1.48,-17.55],target:[0,1.34,-17.55],fov:32},
  'delivery-front':{position:[0,1.4,-11.8],target:[0,1.32,-17.55],fov:32},
  broadcast:{position:[3.8,4.1,-30],target:[0,1.15,-2],fov:17},
  'batter-side':{position:[5.6,1.12,-.26],target:[0,1.12,-.26],fov:30},
  'batter-detail':{position:[2.5,1.4,1.7],target:[0,1,0],fov:40},
  'pitcher-detail':{position:[-2,1.5,-15.8],target:[0,1.25,-60.5*.3048],fov:40},
}
