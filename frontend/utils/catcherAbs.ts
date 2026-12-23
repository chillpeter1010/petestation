import { buildLeaderboardPercentiles } from './leaderboardDisplay'

export const roleNames = { catcher: '捕手', pitcher: '投手', batter: '打者' } as const
export type AbsRole = keyof typeof roleNames
export type AbsEvent = {
  date: string; game: number; pa: number; pitch: number
  role: AbsRole; won: boolean; id: number; name: string; team: string
  inning: number; half: '上' | '下'; outs: number; count: string
  stand: 'L' | 'R'; type: string | null; bases: number
  x: number | null; z: number | null; top: number | null; bottom: number | null
  wpa: number | null; mph: number | null
}
export type AbsSeason = {
  year: number; start: string; end: string; rows: AbsEvent[]
  reference: { start: string; end: string; n: number; counts: Record<string, number> }
}
export const bases = ['壘上無人','一壘','二壘','一二壘','三壘','一三壘','二三壘','滿壘']
export const counts = Array.from({length:12},(_,i)=>Math.floor(i/3)+'-'+i%3)

export function initialAbsFilters(){
  return {role:'catcher',team:'',player:'',result:'',inning:'',half:'',outs:'',count:'',stand:'',bases:'',types:[] as string[]}
}
export function absSituation(rows:AbsEvent[], f:ReturnType<typeof initialAbsFilters>){
  return rows.filter(r=>(!f.role || (f.role==='defense'?r.role!=='batter':f.role===r.role)) &&
    (!f.inning || (f.inning==='10+'?r.inning>=10:r.inning===Number(f.inning))) &&
    (!f.half || f.half===r.half) && (!f.outs || r.outs===Number(f.outs)) &&
    (!f.count || f.count===r.count) && (!f.stand || f.stand===r.stand) &&
    (!f.bases || r.bases===Number(f.bases)) && (!f.types.length || (r.type!==null && f.types.includes(r.type))))
}
export function absTotals(rows:AbsEvent[]){
  const n=rows.length, won=rows.reduce((sum,r)=>sum+Number(r.won),0)
  return {n,won,rate:n ? 100*won/n : null}
}
export function percent(rate:number|null){
  return rate===null?'—':rate.toFixed(1)+'%'
}
export function absRanks(rows:AbsEvent[],byPlayer:boolean,minimum:number){
  const groups=new Map<string,AbsEvent[]>()
  for(const r of rows){
    const side=byPlayer?r.role:(r.role==='batter'?'batter':'defense')
    const key=[side,r.team,byPlayer?r.id:''].join('/')
    if(!groups.has(key))groups.set(key,[])
    groups.get(key)!.push(r)
  }
  const ranked=Array.from(groups,([key,events])=>{
    const {role,team,id,name}=events[0]
    const group=byPlayer?roleNames[role]:(role==='batter'?'打方':'守方')
    return {key,group,team,role,player_id:id,name,...absTotals(events)}
  }).filter(r=>r.n>=minimum)
  const pr=new Map<string,number>()
  for(const group of new Set(ranked.map(r=>r.group))){
    const pop=ranked.filter(r=>r.group===group)
    const scores=buildLeaderboardPercentiles(pop,r=>r.key,{rate:{direction:'higher',value:r=>r.rate}})
    for(const [key,score] of scores)pr.set(key,score.rate)
  }
  return ranked.map(r=>({...r,pr:pr.get(r.key)})).sort((a,b)=>
    (byPlayer ? b.won-a.won : 0) || (b.rate??0)-(a.rate??0) || b.won-a.won || b.n-a.n || a.key.localeCompare(b.key))
}

function median(values:(number|null)[]){
  const sorted=values.filter((v):v is number=>v!==null).sort((a,b)=>a-b)
  const mid=Math.floor(sorted.length/2)
  return sorted.length?(sorted[mid]+sorted[Math.floor((sorted.length-1)/2)])/2:null
}
// One identical frame of reference and density scale for both results.
// The old dashboard uses ±0.83 ft and the median vertical limits.
export function absZones(rows:AbsEvent[]){
  const cells=[new Map<number,number>(),new Map<number,number>()]
  const points=[[],[]] as {x:number;y:number;title:string}[][]
  let peak=0
  for(const r of rows){
    if(r.x===null || r.z===null || r.x< -2 || r.x>=2 || r.z<0 || r.z>=5)continue
    const i=r.won?0:1, x=(r.x+2)*80, y=(5-r.z)*80
    const key=Math.floor(x/10)+32*Math.min(39,Math.floor(y/10))
    const n=(cells[i].get(key)??0)+1
    cells[i].set(key,n)
    peak=Math.max(peak,n)
    points[i].push({x,y,title:[r.date,r.name,r.type,r.count,r.x.toFixed(2)+' / '+r.z.toFixed(2)+' ft'].join(' · ')})
  }
  return {peak,top:median(rows.map(r=>r.top)),bottom:median(rows.map(r=>r.bottom)),
    panels:cells.map((grid,i)=>({points:points[i],cells:Array.from(grid,([key,n])=>({x:key%32*10,y:Math.floor(key/32)*10,n}))}))}
}
