import { deckLift, fenceHeight, wallColumns, type ReplayVenue } from './replayContract'
import { canopy, concourse, fascia, boardBlock, landmarks, openDeck, parkPoint, seatBlock, type Block, type XYZ, type Surface } from './parkGeometry'

const radius=.037
type Edge={x:number;z:number;dx:number;dz:number;length:number;h:number;rise:number}
type WallHit={fraction:number;nx:number;nz:number;top:number;kind:'越牆'|'擦牆頂'|'撞牆反彈'}
type Landing={fraction:number;surface:Surface}

// Index both the wall and the seating by 5 m cells. A short step normally
// looks up just one cell. Long steps and corners visit every touched cell.
class Grid<T>{
  cells=new Map<number,T[]>()
  visit(x:number,z:number,u:number,w:number,pad:number,callback:(id:number)=>void){
    for(let i=Math.floor((Math.min(x,u)-pad)/5);i<=Math.floor((Math.max(x,u)+pad)/5);i++)
      for(let j=Math.floor((Math.min(z,w)-pad)/5);j<=Math.floor((Math.max(z,w)+pad)/5);j++)callback(i*1024+j)
  }
  insert(item:T,x:number,z:number,u:number,w:number,pad:number){
    this.visit(x,z,u,w,pad,id=>{
      const items=this.cells.get(id)
      if(items)items.push(item)
      else this.cells.set(id,[item])
    })
  }
  scan(a:XYZ,b:XYZ,check:(item:T)=>void){
    this.visit(a[0],a[2],b[0],b[2],0,id=>this.cells.get(id)?.forEach(check))
  }
}

function makeWalls(v?:ReplayVenue){
  const grid=new Grid<Edge>(),cs=wallColumns(v)
  for(let i=1;i<cs.length;i++){
    const a=parkPoint(v,cs[i-1]),b=parkPoint(v,cs[i])
    const length=Math.hypot(b.x-a.x,b.z-a.z)
    if(length<1e-8)continue
    const h=fenceHeight(v,cs[i-1])
    grid.insert({...a,dx:(b.x-a.x)/length,dz:(b.z-a.z)/length,length,
      h:h+.08,rise:fenceHeight(v,cs[i])-h},a.x,a.z,b.x,b.z,.55)
  }
  return grid
}

type Triangle={a:XYZ;b:XYZ;c:XYZ;surface:Surface}
type Obstacle=Block|Triangle
const sub=(a:XYZ,b:XYZ):XYZ=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]]
const cross=(a:XYZ,b:XYZ):XYZ=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
const dot=(a:XYZ,b:XYZ)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
function triangleTime(p:XYZ,q:XYZ,{a,b,c}:Triangle){
  const u=sub(b,a),w=sub(c,a),normal=cross(u,w),delta=sub(q,p)
  const rate=dot(normal,delta)
  if(Math.abs(rate)<1e-12)return
  const start=sub(p,a)
  const t=(Math.sign(dot(normal,start))*radius*Math.hypot(...normal)-dot(normal,start))/rate
  if(t<0 || t>1)return
  const rel:XYZ=[start[0]+t*delta[0],start[1]+t*delta[1],start[2]+t*delta[2]]
  const x=dot(cross(rel,w),normal),y=dot(cross(u,rel),normal)
  if(x>=-1e-9 && y>=-1e-9 && x+y<=dot(normal,normal)+1e-9)return t
}

function makeStands(v?:ReplayVenue){
  const grid=new Grid<Obstacle>()
  function add(b?:Block){
    if(!b?.surface)return
    const [x,,z]=b.center,co=Math.abs(Math.cos(b.yaw)),si=Math.abs(Math.sin(b.yaw))
    const dx=(b.size[0]*co+b.size[2]*si)/2,dz=(b.size[0]*si+b.size[2]*co)/2
    grid.insert(b,x-dx,z-dz,x+dx,z+dz,radius)
  }
  add(boardBlock(v))
  landmarks(v).forEach(add)
  const n=v?180:64
  for(let j=0;j<n;j++){
    const lift=deckLift(v,358-j*4)
    for(let row=0;row<18;row++)add(seatBlock(v,j,row,lift))
  }
  function addFace(a:XYZ,b:XYZ,c:XYZ,surface:Surface){
    grid.insert({a,b,c,surface},Math.min(a[0],b[0],c[0]),Math.min(a[2],b[2],c[2]),
      Math.max(a[0],b[0],c[0]),Math.max(a[2],b[2],c[2]),radius)
  }
  // Use the same triangles as LatheGeometry, including the aisles between seats.
  const columns=wallColumns(v),lifts=columns.map(c=>deckLift(v,c))
  for(const profile of [concourse,fascia,canopy]){
    const kind=profile===canopy?'屋頂':'看台'
    let prev:XYZ[]=[]
    for(let i=0;i<columns.length;i++){
      const c=columns[i]
      const next=profile.map(([r,y],j):XYZ=>{
        const p=parkPoint(v,c,r)
        return [p.x,profile===concourse && !j?fenceHeight(v,c):y+lifts[i],p.z]
      })
      if(i>0 && !openDeck(v,(c+columns[i-1])/2))for(let j=1;j<next.length;j++){
        addFace(prev[j-1],next[j-1],prev[j],kind)
        addFace(next[j-1],next[j],prev[j],kind)
      }
      prev=next
    }
  }
  return grid
}
const fallback={}
const walls=new WeakMap<object,Grid<Edge>>(),stands=new WeakMap<object,Grid<Obstacle>>()

// The directed mesh edges run right to left. Positive signed distance
// points out into the stands. Sweep the ball against the segment and its
// rounded ends instead of sampling a gradient across a seam.
export function wallHit(v:ReplayVenue|undefined,a:XYZ,b:XYZ):WallHit|undefined{
  const key=v??fallback
  let grid=walls.get(key)
  if(!grid){grid=makeWalls(v);walls.set(key,grid)}
  const vx=b[0]-a[0],vz=b[2]-a[2],vy=b[1]-a[1]
  const speed2=vx*vx+vz*vz
  if(speed2<1e-16)return
  let best:WallHit|undefined
  grid.scan(a,b,e=>{
    const nx=-e.dz,nz=e.dx,x=a[0]-e.x,z=a[2]-e.z
    const distance=x*nx+z*nz,out=vx*nx+vz*nz
    const along=x*e.dx+z*e.dz,slide=vx*e.dx+vz*e.dz
    if(out<=1e-10 || distance>1e-6 || distance+out< -radius-.03)return
    const test=(f:number,s:number,ux:number,uz:number)=>{
      if(f< -1e-8||f>1 || s< -1e-7||s>e.length+1e-7)return
      const top=e.h+e.rise*s/e.length
      const height=a[1]+vy*f
      let kind:WallHit['kind']=height<top-radius?'撞牆反彈':'擦牆頂'
      if(height>top+radius){
        // Only declare clearance on the actual face, never at a nearby endpoint.
        f=-distance/out
        const u=along+slide*f
        if(f<0||f>1||u<0||u>e.length)return
        kind=a[1]+vy*f>e.h+e.rise*u/e.length+radius?'越牆':'擦牆頂'
        ux=nx;uz=nz
      }
      if(!best || f<best.fraction || (f===best.fraction&&top>best.top))
        best={fraction:Math.max(0,f),nx:ux,nz:uz,top,kind}
    }
    const face=(-radius-distance)/out
    // The padded wall has a 3 cm projecting top strip.
    const lip=(-radius-.03-distance)/out
    const h=a[1]+vy*lip
    const localTop=e.h+e.rise*Math.max(0,Math.min(1,(along+slide*lip)/e.length))
    const f=h>=localTop-.16-radius && h<=localTop+radius?lip:face
    test(Math.max(0,f),along+slide*Math.max(0,f),nx,nz)
    for(const s of [0,e.length]){
      const u=x-e.dx*s,w=z-e.dz*s,dot=u*vx+w*vz
      const disc=dot*dot-speed2*(u*u+w*w-radius*radius)
      if(dot>=0 || disc<0)continue
      const t=(-dot-Math.sqrt(disc))/speed2
      if(t>=0 && t<=1)test(t,s,-(u+t*vx)/radius,-(w+t*vz)/radius)
    }
  })
  return best
}

// Slab intersection in each oriented block's own axes, expanded by ball radius.
export function standHit(v:ReplayVenue|undefined,a:XYZ,b:XYZ):Landing|undefined{
  const key=v??fallback
  let grid=stands.get(key)
  if(!grid){grid=makeStands(v);stands.set(key,grid)}
  let first:Landing|undefined
  grid.scan(a,b,box=>{
    if('a' in box){
      const f=triangleTime(a,b,box)
      if(f!=null && (!first || f<first.fraction))first={fraction:f,surface:box.surface}
      return
    }
    const co=Math.cos(box.yaw),si=Math.sin(box.yaw)
    const local=(p:XYZ)=>{
      const x=p[0]-box.center[0],z=p[2]-box.center[2]
      return [x*co-z*si,p[1]-box.center[1],x*si+z*co]
    }
    const p=local(a),q=local(b)
    let lo=0,hi=1
    for(let i=0;i<3;i++){
      const half=box.size[i]/2+radius,delta=q[i]-p[i]
      if(Math.abs(delta)<1e-10){if(Math.abs(p[i])>half)return;continue}
      const t0=(-half-p[i])/delta,t1=(half-p[i])/delta
      lo=Math.max(lo,Math.min(t0,t1));hi=Math.min(hi,Math.max(t0,t1))
      if(lo>hi)return
    }
    if(!first||lo<first.fraction)first={fraction:lo,surface:box.surface!}
  })
  return first
}
