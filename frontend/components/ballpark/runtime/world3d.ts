// Planning coordinates only. No renderer, storage access, URLs or pixel-space transforms.
import type { WorldRoom } from './worldState'

export const WORLD_3D = {
  revision: 'ballpark-metric-v1',
  storagePrefix: 'petehub.ballpark.world3d.v1:',
  unit: 'm',
  up: '+Y',
  forward: '-Z',
  actorHeight: 1.8,
  actorRadius: 0.32,
  triggerRadius: 1.2,
  triggerHalfHeight: 0.6
} as const

// Each room owns a right-handed local frame. Positions refer to the soles.
type Point = readonly [x: number, y: number, z: number]
export type Pose = { feet: Point; yaw: number } // radians around +Y, in [-pi, pi)
type Door = {
  center: Point
  arrival: Pose
  target: { room: WorldRoom; spawn: string }
}
type RoomPlan = {
  halfWidth: number
  halfDepth: number
  spawn: Pose
  doors: Record<string, Door>
  objects: Record<string, Point>
  // Non-travel v4 portals share the corresponding Nuxt object action.
  aliases?: Record<string, string>
}

// Arrival is two metres inward, facing away from the trigger.
function door(x: number, z: number, yaw: number, room: WorldRoom, spawn = 'default'): Door {
  return {
    center: [x, 0, z],
    arrival: { feet: [x - 2 * Math.sin(yaw), 0, z - 2 * Math.cos(yaw)], yaw },
    target: { room, spawn }
  }
}

function interior(exit: string, objects: RoomPlan['objects'], aliases?: RoomPlan['aliases']): RoomPlan {
  return {
    halfWidth: 12, halfDepth: 10,
    spawn: { feet: [0, 0, exit === 'team-office' ? 7 : 4], yaw: 0 },
    doors: { return: door(0, 9, 0, 'campus', exit) },
    objects, aliases
  }
}

// Object keys are local suffixes of interactionCatalog IDs. Resolve permissions,
// pointer-only controls and unavailable tools through roomInteractions, never here.
export const rooms3d: Record<WorldRoom, RoomPlan> = {
  campus: {
    halfWidth: 32, halfDepth: 24,
    spawn: { feet: [0, 0, 8], yaw: 0 },
    doors: {
      game: door(0, -23, -Math.PI, 'game-center', 'return'),
      batting: door(-21, -23, -Math.PI, 'batting-cages', 'return'),
      pitching: door(21, -23, -Math.PI, 'pitcher-mound', 'return'),
      training: door(-31, 0, -Math.PI / 2, 'training-lab'),
      video: door(31, 0, Math.PI / 2, 'video-game-room'),
      clubhouse: door(-20, 23, 0, 'clubhouse'),
      'team-office': door(20, 23, 0, 'team-office')
    },
    objects: { scoreboard: [0, 0, -12], guide: [4, 0, 0] }
  },
  clubhouse: {
    halfWidth: 12, halfDepth: 10, spawn: { feet: [0, 0, 4], yaw: 0 },
    objects: {
      'player-list': [0, 0, -7], 'north-lockers': [-8, 0, -6], 'south-lockers': [8, 0, 6]
    },
    aliases: { roster: 'player-list' },
    doors: {
      return: door(0, 9, 0, 'campus', 'clubhouse'),
      'smoking-door': door(11, -5, Math.PI / 2, 'clubhouse-smoking-area', 'return')
    }
  },
  'clubhouse-smoking-area': {
    halfWidth: 8, halfDepth: 8, spawn: { feet: [0, 0, 2], yaw: 0 },
    doors: { return: door(0, 7, 0, 'clubhouse', 'smoking-door') },
    objects: {}
  },
  'team-office': interior('team-office', {
    'coach-rotation': [-9.55, 0, -8.55], 'coach-lineup': [-3.95, 0, -8.55],
    'coach-bullpen': [-7, 0, 3.16], 'coach-workspace': [-6.6, 0, -4.1],
    'admin-frame': [9.45, 0, -8.7], 'gm-workspace': [6.6, 0, -4.1],
    'gm-trades': [3.95, 0, -8.25], 'gm-payroll': [7, 0, 4.48], 'gm-contracts': [10.28, 0, -4.4]
  }, { coach: 'coach-workspace', manager: 'gm-workspace' }),
  'training-lab': interior('training', {
    'lab-directory': [0, 0, -7], 'stuff-location': [-8, 0, -6],
    'stamina-performance': [-8, 0, 1], 'comparison-calculator': [8, 0, -6],
    'cross-domain-directory': [8, 0, 1]
  }, { lab: 'lab-directory' }),
  'video-game-room': interior('video', {
    'recommended-screen': [0, 0, -7], 'video-library': [-8, 0, 0], 'future-minigames': [8, 0, 0]
  }, { recommendations: 'recommended-screen' }),
  'game-center': interior('game', {
    'schedule-board': [0, 0, -7], 'game-analysis-console': [-8, 0, -3], 'replay-screen': [8, 0, -3]
  }),
  'batting-cages': interior('batting', {
    'batter-directory': [-8, 0, 5], 'batter-analysis': [-8, 0, -5],
    'batter-comparison': [8, 0, -5], 'batter-lab': [8, 0, 5]
  }),
  'pitcher-mound': interior('pitching', {
    'pitcher-directory': [-9, 0, 5], 'pitch-analysis': [-9, 0, -5],
    'pitcher-comparison': [9, 0, -5], 'pitcher-tools': [9, 0, 5],
    'in-game-west': [-4, 0, -7], 'in-game-east': [4, 0, -7]
  })
}

export function inTrigger3d([x, y, z]: Point, center: Point): boolean {
  return Math.abs(y - center[1]) <= WORLD_3D.triggerHalfHeight
    && Math.hypot(x - center[0], z - center[2]) <= WORLD_3D.triggerRadius
}

// The planning floor defaults to zero. Built scenes must also check physical support and clearance.
export function validPose3d(room: RoomPlan, input: unknown, height: readonly [number, number] = [0, 0]): input is Pose {
  const pose = input as Partial<Pose> | null
  if (!Array.isArray(pose?.feet) || pose.feet.length !== 3 || !pose.feet.every(Number.isFinite)) return false
  const { feet: [x, y, z], yaw } = pose
  return typeof yaw === 'number' && yaw >= -Math.PI && yaw < Math.PI
    && y >= height[0] && y <= height[1] && Math.abs(x) + WORLD_3D.actorRadius <= room.halfWidth
    && Math.abs(z) + WORLD_3D.actorRadius <= room.halfDepth
}

export function savedRoomPose(roomId: WorldRoom, saved: unknown, accountId: number): unknown {
  const checkpoint = saved as Record<string, unknown> | null
  if (Number.isSafeInteger(accountId) && accountId > 0 && checkpoint?.account_id === accountId
    && checkpoint.schema_version === 1 && checkpoint.world_revision === WORLD_3D.revision
    && checkpoint.room === roomId) return checkpoint.pose
}

// Pure candidate selection, never reads or writes the Phaser save. Null means use fallback UI.
export function resolveArrival3d(
  roomId: WorldRoom, spawn: string | undefined, saved: unknown, accountId: number,
  hasClearance: (pose: Pose) => boolean
): Pose | null {
  if (!Object.hasOwn(rooms3d, roomId)) return null
  const room = rooms3d[roomId]
  let candidate: unknown
  if (spawn !== undefined) {
    if (Object.hasOwn(room.doors, spawn)) candidate = room.doors[spawn].arrival
  } else candidate = savedRoomPose(roomId, saved, accountId)
  for (const pose of [candidate, room.spawn]) {
    if (validPose3d(room, pose) && hasClearance(pose)) return { feet: [...pose.feet], yaw: pose.yaw }
  }
  return null
}
