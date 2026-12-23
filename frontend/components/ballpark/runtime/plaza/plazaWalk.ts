import * as T from 'three'
import { createPlayerMotion, playerPace } from './playerMotion'
import type { PlazaPhysics } from './plazaPhysics'
import { limits, start } from './plazaSession'
import type { Pose } from '../world3d'

// The plaza is rotated by π about campus Y. Its +Z is along the walkway away from the doors.
const keys = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ShiftLeft', 'ShiftRight'])
const { clamp } = T.MathUtils
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle))

export function createPlazaWalk() {
  const held = new Set<string>()
  const feet = new T.Vector3()
  const player = createPlayerMotion()
  let yaw = 0, speed = 0, jogging = false
  const delta = new T.Vector3()
  function release() {
    held.clear()
    player.reset()
    speed = 0
  }
  function reset(pose: Pose = start) {
    release()
    jogging = false
    feet.fromArray(pose.feet)
    yaw = pose.yaw
  }
  reset()

  function align(x:number,z:number,nextYaw:number) {
    feet.x=x
    feet.z=z
    yaw=wrap(nextYaw)
  }

  function key(code: string, down: boolean, repeat = false) {
    if (code === 'KeyQ') {
      if (down && !repeat) jogging = !jogging
      return true
    }
    if (!keys.has(code)) return false
    if (down && repeat) return true
    if (down) held.add(code)
    else held.delete(code)
    return true
  }

  function move(dt: number, azimuth: number, physics: Pick<PlazaPhysics, 'resolve'>, indoorBounds?: typeof limits,
    slide?: (feet:T.Vector3,dx:number,dz:number) => {dx:number;dz:number}, reduced = false) {
    const forward = Number(held.has('KeyW')) - Number(held.has('KeyS'))
    const right = Number(held.has('KeyD')) - Number(held.has('KeyA'))
    const sprint = held.has('ShiftLeft') || held.has('ShiftRight')
    const indoors = !!indoorBounds
    const bounds = indoorBounds ?? limits
    const pace = indoors ? playerPace.inside : playerPace.outside
    const intent = !!(forward || right)
    let desired = 0, turn = 0
    if (intent) {
      const angle = wrap(azimuth - Math.atan2(right, forward) - yaw)
      const turnLimit = (10 - 4.6 * T.MathUtils.smoothstep(speed, 1.5, 6)) * dt
      turn = clamp(angle, -turnLimit, turnLimit)
      yaw = wrap(yaw + turn)
      const alignment = Math.max(0, Math.cos(angle - turn))
      desired = (sprint ? pace.sprint : jogging ? pace.run : pace.walk) * alignment
    }
    // At full sprint, braking from 6 m/s over ~1.25 m keeps the old outdoor stopping distance.
    const previous = speed
    const braking = indoors ? 11 : 14.4
    const acceleration = sprint ? 8.5 : jogging ? 7 : 5.5
    const deceleration = speed <= pace.walk ? 8 : braking
    speed += clamp(desired - speed, -deceleration * dt, acceleration * dt)
    const distance = (previous + speed) * dt * .5
    const x = feet.x, z = feet.z
    const nextX = clamp(x + Math.sin(yaw) * distance, bounds.left, bounds.right)
    const nextZ = clamp(z + Math.cos(yaw) * distance, bounds.near, bounds.far)
    const adjusted = slide?.(feet,nextX-x,nextZ-z)
    physics.resolve(feet, adjusted?.dx ?? nextX-x, adjusted?.dz ?? nextZ-z, dt)
    feet.x = clamp(feet.x, bounds.left, bounds.right)
    feet.z = clamp(feet.z, bounds.near, bounds.far)
    // Preserve tangential speed along a wall. Drive the gait from resolved travel only.
    const moved = Math.hypot(feet.x - x, feet.z - z)
    const fraction = distance > 0 ? Math.min(1, moved / distance) : 1
    if (fraction < .01) speed = 0
    const actual = speed * fraction
    const pose = player.advance(dt, actual, moved, turn, intent, indoors, reduced)
    return { speed: actual, pose, yaw, feet }
  }

  // Keep camera and orbit pivot together. Follow the root, never the animated head bob.
  function follow(frame: T.Group, eye: T.Vector3, target: T.Vector3, dt: number, resetView = false) {
    delta.copy(feet)
    delta.y += 1.13
    frame.localToWorld(delta)
    if (resetView) {
      target.copy(delta)
      eye.set(Math.sin(yaw) * 3.85, 1.22, Math.cos(yaw) * 3.85).add(target)
    } else {
      delta.sub(target).multiplyScalar(1 - Math.exp(-13 * dt))
      target.add(delta)
      eye.add(delta)
    }
  }
  return { reset, release, align, key, move, follow, feet,
    interruptIdle: player.interruptIdle,
    get yaw() { return yaw },
    get jogging() { return jogging },
    get view() { return player.view },
    snapshot: (): Pose => ({ feet: [feet.x, feet.y, feet.z], yaw }),
    get active() { return speed > 0 || held.size > 0 } }
}
