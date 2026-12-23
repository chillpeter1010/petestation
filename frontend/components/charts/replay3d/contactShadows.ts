import * as T from 'three'
import { FT_TO_METRES as FT, moundSurface, RUBBER_TOP, RUBBER_Y_FT } from './replayContract'
import type { ReplayArt } from './artSettings'

// Separate from the physics surface. Allow for the raised slab and home plate.
function surface(x:number,z:number){
  if(Math.abs(x)<=FT && Math.abs(z+RUBBER_Y_FT*FT)<=FT/4)return RUBBER_TOP
  if(z<=0 && z>=-17*FT/12 && Math.abs(x)<=Math.min(-z,17*FT/24))return .012
  return moundSurface(x,z)
}

function shoe(model:T.Object3D,side:string){
  // Cache one bottom vertex per stud. Skin it at the current pose, including
  // ankle rotation and player scale. Average each end across the shoe width.
  const studs=[]
  for(let i=0;i<8;i++){
    const mesh=model.getObjectByName('cleat-stud-'+side+'-'+i)
    if(!(mesh instanceof T.SkinnedMesh))continue
    const pos=mesh.geometry.getAttribute('position')
    let index=0
    for(let j=1;j<pos.count;j++)if(pos.getY(j)<pos.getY(index))index=j
    studs.push({mesh,index,z:pos.getZ(index)})
  }
  studs.sort((a,b)=>a.z-b.z)
  return [studs.slice(0,2),studs.slice(-2)]
}

export function shadowCaster(model:T.Object3D){
  const parts=new Map<string,T.Object3D>()
  model.traverse(o=>{if(o instanceof T.Bone || o.name.startsWith('park-') || o.name==='pitcher-held-ball')parts.set(o.name,o)})
  return {model,parts,shoes:[shoe(model,'l'),shoe(model,'r')]}
}

type Caster=ReturnType<typeof shadowCaster>
const segments:[string,string,number][]=[
  ['pelvis','spine_03',.245],['spine_03','Head',.17],
]
for(const side of ['l','r']){
  segments.push(['thigh_'+side,'calf_'+side,.14],['calf_'+side,'foot_'+side,.105],
    ['upperarm_'+side,'lowerarm_'+side,.105],['lowerarm_'+side,'hand_'+side,.085])
}

// A single transparent batch. The grid follows the mound even across a long
// stride. No shadow cameras, scene copies or per-player render targets.
export function createContactShadows(){
  const dim=5,capacity=320,vertices=dim*dim
  const pos=new T.BufferAttribute(new Float32Array(capacity*vertices*3),3).setUsage(T.DynamicDrawUsage)
  const colors=new T.BufferAttribute(new Float32Array(capacity*vertices*4),4).setUsage(T.DynamicDrawUsage)
  const uv=new T.BufferAttribute(new Float32Array(capacity*vertices*2),2)
  const indices:number[]=[]
  for(let i=0;i<pos.count;i++){
    const x=i%dim,y=Math.floor(i/dim)%dim
    uv.setXY(i,x/(dim-1),y/(dim-1))
    if(x && y)indices.push(i-dim-1,i-dim,i,i-dim-1,i,i-1)
  }
  const data=new Uint8Array(64*64*4)
  for(let i=0;i<4096;i++){
    const r2=((i%64-31.5)**2+(Math.floor(i/64)-31.5)**2)/992.25
    data.set([255,255,255,Math.round(255*Math.max(0,1-r2)**2)],4*i)
  }
  const map=new T.DataTexture(data,64,64)
  map.magFilter=map.minFilter=T.LinearFilter
  map.needsUpdate=true
  const geometry=new T.BufferGeometry()
  geometry.setAttribute('position',pos).setAttribute('color',colors).setAttribute('uv',uv)
  geometry.setIndex(indices)
  const material=new T.MeshBasicMaterial({map,color:0x141f31,vertexColors:true,transparent:true,
    side:T.DoubleSide,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1,toneMapped:false})
  material.forceSinglePass=true
  const mesh=new T.Mesh(geometry,material)
  mesh.name='replay-contact-shadows'
  mesh.frustumCulled=false
  mesh.renderOrder=-1
  let count=0,dx=0,dz=0
  const a=new T.Vector3(),b=new T.Vector3(),v=new T.Vector3()
  function patch(x:number,z:number,ex:number,ez:number,width:number,opacity:number){
    if(opacity<.005 || count>=capacity)return
    const length=Math.hypot(ex,ez),cos=length?ex/length:1,sin=length?ez/length:0
    const start=count++*vertices
    for(let i=start;i<start+vertices;i++){
      const u=(uv.getX(i)*2-1)*(length/2+width),w=(uv.getY(i)*2-1)*width
      const px=x+cos*u-sin*w,pz=z+sin*u+cos*w
      pos.setXYZ(i,px,surface(px,pz)+.004,pz)
      colors.setXYZW(i,1,1,1,opacity)
    }
  }
  function project(p:T.Vector3){
    const h=Math.max(0,p.y-surface(p.x,p.z))
    p.x+=dx*h;p.z+=dz*h
    return h
  }
  function cast(width:number,opacity:number){
    const h=(project(a)+project(b))/2
    patch((a.x+b.x)/2,(a.z+b.z)/2,b.x-a.x,b.z-a.z,width+h*.048,opacity/(1+h*.38))
  }
  function baseball(ball:T.Object3D){
    if(!ball.visible)return
    ball.getWorldPosition(a)
    a.y-=.037
    const h=project(a)
    if(h<2.5)patch(a.x,a.z,0,0,.074+.085*h,.65*(1-h/2.5)/(1+2*h))
  }
  function draw(actor:Caster,high:boolean){
    const {parts,model,shoes}=actor
    if(!model.visible || !model.parent?.visible)return
    // SkinnedMesh.updateMatrixWorld also refreshes the attached inverse bind.
    model.parent.updateWorldMatrix(true,false)
    model.updateMatrixWorld(true)
    const hip=parts.get('pelvis')
    if(!hip)return
    a.setFromMatrixPosition(hip.matrixWorld)
    patch(a.x,a.z,0,.22,.49,.13)
    for(const shoe of shoes){
      for(let i=0;i<2;i++){
        const p=i?b:a
        p.set(0,0,0)
        for(const {mesh,index} of shoe[i])p.add(mesh.getVertexPosition(index,v).applyMatrix4(mesh.matrixWorld))
        if(shoe[i].length)p.divideScalar(shoe[i].length)
      }
      if(!shoe[0].length)continue
      const lift=Math.min(a.y-surface(a.x,a.z),b.y-surface(b.x,b.z))
      if(lift<.18)patch((a.x+b.x)/2,(a.z+b.z)/2,b.x-a.x,b.z-a.z,.119,.45*(1-Math.max(0,lift)/.18))
      cast(.103,.31)
    }
    if(!high)return
    for(const [from,to,width] of segments){
      const start=parts.get(from),end=parts.get(to)
      if(!start || !end)continue
      a.setFromMatrixPosition(start.matrixWorld);b.setFromMatrixPosition(end.matrixWorld)
      cast(width,.32)
    }
    // The pitcher's glove may be attached only after the first valid delivery.
    if(model.name==='park-pitcher' && !parts.has('park-pitching-glove')){
      const glove=model.getObjectByName('park-pitching-glove')
      if(glove)parts.set(glove.name,glove)
    }
    const bat=parts.get('park-bat'),mitt=parts.get('park-pitching-glove'),held=parts.get('pitcher-held-ball')
    if(bat?.visible){
      a.set(0,-.12,0).applyMatrix4(bat.matrixWorld);b.set(0,.735,0).applyMatrix4(bat.matrixWorld)
      cast(.05,.24)
    }
    if(mitt?.visible){
      a.setFromMatrixPosition(mitt.matrixWorld);b.set(0,.18,0).applyMatrix4(mitt.matrixWorld)
      cast(.135,.35)
    }
    if(held)baseball(held)
  }
  return {mesh,update(quality:ReplayArt['shadows'],sun:T.Vector3,actors:Caster[],ball:T.Object3D){
    count=0
    dx=-sun.x/sun.y;dz=-sun.z/sun.y
    if(quality!=='off'){
      baseball(ball)
      for(const actor of actors)draw(actor,quality==='high')
    }
    mesh.visible=count>0
    geometry.setDrawRange(0,count*6*(dim-1)**2)
    for(const attribute of [pos,colors]){
      attribute.clearUpdateRanges()
      if(count)attribute.addUpdateRange(0,count*vertices*attribute.itemSize)
      attribute.needsUpdate=true
    }
  },dispose(){mesh.removeFromParent();material.dispose();geometry.dispose();map.dispose()}}
}
