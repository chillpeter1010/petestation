import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { stadiumEffects } from './stadiumEffects'
import { chasePose } from './battedFlight'
import { buildReplayWorld } from './buildReplayWorld'
import { REPLAY_CAMERAS, worldPoint, type Replay3DInput, type DeliveryReport, type ReplayView } from './replayContract'
import { createReplayActors } from './parkReplayActors'
import { createReplayArt } from './replayArt'
import { artPreset, type ReplayArt, type ArtCost } from './artSettings'

export function createReplayScene(host:HTMLElement,onPick:(key:string)=>void,onFailure:(message:string)=>void,onActorStatus:(message:string,ready:boolean)=>void=()=>{},onHover:(key:string|null)=>void=()=>{},onReport:(r:DeliveryReport|null)=>void=()=>{},onFree:()=>void=()=>{},onSchedule?:()=>void) {
  const world=buildReplayWorld(),scene=new THREE.Scene()
  scene.background=new THREE.Color(0x456378);scene.fog=new THREE.Fog(0x58758a,64,206)
  const fill=new THREE.HemisphereLight(0xddefff,0x655340,1.85)
  scene.add(world.root,fill)
  const sun=new THREE.DirectionalLight(0xffebca,2.15);sun.position.set(-12,20,8);scene.add(sun)
  const rim=new THREE.DirectionalLight(0xc8e6ff,1.05)
  rim.position.set(14,12,-22)
  scene.add(rim)
  let renderer:THREE.WebGLRenderer
  try {renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'low-power'})}
  catch(error){world.dispose();throw error}
  const effects=stadiumEffects(world.root,world.boardFrame,!!onSchedule)
  const canvas=renderer.domElement
  canvas.tabIndex=0;canvas.setAttribute('role','img');canvas.setAttribute('aria-label','3D historical pitch scene. Drag or arrows to orbit, wheel or plus/minus to dolly, Home to reset.')
  host.appendChild(canvas);renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.5))
  const camera=new THREE.PerspectiveCamera(52,1,.03,600),controls=new OrbitControls(camera,canvas)
  controls.zoomToCursor=true;controls.screenSpacePanning=true
  controls.enablePan=false;controls.enableDamping=false;controls.minDistance=1.8;controls.maxDistance=36
  controls.minPolarAngle=THREE.MathUtils.degToRad(1);controls.maxPolarAngle=THREE.MathUtils.degToRad(115)
  const fog=scene.fog
  let art:ReturnType<typeof createReplayArt>|undefined,actorRoot:THREE.Group|undefined
  let artFailure=()=>{}
  let artSample:((cost:ArtCost)=>void)|undefined
  let artStart=0
  function resolution(cap:number){
    const ratio=Math.min(window.devicePixelRatio||1,cap)
    if(renderer.getPixelRatio()!==ratio)renderer.setPixelRatio(ratio)
  }
  function restoreArt(){
    art?.dispose()
    art=undefined
    resolution(1.5)
    world.setDetail(true)
  }
  function draw(){
    if(!art){renderer.render(scene,camera);return}
    const previous=renderer.debug.onShaderError
    let failed=false
    try{
      art.frame(camera.position,lastInput?.venue)
      renderer.debug.onShaderError=(...args)=>{failed=true;previous?.(...args)}
      renderer.render(scene,camera)
    }catch{failed=true}
    finally{renderer.debug.onShaderError=previous}
    if(failed){
      restoreArt()
      artFailure()
      renderer.render(scene,camera)
    }
  }
  let tracking=false,manual=false,gesture=false
  const eye=new THREE.Vector3(),focus=new THREE.Vector3()
  let baseFov=52
  let currentView:ReplayView='catcher',disposed=false,frame=0
  let lastInput:Replay3DInput|undefined
  const actorAbort=new AbortController()
  // One arrival per stadium visit. This never advances the selected pitch.
  let arrival:number|undefined
  const render=()=>{
    frame=0
    if(disposed || document.hidden)return
    try{
      const now=performance.now()
      if(arrival!==undefined){
        const t=Math.min(1,(now-arrival)/1350),w=t*t*(3-2*t)
        const start=REPLAY_CAMERAS.stands
        camera.position.set(...start.position).lerp(eye,w)
        controls.target.set(...start.target).lerp(focus,w)
        camera.fov=THREE.MathUtils.lerp(start.fov,baseFov,w)
        camera.updateProjectionMatrix()
        controls.update()
        if(t===1)arrival=undefined
      }
      effects.portal.visible=arrival!==undefined
      world.previewActors(now/1000)
      // Keep the baseball round and legible at distance without a square point sprite.
      if(lastInput?.hit){
        const pixelSize=2*camera.position.distanceTo(world.ball.position)*Math.tan(THREE.MathUtils.degToRad(camera.fov/2))/Math.max(1,canvas.clientHeight)
        world.ball.scale.setScalar(Math.max(1,4*pixelSize/.074))
      }
      draw()
      if(artSample){
        const report=artSample
        artSample=undefined
        report({submitMs:Math.round((performance.now()-artStart)*10)/10,pixelRatio:renderer.getPixelRatio(),
          calls:renderer.info.render.calls,triangles:renderer.info.render.triangles})
      }
      if(world.idlePreview || arrival!==undefined)requestRender()
    }catch{onFailure('3D rendering failed. Use the schematic or retry 3D.')}
  }
  const requestRender=()=>{if(!disposed&&!document.hidden&&!frame)frame=requestAnimationFrame(render)}
  // Keep both endpoints of the side view in frame on narrow screens.
  function fitLens(){
    const fov = lastInput?.previewOnly ? 45 : REPLAY_CAMERAS[currentView].fov
    const sideFit=THREE.MathUtils.radToDeg(2*Math.atan(10.5/(20*camera.aspect)))
    const bodyFit=THREE.MathUtils.radToDeg(2*Math.atan(1.95/(5.6*camera.aspect)))
    camera.fov=currentView.startsWith('delivery-') || currentView==='batter-side' ? Math.min(96,Math.max(fov,bodyFit)) : currentView==='side' && !lastInput?.previewOnly ? Math.min(100,Math.max(fov,sideFit)) : fov
    if(currentView==='catcher' && !lastInput?.previewOnly){
      const fit=THREE.MathUtils.radToDeg(2*Math.atan(1.48/(3.07*camera.aspect)))
      camera.fov=Math.min(96,Math.max(fov,fit))
    }
    camera.updateProjectionMatrix()
  }
  const resize=()=>{
    if(disposed)return
    const {width,height}=host.getBoundingClientRect();if(!width||!height)return
    renderer.setSize(width,height);camera.aspect=width/height;fitLens();baseFov=camera.fov
    if(tracking)track()
    else if(!manual && currentView==='spray')reset()
    requestRender()
  }
  const observer=new ResizeObserver(resize)
  const visibility=()=>{if(document.hidden&&frame){cancelAnimationFrame(frame);frame=0}else requestRender()}
  const lost=(event:Event)=>{event.preventDefault();onFailure('WebGL context lost. Use the schematic or retry 3D.')}
  function track(){
    const hit=lastInput?.hit
    if(currentView==='spray')return
    const action=lastInput?.action
    const review=action?.review??0
    const called=!hit && review>0 && !manual && !currentView.includes('detail')
    if(!hit && !called && tracking){
      tracking=false
      controls.target.copy(focus)
      camera.position.copy(eye)
      camera.fov=baseFov
      camera.updateProjectionMatrix()
      controls.update()
    }
    if(!hit?.follow && !called)return
    if(!tracking){
      eye.copy(camera.position)
      focus.copy(controls.target)
      baseFov=camera.fov
    }
    const pose=hit?chasePose({...hit,xyz:action?.ball??hit.xyz,resultTime:action?.plan.jobs.length?null:hit.resultTime},eye.toArray(),focus.toArray(),baseFov):
      {target:focus.toArray(),position:eye.toArray(),fov:baseFov}
    tracking=true
    controls.target.set(...pose.target)
    camera.position.set(...pose.position)
    camera.fov=pose.fov
    if(hit && action && action.running){
      // Leave a settled ball to show runners instead of holding the outfield shot.
      const settled=action.plan.landing ? action.plan.landing.t+.5 : action.plan.keys.at(-1)?.t??hit.path.duration
      const u=THREE.MathUtils.smoothstep(action.t,settled+.15,settled+1.45)
      controls.target.lerp(new THREE.Vector3(0,0,-18),u)
      camera.position.lerp(new THREE.Vector3(0,36,20),u)
      camera.fov=THREE.MathUtils.lerp(camera.fov,64,u)
    }
    if(review){
      // The result shot is derived from the same clock, including after seeks.
      const scores=action?.plan.runs.some(r=>r.end===4&&!r.out)
      const wide=hit&&!scores
      controls.target.lerp(new THREE.Vector3(0,1,wide?-18:0),review)
      camera.position.lerp(wide?new THREE.Vector3(-10,32,24):new THREE.Vector3(-6,3,-5),review)
      camera.fov=THREE.MathUtils.lerp(camera.fov,wide?57:42,review)
    }
    camera.updateProjectionMatrix()
    controls.update()
  }
  function reset(view:ReplayView=currentView){
    arrival=undefined
    manual=tracking=false
    scene.fog=view==='spray'||view==='outfield'?null:fog
    controls.maxDistance=view==='spray'?500:view==='outfield'?155:view==='first'||view==='third'?70:36
    setPreset(view)
    eye.copy(camera.position)
    focus.copy(controls.target)
    baseFov=camera.fov
    track()
    requestRender()
  }
  function setPreset(view:ReplayView){
    currentView=view;const preset=REPLAY_CAMERAS[view]
    if(lastInput?.previewOnly){camera.position.set(-3.6,2,-14.2);camera.fov=45;camera.updateProjectionMatrix();controls.target.set(0,1.2,-17.6);controls.update();requestRender();return}
    camera.position.set(...preset.position);fitLens()
    if(view==='spray' && lastInput?.spray){
      const [x,,z]=lastInput.spray
      const halfAngle=THREE.MathUtils.degToRad(camera.fov/2)
      const halfRange=Math.hypot(x,z)/2+6
      const distance=halfRange/Math.sin(Math.atan(Math.tan(halfAngle)*Math.min(1,camera.aspect)))
      controls.target.set(x/2,0,z/2)
      camera.position.set(x/2,distance*.92,z/2+distance*.4)
      controls.update()
      return
    }
    if(view==='batter-side'){
      // Look across home plate at the chest from the unoccupied box.
      const direction=lastInput?.stand==='L'?-1:1
      const centre=-direction*2.85*.3048
      camera.position.x=centre+direction*preset.position[0]
      controls.target.set(centre,preset.target[1],preset.target[2])
      controls.update();requestRender();return
    }
    if(view==='batter-detail')camera.position.x=(lastInput?.stand==='L'?-1:1)*preset.position[0]+(lastInput?.stand==='L'?1:-1)*3.2*.3048
    controls.target.set(...preset.target);controls.update();requestRender()
    if(view==='pitcher-detail'&&lastInput?.points[0]){controls.target.set(...worldPoint(lastInput.points[0]));camera.position.copy(controls.target).add(new THREE.Vector3(2.4,1.1,4));controls.update()}
    if(view==='batter-detail'){controls.target.x=(lastInput?.stand==='L'?1:-1)*3.2*.3048;controls.update()}
  }
  function takeControl(){
    if(tracking && lastInput?.hit?.follow)onFree()
    tracking=false
    arrival=undefined
    manual=true
  }
  const startGesture=()=>{if(arrival!==undefined)reset();gesture=true}
  const endGesture=()=>{gesture=false}
  const keydown=(event:KeyboardEvent)=>{
    if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-','=','Home'].includes(event.key))return
    event.preventDefault();event.stopPropagation()
    if(event.key==='Home'){reset();return}
    takeControl()
    const offset=camera.position.clone().sub(controls.target),spherical=new THREE.Spherical().setFromVector3(offset)
    if(event.key==='ArrowLeft')spherical.theta-=.08
    if(event.key==='ArrowRight')spherical.theta+=.08
    if(event.key==='ArrowUp')spherical.phi-=.06
    if(event.key==='ArrowDown')spherical.phi+=.06
    if(event.key==='+'||event.key==='=')spherical.radius*=.9
    if(event.key==='-')spherical.radius*=1.1
    spherical.phi=THREE.MathUtils.clamp(spherical.phi,controls.minPolarAngle,controls.maxPolarAngle)
    spherical.radius=THREE.MathUtils.clamp(spherical.radius,controls.minDistance,controls.maxDistance)
    camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(spherical));controls.update();requestRender()
  }
  let down:[number,number]|null=null
  const hover=(event:PointerEvent)=>{
    if(down){onHover(null);return}
    const bounds=canvas.getBoundingClientRect(),ray=new THREE.Raycaster()
    ray.params.Line={threshold:.08};ray.setFromCamera(new THREE.Vector2((event.clientX-bounds.left)/bounds.width*2-1,-(event.clientY-bounds.top)/bounds.height*2+1),camera)
    const hit=ray.intersectObjects(world.ball.visible?[world.ball,...world.candidates]:world.candidates,false)[0]
    if(onSchedule && effects.board)canvas.style.cursor=!hit && effects.scheduleHit(ray)?'pointer':''
    onHover(hit?.object.userData.pitchKey?String(hit.object.userData.pitchKey):null)
  }
  const leave=()=>{down=null;onHover(null)}
  const pointerdown=(event:PointerEvent)=>{down=event.button===0?[event.clientX,event.clientY]:null;canvas.focus({preventScroll:true})}
  const pointerup=(event:PointerEvent)=>{
    if(!down||Math.hypot(event.clientX-down[0],event.clientY-down[1])>5){down=null;return}
    down=null;const bounds=canvas.getBoundingClientRect(),ray=new THREE.Raycaster()
    ray.params.Line={threshold:.1};ray.setFromCamera(new THREE.Vector2((event.clientX-bounds.left)/bounds.width*2-1,-(event.clientY-bounds.top)/bounds.height*2+1),camera)
    const hit=ray.intersectObjects(world.ball.visible?[world.ball,...world.candidates]:world.candidates,false)[0]
    if(hit?.object.userData.pitchKey)onPick(String(hit.object.userData.pitchKey))
    else if(onSchedule && effects.scheduleHit(ray))onSchedule()
  }
  const orbitChange=()=>{
    if(gesture)takeControl()
    // Allow lower viewing angles around the focus without entering the turf.
    if(camera.position.y<.12){camera.position.y=.12;controls.update()}
    requestRender()
  }
  controls.addEventListener('start',startGesture)
  controls.addEventListener('end',endGesture)
  controls.addEventListener('change',orbitChange)
  canvas.addEventListener('keydown',keydown);canvas.addEventListener('pointerdown',pointerdown);canvas.addEventListener('pointerup',pointerup);canvas.addEventListener('webglcontextlost',lost)
  canvas.addEventListener('pointermove',hover);canvas.addEventListener('pointerleave',leave)
  document.addEventListener('visibilitychange',visibility);observer.observe(host);reset();resize()
  const actorTimeout=setTimeout(()=>actorAbort.abort(),15000)
  void createReplayActors(actorAbort.signal,onReport).then(actors=>{
    if(disposed){actors.dispose();return}
    world.attachActors(actors)
    actorRoot=actors.root
    art?.attach(actorRoot)
    onActorStatus('園區共用人物 · 通用動作',true);requestRender()
  }).catch(()=>{if(!disposed)onActorStatus('共用人物載入失敗，保留歷史球路及分析。',false)}).finally(()=>clearTimeout(actorTimeout))
  return {
    setArt(settings:ReplayArt,onFailure:()=>void,onSample?:(cost:ArtCost)=>void){
      if(disposed)return
      artStart=performance.now()
      artSample=onSample
      artFailure=onFailure
      if(artPreset(settings)==='original')restoreArt()
      else try{
        resolution(settings.pixelCap)
        world.setDetail(settings.pixelCap>1)
        if(!art){
          art=createReplayArt(scene,renderer,world.field,world.ball,fog,fill,sun,rim,effects.board)
          if(actorRoot)art.attach(actorRoot)
        }
        art.apply(settings)
      }catch{
        restoreArt()
        artFailure()
      }
      requestRender()
    },
    enterStands(){
      if(currentView!=='catcher'||!lastInput || lastInput.progress>0 || disposed)return
      arrival=performance.now()
      requestRender()
    },
    update(input:Replay3DInput){
      if(disposed)return
      const flip=currentView==='batter-side' && input.stand!==lastInput?.stand
      const changed=lastInput?.selectedKey!==input.selectedKey
      if(input.venue!==lastInput?.venue)effects.setVenue(input.venue)
      lastInput=input
      world.update(input)
      // Manual framing belongs to the viewer. Only reframe subjects whose
      // target is data-dependent, or return from an automatic chase.
      const reframe=!manual && (flip || (changed && (currentView==='spray' || currentView==='pitcher-detail')))
      if(reframe || (arrival!==undefined && (changed || input.progress>0 || (input.motion?.delivery??0)>0)))reset()
      else {track();requestRender()}
    },reset,
    dispose(){
      if(disposed)return;disposed=true;if(frame)cancelAnimationFrame(frame)
      actorAbort.abort();clearTimeout(actorTimeout)
      observer.disconnect();document.removeEventListener('visibilitychange',visibility)
      canvas.removeEventListener('keydown',keydown);canvas.removeEventListener('pointerdown',pointerdown);canvas.removeEventListener('pointerup',pointerup);canvas.removeEventListener('webglcontextlost',lost)
      canvas.removeEventListener('pointermove',hover);canvas.removeEventListener('pointerleave',leave)
      controls.removeEventListener('start',startGesture)
      controls.removeEventListener('end',endGesture)
      controls.removeEventListener('change',orbitChange);controls.dispose();restoreArt();world.dispose();renderer.dispose();renderer.forceContextLoss();canvas.remove()
    },
  }
}
