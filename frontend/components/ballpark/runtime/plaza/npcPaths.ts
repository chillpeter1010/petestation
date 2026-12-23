import { furniture } from './furniture'
import { entrances, paths, destinations } from './campusPlan'
import type { Interior, Station } from './interiorPlan'
import type { PlazaSolid } from './plazaPhysics'

export type Spot = { x:number; z:number }
export type Stop = Spot & { yaw:number; activity:'look'|'rest'|'seat'; seat?:number }
export const distance = (a: Spot,b: Spot) => Math.hypot(a.x-b.x,a.z-b.z)
const half = Math.PI / 2
const stop = (x:number,z:number,yaw:number,activity:Stop['activity']='look',seat?:number): Stop =>
  ({x,z,yaw,activity,seat})

// Same horizontal frame as walk.feet. Seats specify the approach at the feet and the seat top in metres.
const {desk,bench}=furniture
const plazaSeatX=Number((4.48+bench.feet[0]).toFixed(3))
export const officeSeats = [6.6,-6.6].map(x=>stop(x,5.45-desk.feet[2],Math.PI,'seat',desk.seat[1]))

// Seat origins are foot positions in the walk frame. Keep the reserved office seats separate.
export type Seat = Stop & { name:string; seat:number }
export function seatsFor(room?:Interior) {
  const seats:Seat[]=[]
  function add(name:string,x:number,z:number,yaw:number,seat:number) {
    seats.push({name,x,z,yaw,seat,activity:'seat'})
  }
  for(const s of [-1,1]) {
    if(room==='clubhouse-smoking-area') add('遮棚長椅',5+bench.feet[0],3+s*.58,-half,bench.seat[1])
    if(!room) add('長椅',s*plazaSeatX,5.5,-s*half,bench.seat[1])
    if(room==='clubhouse') for(const z of [3.2,-3.2]) for(const offset of [0,-1,1])
      add('長椅',s*5.18,z+offset,-s*half,.57)
    if(room==='video-game-room') for(const offset of [0,-1,1]) add('沙發',s*3.5+offset,2.67,0,.58)
    if(room==='team-office') for(const dx of [-1.24,1.24]) add('會客椅',s*6.6+dx,4.47,0,.51)
  }
  if(room==='team-office') for(const x of [-5,-6,-7]) add('等候椅',x,-8.12,Math.PI,.576)
  if(!room) for(const [x,z] of [[-26,18.3],[-26,29.7],[-14,29.7],[-36,14],[-36,32],[4.5,32]]) {
    const side=x< -20 ? -1:1
    add('長椅',x-side*(1.14-bench.feet[0]),z,-side*half,bench.seat[1])
  }
  return seats
}
const seatAt=(room:Interior|undefined,x:number,z:number) => seatsFor(room).find(s=>s.x===x && s.z===z)!

// The walk frame reverses A3. Keep each training group on its own side, including detours.
export function workArea(room:Interior|undefined,index:number) {
  if(room==='pitcher-mound') return (p:Spot)=>index===1 ? p.x>=3.8 : p.x<=-3.8
  if(room==='batting-cages') return (p:Spot)=>Math.abs(p.x)<=2.5 && (index===0 ? p.x<=-.5 : p.x>=.5)
  return () => true
}

export const stops: Record<Interior|'campus',Stop[]> = {
  'clubhouse-smoking-area': [],
  campus: [
    stop(-1.5,7,0), stop(-7,24,Math.PI,'rest'), stop(-20,13,0), stop(-1.5,30,half),
    stop(-20,37,0,'rest'), stop(-40.5,26,half), stop(-2,39,Math.PI), stop(-22,24,half),
    stop(-40.5,12,0), stop(-20,7,-half), seatAt(undefined,-plazaSeatX,5.5)
  ],
  clubhouse: [
    seatAt('clubhouse',-5.18,3.2), stop(7,-1,half,'rest'), stop(0,3,0),
    seatAt('clubhouse',5.18,-3.2), stop(-7,0,-half), stop(3,-5,Math.PI,'rest')
  ],
  'team-office': [],
  'pitcher-mound': [
    stop(-4.5,1,-half), stop(4.5,-2,half,'rest'), stop(-6,2,0),
    stop(5.5,1.5,Math.PI), stop(-4.5,-4,half,'rest'), stop(4.5,0,-half)
  ],
  'batting-cages': [
    stop(-2,2,-half), stop(2,-3,half,'rest'), stop(-1.5,-5,-half), stop(1.5,4,half)
  ],
  'training-lab': [
    stop(-4,-3,-half,'rest'), stop(4,4,half), stop(0,2,0), stop(4,-4,half,'rest'), stop(-4,4,-half)
  ],
  'video-game-room': [
    seatAt('video-game-room',-3.5,2.67), stop(5,-4,Math.PI,'rest'), stop(6,0,half),
    seatAt('video-game-room',3.5,2.67), stop(-5,-4,-half), stop(0,4.5,0)
  ]
}

export function ground(p:Spot, room?:Interior) {
  if (room) return 0
  let y = -.025
  for (const path of paths) if (Math.abs(p.x-path.x)<=path.w/2 && Math.abs(p.z-path.z)<=path.d/2) y=Math.max(y,path.y)
  return y
}

// Build a half-metre navigation lattice once per active scene. No Rapier bodies or persisted NPC state.
export function navigation(room:Interior|undefined, solids:PlazaSolid[], stations:Station[]) {
  const blocks = solids.filter(b => b.y+b.h/2 > .07 && b.y-b.h/2 < 1.86)
  const protectedPoints = room
    ? [...stations.map(({center:[x,,z]})=>({x:-x,z:-z})), {x:0,z:-7},{x:0,z:-4}]
    : [...entrances.map(({center:[x,,z]})=>({x,z})), ...destinations.map(({pose:{feet:[x,,z]}})=>({x,z}))]
  function free(p:Spot) {
    if (room==='pitcher-mound' && Math.hypot(Math.abs(p.x)-5.8,p.z-3.7)<1.52) return false
    if (!room && !paths.some(b => Math.abs(p.x-b.x) <= b.w/2-.3 && Math.abs(p.z-b.z) <= b.d/2-.3)
      && !(p.x>=-4 && p.x<=-2 && p.z>=5 && p.z<=6)) return false
    if (protectedPoints.some(a => distance(a,p)<1.32)) return false
    return !blocks.some(b => Math.abs(p.x-b.x)<b.w/2+.39 && Math.abs(p.z-b.z)<b.d/2+.39)
  }
  const points: Spot[] = []
  const cells = new Map<number,number>()
  const id = (x:number,z:number) => Math.round(x*2)*256 + Math.round(z*2)
  for (let x=room?-11.5:-49; x<=(room?11.5:8); x+=.5) {
    for (let z=room?-9.5:3.5;z<=(room?9.5:45);z+=.5) {
      if (!free({x,z})) continue
      cells.set(id(x,z),points.length)
      points.push({x,z})
    }
  }
  const directions = [[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,-1],[-1,1],[1,-1]]
  const edges = points.map(p => {
    const at=id(p.x,p.z), links:number[]=[]
    for (const [dx,dz] of directions) {
      if (dx && dz && (!cells.has(at+dx*256) || !cells.has(at+dz))) continue
      const index=cells.get(at+dx*256+dz)
      if (index!==undefined) links.push(index)
    }
    return links
  })
  const nearest=(p:Spot) => {
    const exact=cells.get(id(p.x,p.z))
    if (exact!==undefined) return exact
    let best=-1, range=.76
    points.forEach((q,i)=>{const d=distance(p,q);if(d<range){range=d;best=i}})
    return best
  }
  const sites=stops[room??'campus'].filter(s=>free(s)&&nearest(s)>=0)
  function route(from:Spot,to:Spot,others:Spot[]=[],allowed:(p:Spot)=>boolean=()=>true):Spot[] {
    const begin=nearest(from), end=nearest(to)
    if(begin<0 || end<0 || others.some(a=>distance(a,to)<.86)) return []
    const parent=new Int32Array(points.length).fill(-1)
    const queue=[begin]
    parent[begin]=begin
    for(let k=0;k<queue.length && parent[end]===-1;k++) {
      const at=queue[k]
      for(const next of edges[at]) {
        if(parent[next]!==-1 || !allowed(points[next]) || others.some(a=>distance(a,points[next])<.85 &&
          distance(a,points[next])<=distance(a,points[at]))) continue
        parent[next]=at
        queue.push(next)
      }
    }
    if(parent[end]===-1) return []
    const path:Spot[]=[to]
    for(let n=end;n!==begin;n=parent[n]) {
      const p=points[n]
      if(distance(path[path.length-1],p)>.04) path.push(p)
    }
    return path.reverse()
  }
  return { sites, route, free }
}
