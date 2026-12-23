import { rooms3d, savedRoomPose, validPose3d, WORLD_3D, type Pose } from '../world3d'
import { convert, destinations, entrances, limits, start, type Entrance } from './campusPlan'
import { indoorPose, type Interior, type Station } from './interiorPlan'
import type { Guide } from './crewPlan'
export { destinations, entrances, limits, start, type Entrance }
export const ringRadius = .395
type Feet = { x: number; y: number; z: number }

export function entranceGate() {
  let inside: Entrance | undefined
  function contact(feet: Feet, manual = false) {
    const nearby = entrances.find(door => {
      const [x, y, z] = door.center
      const distance = Math.hypot(feet.x - x, feet.z - z)
      return Math.abs(feet.y - y) <= .22 && distance <= ringRadius + WORLD_3D.actorRadius
        + (inside === door && !manual ? .17 : 0)
    })
    if (manual) return nearby
    const previous = inside
    inside = nearby
    return previous === nearby ? undefined : nearby
  }
  return { contact, restore(feet: Feet) { inside = undefined; contact(feet) } }
}

export function plazaCheckpoint(accountId: number, local: Pose, room?: Interior) {
  return { schema_version: 1, world_revision: WORLD_3D.revision, room: room ?? 'campus',
    account_id: accountId, pose: room ? indoorPose(local) : convert(local) }
}
export function arriveAtPlaza(accountId: number, saved: unknown, spawn: string | undefined,
  safe: (pose: Pose) => boolean): Pose | null {
  let candidate: Pose | undefined
  if (spawn !== undefined) {
    candidate = destinations.find(d => d.id === spawn)?.pose
    const exit = entrances.find(d => spawn === 'exit-' + d.id)
    if (exit) candidate = { feet: exit.arrival, yaw: exit.front }
  } else {
    const pose = savedRoomPose('campus', saved, accountId)
    if (validPose3d(rooms3d.campus, pose, [-.06, .54])) candidate = convert(pose)
  }
  if (candidate) {
    const [x, , z] = candidate.feet
    if (x >= limits.left && x <= limits.right && z >= limits.near && z <= limits.far && safe(candidate)) return candidate
  }
  return safe(start) ? start : null
}

export type HudState = {
  x:number; z:number; yaw:number; camera:number
  primary:string; extra:string; held:boolean; message:string
}
export type WalkSession = {
  throwingHand: 'l' | 'r'
  hud: (state: HudState) => void
  room?: Interior
  admin: boolean
  near: (station?: Station) => void
  use: (station: Station) => void
  guide: (guide?: Guide) => void
  meet: (guide: Guide) => void
  crewFailed: () => void
  paceChanged: (jogging: boolean) => void
  account: number
  saved: unknown
  spawn?: string
  save: (value: ReturnType<typeof plazaCheckpoint>) => void
  ask: (door: Entrance) => void
}
