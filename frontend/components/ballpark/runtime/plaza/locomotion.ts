import * as T from 'three'
import type { PlayerMotion } from './playerMotion'

export const gaits = {
  idle: { speed: 0, seconds: 3.8, contact: 1 },
  walk: { speed: 1.3, seconds: 1.04, contact: .57 },
  run: { speed: 3.2, seconds: .72, contact: .35 }
} as const
export type Gait = keyof typeof gaits
const tau = 2 * Math.PI
const { smoothstep, lerp } = T.MathUtils
const ease = (x: number) => smoothstep(x, 0, 1)
const quarter = Math.PI / 2

// Local +Z forward. The distance travelled by the support foot is speed × stance time.
// During recovery, continue through toe-off, pass under the hip, then reach for the heel strike.
function stride(phase: number, run: number, weight: number, player?: PlayerMotion) {
  const contact = player?.contact ?? lerp(gaits.walk.contact, gaits.run.contact, run)
  const length = player?.stride ?? lerp(gaits.walk.speed * gaits.walk.seconds, gaits.run.speed * gaits.run.seconds, run)
  const sprint = player?.sprint ?? 0
  const swing = Math.max(0, (phase - contact) / (1 - contact))
  const flight = Math.sin(Math.PI * swing)
  const z = length * (contact / 2 - phase + ease(swing)) * weight
  const level = (1 - smoothstep(phase, 0, contact * .28)) + smoothstep(swing, .72, 1)
  const push = smoothstep(phase, contact * .63, contact) * (1 - smoothstep(swing, .16, .79))
  const pitch = weight * ((lerp(.36, .66, run) + .11 * sprint) * push - lerp(.19, .06, run) * level)
  // Rotate about the studs rather than pushing the toe or heel below the pavement.
  const rise = Math.sin(pitch) * (pitch > 0 ? .204 : -.037) + .097 * (Math.cos(pitch) - 1)
  const lift = weight * flight * flight * (.068 + run * (.095 + .077 * Math.cos(Math.PI * swing))
    + sprint * (.105 + .05 * Math.cos(Math.PI * swing)))
  return { z, y: rise + lift, pitch }
}

export function createLocomotion() {
  let phase = 0, breath = 0, speed = 0, yaw = 0
  let turning = 0, turnTime = 0
  const duration = .96
  function reset() {
    phase = breath = speed = yaw = turning = turnTime = 0
  }
  function turn(direction: 1 | -1) {
    if (!turning) turning = direction
  }
  function step(dt: number, gait: Gait, travelSpeed?: number, player?: PlayerMotion) {
    const goal = turning ? 0 : gaits[gait].speed
    const previous = speed
    // In the plaza, actual displacement already includes acceleration and the preview limits.
    speed = travelSpeed ?? (speed + T.MathUtils.clamp(goal - speed, -6 * dt, 4.5 * dt))
    const run = player?.jog ?? smoothstep(speed, gaits.walk.speed, gaits.run.speed)
    const weight = ease(speed / gaits.walk.speed)
    // Free walk integrates real metres. Preview and crew keep the original time-based cycles.
    if (speed > 0) phase = (phase + (player?.cycles ?? dt / lerp(gaits.walk.seconds, gaits.run.seconds, run))) % 1
    else if (!player || player.brake < .01) phase = 0
    breath = (breath + dt / gaits.idle.seconds) % 1
    const inhale = Math.sin(tau * breath) * (1 - weight)
    if (turning && !previous && !speed) {
      turnTime += dt / duration
      if (turnTime >= 1 - 1e-9) turnTime = 1
    }
    // Open the lead foot to 45°, step through with the trailing foot, then recover stance width.
    const angle = turning * quarter * ease(turnTime)
    // Let the last leading foot stay a little forward as the hips settle after braking.
    const brace = (player?.brake ?? 0) * (1 - weight) * .10 * Math.cos(tau * (phase - .045))
    const foot = (side: number) => {
      const p = (phase + (side > 0 ? 0 : .5)) % 1
      const travel = stride(p, run, weight, player)
      const lead = side === turning
      const open = ease(3 * turnTime), close = ease(3 * turnTime - 2)
      const progress = lead ? (open + close) * .5 : ease(3 * turnTime - 1)
      const relative = turning * quarter * progress - angle
      const lift = Math.sin(Math.PI * progress * (lead ? 2 : 1)) ** 2
      const width = side * (lift * .034 + (lead ? .056 * (open - close) : 0))
      return {
        width,
        y: travel.y + .082 * lift + .046 * Math.max(0, side * (player?.pivot ?? 0)),
        z: travel.z + side * brace,
        pitch: travel.pitch, yaw: relative
      }
    }
    const beat = Math.cos(tau * (phase - .29))
    const swing = Math.cos(tau * (phase - .045)) * weight
    const pivot = turning * Math.sin(3 * Math.PI * turnTime)
    const sprint = player?.sprint ?? 0
    const brake = player?.brake ?? 0
    const state = {
      yaw: yaw + angle, left: foot(1), right: foot(-1),
      shift: beat * weight * lerp(.035, .018, run) - pivot * .042,
      drop: weight * (.045 + .039 * run + (.027 + .023 * run) * Math.cos(2 * tau * (phase - .057)))
        + .022 * Math.abs(pivot) + .035 * brake + .012 * sprint,
      twist: turning * .20 * Math.sin(Math.PI * turnTime) + swing * (.112 + .045 * sprint),
      swing: swing * (player?.armScale ?? 1), weight, run, inhale, speed, player
    }
    if (turnTime === 1) {
      yaw = (yaw + angle) % tau
      turnTime = turning = 0
    }
    return state
  }
  return { reset, step, turn, get turning() { return !!turning } }
}
export type MotionFrame = ReturnType<ReturnType<typeof createLocomotion>['step']>
