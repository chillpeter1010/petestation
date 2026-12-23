import type { ReplayView } from './replayContract'
import { reactive, type InjectionKey } from 'vue'

export type StadiumDrawer='board'|'roster'|'room'|'filters'|'camera'|'motion'|'scout'|'steps'|'settings'|'numbers'|'tablet'
export type PlateSelection={game:number;pitcher:number;pa:number;pitch?:number}
export type StadiumGame={game_pk:number;game_date:string;away_team:string;home_team:string;away_score?:number;home_score?:number}
export type StadiumPitcher=Record<string,unknown>&{pitcher_id:number;name:string;team?:string}
export type StadiumDetail={
  teams:{team:string;pitchers:StadiumPitcher[]}[]
  batting?:{team:string;hitters:(Record<string,unknown>&{player_id:number;name:string;position?:string;lineup_slot?:number})[]}[]
  plays?:{pitcher_id:number;batter_id:number;at_bat_number:number;inning:number;inning_half:string;pitcher_name:string}[]
}

export function findStadiumPitch<T extends Record<string,unknown>>(rows:T[],t:PlateSelection,eligible?:(r:T)=>boolean){
  return rows.find(r=>Number(r.game_pk)===t.game && Number(r.pitcher)===t.pitcher &&
    Number(r.at_bat_number)===t.pa && (t.pitch==null || Number(r.pitch_number)===t.pitch) && (!eligible || eligible(r)))
}

type Appearances=NonNullable<StadiumDetail['plays']>
type ContinueGame={rate:number;view:ReplayView;click:boolean;follow:boolean;defense:boolean}
export function gameOrder(detail:StadiumDetail){
  const staff=new Set(detail.teams.flatMap(t=>t.pitchers.map(p=>p.pitcher_id)))
  return (detail.plays??[]).filter(p=>staff.has(p.pitcher_id)&&p.at_bat_number>0)
    .sort((a,b)=>a.at_bat_number-b.at_bat_number)
}

// Cross-pitcher targets carry no trajectory. The new panel resolves them
// against its own game, pitcher, PA and validated paths before resuming.
export function nextInGame(order:Appearances,rows:Record<string,unknown>[],current:Record<string,unknown>,playable:(r:Record<string,unknown>)=>boolean){
  const game=Number(current.game_pk)
  for(const p of order){
    if(p.at_bat_number<=Number(current.at_bat_number))continue
    if(p.pitcher_id!==Number(current.pitcher))return {game_pk:game,pitcher:p.pitcher_id,at_bat_number:p.at_bat_number}
    const row=rows.find(r=>Number(r.game_pk)===game && Number(r.pitcher)===p.pitcher_id &&
      Number(r.at_bat_number)===p.at_bat_number && playable(r))
    if(row)return row
  }
  return null
}

export function createStadium(){
  return reactive({
    drawer:null as StadiumDrawer|null,
    view:'broadcast' as 'live'|'broadcast'|'scout',
    pinned:false, tab:'pitcher' as 'pitcher'|'batter'|'sequence',
    order:[] as Appearances,
    advance:null as ((pitcher:number,pa:number,resume:ContinueGame)=>void)|null,
    target:null as (PlateSelection & {resume?:ContinueGame})|null,
    markers:false, entered:false, idle:false,
    toggle(name:StadiumDrawer){
      this.idle=false
      this.drawer=this.drawer===name?null:name
    },
    close(){this.drawer=null;this.idle=false}
  })
}
export const stadiumKey:InjectionKey<ReturnType<typeof createStadium>>=Symbol('park-stadium')
