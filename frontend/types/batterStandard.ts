export type StandardRow=Record<string,string|number|null> & {year:number;teams:string}
export type BatterStandard={
  schema:'batter_standard_v1';player_id:number;through_year:number;rows:StandardRow[]
  total:Record<string,string|number|null>|null;seasons?:number;total_method?:string
  state:'available'|'unavailable';version?:string
  source:{provider:string;url:string;fetched_at:string;game_type:string}|null
}
