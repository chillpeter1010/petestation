import { rooms3d, WORLD_3D, type Pose } from '../world3d'

const campus = rooms3d.campus
const [ox, , entryZ] = campus.doors.clubhouse.center
const oz = entryZ + 1
// The existing Clubhouse frame turns the campus through π. Conversion is its own inverse.
export function convert(pose: Pose): Pose {
  const [x, y, z] = pose.feet
  return { feet: [ox - x, y, oz - z], yaw: pose.yaw === Math.PI ? -Math.PI : pose.yaw }
}
const margin = WORLD_3D.actorRadius
export const limits = {
  left: ox - campus.halfWidth + margin, right: ox + campus.halfWidth - margin,
  near: oz - campus.halfDepth + margin, far: oz + campus.halfDepth - margin
}
export const start = convert(campus.spawn)
export const plaza: Pose = { feet: [ox, .012, oz], yaw: 0 }

// The same footprints feed the road meshes, map and connectivity check. Heights separate crossings.
export const paths = [
  { x: 0, z: 24, w: 5.4, d: 48, y: 0 },
  { x: -20, z: 24, w: 6, d: 48, y: 0 },
  { x: -40.5, z: 24, w: 5.4, d: 48, y: 0 },
  { x: -20, z: 24, w: 64, d: 5, y: .006 },
  { x: -20, z: 39, w: 45, d: 3.8, y: .006 },
  { x: -30, z: 6, w: 24, d: 3.8, y: .006 },
  { x: 0, z: 5.6, w: 11, d: 3, y: .006 },
  { x: -20, z: 24, w: 15, d: 15, y: .012 }
] as const

function site(id: string, number: string, name: string, sign: string, panel: string, object: string,
  color: string, width: number, height: number) {
  const door = campus.doors[id]
  const [x, , z] = convert({ feet: door.center, yaw: 0 }).feet
  const [ax, , az] = convert(door.arrival).feet
  const clubhouse = id === 'clubhouse'
  const y = id === 'training' || id === 'video' ? .006 : 0
  const center: Pose['feet'] = clubhouse ? [x, .48, 1.1] : [x, y, z]
  const arrival: Pose['feet'] = clubhouse ? [x, 0, 3.8] : [ax, y, az]
  return { id, number, name, sign, panel, room: door.target.room, object: door.target.room + '/' + object,
    color, width, height, center, arrival, front: door.arrival.yaw }
}

export const sites = [
  site('clubhouse', '01', '球員休息室', 'CLUBHOUSE', '球員名單', 'player-list', '#155658', 20, 6),
  site('team-office', '02', '球團辦公室', 'TEAM OFFICE', '球隊工作區', 'coach-workspace', '#305875', 16, 7.7),
  site('training', '03', '訓練中心', 'TRAINING LAB', '研究工具', 'lab-directory', '#136765', 14, 5.6),
  site('video', '04', '遊戲室', 'GAME ROOM', '推薦影片', 'recommended-screen', '#654761', 14, 5.2),
  site('batting', '05', '打擊練習場', 'BATTING CAGES', '打者目錄', 'batter-directory', '#974731', 15, 5.2),
  site('pitching', '06', '投手牛棚', 'BULLPEN', '投手目錄', 'pitcher-directory', '#315d4f', 15, 5.2),
  site('game', '07', '主球場', 'DaPeter PARK', '賽程與比分', 'schedule-board', '#122f38', 24, 9.8)
]
export const entrances = [...sites, {
  id: 'practice', number: '08', room: 'pitcher-mound' as const, object: 'pitcher-mound/pitcher-tools',
  name: '戶外練習區', sign: 'PRACTICE', panel: '投手工具', color: '#315d4f', front: 0,
  center: [-11, 0, 19.2] as const, arrival: [-11, .006, 23.6] as const
}]
export type Entrance = typeof entrances[number]

export const destinations = [
  ...entrances.map(d => ({ id: d.id, number: d.number, name: d.name, sign: d.sign, center: d.center,
    pose: { feet: d.arrival, yaw: d.front >= 0 ? d.front - Math.PI : d.front + Math.PI } })),
  { id: 'plaza', number: '09', name: '中央廣場', sign: 'CENTRAL PLAZA', center: plaza.feet, pose: plaza }
]
