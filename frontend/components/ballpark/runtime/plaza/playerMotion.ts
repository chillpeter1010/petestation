import { MathUtils } from 'three'

const { smoothstep, lerp, clamp } = MathUtils
export const playerPace = {
  outside: { walk: 1.5, run: 3.8, sprint: 6 },
  inside: { walk: 1.5, run: 2.7, sprint: 3.84 }
} as const

type Action = 'idle' | 'look' | 'stretch' | 'adjust' | 'start' | 'walk' | 'run' | 'sprint' | 'brake' | 'turn'

// Only the player in free walk uses this layer. The wardrobe preview and NPC cycles stay independent.
// Feed it resolved distance, not requested speed, so blocked steps cannot advance the running cycle.
export function createPlayerMotion() {
  let lastSpeed = 0, idleTime = 0, drive = 0, brake = 0, bank = 0, view = 0
  let pivot = 0
  let glance = 0, stretch = 0, adjust = 0
  function reset() {
    lastSpeed = pivot = idleTime = drive = brake = bank = view = glance = stretch = adjust = 0
  }
  function advance(dt: number, speed: number, distance: number, turn: number,
    intent: boolean, indoors: boolean, reduced: boolean) {
    const pace = indoors ? playerPace.inside : playerPace.outside
    const acceleration = dt > 0 ? (speed - lastSpeed) / dt : 0
    const turning = dt > 0 ? clamp(turn / (dt * 5), -1, 1) : 0
    const moving = speed > .01
    const jog = smoothstep(speed, pace.walk, pace.run)
    const sprint = smoothstep(speed, pace.run, pace.sprint)
    const effort = smoothstep(speed, .25, pace.run)
    const stopping = acceleration < -2 && lastSpeed > .65
    const starting = acceleration > 2 && speed < pace.run
    const blend = 1 - Math.exp(-13 * dt)
    drive = lerp(drive, starting ? Math.min(1, acceleration / 8) : 0, blend)
    brake = lerp(brake, stopping ? Math.min(1, -acceleration / 10) : 0, blend)
    bank = lerp(bank, turning * effort, blend)
    pivot = lerp(pivot, turning * (1 - effort), blend)
    // Reduced motion stops requesting frames at rest. Finish in a neutral pose on that same frame.
    if (reduced && !moving) drive = brake = bank = pivot = 0
    lastSpeed = speed
    const resting = !intent && !moving && !reduced
    idleTime = resting ? (idleTime + dt) % 25 : 0
    const pulse = (start: number, end: number) =>
      smoothstep(idleTime, start, start + .75) * (1 - smoothstep(idleTime, end - .75, end))
    const look = pulse(4, 7.5)
    const relax = pulse(10.5, 14.5)
    const cuff = pulse(18, 21)
    const fade = reduced ? 1 : resting ? blend : 1 - Math.exp(-25 * dt)
    glance = lerp(glance, look * .48 * Math.cos((idleTime - 5) * 1.8) - .17 * relax, fade)
    stretch = lerp(stretch, relax, fade)
    adjust = lerp(adjust, cuff, fade)
    let action: Action = 'idle'
    if (stopping || (!moving && brake > .13)) action = 'brake'
    else if (Math.abs(turning) > .35) action = 'turn'
    else if (starting) action = 'start'
    else if (moving) action = sprint > .5 ? 'sprint' : jog > .35 ? 'run' : 'walk'
    else if (look) action = 'look'
    else if (relax) action = 'stretch'
    else if (cuff) action = 'adjust'

    // Distance per complete left/right cycle. Shorter ground contact keeps the foot within reach at 6 m/s.
    const seconds = lerp(1, .68, jog) - .12 * sprint
    const stride = Math.max(1.18, seconds * speed)
    const contact = lerp(.57, .35, jog) - .08 * sprint
    const focus = (jog * .42 + sprint * .58) * (indoors ? .34 : 1)
    view = reduced ? 0 : lerp(view, focus, 1 - Math.exp(-dt * (focus > view ? 4 : 6)))
    // Keep the shorter indoor stride from driving a full outdoor arm pump.
    const armScale = indoors ? 1 - .4 * jog + .15 * sprint : 1
    return { action, jog, sprint, armScale, stride, contact, cycles: distance / stride,
      drive, brake, bank, glance, stretch, adjust, pivot }
  }
  function interruptIdle() { idleTime = 0 }
  return { reset, advance, interruptIdle, get view() { return view } }
}
export type PlayerMotion = ReturnType<ReturnType<typeof createPlayerMotion>['advance']>
