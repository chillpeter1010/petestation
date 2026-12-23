import * as T from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { buildPlaza, plazaFrame } from './buildPlaza'
import { createCampusSound } from './campusSound'
import type { HomeColors } from './surfaces'
import type { createPersonRig, PersonPose } from './personRig'
import type { StyledLook } from './look'
import type { createLocomotion, Gait } from './locomotion'
import type { createPlazaWalk } from './plazaWalk'
import { createPlayerActions } from './playerActions'
import type { PlazaPhysics, PlazaSolid } from './plazaPhysics'
import { arriveAtPlaza, destinations, entranceGate, plazaCheckpoint, type WalkSession } from './plazaSession'
import type { createEntranceLights } from './entranceLights'
import type { Pose } from '../world3d'
import { indoorArrival, type LockerName } from './interiorPlan'
import type { buildInterior } from './buildInterior'
import type { createCrew } from './parkCrew'
import personUrl from '~/assets/ballpark/characters3d/park-person-v1.glb?url'

// Pivot at the soles on the raised crosswalk, between the steps and the scale marker.
const personOrigin = new T.Vector3(1.65, .006, 5.85)
const portraits = {
  front: { eye: [0, 1.04, 2.47], target: [0, .9, 0] },
  side: { eye: [-2.47, 1.04, 0], target: [0, .9, 0] },
  back: { eye: [0, 1.04, -2.47], target: [0, .9, 0] },
  face: { eye: [0, 1.69, .56], target: [0, 1.655, 0] },
  jersey: { eye: [0, 1.32, .98], target: [0, 1.24, 0] },
  shoes: { eye: [-.44, .26, .63], target: [0, .18, -.01] }
} as const
const views = {
  ...portraits,
  campus: { eye: [-20, 74, -4], target: [-20, 0, 24] },
  stadium: { eye: [-20, 3.3, 18], target: [-20, 8.6, 48] },
  plaza: { eye: [5.4, 4.7, 17], target: [-1.6, 2.15, 2.8] },
  entry: { eye: [0, 1.65, 9], target: [0, 2.55, .55] },
  bullpen: { eye: [-3.5, 7, 17], target: [-11, .8, 7.2] }
} as const
const profiles = {
  low: { ratio: 1, shadow: 0 },
  medium: { ratio: 1.35, shadow: 1024 },
  high: { ratio: 2, shadow: 2048 }
}
export type PlazaView = keyof typeof views
export type PlazaQuality = keyof typeof profiles
export type Plaza = ReturnType<typeof createPlaza>

function releaseScene(scene: T.Object3D) {
  const resources = new Set<{ dispose(): void }>()
  const bitmaps = new Set<ImageBitmap>()
  scene.traverse(node => {
    if (node instanceof T.DirectionalLight) resources.add(node.shadow)
    if (!(node instanceof T.Mesh)) return
    if (node instanceof T.InstancedMesh) resources.add(node)
    if (node instanceof T.SkinnedMesh) resources.add(node.skeleton)
    resources.add(node.geometry)
    for (const material of [node.material].flat()) {
      if (material.map) {
        resources.add(material.map)
        const image = material.map.source.data
        if (typeof image?.close === 'function') bitmaps.add(image)
      }
      resources.add(material)
    }
  })
  resources.forEach(resource => resource.dispose())
  bitmaps.forEach(image => image.close())
  scene.clear()
}

export function createPlaza(host: HTMLElement, initial: PlazaQuality, ready: () => void, failed: () => void) {
  const scene = new T.Scene()
  const frame = plazaFrame()
  scene.add(frame)
  const outdoors = new T.Group()
  frame.add(outdoors)
  let indoors: (ReturnType<typeof buildInterior> & { group: T.Group }) | undefined
  const fog = new T.FogExp2(0xffead1, .019)
  scene.fog = fog
  const camera = new T.PerspectiveCamera(48, 1, .12, 220)
  const walkCamera = camera.clone()
  const solids: PlazaSolid[] = []
  let physics: PlazaPhysics | undefined
  const canvas = document.createElement('canvas')
  canvas.tabIndex = 0
  const previewLabel = '三維廣場，方向鍵旋轉，加減鍵縮放，Home 重設視角'
  canvas.setAttribute('aria-label', previewLabel)
  const events = new AbortController()
  const options = { signal: events.signal }
  let renderer: T.WebGLRenderer
  let sun: T.DirectionalLight
  let campus: ReturnType<typeof buildPlaza>
  const sound = createCampusSound()
  let night = false
  let controls: OrbitControls | undefined
  let observer: ResizeObserver | undefined
  let quality = initial
  let view: PlazaView = 'plaza'
  let request = 0
  let disposed = false
  let first = true
  let suspended = false
  let person: ReturnType<typeof createPersonRig> | undefined
  let motion: ReturnType<typeof createLocomotion> | undefined
  let actor: T.Group | undefined
  let personBytes: ArrayBuffer | undefined
  let crew: ReturnType<typeof createCrew> | undefined
  let crewGroup: T.Group | undefined
  let homeColors: HomeColors | undefined
  let walk: ReturnType<typeof createPlazaWalk> | undefined
  let walking = false
  let actions: ReturnType<typeof createPlayerActions> | undefined
  let lastHud = -Infinity, lastPrompt = '', lastX=Infinity, lastZ=Infinity, lastCamera=Infinity, lastYaw=Infinity
  let session: WalkSession | undefined
  let lights: ReturnType<typeof createEntranceLights> | undefined
  const entrance = entranceGate()
  let blocked = false, changed = false
  let lastSave = 0
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
  let gait: Gait | undefined
  let turnDone: (() => void) | undefined
  let playing = false, skeleton = false, lastTime = 0, heading = 0
  const up = new T.Vector3(0, 1, 0)
  let editLook: ((value: StyledLook) => void) | undefined
  let raised = false
  const headOffset = new T.Vector3()
  const target = new T.Vector3()

  async function addPerson(signal: AbortSignal) {
    if (person) return
    const [{ GLTFLoader }, { createPersonRig }, { createAppearance }, { createLocomotion }, { createPlazaWalk }] = await Promise.all([
      import('three/addons/loaders/GLTFLoader.js'), import('./personRig'), import('./appearance'), import('./locomotion'),
      import('./plazaWalk')
    ])
    signal.throwIfAborted()
    const response = await fetch(personUrl, { signal })
    if (!response.ok) throw new Error('Person asset unavailable')
    const bytes = await response.arrayBuffer()
    signal.throwIfAborted()
    const { scene: model } = await new GLTFLoader().parseAsync(bytes, '')
    // Embedded texture decoding may finish after navigation or cancellation.
    if (disposed || signal.aborted || person) {
      releaseScene(model)
      signal.throwIfAborted()
      return
    }
    let missing = false
    model.traverse(node => {
      if (!(node instanceof T.Mesh)) return
      node.castShadow = node.receiveShadow = true
      if (['skin', 'eyes', 'hair'].includes(node.material.name) && !node.material.map) missing = true
    })
    if (missing) {
      releaseScene(model)
      throw new Error('Person texture unavailable')
    }
    try {
      const rig = createPersonRig(model)
      editLook = createAppearance(model, rig.thighSides, document.createElement('canvas'))
      motion = createLocomotion()
      walk = createPlazaWalk()
      actor = model
      personBytes = bytes
      person = rig
    } catch (error) {
      releaseScene(model)
      throw error
    }
    model.position.copy(personOrigin)
    frame.add(model)
    sun.shadow.needsUpdate = true
    invalidate()
  }

  function setLook(value: StyledLook) {
    if (!editLook || disposed) return
    editLook(value)
    sun.shadow.needsUpdate = true
    invalidate()
  }

  function resetCamera() {
    if (!walking || !walk) return
    physics?.resetView()
    walk.follow(frame, camera.position, target, 0, true)
    camera.lookAt(target)
    if (controls) applyLimits(controls)
    canvas.focus({ preventScroll: true })
    invalidate()
  }

  function checkpoint() {
    if (!changed || !walk || !session || !physics) return
    const pose = walk.snapshot()
    if (!physics.safe(pose)) return
    session.save(plazaCheckpoint(session.account, pose, session.room))
    changed = false
  }

  function setPanel(open: boolean) {
    if (!walking || disposed || blocked === open) return
    blocked = open
    clearInput()
    if (controls) controls.enabled = !open
    if (!open) canvas.focus({ preventScroll: true })
    invalidate()
  }

  function resetWalk(pose?: Pose) {
    if (!walking || !walk || !actor) return
    if (!pose && session?.room && physics) {
      const spawn = indoorArrival(session.room, session.account, undefined, 'default', physics.safe)
      if (spawn) {
        resetWalk(spawn)
        changed = true
        checkpoint()
      }
      return
    }
    actions?.reset()
    lastHud=-Infinity
    walk.reset(pose)
    session?.paceChanged(walk.jogging)
    entrance.restore(walk.feet)
    changed = !pose
    physics?.reset()
    motion?.reset()
    lastTime = 0
    actor.position.copy(walk.feet)
    resetCamera()
    if (!pose) checkpoint()
  }

  function travelTo(id: string) {
    if (!walking || !physics || !walk || !session || disposed || indoors) return false
    const destination = destinations.find(d => d.id === id)
    if (!destination || !physics.safe(destination.pose)) return false
    resetWalk(destination.pose)
    changed = true
    checkpoint()
    return true
  }

  async function startWalk(signal: AbortSignal, context: WalkSession) {
    const [{ loadPlazaPhysics }, { createEntranceLights }] = await Promise.all([
      import('./plazaPhysics'), import('./entranceLights')
    ])
    signal.throwIfAborted()
    let interior: typeof indoors
    let next: PlazaPhysics | undefined
    const group = new T.Group()
    try {
      if (context.room) {
        const { buildInterior } = await import('./buildInterior')
        signal.throwIfAborted()
        interior = { ...buildInterior(group, context.room, context.admin,quality==='low'), group }
        interior.setNight(night)
      }
      next = await loadPlazaPhysics(interior?.solids ?? solids, signal)
      signal.throwIfAborted()
      if (disposed || !actor || !walk || walking) throw new Error('Inactive walk')
      const arrival = context.room
        ? indoorArrival(context.room, context.account, context.saved, context.spawn, next.safe)
        : arriveAtPlaza(context.account, context.saved, context.spawn, next.safe)
      if (!arrival) throw new Error('No safe plaza arrival')
      if (!interior && !lights) {
        lights = createEntranceLights()
        outdoors.add(lights.group)
      }
      indoors = interior
      outdoors.visible = !interior
      if (interior) frame.add(group)
      physics = next
      session = context
      sound.room(!!interior && context.room!=='clubhouse-smoking-area')
      actions=createPlayerActions(walk,next,interior?.solids??solids,interior?.stations??[],
        context.throwingHand,context.room,interior?.baseball,interior?.props)
      setWalking(true, arrival)
      if (personBytes && context.room !== 'clubhouse-smoking-area') void loadCrew(personBytes,context,signal)
      if (context.spawn !== undefined || context.room) {
        changed = true
        checkpoint()
      }
    } catch (error) {
      if (next !== physics) next?.dispose()
      if (group !== indoors?.group) releaseScene(group)
      throw error
    }
  }

  // Reuse the downloaded GLB. A late decode must not attach to the next room or stall entry.
  async function loadCrew(bytes:ArrayBuffer,context:WalkSession,signal:AbortSignal) {
    const group=new T.Group()
    try {
      const [{createCrew},{GLTFLoader}]=await Promise.all([
        import('./parkCrew'), import('three/addons/loaders/GLTFLoader.js')
      ])
      if (signal.aborted || disposed || session!==context) return
      const {scene:model}=await new GLTFLoader().parseAsync(bytes,'')
      group.add(model)
      if (signal.aborted || disposed || session!==context || !walk) { releaseScene(group);return }
      crew=createCrew(group,model,context.room,indoors?.solids??solids,indoors?.stations??[],walk.feet,homeColors)
      crewGroup=group
      frame.add(group)
      invalidate()
    } catch {
      releaseScene(group)
      if (!signal.aborted && session===context && !disposed) context.crewFailed()
    }
  }

  function releaseCrew() {
    if(crewGroup) {
      frame.remove(crewGroup)
      releaseScene(crewGroup)
    }
    crew=crewGroup=undefined
    session?.guide()
  }

  function setWalking(value: boolean, pose?: Pose) {
    if (!actor || !walk || disposed || walking === value) return
    if (!value) checkpoint()
    if (lights) lights.group.visible = value
    blocked = changed = false
    if (controls) controls.enabled = true
    walking = value
    walk.release()
    if (!value) {
      actions=undefined
      releaseCrew()
      if (indoors) {
        frame.remove(indoors.group)
        releaseScene(indoors.group)
        indoors = undefined
        outdoors.visible = true
        session?.near()
      }
      sound.room(false)
      session = undefined
      physics?.dispose()
      physics = undefined
    }
    actor.visible = true
    actor.position.copy(personOrigin)
    setPose('stand', 0, false)
    canvas.setAttribute('aria-label', value
      ? '自由走動，WASD 移動，Q 切換走跑，按住 Shift 衝刺，方向鍵環繞，加減鍵縮放，Home 回到背後，0 回起點，E 互動，F 操作，G 放回，空白鍵起身，M 地圖，H 顯示介面，Esc 暫停'
      : previewLabel)
    if (value) {
      view = 'plaza'
      resetWalk(pose)
    } else setView('plaza')
  }

  function setPose(pose: PersonPose, amount: number, bones: boolean) {
    if (!person || disposed) return
    gait = undefined
    turnDone = undefined
    lastTime = heading = 0
    motion?.reset()
    trackHead(person.apply(pose, amount, bones))
    raised = pose === 'raise' && amount > 0
    invalidate()
  }

  function setMotion(next: Gait, play: boolean, bones: boolean, turn?: 1 | -1, done?: () => void) {
    if (!person || !motion || disposed) return
    gait = next
    raised = false
    skeleton = bones
    if (!play || !playing) lastTime = 0
    playing = play
    if (turn) {
      motion.turn(turn)
      turnDone = done
    }
    invalidate()
  }

  function trackHead(offset: T.Vector3) {
    if (view === 'face') {
      // Move the existing orbit by the head displacement without losing zoom or angle.
      const delta = offset.clone().sub(headOffset).applyQuaternion(frame.quaternion)
      camera.position.add(delta)
      target.add(delta)
      controls?.target.copy(target)
    }
    headOffset.copy(offset)
    sun.shadow.needsUpdate = true
  }

  function dispose() {
    if (disposed) return
    checkpoint()
    disposed = true
    cancelAnimationFrame(request)
    events.abort()
    sound.stop()
    observer?.disconnect()
    controls?.dispose()
    physics?.dispose()
    physics = undefined
    person = undefined
    motion = undefined
    actions=undefined
    actor = undefined
    personBytes = undefined
    releaseCrew()
    walk = undefined
    editLook = undefined
    releaseScene(scene)
    renderer?.dispose()
    renderer?.forceContextLoss()
    canvas.remove()
  }

  function fail() {
    if (disposed) return
    dispose()
    failed()
  }

  // Use the same frame loop for fitting and walking. Static views remain event-driven.
  function invalidate() {
    if (disposed || request || document.hidden || suspended) return
    request = requestAnimationFrame(time => {
      request = 0
      if (disposed || suspended || document.hidden) return
      const w = host.clientWidth, h = host.clientHeight
      if (!w || !h) { lastTime = 0; return }
      try {
        const dt = lastTime ? Math.min(.05, (time - lastTime) / 1000) : 0
        if (walking && !blocked && actor && walk && person && motion && controls && physics) {
          lastTime = time
          const moving = walk.active || !!actions?.aligning
          actions?.update(dt,reduced.matches,crew)
          physics.updateDoors(walk.feet,dt,reduced.matches)
          const travel = walk.move(dt, controls.getAzimuthalAngle(), physics, indoors?.bounds,crew?.slide, reduced.matches)
          if (moving) changed = true
          if (changed && !actions?.aligning && !physics.airborne && (!walk.active || time - lastSave > 2000)) {
            checkpoint()
            lastSave = time
          }
          lights?.update(reduced.matches ? 0 : time)
          actor.position.copy(travel.feet)
          const sample = motion.step(reduced.matches && !travel.speed ? 0 : dt, 'idle', travel.speed, travel.pose)
          sample.yaw = travel.yaw
          person.animate(sample, false, actions?.pose())
          actions?.placeProps(person)
          walk.follow(frame, camera.position, target, reduced.matches ? 1 : dt)
          controls.target.copy(target)
          sun.shadow.needsUpdate = true
          if(crew && session) {
            try { crew.tick(reduced.matches ? 0 : dt,travel.feet,quality==='low') }
            catch { releaseCrew();session.crewFailed() }
          }
          if (actions && session) {
            const selected=actions.pick(crew)
            session.guide(selected.guide)
            if (indoors) session.near(selected.station)
            else if (!actions.locked) {
              const door = entrance.contact(travel.feet)
              if (door) session.ask(door)
            }
            const {x,z}=travel.feet, yaw=travel.yaw, cameraAngle=controls.getAzimuthalAngle()
            const {primary,extra,held,message}=selected
            const label=primary+'|'+extra+'|'+held+'|'+message
            const moved=x!==lastX || z!==lastZ || yaw!==lastYaw || cameraAngle!==lastCamera
            if (lastHud<0 || label!==lastPrompt || (moved && (time-lastHud>=80 || !walk.active))) {
              session.hud({x,z,yaw,camera:cameraAngle,primary,extra,held,message})
              lastPrompt=label
              lastHud=time
              lastX=x; lastZ=z; lastYaw=yaw; lastCamera=cameraAngle
            }
          }
        } else if (person && motion && gait) {
          lastTime = playing ? time : 0
          const sample = motion.step(playing ? dt : 0, gait)
          heading = sample.yaw
          trackHead(person.animate(sample, skeleton))
          if (turnDone && !motion.turning) {
            turnDone()
            turnDone = undefined
          }
        }
        const ratio = Math.min(window.devicePixelRatio || 1, profiles[quality].ratio,
          4096 / Math.max(w, h), Math.sqrt(6000000 / (w * h)))
        if (canvas.width !== Math.floor(w * ratio) || canvas.height !== Math.floor(h * ratio)) {
          renderer.setDrawingBufferSize(w, h, ratio)
        }
        camera.aspect = w / h
        const span = view in portraits ? (raised && view !== 'face' ? .38 : .22) : .59
        camera.fov = walking ? 54 : T.MathUtils.clamp(T.MathUtils.radToDeg(2 * Math.atan(span / camera.aspect)), 48, 80)
        camera.updateProjectionMatrix()
        if (walking && physics && actor) {
          // Apply the speed offset to the rendered eye only. OrbitControls retains the user's zoom.
          walkCamera.copy(camera, false)
          const speedView = reduced.matches ? 0 : walk?.view ?? 0
          if (speedView > .001) {
            walkCamera.fov += 4 * speedView
            walkCamera.updateProjectionMatrix()
            walkCamera.position.sub(target).multiplyScalar(1 + .105 * speedView).add(target)
          }
          const visible = physics.avoid(frame, actor.position, walkCamera, walkCamera.position, reduced.matches ? 1 : dt)
          if (visible !== actor.visible) sun.shadow.needsUpdate = true
          actor.visible = visible
          renderer.render(scene, walkCamera)
        } else renderer.render(scene, camera)
        if (renderer.getContext().isContextLost()) return fail()
        if ((walking && !blocked && document.activeElement === canvas && (!reduced.matches || walk?.active || actions?.animating || physics?.airborne)) || (playing && gait)) invalidate()
        else lastTime = 0
        if (first) {
          first = false
          ready()
        }
      } catch {
        fail()
      }
    })
  }

  function setHome(home?: HomeColors) {
    homeColors=home
    crew?.setHome(home)
    campus.setHome(home)
    invalidate()
  }

  function setNight(value: boolean) {
    night = value
    indoors?.setNight(value)
    fog.color.set(night ? 0x423853 : 0xffead1)
    campus.setLighting(night, quality)
    sound.configure(night, quality === 'low')
    invalidate()
  }

  function setQuality(value: PlazaQuality) {
    quality = value
    const size = profiles[value].shadow
    renderer.shadowMap.enabled = sun.castShadow = size > 0
    if (sun.shadow.map) {
      sun.shadow.map.dispose()
      sun.shadow.map = null
    }
    sun.shadow.mapSize.setScalar(size || 1)
    setNight(night)
  }

  function applyLimits(orbit: OrbitControls) {
    const portrait = view in portraits
    const overview = view === 'campus'
    fog.density = indoors ? 0 : walking ? .012 : overview ? .004 : .019
    orbit.minDistance = indoors ? 1.65 : walking ? 2.7 : portrait ? .42 : 4
    orbit.maxDistance = indoors ? 4.6 : walking ? 7 : portrait ? 2.65 : overview ? 115 : view === 'stadium' ? 42 : view === 'entry' ? 16 : 29
    orbit.minPolarAngle = portrait ? .82 : overview ? .12 : .55
    orbit.maxPolarAngle = walking ? 1.66 : view === 'shoes' ? Math.PI / 2 : portrait || view === 'stadium' ? 1.78 : view === 'entry' ? 1.69 : Math.PI / 2
    orbit.minAzimuthAngle = view === 'stadium' ? -1.18 : portrait || walking || overview ? -Infinity : 1.98
    orbit.maxAzimuthAngle = view === 'stadium' ? 1.18 : portrait || walking || overview ? Infinity : -1.98
    orbit.target.copy(target)
    orbit.update()
  }

  function setView(value: PlazaView) {
    view = value
    const preset = views[value]
    camera.position.fromArray(preset.eye)
    target.fromArray(preset.target)
    if (view in portraits) {
      camera.position.applyAxisAngle(up, heading)
      target.applyAxisAngle(up, heading)
      camera.position.add(personOrigin)
      target.add(personOrigin)
      if (view === 'face') {
        camera.position.add(headOffset)
        target.add(headOffset)
      }
    }
    frame.localToWorld(camera.position)
    frame.localToWorld(target)
    camera.lookAt(target)
    if (controls) applyLimits(controls)
    invalidate()
  }

  function interact(key:'E'|'F'|'G'|'Space'='E') {
    if (!walk || !actions || blocked || disposed) return
    if(actions.use(key,crew)) {
      canvas.focus({preventScroll:true})
      invalidate()
      return
    }
    const {station,guide}=actions.pick(crew)
    if (station) return session?.use(station)
    if (!indoors) {
      const door = entrance.contact(walk.feet, true)
      if (door) return session?.ask(door)
    }
    if(guide) {
      crew?.focus(walk.feet,walk.yaw)
      session?.meet(guide)
    }
  }
  function onKey(event: KeyboardEvent) {
    if (blocked || !controls || event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return
    if (walking) walk?.interruptIdle()
    if (walking && (event.key==='Escape' || ['KeyW','KeyA','KeyS','KeyD'].includes(event.code)) && actions?.cancel()) {
      invalidate()
      if(event.key==='Escape') { event.preventDefault(); event.stopPropagation(); return }
    }
    if (walking && walk && (event.code === 'KeyE' || event.key === 'Enter' || event.key === '0')) {
      event.preventDefault()
      if (event.repeat) return
      if (event.key === '0') return resetWalk()
      return interact()
    }
    if (walking && (event.code==='KeyF' || event.code==='KeyG' || event.code==='Space')) {
      event.preventDefault()
      if (!event.repeat) interact(event.code==='KeyF'?'F':event.code==='KeyG'?'G':'Space')
      return
    }
    if (walking && actions?.locked && ['KeyW','KeyA','KeyS','KeyD','ShiftLeft','ShiftRight','KeyQ'].includes(event.code)) {
      event.preventDefault()
      return
    }
    if (walking && walk?.key(event.code, true, event.repeat)) {
      if (event.code === 'KeyQ') session?.paceChanged(walk.jogging)
      event.preventDefault()
      invalidate()
      return
    }
    switch (event.key) {
      case 'ArrowLeft': controls.rotateLeft(.09); break
      case 'ArrowRight': controls.rotateLeft(-.09); break
      case 'ArrowUp': controls.rotateUp(.07); break
      case 'ArrowDown': controls.rotateUp(-.07); break
      case '+': case '=': controls.dollyIn(.9); break
      case '-': controls.dollyOut(.9); break
      case 'Home': walking ? resetCamera() : setView(view); break
      default: return
    }
    event.preventDefault()
  }

  function clearInput() {
    if (!walking) return
    checkpoint()
    actions?.cancel()
    walk?.release()
    motion?.reset()
    lastTime = 0
    invalidate()
  }

  function pause() {
    suspended = true
    sound.pause()
    clearInput()
    lastTime = 0
    cancelAnimationFrame(request)
    request = 0
    controls?.dispose()
    controls = undefined
  }

  function resume() {
    if (disposed || document.hidden) return
    sound.resume()
    suspended = false
    if (!controls) {
      controls = new OrbitControls(camera, canvas)
      controls.enabled = !blocked
      controls.enablePan = false
      applyLimits(controls)
      controls.addEventListener('change', invalidate)
      controls.addEventListener('start', () => { if (walking) walk?.interruptIdle() })
    }
    invalidate()
  }

  try {
    renderer = new T.WebGLRenderer({ canvas, antialias: initial !== 'low' })
    renderer.shadowMap.type = T.PCFShadowMap
    campus = buildPlaza(outdoors, solids)
    sun = campus.sun
    host.append(canvas)
    canvas.addEventListener('webglcontextlost', fail, options)
    canvas.addEventListener('keydown', onKey, options)
    canvas.addEventListener('keyup', event => { if (walking) walk?.key(event.code, false) }, options)
    canvas.addEventListener('blur', clearInput, options)
    canvas.addEventListener('focus', () => { if (walking) { lastTime = 0; invalidate() } }, options)
    canvas.addEventListener('pointerdown', event => {
      if (blocked) return
      // OrbitControls swaps rotate and pan on Shift. Keep left drag rotating during a sprint.
      if (controls) controls.mouseButtons.LEFT = walking && event.shiftKey ? T.MOUSE.PAN : T.MOUSE.ROTATE
      if (walking) canvas.focus({ preventScroll: true })
    }, { ...options, capture: true })
    reduced.addEventListener('change', invalidate, options)
    document.addEventListener('visibilitychange', () => document.hidden ? pause() : resume(), options)
    window.addEventListener('pagehide', pause, options)
    window.addEventListener('pageshow', resume, options)
    window.addEventListener('blur', pause, options)
    window.addEventListener('focus', resume, options)
    window.addEventListener('resize', invalidate, options)
    observer = new ResizeObserver(invalidate)
    observer.observe(host)
    setView(view)
    setQuality(initial)
    resume()
    return { setQuality, setNight, setHome, sound, setView, addPerson, setLook, setPose, setMotion, startWalk, checkpoint, setPanel,
      currentPose: () => walk?.snapshot(), travelTo, interact,
      setRoster: (list: LockerName[]) => { indoors?.setRoster(list); invalidate() },
      stopWalk: () => setWalking(false), resetWalk, resetCamera, dispose }
  } catch (error) {
    dispose()
    throw error
  }
}
