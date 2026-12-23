import * as T from 'three'
import type { makeParkPlayer } from './parkPitcher'
import { chain, deliveryHeight, rotateWorld } from './pitchDelivery'
import { FT_TO_METRES, PLATE_FRONT_Y_FT, worldPoint, type Replay3DInput } from './replayContract'

type Player = ReturnType<typeof makeParkPlayer>
type Side = 'l' | 'r'
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
const X=V(1),Y=V(0,1),Z=V(0,0,1)
const at=(b:T.Object3D)=>b.getWorldPosition(V())
const q=(axis:T.Vector3,angle:number)=>new T.Quaternion().setFromAxisAngle(axis,angle)
const {smoothstep:ramp,clamp,lerp,DEG2RAD:rad}=T.MathUtils
const halfGrip=.045, sweet=.59, tip=.735

// Authored generic motion, in seconds relative to the front of the plate.
// Handle X/Y/forward, barrel azimuth/elevation and forearm roll. Unwrapped
// angles preserve the path around the lead shoulder on the follow-through.
const keys=[
  [-.85, .36,1.34,-.12, -108,66,26],
  [-.54, .36,1.35,-.14, -113,65,28],
  [-.30, .32,1.37,-.215,-127,57,31],
  [-.17, .34,1.37,-.17, -129,54,30],
  [-.115,.38,1.30,-.09, -122,32,20],
  [-.074,.41,1.15, .12,-100, 5, 5],
  [-.04, .4,1.065,.33,  -66,-14,-9],
  [0,    .36,1.065,.49,    0,-17,-8],
  [.04,  .24,1.16, .60,   62, 0, 8],
  [.088,-.01,1.32, .58,  115,23,50],
  [.16, -.24,1.48, .39,  167,41,111],
  [.27, -.34,1.53, .245,  225,34,151],
  [.43, -.33,1.49, .215, 248,26,162],
  [.70, -.33,1.43, .215, 238,32,157]
]
// Nonuniform cubic Hermite interpolation. Stop at local extrema without
// stopping at every key, especially through the hitting zone.
function sample(t:number) {
  const i=Math.max(0,keys.findIndex(row=>row[0]>=t)-1)
  if(t>=keys[keys.length-1][0])return keys[keys.length-1].slice(1)
  const a=keys[i],b=keys[i+1],h=b[0]-a[0],u=clamp((t-a[0])/h,0,1)
  const slope=(j:number,k:number)=>{
    if(j===0 || j===keys.length-1)return 0
    const p=keys[j-1],v=keys[j],n=keys[j+1]
    const l=(v[k]-p[k])/(v[0]-p[0]),r=(n[k]-v[k])/(n[0]-v[0])
    return l*r<=0?0:2*l*r/(l+r)
  }
  return [1,2,3,4,5,6].map(k=>lerp(a[k],b[k],u*u*(3-2*u))+
    h*u*(1-u)*((1-u)*slope(i,k)-u*slope(i+1,k)))
}

function woodenBat() {
  const profile=[[0,-.121],[.024,-.121],[.024,-.106],[.014,-.095],[.014,.112],
    [.016,.23],[.024,.39],[.033,.51],[.033,.722],[.029,tip],[0,tip]]
  const geo=new T.LatheGeometry(profile.map(([r,y])=>new T.Vector2(r,y)),24)
  const bat=new T.Mesh(geo,new T.MeshStandardMaterial({color:0xe9bc85,roughness:.46}))
  bat.name='park-bat'
  const grip=new T.Mesh(new T.CylinderGeometry(.015,.015,.209,18),new T.MeshStandardMaterial({color:0x282329}))
  bat.add(grip)
  return bat
}

function armOf(player:Player,s:Side) {
  const bone=(id:string)=>player.bones.get(id+'_'+s)!
  const shoulder=bone('upperarm'),elbow=bone('lowerarm'),hand=bone('hand')
  const arm=chain(shoulder,elbow,hand,false)
  const palmSign=s==='l'?1:-1
  const socket=V(.035*palmSign,.086,0)
  // Wrap phalanges around a 30 mm handle, with the thumb opposing the fingers.
  for(const f of ['index','middle','ring','pinky','thumb']){
    const directions=f==='thumb'?[[.62,.77,-.1],[.22,.78,-.59],[-.32,.16,-.93]]:
      [[.96,.26,0],[.62,-.78,0],[-.46,-.89,0]]
    const parent=new T.Quaternion()
    directions.forEach(([x,y,z],i)=>{
      const joint=bone(f+'_0'+(i+1))
      const target=V(x*palmSign,y,z).normalize().applyQuaternion(parent.clone().invert())
      const change=new T.Quaternion().setFromUnitVectors(Y.clone().applyQuaternion(joint.quaternion),target)
      joint.quaternion.premultiply(change)
      parent.multiply(joint.quaternion)
    })
  }
  return {shoulder,elbow,hand,arm,socket}
}

function legOf(player:Player,s:Side) {
  const hip=player.bones.get('thigh_'+s)!,foot=player.bones.get('foot_'+s)!
  const leg=chain(hip,player.bones.get('calf_'+s)!,foot,true)
  const sole:T.Vector3[]=[]
  const ankle=at(foot)
  player.model.traverse(mesh=>{
    if(!(mesh instanceof T.SkinnedMesh) ||
       !(mesh.name==='cleat-outsole-'+s || mesh.name.startsWith('cleat-stud-'+s+'-')))return
    for(let i=0;i<mesh.geometry.attributes.position.count;i++){
      const v=mesh.localToWorld(mesh.getVertexPosition(i,V())).sub(ankle)
      if(v.y<-.075)sole.push(v)
    }
  })
  function plan(x:number,z:number,yaw:number,pitch:number,lift:number,scale:number){
    const turn=q(Y,yaw).multiply(q(X,pitch))
    let bottom=Infinity
    const p=V()
    for(const v of sole)bottom=Math.min(bottom,p.copy(v).applyQuaternion(turn).y)
    return {turn,point:V(x,scale*(lift-bottom),z)}
  }
  return {hip,foot,leg,plan}
}

export function createBattingSwing(player:Player) {
  const {root,bones}=player
  const pelvis=bones.get('pelvis')!,head=bones.get('Head')!,neck=bones.get('neck_01')!
  const spine=['spine_01','spine_02','spine_03'].map(id=>bones.get(id)!)
  const bind=new Map([...bones.values()].map(b=>[b,b.getWorldQuaternion(new T.Quaternion())]))
  const apply=(b:T.Bone,rotation:T.Quaternion)=>rotateWorld(b,rotation.clone().multiply(bind.get(b)!))
  const arms={l:armOf(player,'l'),r:armOf(player,'r')}
  const legs={l:legOf(player,'l'),r:legOf(player,'r')}
  const bat=woodenBat()
  root.add(bat)
  function pose(input:Replay3DInput,t:number,traceOnly=false) {
    const sign=input.stand==='L'?-1:1
    const lead:Side=sign===1?'l':'r', rear:Side=lead==='l'?'r':'l'
    const scale=(deliveryHeight(input.batterHeightM)??1.83)/player.baseHeight
    const result=input.batting?.enabled===false?'unknown':input.motion?.swingResult??'unknown'
    const bunt=result!=='unknown' && input.motion?.batterAction==='bunt'
    const swing=!bunt && (result==='contact'||result==='miss')
    // Square early, lower with the knees, then yield the barrel at the plate.
    const square=bunt?ramp(t,-.81,-.29)*(1-ramp(t,.16,.63)):0
    const present=square*ramp(t,-.39,-.055)
    const give=present*ramp(t,-.01,.105)
    if(result==='unknown')t=-1
    const step=!bunt && input.batting?.stride!==false
    const load=bunt?0:ramp(t,-.65,-.31)*(1-ramp(t,-.30,-.056))
    const plant=ramp(t,-.36,-.15)
    const lift=step?ramp(t,-.51,-.32)*(1-plant):0
    const shift=bunt?square:plant*(swing?1:1-ramp(t,.08,.52))
    const hips=swing?ramp(t,-.183,.045):.45*square
    const chest=swing?ramp(t,-.145,.081):.56*square
    const finish=swing?ramp(t,.015,.32):0
    const settle=swing?ramp(t,.32,.7):0
    const hipYaw=sign*(Math.PI/2-.22*load+1.37*hips+.35*finish-.14*settle)
    const chestYaw=sign*(Math.PI/2-.33*load+1.90*chest+.53*finish-.29*settle)
    const box=-sign*2.85*FT_TO_METRES
    const centreZ=-PLATE_FRONT_Y_FT*FT_TO_METRES+.46*scale
    root.scale.setScalar(scale)
    root.updateWorldMatrix(true,false)
    const frontYaw=sign*(Math.PI/2+.12+.34*(step?plant:1))
    const front=legs[lead].plan(box-sign*.035*scale,centreZ-(step ? .30+.17*plant : .47)*scale,
      frontYaw,.32*lift,.14*lift,scale)
    // A take has no pivot to unwind. Applying a swing recovery alone raises the toe.
    // During a swing keep the back forefoot planted as the heel turns up.
    const pivot=sign*(1.12*hips+.26*finish-.18*settle)
    const rearYaw=sign*Math.PI/2+pivot
    const pitch=bunt ? .12*square : .73*hips+.18*finish-.27*settle
    const toe=.157*Math.cos(pitch)-.095*Math.sin(pitch)
    const back=legs[rear].plan(box+scale*(sign*.157-Math.sin(rearYaw)*toe),
      centreZ+scale*(.355-Math.cos(rearYaw)*toe),rearYaw,pitch,0,scale)
    const px=box+sign*scale*(.015-.034*load+.035*hips+.093*square)
    const pz=centreZ+scale*(.034+.083*load-.109*shift-.026*finish-.049*square)
    const dip=clamp(.86-(input.points.at(-1)?.z_ft??3)*FT_TO_METRES/scale,0,.32)
    let py=scale*(.86-.047*load-.05*shift+.053*hips+.028*finish-(swing ? .34*dip*shift*(1-finish):present*.68*dip+.055*square))
    apply(pelvis,q(Y,hipYaw))
    const origin=at(pelvis)
    for(const s of [lead,rear]){
      const hip=at(legs[s].hip).sub(origin),foot=(s===lead?front:back).point
      const planar=(px+hip.x-foot.x)**2+(pz+hip.z-foot.z)**2
      const limit=foot.y-hip.y+Math.sqrt(Math.max(0,((legs[s].leg.reach-.008)*scale)**2-planar))
      py-=Math.log1p(Math.exp((py-limit)*60))/60
    }
    pelvis.position.copy(pelvis.parent!.worldToLocal(V(px,py,pz)))
    pelvis.updateWorldMatrix(false,false)
    if(!traceOnly)for(const s of [lead,rear]){
      const f=s===lead?front:back,leg=legs[s]
      const yaw=s===lead?frontYaw:rearYaw
      leg.leg.solve(f.point,Z.clone().applyAxisAngle(Y,.73*yaw+.27*hipYaw),scale)
      apply(leg.foot,f.turn)
    }
    const low=input.points.at(-1)
    const end=low?V(...worldPoint(low)):V(0,.89,-PLATE_FRONT_Y_FT*FT_TO_METRES)
    const zone=swing?ramp(t,-.17,-.012)*(1-ramp(t,.01,.17)):present
    const targetHeight=clamp(end.y/scale+(result==='miss'?(end.y/scale>(bunt?1.05:.88)?-.17:.17):0),.51,1.32)
    const bend=.19+.075*load+zone*(.17+.52*(.89-targetHeight)+.45*sign*clamp(end.x,-.2,.2))-.12*finish
    spine.forEach((bone,i)=>{
      const u=(i+1)/3
      apply(bone,q(Z,-sign*bend*u).multiply(q(X,(.04+.15*load+.13*finish-.38*square)*u))
        .multiply(q(Y,lerp(hipYaw,chestYaw,u))))
    })
    if(!traceOnly){
      const gaze=sign*(Math.PI-.27+.28*chest+.25*finish-.18*load)
      apply(neck,q(Y,lerp(chestYaw,gaze,.48)).multiply(q(X,.04+.13*zone)))
      apply(head,q(Y,gaze).multiply(q(X,.06+.28*zone)))
    }
    const [x,y,p,az,el,roll]=sample(bunt?-.85:swing?t:Math.min(-.21,t)-.64*ramp(t,.04,.55))
    // The plate sample is a timing reference, not a measured impact. Only
    // adjust the generic path within reach. Never feed it back into the ball.
    const cross=clamp(sign*end.x,-.18,.18)
    const heightDelta=targetHeight-.89
    const attack=clamp(input.batting?.attackAngle??10,-20,35)
    const tilt=clamp(input.batting?.tilt??30,5,60)
    const alpha=lerp(az,3,square)*rad
    const elevation=rad*(bunt?lerp(el,7-5*present,square):el+zone*(heightDelta*53+(1-scale)*16+(attack-10)*t*19+
      (tilt-30)*Math.sin(alpha)*.30))
    const axis=V(sign*Math.cos(alpha)*Math.cos(elevation),Math.sin(elevation),-Math.sin(alpha)*Math.cos(elevation))
    const radial=V(-sign*Math.sin(alpha),0,-Math.cos(alpha))
    const up=axis.clone().cross(radial).multiplyScalar(sign)
    const centre=V(box+sign*(scale*x+zone*(cross+.53-scale*.60)),
      scale*(y+zone*.57*heightDelta),centreZ-scale*p)
    if(bunt){
      const ready=V(box+sign*scale*.31,scale*.99,centreZ-.37*scale)
      const aim=V(clamp(end.x,-.19,.19),scale*targetHeight,end.z).addScaledVector(axis,-sweet)
      aim.z+=give*.084
      centre.lerp(ready,square).lerp(aim,present)
    }
    const handDistance=(bottom:boolean)=>bottom?-halfGrip:halfGrip+.264*square
    const targets=[lead,rear].map(s=>{
      const arm=arms[s],bottom=s===lead
      const twist=bunt?lerp(roll+(bottom?-13:13),bottom?-62:-42,square)*rad:(roll+(bottom?-13:13)+(bottom?135*ramp(t,-.042,.069):34*ramp(t,0,.138))*(1-ramp(t,.135,.35)))*rad
      const along=radial.clone().multiplyScalar(Math.cos(twist)).addScaledVector(up,Math.sin(twist))
      const frame=new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(
        along.clone().cross(axis),along,axis))
      const offset=axis.clone().multiplyScalar(handDistance(bottom))
        .addScaledVector(arm.socket.clone().applyQuaternion(frame),-scale)
      const shoulder=at(arm.shoulder)
      return {arm,bottom,frame,limit:shoulder.sub(offset),radius:(arm.arm.reach-.007)*scale}
    })
    // Constrain the common handle to both reach spheres, never stretch the
    // arms or fit the off hand to a previously solved animation frame.
    const delta=V()
    for(let i=0;i<6;i++)for(const target of targets){
      delta.subVectors(centre,target.limit)
      const distance=delta.length()
      if(distance>target.radius)centre.addScaledVector(delta,target.radius/distance-1)
    }
    const state={centre,axis,lead,rear,front:front.point,back:back.point,
      barrel:centre.clone().addScaledVector(axis,tip),sweetSpot:centre.clone().addScaledVector(axis,sweet)}
    if(traceOnly)return state
    for(const {arm,bottom,frame} of targets){
      const pole=bottom?V(sign*.4,-.75,-1):V(-sign*(1.1-.85*chest),-.85,.65+.35*chest)
      pole.applyAxisAngle(Y,(chestYaw-sign*Math.PI/2)*(bottom ? .63 : 1))
      if(!bottom && !bunt)pole.lerp(V(sign*.9,-1,.4),ramp(t,.008,.098)*(1-ramp(t,.14,.29)))
      // Resolve deviation from the authored handle frame around the wrist.
      // Adjust in wrist space and re-solve the arm so the grip stays fixed.
      const grip=centre.clone().addScaledVector(axis,handDistance(bottom))
      const wrist=V(),rot=new T.Quaternion()
      for(let j=0;j<4;j++){
        wrist.copy(arm.socket).applyQuaternion(frame).multiplyScalar(-scale).add(grip)
        arm.arm.solve(wrist,pole,scale)
        if(j===3)break
        const dir=Y.clone().applyQuaternion(frame)
        const forearm=at(arm.hand).sub(at(arm.elbow)).normalize()
        const error=dir.angleTo(forearm)
        if(error<.7)break
        const change=rot.setFromUnitVectors(dir,forearm)
        frame.premultiply(new T.Quaternion().slerp(change,(error-.66)/error*.76))
      }
      rotateWorld(arm.hand,frame)
    }
    bat.position.copy(centre).divideScalar(scale)
    bat.scale.setScalar(1/scale)
    bat.quaternion.setFromUnitVectors(Y,axis)
    root.updateMatrixWorld(true)
    return state
  }

  const count=53
  const attribute=new T.BufferAttribute(new Float32Array(count*3),3)
  const geometry=new T.BufferGeometry().setAttribute('position',attribute)
  const path=new T.Line(geometry,new T.LineBasicMaterial({color:0xffbc4f,transparent:true,opacity:.95}))
  path.frustumCulled=false
  path.name='estimated-barrel-path'
  root.add(path)
  let traceKey=''
  function update(input:Replay3DInput){
    const motion=input.motion
    path.visible=input.batting?.enabled!==false && !!input.batting?.trace && motion?.batterAction==='swing'
    if(path.visible){
      const key=[input.selectedKey,input.stand,input.batterHeightM,input.batting?.stride,
        input.batting?.attackAngle,input.batting?.tilt,motion?.swingResult,input.points.at(-1)?.x_ft,input.points.at(-1)?.z_ft].join('|')
      if(key!==traceKey){
        for(let i=0;i<count;i++){
          const {barrel}=pose(input,-.14+i*.005,true)
          attribute.setXYZ(i,barrel.x/root.scale.x,barrel.y/root.scale.y,barrel.z/root.scale.z)
        }
        attribute.needsUpdate=true
        traceKey=key
      }
    }
    pose(input,motion?.batterSeconds??-1)
  }
  return {pose,update,arms,bat,path}
}
