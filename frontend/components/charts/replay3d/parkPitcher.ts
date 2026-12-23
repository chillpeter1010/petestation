import * as T from 'three'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'

type Ring=[number,number,number,number,number] // centre X,Y,Z and two radii
function loft(rings:Ring[]){
  const points:number[]=[], faces:number[]=[], n=20
  for(const [x,y,z,w,d] of rings) {
    const start=points.length/3
    for(let i=0;i<n;i++){
      const a=i*2*Math.PI/n
      points.push(x+w*Math.cos(a),y,z+d*Math.sin(a))
      if(!start)continue
      const j=start+i,k=start+(i+1)%n
      faces.push(j-n,j,k,k,k-n,j-n)
    }
  }
  const last=points.length/3-n
  for(let i=1;i<n-1;i++)faces.push(0,i,i+1,last,last+i+1,last+i)
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(points,3))
  g.setIndex(faces)
  g.computeVertexNormals()
  return g
}

// Wrist frame in metres. +Y follows the fingers, +X is the thumb edge,
// +Z faces into the pocket. The entire shell mirrors for the opposite hand.
export function pitchingGlove() {
  const group=new T.Group()
  group.name='park-pitching-glove'
  const leather:T.BufferGeometry[]=[], piping:T.BufferGeometry[]=[], laces:T.BufferGeometry[]=[]
  function panel(layer:T.BufferGeometry[], rings:Ring[]) {
    layer.push(loft(rings))
  }
  function cord(layer:T.BufferGeometry[], radius:number, path:[number,number,number][]) {
    const curve=new T.CatmullRomCurve3(path.map(v=>new T.Vector3(...v)))
    const tube=new T.TubeGeometry(curve,path.length*3,radius,6,false)
    tube.deleteAttribute('uv')
    layer.push(tube)
  }
  // Padded heel, concave palm, closed web and flared thumb stall.
  panel(leather,[[0,-.014,0,.042,.04],[0,.041,0,.069,.048],[0,.107,.004,.091,.046],
    [-.005,.154,.008,.094,.044],[-.012,.193,.015,.082,.037],[-.016,.21,.022,.06,.026]])
  panel(piping,[[0,-.018,0,.046,.043],[0,.004,0,.056,.046],[0,.012,0,.055,.044]])
  panel(leather,[[.035,.029,.013,.026,.03],[.06,.077,.04,.038,.045],[.09,.135,.069,.038,.044],
    [.106,.186,.096,.03,.033],[.107,.203,.104,.021,.025],[.106,.211,.107,.006,.009]])
  panel(leather,[[.05,.104,.035,.04,.022],[.066,.159,.061,.05,.023],[.071,.21,.081,.042,.016],
    [.059,.232,.078,.03,.013]])
  for(let i=0;i<4;i++){
    const u=i-1.5, x=u*.046-.017, h=[.236,.258,.272,.264][i], z=.05+.009*u*u
    panel(leather,[[x*.69,.088,0,.026,.035],[x*.87,.156,.004,.032,.046],
      [x,h-.044,.027,.03,.04],[x,h-.015,z,.026,.032],[x,h,z+.016,.012,.017],[x,h+.003,z+.017,.003,.006]])
    cord(piping,.0024,[[x*.81,.121,-.04],[x*.9,.17,-.038],[x,h-.044,-.013],[x,h-.012,z-.028],[x,h+.003,z+.018]])
    for(const s of [-1,1])cord(laces,.003,[[x+s*.013,h-.034,z-.033],[x-s*.013,h-.019,z-.034],[x-s*.022,h-.02,z+.01]])
  }
  cord(piping,.004,[[.031,.243,.07],[.067,.23,.081],[.107,.202,.109],[.133,.179,.092],[.123,.13,.065],[.084,.069,.038]])
  for(let i=0;i<4;i++)cord(laces,.003,[[.04,.166+i*.017,.038+i*.008],[.07,.154+i*.018,.036+i*.008],[.103,.145+i*.017,.028+i*.012]])
  for(const [parts,color,name] of [[leather,0x382022,'leather'],[piping,0x974035,'binding'],[laces,0xbc8760,'laces']] as const){
    const mesh=new T.Mesh(mergeGeometries(parts),new T.MeshStandardMaterial({color,roughness:.71}))
    mesh.name='glove-'+name
    group.add(mesh)
    for(const g of parts)g.dispose()
  }
  return group
}

// Keep the saddle attached to the pelvis, gradually handing each inner
// panel to its own thigh. The walking fit overlaps slightly at rest.
function fitPitcherInseam(mesh:T.SkinnedMesh) {
  const {skinIndex,skinWeight,position,normal}=mesh.geometry.attributes
  const {bones,boneInverses}=mesh.skeleton
  const transforms=bones.map((b,i)=>b.matrixWorld.clone().multiply(boneInverses[i]))
  const pelvis=bones.findIndex(b=>b.name==='pelvis')
  const blend=(i:number)=>{
    const sum=new T.Matrix4()
    sum.elements.fill(0)
    for(let j=0;j<4;j++){
      const values=transforms[skinIndex.getComponent(i,j)].elements
      const weight=skinWeight.getComponent(i,j)
      for(let k=0;k<16;k++)sum.elements[k]+=values[k]*weight
    }
    return sum.multiply(mesh.bindMatrix)
  }
  const smooth=T.MathUtils.smoothstep
  const changed:number[]=[]
  for(const i of new Set(mesh.geometry.index!.array)){
    const y=position.getY(i), x=Math.abs(position.getX(i))
    if(y<=.65 || y>=.97 || x>=.115 || skinIndex.getX(i)!==pelvis)continue
    const inner=1-smooth(x,.01,.115)
    const keep=1-.91*inner*smooth(y,.735,.88)
    const panel=inner*smooth(y,.65,.75)*(1-smooth(y,.82,.895))
    // At the overlap the inward-facing normal identifies the trouser leg
    // even where a vertex crosses the centre plane.
    const side=x<.02 && Math.abs(normal.getX(i))>.5?-Math.sign(normal.getX(i)):Math.sign(position.getX(i))
    const old=blend(i)
    const a=skinWeight.getZ(i),b=skinWeight.getW(i)
    const left=T.MathUtils.lerp(a,side>0?a+b:0,panel)
    skinWeight.setXYZW(i,skinWeight.getX(i)+(a+b)*(1-keep),skinWeight.getY(i),left*keep,(a+b-left)*keep)
    const correction=blend(i).invert().multiply(old)
    const p=new T.Vector3().fromBufferAttribute(position,i)
    p.x=T.MathUtils.lerp(p.x,side*Math.max(x,.018),panel)
    p.y-=.034*inner*smooth(y,.76,.895)*(1-smooth(y,.9,.97))
    p.applyMatrix4(correction)
    position.setXYZ(i,p.x,p.y,p.z)
    changed.push(i)
  }
  // Other garments share the attributes. Only replace normals in the fit.
  const surface=new T.BufferGeometry().setAttribute('position',position).setIndex(mesh.geometry.index)
  surface.computeVertexNormals()
  const fitted=surface.getAttribute('normal')
  for(const i of changed)normal.setXYZ(i,fitted.getX(i),fitted.getY(i),fitted.getZ(i))
  surface.dispose()
}

// Relax folds locally in the jersey before fitting the player's build.
// Group UV splits so adjacent triangles keep the same seam position.
function softenSleeves(mesh:T.SkinnedMesh){
  const {position,normal}=mesh.geometry.attributes
  const index=mesh.geometry.index!.array
  const smooth=T.MathUtils.smoothstep
  const groups=new Map<string,Set<number>>()
  const regions=new Map<number,{neighbors:Set<number>;amount:number}>()
  for(let k=0;k<index.length;k++){
    const i=index[k], x=Math.abs(position.getX(i)), y=position.getY(i)
    const amount=smooth(x,.14,.22)*(1-smooth(x,.34,.425))*smooth(y,1.23,1.36)
    if(!amount)continue
    const key=[position.getX(i),y,position.getZ(i)].join('/')
    const neighbors=groups.get(key)??new Set<number>()
    groups.set(key,neighbors)
    const base=k-k%3
    neighbors.add(index[base+(k+1)%3]).add(index[base+(k+2)%3])
    regions.set(i,{neighbors,amount})
  }
  const sum=new T.Vector3(), v=new T.Vector3()
  for(const attr of [position,normal]){
    for(let pass=0;pass<3;pass++){
      const before=attr.clone()
      for(const [i,{neighbors,amount}] of regions){
        sum.set(0,0,0)
        for(const j of neighbors)sum.add(v.fromBufferAttribute(before,j))
        v.fromBufferAttribute(before,i).lerp(sum.divideScalar(neighbors.size),amount*.34)
        if(attr===normal)v.normalize()
        attr.setXYZ(i,v.x,v.y,v.z)
      }
    }
  }
}

export function makeParkPlayer(source:T.Group, role:'pitcher'|'batter') {
  const root=new T.Group(), model=clone(source) as T.Group
  root.name='park-'+role
  root.add(model)
  const bones=new Map<string,T.Bone>()
  const rest:{bone:T.Bone;position:T.Vector3;quaternion:T.Quaternion}[]=[]
  // Appearance edits the fitted attributes. Keep seams shared between garments
  // without altering the player used for comparison or the batter.
  let skeleton:T.Skeleton|undefined
  const attrs=new Map<T.BufferAttribute|T.InterleavedBufferAttribute,T.BufferAttribute|T.InterleavedBufferAttribute>()
  root.updateMatrixWorld(true)
  model.traverse(o=>{
    if(o instanceof T.Bone){
      bones.set(o.name,o)
      rest.push({bone:o,position:o.position.clone(),quaternion:o.quaternion.clone()})
    }
    if(!(o instanceof T.SkinnedMesh))return
    // SkeletonUtils clones a skeleton for every surface of the same body.
    skeleton??=o.skeleton
    if(o.skeleton.bones.some((bone,i)=>skeleton!.bones[i]!==bone))throw new Error('Inconsistent park rig')
    o.skeleton=skeleton
    o.frustumCulled=false
    o.material=(o.material as T.Material).clone()
    const geometry=new T.BufferGeometry()
    geometry.setIndex(o.geometry.index)
    for(const key of Object.keys(o.geometry.attributes)){
      const value=(o.geometry as T.BufferGeometry).getAttribute(key)
      if(!attrs.has(value))attrs.set(value,value.clone())
      geometry.setAttribute(key,attrs.get(value)!)
    }
    o.geometry=geometry
    if(o.material.name==='uniform_pants'){
      o.material.side=T.DoubleSide
      if(role==='pitcher')fitPitcherInseam(o)
    }else if(role==='pitcher' && o.material.name==='uniform_jersey')softenSleeves(o)
  })
  root.updateMatrixWorld(true)
  return {root,model,bones,rest,baseHeight:1.8}
}

export function makeParkPitcher(source:T.Group) {
  const player=makeParkPlayer(source,'pitcher')
  const {root,model,bones}=player
  const glove=pitchingGlove()
  const ball=new T.Mesh(new T.SphereGeometry(.037,24,16),new T.MeshStandardMaterial({color:0xfff8ec,roughness:.78}))
  ball.name='pitcher-held-ball'
  model.add(ball)
  const releaseSockets={l:new T.Object3D(),r:new T.Object3D()}
  for(const s of ['l','r'] as const)bones.get('hand_'+s)!.add(releaseSockets[s])
  root.updateMatrixWorld(true)
  return {...player,releaseSockets,glove,ball}
}
