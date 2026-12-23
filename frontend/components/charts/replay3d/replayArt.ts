import * as T from 'three'
import { bowlPoint, deckLift, PARK_WALL, type ReplayVenue } from './replayContract'
import { createContactShadows, shadowCaster } from './contactShadows'
import { createReplayMaterials } from './replayMaterials'
import { createFieldMaterials } from './replayFieldMaterials'
import { originalArt, type ReplayArt } from './artSettings'

function skyDome(night:boolean){
  const geometry=new T.SphereGeometry(415,32,32)
  const p=geometry.getAttribute('position'),colors=new T.BufferAttribute(new Float32Array(p.count*3),3)
  const horizon=new T.Color(night?0x324765:0xd8eaf2),zenith=new T.Color(night?0x050c20:0x397cbb),color=new T.Color()
  for(let i=0;i<p.count;i++){
    color.copy(horizon).lerp(zenith,Math.pow(Math.max(0,p.getY(i)/415),.55))
    colors.setXYZ(i,color.r,color.g,color.b)
  }
  geometry.setAttribute('color',colors)
  const sky=new T.Mesh(geometry,new T.MeshBasicMaterial({side:T.BackSide,vertexColors:true,depthWrite:false,fog:false,toneMapped:false}))
  sky.name=night?'night-sky':'daylight-sky'
  sky.renderOrder=-2
  return sky
}

// Eight banks on the roof. Emissive-looking lenses share one draw call.
function floodlights(){
  const lamps=new T.InstancedMesh(new T.BoxGeometry(.91,.54,.22),
    new T.MeshBasicMaterial({color:0xe4f4ff,toneMapped:false,fog:false}),8*3*12)
  lamps.name='roof-floodlights'
  return lamps
}
function placeLights(lamps:ReturnType<typeof floodlights>,v?:ReplayVenue){
  const cell=new T.Object3D()
  for(let bank=0;bank<8;bank++){
    const column=360-(bank+.5)*90
    const phi=(bank+.5)*Math.PI/4
    const {x,z}=v?bowlPoint(v,column,82):{x:82*Math.sin(phi),z:82*Math.cos(phi)}
    const angle=Math.atan2(x,z),lift=deckLift(v,column)
    for(let i=0;i<36;i++){
      const offset=(i%12-5.5)*1.06
      cell.position.set(x+offset*Math.cos(angle),17.94+lift+Math.floor(i/12)*.69,
        PARK_WALL.centreZ+z-offset*Math.sin(angle))
      cell.rotation.set(-.34,angle,0,'YXZ')
      cell.updateMatrix()
      lamps.setMatrixAt(bank*36+i,cell.matrix)
    }
  }
  lamps.instanceMatrix.needsUpdate=true
  lamps.computeBoundingSphere()
}

export function createReplayArt(scene:T.Scene,renderer:Pick<T.WebGLRenderer,'toneMapping'|'toneMappingExposure'>,
  field:T.Group,ball:T.Object3D,fog:T.Fog,fill:T.HemisphereLight,sun:T.DirectionalLight,rim:T.DirectionalLight,
  board?:T.Mesh|null){
  const base={fill:fill.clone(),sun:sun.clone(),rim:rim.clone(),fog:fog.clone(),
    mapping:renderer.toneMapping,exposure:renderer.toneMappingExposure}
  const applyField=createFieldMaterials(field,board)
  const display=board?.material instanceof T.MeshBasicMaterial?board.material:null
  const displayColor=display?.color.clone()
  const materials=createReplayMaterials(ball)
  const casters:ReturnType<typeof shadowCaster>[]=[]
  let sky:ReturnType<typeof skyDome>|undefined,shadows:ReturnType<typeof createContactShadows>|undefined
  let lamps:ReturnType<typeof floodlights>|undefined
  let lampVenue:ReplayVenue|null|undefined=null
  let settings:ReplayArt=originalArt,actors:T.Group|undefined,registered=0

  // Keep the original bind pose untouched: defense clones it on demand.
  function register(model:T.Object3D){
    casters.push(shadowCaster(model))
    model.traverse(materials.register)
  }
  function lights(mode:ReplayArt['lighting']){
    const night=mode==='night'
    if(display && displayColor)display.color.copy(displayColor).multiplyScalar(night?.78:1)
    if(night && !lamps){lamps=floodlights();field.add(lamps)}
    if(lamps)lamps.visible=night
    if(mode!=='original'){
      if(!sky || sky.name!==(night?'night-sky':'daylight-sky')){
        if(sky){sky.removeFromParent();sky.geometry.dispose();sky.material.dispose()}
        sky=skyDome(night);scene.add(sky)
      }
      sky.visible=true
      renderer.toneMapping=T.NeutralToneMapping
      if(night){
        fill.color.setHex(0xb4cbea);fill.groundColor.setHex(0x736668);fill.intensity=1.06
        sun.color.setHex(0xf7faff);sun.position.set(15,28,14);sun.intensity=2.2
        rim.color.setHex(0xc4ddff);rim.position.set(-21,25,-18);rim.intensity=1.69
        fog.color.setHex(0x16263e);fog.near=63;fog.far=218
        renderer.toneMappingExposure=.86
        return
      }
      fill.color.setHex(0xe2f1ff);fill.groundColor.setHex(0xb59a82);fill.intensity=1.63
      sun.color.setHex(0xfff1dc);sun.position.set(-10,17,9);sun.intensity=2.48
      rim.color.setHex(0xc3e3ff);rim.position.copy(base.rim.position);rim.intensity=.83
      fog.color.setHex(0xb5d2e2);fog.near=79;fog.far=255
      renderer.toneMappingExposure=.94
    }else{
      if(sky)sky.visible=false
      for(const [light,source] of [[fill,base.fill],[sun,base.sun],[rim,base.rim]] as const){
        light.color.copy(source.color);light.intensity=source.intensity;light.position.copy(source.position)
      }
      fill.groundColor.copy(base.fill.groundColor)
      fog.color.copy(base.fog.color);fog.near=base.fog.near;fog.far=base.fog.far
      renderer.toneMapping=base.mapping;renderer.toneMappingExposure=base.exposure
    }
  }
  function apply(next:ReplayArt){
    settings={...next}
    applyField(next.field)
    lights(next.lighting)
    materials.apply(settings)
    if(next.shadows!=='off' && !shadows){
      shadows=createContactShadows()
      scene.add(shadows.mesh)
    }
    if(shadows)shadows.mesh.visible=next.shadows!=='off'
  }
  return {apply,
    attach(root:T.Group){actors=root},
    frame(eye:T.Vector3,venue?:ReplayVenue){
      if(lamps?.visible && venue!==lampVenue){placeLights(lamps,venue);lampVenue=venue}
      if(sky?.visible)sky.position.copy(eye)
      // Only discover new groups on attach and on the first defensive play.
      while(actors && registered<actors.children.length){
        const model=actors.children[registered++]
        if(model.name==='estimated-defense')model.children.forEach(register)
        else if(model.name==='park-batter' || model.name==='park-pitcher')register(model)
      }
      materials.frame()
      if(settings.shadows!=='off')shadows?.update(settings.shadows,sun.position,actors?.visible?casters:[],ball)
    },
    dispose(){
      apply(originalArt)
      materials.dispose()
      if(sky){sky.removeFromParent();sky.geometry.dispose();sky.material.dispose()}
      if(lamps){lamps.removeFromParent();lamps.dispose();lamps.geometry.dispose();lamps.material.dispose()}
      shadows?.dispose()
      for(const light of [base.fill,base.sun,base.rim])light.dispose()
    },
  }
}
