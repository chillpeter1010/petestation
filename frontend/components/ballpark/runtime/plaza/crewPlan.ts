import type { Interior } from './interiorPlan'

export type Role = 'pitcher'|'catcher'|'batter'|'all'
export const topics = {pitcher:'投手',catcher:'捕手',batter:'打者',all:'全隊'} as const
const assignments:Record<Interior|'campus',Role[]> = {
  'clubhouse-smoking-area':[],
  campus:['all','pitcher','batter','catcher'],
  clubhouse:['all','batter','pitcher'],
  'team-office':['all','all'],
  'pitcher-mound':['catcher','pitcher','pitcher'],
  'batting-cages':['batter','batter'],
  'training-lab':['pitcher','batter','catcher'],
  'video-game-room':['all','batter','pitcher']
}
export function crewFor(room?:Interior) {
  const roles=assignments[room??'campus']
  return roles.map((role,index)=>{
    const slot=roles.slice(0,index).filter(r=>r===role).length
    const suffix=roles.indexOf(role)===roles.lastIndexOf(role)?'':' '+(slot+1)
    const desk=room==='team-office' ? (index===0?'coach-workspace':'gm-workspace') : undefined
    const name=desk ? (index===0?'總教練 · 工作桌':'總管 · 工作桌') : '園區隊員 · '+topics[role]+'名單'+suffix
    return {key:'guide-'+index, role, slot, name, desk}
  })
}
export type Guide = ReturnType<typeof crewFor>[number]

export type Member = {
  id:number; name:string; number:string; position:string; pitcher:boolean; catcher:boolean; twoWay:boolean
}
export type Directory = {
  freshness:'fresh'|'stale'|'unavailable'; retrieved:string|null; asOf:string|null; members:Member[]
}
type Response = {
  contract_version:string; team_code:string; season:number; roster_type:string
  freshness:Directory['freshness']; retrieved_at:string|null; source_as_of:string|null
  players:{player_id:number;name:string;jersey_number?:string|null;position_type?:string|null;
    position_code?:string|null;position_name?:string|null}[]
}
export function readDirectory(data:Response, team:string, year:number):Directory {
  if(data.contract_version!=='official_active_roster_v1' || data.team_code!==team || data.season!==year ||
    data.roster_type!=='active' || !['fresh','stale','unavailable'].includes(data.freshness)) throw new Error('Roster context mismatch')
  const seen=new Set<number>()
  const members:Member[]=[]
  if(data.freshness!=='unavailable') for(const row of data.players) {
    if(!Number.isSafeInteger(row.player_id)||row.player_id<=0||seen.has(row.player_id)||!row.name?.trim()) continue
    seen.add(row.player_id)
    const twoWay = row.position_code==='Y' || /two.way/i.test([row.position_name,row.position_type].join(' '))
    members.push({id:row.player_id,name:row.name,number:row.jersey_number??'',position:row.position_name||row.position_type||'',
      pitcher:row.position_type==='Pitcher'||row.position_code==='1'||twoWay,
      catcher:row.position_code==='2'||row.position_name==='Catcher',twoWay})
  }
  return {freshness:data.freshness,retrieved:data.retrieved_at,asOf:data.source_as_of,members}
}
export function eligible(m:Member,role:Role) {
  if(role==='pitcher') return m.pitcher
  if(role==='catcher') return m.catcher
  if(role==='batter') return m.twoWay || m.catcher || (!!m.position && !m.pitcher)
  return true
}
