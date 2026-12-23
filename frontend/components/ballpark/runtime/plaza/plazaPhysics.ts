import * as T from 'three'
import { WORLD_3D, type Pose } from '../world3d'

type Engine = typeof import('@dimforge/rapier3d-compat')['default']
let loading: Promise<Engine> | undefined

// Only the WASM initialization is shared. Each walk owns its own world and controller.
function loadEngine() {
  return loading ??= import('@dimforge/rapier3d-compat').then(async module => {
    const engine = module.default
    await engine.init()
    return engine
  }).catch(error => {
    loading = undefined
    throw error
  })
}

export type PlazaSolid = {
  x: number; y: number; z: number
  w: number; h: number; d: number
  round: boolean
  pitch?: number
  fixture?: { key:string; open:boolean; progress:number; travel:number; place:(amount:number)=>void }
  slide?: {cx:number;cz:number;alongX:boolean;dx:number;dz:number;place:(x:number,z:number)=>void}
}

export async function loadPlazaPhysics(solids: PlazaSolid[], signal: AbortSignal) {
  const engine = await loadEngine()
  signal.throwIfAborted()
  return buildPhysics(engine, solids)
}

const half = WORLD_3D.actorHeight / 2
const radius = WORLD_3D.actorRadius
const skin = .008
const identity = { x: 0, y: 0, z: 0, w: 1 }
export type PlazaPhysics = ReturnType<typeof buildPhysics>

function buildPhysics(engine: Engine, solids: PlazaSolid[]) {
  const world = new engine.World({ x: 0, y: -9.81, z: 0 })
  try {
    const doors:((feet:T.Vector3,step:number)=>boolean)[]=[]
    const restoreSlides:(()=>void)[]=[]
    for (const s of solids) {
      const shape = s.round
        ? engine.ColliderDesc.cylinder(s.h / 2, s.w / 2)
        : engine.ColliderDesc.cuboid(s.w / 2, s.h / 2, s.d / 2)
      if (s.pitch) shape.setRotation({ x: Math.sin(s.pitch / 2), y: 0, z: 0, w: Math.cos(s.pitch / 2) })
      const collider=world.createCollider(shape.setTranslation(s.x, s.y, s.z))
      const fixture=s.fixture
      if (fixture) {
        const {y,z,h,d}=s
        doors.push((feet,step)=>{
          const next=T.MathUtils.clamp(fixture.progress+(fixture.open?step:-step),0,1)
          if(next===fixture.progress) return false
          const amount=T.MathUtils.smoothstep(next,0,1)
          const depth=d+fixture.travel*amount
          const height=fixture.travel?h:h*(1-.96*amount)
          const centre=z-(depth-d)/2
          // A drawer cannot extend through the player. Retract if the approach becomes blocked.
          if(fixture.open && fixture.travel && Math.abs(feet.x-s.x)<s.w/2+radius+skin &&
            Math.abs(feet.z-centre)<depth/2+radius+skin) { fixture.open=false; return false }
          fixture.progress=next
          s.y=y+(h-height)/2
          s.z=centre
          s.d=depth
          s.h=height
          collider.setHalfExtents({x:s.w/2,y:height/2,z:depth/2})
          collider.setTranslation({x:s.x,y:s.y,z:s.z})
          fixture.place(amount)
          return true
        })
      }
      const slide=s.slide
      if (slide) {
        const closedX=s.x, closedZ=s.z
        // Outdoor geometry survives a session. Never use a half-open position as the next origin.
        restoreSlides.push(()=>{
          s.x=closedX
          s.z=closedZ
          slide.place(closedX,closedZ)
        })
        let open=false, amount=0
        doors.push((feet,step)=>{
          const x=Math.abs(feet.x-slide.cx),z=Math.abs(feet.z-slide.cz)
          const depth=slide.alongX?z:x, lateral=slide.alongX?x:z
          // Wider release range keeps a leaf from closing on the player or jittering at the threshold.
          // Side doors face each other across a 4.5 m hall. Leave its centre line quiet.
          const reach=slide.alongX ? (open?3.1:2.26) : (open?2.1:1.72)
          open=depth<reach && lateral<(open?2.05:1.58)
          const next=T.MathUtils.clamp(amount+(open?step:-step),0,1)
          if (next===amount) return false
          amount=next
          const t=T.MathUtils.smoothstep(amount,0,1)
          const px=closedX+slide.dx*t, pz=closedZ+slide.dz*t
          s.x=px
          s.z=pz
          collider.setTranslation({x:px,y:s.y,z:pz})
          slide.place(px,pz)
          return true
        })
      }
    }
    const body = world.createCollider(engine.ColliderDesc.capsule(half - radius, radius))
    const controller = world.createCharacterController(skin)
    controller.setSlideEnabled(true)
    controller.enableAutostep(.19, .20, false)
    controller.enableSnapToGround(.21)
    controller.setMaxSlopeClimbAngle(42 * Math.PI / 180)
    controller.setMinSlopeSlideAngle(48 * Math.PI / 180)
    // All other colliders are fixed. Both the controller and the camera exclude the capsule.
    world.updateSceneQueries()
    function updateDoors(feet:T.Vector3,dt:number,reduced:boolean) {
      let changed=false
      for (const update of doors) if (update(feet,reduced?1:dt/.36)) changed=true
      if (changed) world.updateSceneQueries()
    }

    let fall = 0, grounded = false, disposed = false
    const centre = new T.Vector3()
    const step = new T.Vector3()
    function reset() {
      fall = 0
      grounded = false
    }
    function resolve(feet: T.Vector3, dx: number, dz: number, dt: number) {
      if (dt <= 0 || (grounded && !dx && !dz)) return
      // Keep each solve within 5.4 cm, including the faster outdoor sprint.
      const count = Math.max(1, Math.ceil(dt * 60), Math.ceil(Math.hypot(dx, dz) / .054))
      const h = dt / count
      world.timestep = h
      for (let i = 0; i < count; i++) {
        centre.copy(feet)
        // Rapier already accounts for the contact skin during the sweep.
        centre.y += half
        body.setTranslation(centre)
        fall = Math.min(10, fall + 9.81 * h)
        step.set(dx / count, -Math.max(.002, fall * h), dz / count)
        controller.computeColliderMovement(body, step)
        const movement = controller.computedMovement()
        feet.x += movement.x
        feet.y += movement.y
        feet.z += movement.z
        grounded = controller.computedGrounded()
        if (grounded) fall = 0
      }
      if (!Number.isFinite(feet.lengthSq()) || feet.y < -1) throw new Error('Invalid plaza support')
    }

    // A slightly inset capsule allows for numeric contact at rest. Reject overlaps and unsupported saves.
    const clearance = new engine.Capsule(half - radius, radius - .012)
    function safe(pose: Pose) {
      const [x, y, z] = pose.feet
      const point = { x, y: y + half, z }
      if (world.intersectionWithShape(point, identity, clearance, undefined, undefined, body)) return false
      return !!world.castShape(point, identity, { x: 0, y: -1, z: 0 }, clearance, .065, true, undefined, undefined, body)
    }
    const probe = new engine.Ball(.16)
    const origin = new T.Vector3(), ray = new T.Vector3()
    let distance = Infinity, restoring = false, hidden = false
    function resetView() {
      distance = Infinity
      restoring = hidden = false
    }
    // Compute the rendered eye separately. OrbitControls retains the requested angle and zoom.
    function avoid(frame: T.Group, feet: T.Vector3, camera: T.PerspectiveCamera, eye: T.Vector3, dt: number) {
      origin.copy(feet)
      origin.y += 1.13
      frame.worldToLocal(ray.copy(camera.position)).sub(origin)
      const desired = ray.length()
      ray.normalize()
      const nearHeight = camera.near * Math.tan(T.MathUtils.degToRad(camera.fov / 2))
      probe.radius = T.MathUtils.clamp(nearHeight * Math.hypot(1, camera.aspect) + .025, .15, .28)
      const hit = world.castShape(origin, identity, ray, probe, desired, true, undefined, undefined, body)
      const limit = hit ? Math.max(.03, hit.toi - .035) : desired
      if (hit) restoring = true
      if (!restoring || limit < distance) distance = limit
      else distance += (limit - distance) * (1 - Math.exp(-7 * dt))
      if (limit - distance < .005) {
        distance = limit
        restoring = !!hit
      }
      eye.copy(origin).addScaledVector(ray, distance)
      frame.localToWorld(eye)
      // Avoid showing the inside of the character when there is no room behind it.
      hidden = distance < (hidden ? .82 : .65)
      return !hidden
    }

    function dispose() {
      if (disposed) return
      disposed = true
      for (const restore of restoreSlides) restore()
      world.removeCharacterController(controller)
      world.free()
    }
    return { resolve, reset, safe, avoid, resetView, updateDoors, dispose, get airborne() { return !grounded } }
  } catch (error) {
    world.free()
    throw error
  }
}
