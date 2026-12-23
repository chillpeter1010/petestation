import * as T from 'three'
import { originalArt, type ReplayArt } from './artSettings'
import { applyPattern, type SurfacePattern } from './replaySurfaceShaders'

type Finish=[group:'players'|'uniform'|'gear',pattern:SurfacePattern,roughness:number,metalness?:number]
const finishes:Record<string,Finish>={
  skin:['players','skin',.54],hair:['players','hair',.59],
  'hair-base':['players','hair',.64],'hair-locks':['players','hair',.49],
  uniform_jersey:['uniform','jersey',.74],uniform_pants:['uniform','pants',.8],
  uniform_cuff:['uniform','knit',.77],socks:['uniform','knit',.92],
  'cap-panels':['uniform','knit',.78],'cap-trim':['uniform','knit',.55],'cap-bill':['uniform','knit',.68],
  ball:['gear','baseball',.69],'pitcher-held-ball':['gear','baseball',.69],
  'glove-leather':['gear','leather',.5],'glove-laces':['gear','leather',.6],'glove-binding':['gear','leather',.39],
  'park-bat':['gear','wood',.35],'bat-grip':['gear','wrap',.75],
  cleats:['gear','leather',.36],cleat_laces:['gear','knit',.81],
  cleat_outsole:['gear','leather',.68],cleat_studs:['gear','leather',.37,.54],
}

// A material can be shared across the entire defense. Chain the existing
// complexion, jersey and trouser hooks exactly once and keep their uniforms.
function finishMaterial(mat:T.MeshStandardMaterial,[group,pattern,roughness,metalness]:Finish){
  const previous={roughness:mat.roughness,metalness:mat.metalness,
    onBeforeCompile:mat.onBeforeCompile,customProgramCacheKey:mat.customProgramCacheKey}
  const key=mat.customProgramCacheKey()+'|park-surface-v1:'+pattern
  let active=false
  return (settings:ReplayArt)=>{
    if(active===settings[group])return
    active=settings[group]
    if(active){
      mat.roughness=roughness
      mat.metalness=metalness??previous.metalness
      mat.onBeforeCompile=(shader,renderer)=>{
        previous.onBeforeCompile.call(mat,shader,renderer)
        applyPattern(shader,pattern)
      }
      mat.customProgramCacheKey=()=>key
    }else Object.assign(mat,previous)
    mat.needsUpdate=true
  }
}

export function createReplayMaterials(ball:T.Object3D){
  const entries=new Map<T.MeshStandardMaterial,ReturnType<typeof finishMaterial>>()
  const sockets=new Set<T.Object3D>()
  const cleats=new Set<T.MeshStandardMaterial>()
  let settings:ReplayArt=originalArt
  function forget({target}: {target:T.MeshStandardMaterial}){
    entries.delete(target)
    cleats.delete(target)
    target.removeEventListener('dispose',forget)
  }
  function added({child}:{child:T.Object3D}){child.traverse(register)}
  function register(node:T.Object3D){
    // Hats and locks are rebuilt on kit changes. The glove can be attached
    // after the first pose or reparented when the throwing hand changes.
    if(node.name==='hand_l'||node.name==='hand_r'||(node instanceof T.Group && node.parent?.name==='Head')){
      node.addEventListener('childadded',added)
      sockets.add(node)
    }
    if(!(node instanceof T.Mesh))return
    const mat=node.material
    if(!(mat instanceof T.MeshStandardMaterial)||entries.has(mat))return
    const name=node.parent?.name==='park-bat'?'bat-grip':node.name
    const finish=finishes[name]??finishes[mat.name]
    if(!finish)return
    const apply=finishMaterial(mat,finish)
    entries.set(mat,apply)
    if(mat.name==='cleats')cleats.add(mat)
    mat.addEventListener('dispose',forget)
    apply(settings)
  }
  register(ball)
  function apply(next:ReplayArt){
    settings=next
    for(const set of entries.values())set(next)
  }
  return {apply,register,
    frame(){
      // dressKit resets the cleat roughness when changing teams.
      if(settings.gear)for(const mat of cleats)mat.roughness=finishes.cleats[2]
    },
    dispose(){
      apply(originalArt)
      for(const socket of sockets)socket.removeEventListener('childadded',added)
      for(const mat of entries.keys())mat.removeEventListener('dispose',forget)
      sockets.clear();entries.clear();cleats.clear()
    },
  }
}
