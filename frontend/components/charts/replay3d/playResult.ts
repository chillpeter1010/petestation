type Row=Record<string,unknown>
type Result={home?:number;away?:number;outs?:number;bases?:boolean[];description?:string}
const events:Record<string,string>={
  walk:'四壞球保送',intent_walk:'故意四壞球',hit_by_pitch:'觸身球',catcher_interf:'捕手妨礙打擊',
  strikeout:'三振',strikeout_double_play:'三振雙殺',single:'一壘安打',double:'二壘安打',
  triple:'三壘安打',home_run:'全壘打',field_error:'守備失誤',fielders_choice:'野手選擇',
  fielders_choice_out:'野手選擇出局',force_out:'封殺',sac_fly:'高飛犧牲打',sac_bunt:'犧牲觸擊',
  sac_fly_double_play:'高飛犧牲打雙殺',double_play:'雙殺',grounded_into_double_play:'滾地雙殺',
  triple_play:'三殺',field_out:'擊球出局',truncated_pa:'打席中止'
}
function occupied(value:unknown){
  if(!Array.isArray(value)||value.length!==3||value.some(b=>typeof b!=='boolean'))return null
  return value as boolean[]
}
function baseText(bases:boolean[]|null){
  if(!bases)return '壘況不詳'
  if(bases.every(Boolean))return '滿壘'
  const names=['一','二','三'].filter((_,i)=>bases[i])
  return names.length?names.join('、')+'壘有人':'壘上無人'
}
export function scoreboard(row:Row,ended:boolean,catchLabel?:string|null){
  const event=String(row.events??'').trim()
  const after=ended && !!event
  const result=(row.play_result??{}) as Result
  const bases=occupied(after?result.bases:row.bases_before)
  const outs=after?result.outs:row.outs_when_up
  const home=after?result.home:row.home_score,away=after?result.away:row.away_score
  const difference=(a:unknown,b:unknown)=>typeof a==='number'&&typeof b==='number'?Math.max(0,a-b):0
  const runs=after?difference(home,row.home_score)+difference(away,row.away_score):0
  let title=events[event]||event
  if(event==='strikeout')title=row.description==='called_strike'?'見逃三振':
    String(row.description).startsWith('swinging_strike')?'揮空三振':title
  if(event==='double_play' && catchLabel)title=catchLabel+' · 雙殺'
  if(event==='field_out')title=catchLabel||({ground_ball:'滾地出局',line_drive:'平飛出局',
    fly_ball:'飛球出局',popup:'內野高飛出局'} as Record<string,string>)[String(row.bb_type)]||title
  const description=after?String(result.description||row.des||row.batter_name||''):''
  return {after,bases,home,away,outs,runs,description,title:after?title:'',
    status:outs===3?'半局結束':baseText(bases)}
}
