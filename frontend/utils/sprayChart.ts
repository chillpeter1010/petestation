import type {SprayEvent} from '../types/spray'
export const sprayColors:Record<string,string>={single:'#ef8a36',double:'#8b73e8',triple:'#f3c746',home_run:'#dc5a9b',out:'#8ba1b2',other:'#60c7c0'}
export const sprayEventLabels:Record<string,string>={single:'一壘安打',double:'二壘安打',triple:'三壘安打',home_run:'全壘打',field_out:'擊球出局',force_out:'封殺',grounded_into_double_play:'滾地雙殺',field_error:'失誤',fielders_choice:'野手選擇',fielders_choice_out:'野手選擇出局',sac_fly:'高飛犧牲打',sac_bunt:'犧牲觸擊',double_play:'雙殺',triple_play:'三殺'}
export const isHit=(event:SprayEvent)=>['single','double','triple','home_run'].includes(event.events)
export const colorForSpray=(event:SprayEvent)=>sprayColors[event.events]||(['field_out','force_out','grounded_into_double_play','double_play','triple_play','fielders_choice_out','sac_fly','sac_bunt'].includes(event.events)?sprayColors.out:sprayColors.other)
export const hasSprayPoint=(event:SprayEvent)=>event.x_ft!==null&&event.y_ft!==null&&Number.isFinite(event.x_ft)&&Number.isFinite(event.y_ft)
export const toSpraySvg=(x:number,y:number)=>({x,y:-y})
export const sprayBases=()=>{const d=90/Math.sqrt(2);return [{name:'一壘',x:d,y:d},{name:'二壘',x:0,y:2*d},{name:'三壘',x:-d,y:d}]}
export type SprayFilters={mode:'generic'|'pnc'|'venue';venueId?:number|null;hitsOnly:boolean;hand:string;stand:string;direction:string;type:string}
export function filterSprayEvents(rows:SprayEvent[],filters:SprayFilters){
  const types:Record<string,string[]>={GB:['ground_ball'],AIR:['fly_ball','line_drive','popup'],FB:['fly_ball'],LD:['line_drive'],PU:['popup']}
  return rows.filter(row=>(filters.mode!=='pnc'||row.venue_id===31)&&(filters.mode!=='venue'||row.venue_id===filters.venueId)&&(!filters.hitsOnly||isHit(row))&&
    (filters.hand==='All'||row.p_throws===filters.hand)&&(filters.stand==='All'||row.stand===filters.stand)&&
    (filters.direction==='All'||row.batted_direction===filters.direction)&&(filters.type==='All'||types[filters.type]?.includes(row.bb_type||'')))
}
export function sprayViewBox(zoom:number,panX:number,panY:number){
  const scale=Math.max(1,Math.min(3,zoom)),w=680/scale,h=560/scale
  return [panX-w/2,-190+panY-h/2,w,h].join(' ')
}
