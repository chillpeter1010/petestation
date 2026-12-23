import { rooms3d, WORLD_3D, savedRoomPose, validPose3d, type Pose } from '../world3d'
import type { Guide } from './crewPlan'

export const interiorNames = {
  'clubhouse-smoking-area': '休息室庭院', clubhouse: '球員休息室', 'team-office': '球團辦公室',
  'pitcher-mound': '投手牛棚', 'batting-cages': '打擊練習場',
  'training-lab': '訓練中心', 'video-game-room': '遊戲室'
} as const
export type Interior = keyof typeof interiorNames
export function isInterior(value: unknown): value is Interior {
  return typeof value === 'string' && Object.hasOwn(interiorNames, value)
}
export const courtyard = 'clubhouse-smoking-area'
export const stereo = [ -5, 0, -7 ] as const
export type Station = {
  key: string; name: string; sign: string; center: Pose['feet']; locker?: number
}
export type LockerName = { id: number; name: string; number: string }
export type Facility = { room: keyof typeof rooms3d; object: string; name: string; panel: string; guide?:Guide }
const labels: Record<string, [string, string]> = {
  'lab-directory': ['研究目錄', 'RESEARCH HUB'],
  'stuff-location': ['球質與落點', 'PITCH DESIGN'],
  'stamina-performance': ['體能與狀態', 'PERFORMANCE'],
  'comparison-calculator': ['比較與計算', 'SIMULATION'],
  'cross-domain-directory': ['跨領域研究', 'ANALYTICS'],
  'recommended-screen': ['推薦影片', 'HIGHLIGHTS'],
  'video-library': ['影片片庫', 'VIDEO LIBRARY'],
  'future-minigames': ['街機 · 尚未開放', 'ARCADE'],
  'player-list': ['現役球員名單', 'ROSTER'],
  'north-lockers': ['北側置物櫃', 'LOCKERS A'], 'south-lockers': ['南側置物櫃', 'LOCKERS B'],
  'coach-rotation': ['先發輪值', 'ROTATION'], 'coach-lineup': ['先發打線', 'LINEUPS'],
  'coach-bullpen': ['牛棚調度', 'BULLPEN'], 'coach-workspace': ['總教練工作桌', 'MANAGER'],
  'gm-workspace': ['總管工作桌', 'GENERAL MANAGER'], 'gm-trades': ['交易紀錄', 'TRADES'],
  'gm-payroll': ['球隊薪資', 'PAYROLL'], 'gm-contracts': ['合約與薪資', 'CONTRACTS'],
  'admin-frame': ['專案追蹤', 'PER ASPERA AD ASTRA'],
  'pitcher-directory': ['投手名單', 'PITCHERS'], 'pitch-analysis': ['投手分析', 'PITCH DESIGN'],
  'pitcher-comparison': ['投手比較', 'COMPARE'], 'pitcher-tools': ['投手工具', 'PITCH LAB'],
  'in-game-west': ['西牛棚 · In game', 'WEST  /  IN GAME'], 'in-game-east': ['東牛棚 · In game', 'EAST  /  IN GAME'],
  'batter-directory': ['打者名單', 'BATTERS'], 'batter-analysis': ['打者個人分析', 'HITTING'],
  'batter-comparison': ['打者比較', 'COMPARE'], 'batter-lab': ['打擊研究', 'BATTING LAB']
}
export const catcherStations: Station[] = [
  { key: 'catcher-locker', name: '捕手裝備櫃', sign: 'CATCHERS', center: [-2.7, 0, 3.2] },
  { key: 'catcher-lab', name: '捕手研究平板', sign: 'METRICS', center: [-2.7, 0, 0] },
  { key: 'catcher-board', name: '捕手成績牆', sign: 'RANKINGS', center: [-2.7, 0, -3.2] },
  { key: 'battery-board', name: '投捕搭配板', sign: 'PAIRS', center: [2.7, 0, 3.2] },
  { key: 'battery-sequence', name: '投捕配球桌', sign: 'SEQUENCE', center: [2.7, 0, 0] },
  { key: 'catcher-calling', name: '配球回測螢幕', sign: 'CALLING', center: [2.7, 0, -3.2] }
]
export function stationsFor(room: Interior, admin: boolean): Station[] {
  const plan = rooms3d[room]
  const stations: Station[] = []
  for (const [key, center] of Object.entries(plan.objects)) {
    if (key === 'admin-frame' && !admin) continue
    const [name, sign] = labels[key]
    stations.push({ key, name, sign, center })
  }
  if (room === 'pitcher-mound') stations.push(...catcherStations)
  if (room === 'clubhouse') stations.push({ key: 'mirror', name: '更衣鏡', sign: 'WARDROBE', center: [8,0,-6] })
  if (room === 'clubhouse') stations.push(
    { key: 'smoking-door', name: '前往休息室庭院', sign: 'COURTYARD', center: plan.doors['smoking-door'].center },
    { key: 'stereo', name: '休息室音響', sign: 'CLUB RADIO', center: stereo })
  if (room === courtyard) stations.push(
    { key: 'drink', name: '喝水', sign: 'WATER', center: [-4,0,1] },
    { key: 'smoke', name: '抽菸', sign: 'SMOKING AREA', center: [4,0,-3] })
  stations.push({ key: 'return', name: room === courtyard ? '回球員休息室' : '返回園區', sign: 'EXIT', center: plan.doors.return.center })
  return stations
}

// Both locker banks are on the side walls. Number from the back wall toward the exit.
export const lockerZ = (i: number) => i < 16 ? (i - 7.5) * 1.04
  : i < 19 ? -9 + (i - 16) * 1.04 : -3.18 + (i - 19) * 1.04
export function nearbyStation(stations: Station[], feet: { x: number; y: number; z: number }): Station | undefined {
  const x = -feet.x, z = -feet.z
  if (Math.abs(feet.y) > WORLD_3D.triggerHalfHeight) return
  if (Math.abs(x) >= 9.25) {
    const bank = stations.find(s => s.key === (x < 0 ? 'north-lockers' : 'south-lockers'))
    if (bank) {
      const start = x < 0 ? 0 : 16
      for (let locker=start; locker<start+16; locker++) {
        if (Math.abs(z-lockerZ(locker)) <= .520001) return { ...bank, locker }
      }
    }
  }
  return stations.find(s => Math.hypot(x - s.center[0], z - s.center[2]) <=
    (s.key === 'admin-frame' ? .82 : WORLD_3D.triggerRadius))
}

// The existing character controller uses the opposite horizontal axes to A3.
export function indoorPose(pose: Pose): Pose {
  const [x,y,z] = pose.feet
  return { feet: [-x,y,-z], yaw: pose.yaw === Math.PI ? -Math.PI : pose.yaw }
}
export function indoorArrival(room: Interior, account: number, saved: unknown, spawn: string | undefined,
  safe: (local: Pose) => boolean) {
  const plan = rooms3d[room]
  const first = spawn === 'return' ? plan.doors.return.arrival
    : room === 'clubhouse' && spawn === 'smoking-door' ? plan.doors[spawn].arrival
    : room === 'pitcher-mound' && (spawn === 'in-game-west' || spawn === 'in-game-east')
      ? { feet: plan.objects[spawn], yaw: 0 }
    : spawn === undefined ? savedRoomPose(room, saved, account) : plan.spawn
  for (const candidate of [first, plan.spawn]) {
    if (!validPose3d(plan, candidate, [-.02, .06])) continue
    const local = indoorPose(candidate)
    if (safe(local)) return local
  }
  return null
}
export function indoorLimits(room: Interior) {
  const x = rooms3d[room].halfWidth - WORLD_3D.actorRadius
  const z = rooms3d[room].halfDepth - WORLD_3D.actorRadius
  return { left: -x, right: x, near: -z, far: z }
}
