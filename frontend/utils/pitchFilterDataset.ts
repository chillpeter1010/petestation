import type { MetricItem, TablePayload } from '../types/api'
import type { DisciplinePanel } from '../components/discipline/DisciplineZonePanel.vue'

export type PitchRow = Record<string, unknown>
export type FilterKey = 'base'|'opponent'|'catcher'|'venue'|'hand'|'stand'|'count'|'zone'|'call'|'batted'|'direction'|'cross'|'quality'|'pitch'|'result'
export type PitchFilters = { selections: Partial<Record<FilterKey,string[]>>; excluded: FilterKey[]; startDate: string; endDate: string }
export type PitchDataset = {
  version: string; source_version: string; year: number; batter_id: number; data_through: string|null
  columns: string[]; rows: unknown[][]; availability: Record<string,boolean>
  panel_specs: {group:string;section:string;key:string;label:string;tag:string}[]
}
export type FilterGroup = { key:FilterKey; label:string; options:{value:string;label:string}[]; reason?:string }
export const emptyPitchFilters = ():PitchFilters => ({ selections:{},excluded:[],startDate:'',endDate:'' })
const missing='__missing__'
const fields: Partial<Record<FilterKey,string>> = {base:'base_state',opponent:'pitcher',catcher:'fielder_2',venue:'venue_id',
  hand:'p_throws',stand:'stand',count:'count',zone:'zone',call:'description',direction:'batted_direction',quality:'launch_speed_angle',pitch:'pitch_name',result:'events'}
const types:Record<string,string[]>= {GB:['ground_ball'],AIR:['fly_ball','line_drive','popup'],FB:['fly_ball'],LD:['line_drive'],PU:['popup']}
export const pitchLabels:Record<string,string> = {
  R:'右手',L:'左手',ground_ball:'滾地球',fly_ball:'飛球',line_drive:'平飛球',popup:'內野高飛球',
  Pull:'拉打',Straight:'中間方向',Oppo:'反方向',
  called_strike:'未揮棒好球',swinging_strike:'揮棒落空',swinging_strike_blocked:'揮空（擋球）',
  foul:'界外球',foul_tip:'擦棒球',foul_bunt:'觸擊界外',missed_bunt:'觸擊落空',bunt_foul_tip:'觸擊擦棒',
  ball:'壞球',blocked_ball:'壞球（擋球）',hit_by_pitch:'觸身球',pitchout:'投手外吊球',swinging_pitchout:'外吊球揮空',
  hit_into_play:'擊球進場',hit_into_play_no_out:'擊球進場（未出局）',hit_into_play_score:'擊球進場（得分）',
  single:'一壘安打',double:'二壘安打',triple:'三壘安打',home_run:'全壘打',field_out:'擊球出局',force_out:'封殺出局',
  strikeout:'三振',strikeout_double_play:'三振雙殺',walk:'保送',intent_walk:'故意保送',field_error:'守備失誤',
  grounded_into_double_play:'滾地雙殺',double_play:'雙殺',triple_play:'三殺',fielders_choice:'野手選擇',
  fielders_choice_out:'野手選擇出局',sac_fly:'高飛犧牲打',sac_bunt:'犧牲觸擊',sac_fly_double_play:'高飛犧牲雙殺',
  catcher_interf:'捕手妨礙',truncated_pa:'未完成打席',
  '4-Seam Fastball':'四縫線速球',Sinker:'伸卡球',Cutter:'卡特球',Slider:'滑球',Sweeper:'橫掃球',Curveball:'曲球',
  'Knuckle Curve':'彈指曲球',Changeup:'變速球','Split-Finger':'指叉球',Splitter:'指叉球',Slurve:'滑曲球',Eephus:'小便球',Knuckleball:'蝴蝶球'
}
export const displayPitchValue=(value:string)=>pitchLabels[value] ? `${pitchLabels[value]} · ${value}` : value
const numeric=(value:unknown):number|null=>value===null||value===undefined||value===''?null:Number.isFinite(Number(value))?Number(value):null
const str=(value:unknown)=>value===null||value===undefined||value===''||value==='-'?missing:String(value)
export const decodePitchDataset=(dataset:PitchDataset):PitchRow[]=>dataset.rows.map(values=>Object.fromEntries(dataset.columns.map((key,i)=>[key,values[i]])))

export function buildPitchFilterGroups(rows:PitchRow[]):FilterGroup[] {
  const unique=(key:string)=>[...new Set(rows.map(row=>str(row[key])))].sort((a,b)=>a.localeCompare(b,undefined,{numeric:true}))
  const baseLabels=['壘上無人','一壘有人','二壘有人','一、二壘有人','三壘有人','一、三壘有人','二、三壘有人','滿壘']
  const group=(key:FilterKey,label:string,labels?:(value:string)=>string,reason?:string):FilterGroup=>{
    const values=unique(fields[key]!)
    const available=values.some(v=>v!==missing)
    return {key,label,options:available?values.map(value=>({value,label:value===missing?'資料缺失':labels?.(value)||displayPitchValue(value)})):[],reason:available?undefined:reason||'此球員年度沒有可用的逐球欄位'}
  }
  const directions=['Pull','Straight','Oppo']; const directionAvailable=rows.some(row=>row.batted_direction)
  return [group('base','壘包狀況',v=>baseLabels[Number(v)]||v),
    group('opponent','對戰投手',v=>String(rows.find(r=>str(r.pitcher)===v)?.pitcher_display||`投手 #${v}`)),
    group('catcher','捕手',v=>`捕手 #${v}`),
    group('venue','場地',v=>String(rows.find(r=>str(r.venue_id)===v)?.venue_name||`球場 #${v}`),'尚未接入逐場實際球場，不能用主隊代替場地'),
    group('hand','對戰投手左右手',v=>v==='R'?'右投 RHP':v==='L'?'左投 LHP':v),
    group('stand','打擊側',v=>v==='R'?'右打 R':v==='L'?'左打 L':v),
    group('count','球數（壞球－好球）'),group('zone','進壘區域（Statcast zone）',v=>`區域 ${v}`),
    group('call','判決（PitchCode）'),
    {key:'batted',label:'擊球型態',options:Object.keys(types).map(value=>({value,label:({GB:'滾地球 GB',AIR:'空中球 AIR（FB＋LD＋PU）',FB:'飛球 FB',LD:'平飛球 LD',PU:'內野高飛球 PU'} as Record<string,string>)[value]!}))},
    {key:'direction',label:'擊球方向',options:directionAvailable?directions.map(value=>({value,label:displayPitchValue(value)})):[],reason:directionAvailable?undefined:'尚未收集此年份的官方逐球方向'},
    {key:'cross',label:'方向 × 型態',options:directionAvailable?directions.flatMap(direction=>['GB','AIR'].map(type=>({value:`${direction} ${type}`,label:`${pitchLabels[direction]} ${type}`}))):[],reason:directionAvailable?undefined:'尚未收集此年份的官方逐球方向'},
    group('quality','擊球品質（Statcast 六分類）',v=>`${v} · ${['','軟弱擊球 Weak','打到球上緣 Topped','打到球下緣 Under','小飛球／扎實 Flare/Burner','紮實擊球 Solid','甜蜜點擊球 Barrel'][Number(v)]||v}`),
    group('pitch','球種'),group('result','打席結果')]
}

export function filterPitchRows(rows:PitchRow[],filters:PitchFilters):PitchRow[] {
  const groups=Object.entries(filters.selections).filter(([,values])=>values?.length) as [FilterKey,string[]][]
  return rows.filter(row=>{
    const date=String(row.game_date||'')
    if((filters.startDate && (!date||date<filters.startDate))||(filters.endDate&&(!date||date>filters.endDate)))return false
    return groups.every(([key,values])=>{
      let hit:boolean
      if(key==='batted')hit=Boolean(row.is_in_play)&&values.some(value=>types[value]?.includes(String(row.bb_type)))
      else if(key==='cross')hit=Boolean(row.is_in_play)&&values.some(value=>{const [direction,type]=value.split(' ');return row.batted_direction===direction&&types[type!]?.includes(String(row.bb_type))})
      else hit=values.includes(str(row[fields[key]!]))
      return filters.excluded.includes(key)?!hit:hit
    })
  })
}
const count=(rows:PitchRow[],flag:string)=>rows.reduce((sum,row)=>sum+Number(row[flag]===true),0)
const rate=(n:number,d:number)=>d?n/d*100:null
const avg=(rows:PitchRow[])=>{const ab=count(rows,'is_ab');return ab?count(rows,'is_hit')/ab:null}
// Python's existing table builder rounds binary floats with ties to even.
// Use the exact IEEE-754 fraction, avoiding JS toFixed's different tie rule.
function round(value:number|null,digits=1):number|null {
  if(value===null)return null
  const data=new DataView(new ArrayBuffer(8));data.setFloat64(0,Math.abs(value))
  const bits=data.getBigUint64(0),exponent=Number((bits>>52n)&2047n)
  let numerator=(bits&((1n<<52n)-1n))+(exponent?1n<<52n:0n)
  const power=(exponent||1)-1023-52
  numerator*=10n**BigInt(digits)
  let denominator=1n
  if(power>=0)numerator<<=BigInt(power);else denominator<<=BigInt(-power)
  let integer=numerator/denominator;const remainder=numerator%denominator
  if(remainder*2n>denominator||(remainder*2n===denominator&&integer%2n===1n))integer++
  return Math.sign(value)*Number(integer)/10**digits
}
const formattedAvg=(rows:PitchRow[])=>round(avg(rows),3)?.toFixed(3) ?? '-'
export function pitchMeanEv(rows:PitchRow[]):number|null {
  let sum=0,correction=0,size=0
  for(const row of rows){const value=numeric(row.launch_speed);if(value===null)continue
    const adjusted=value-correction,next=sum+adjusted;correction=(next-sum)-adjusted;sum=next;size++
  }
  return size?sum/size:null
}
export function pitchSummary(rows:PitchRow[]):MetricItem[] {
  return [
    {key:'pitches',label:'投球數',value:rows.length},
    {key:'zone_pct',label:'好球帶比例',value:rate(count(rows,'is_zone'),rows.length),unit:'%'},
    {key:'swing_pct',label:'揮棒率',value:rate(count(rows,'is_swing'),rows.length),unit:'%'},
    {key:'str_pct',label:'好球率',value:rate(count(rows,'is_strike'),rows.length),unit:'%'},
    {key:'whiff_pct',label:'揮空率',value:rate(count(rows,'is_whiff'),count(rows,'is_swing')),unit:'%'},
    {key:'avg',label:'打擊率',value:avg(rows)}]
}
export function pitchPanelMetrics(rows:PitchRow[]) {
  const out=rows.filter(row=>row._out_zone)
  // Small panels historically use discipline_service.NON_AB_EVENTS (not local is_ab).
  const nonAb=new Set(['walk','intent_walk','hit_by_pitch','sac_fly','sac_bunt','sac_fly_double_play','catcher_interf'])
  const abs=rows.filter(row=>row.events&&!nonAb.has(String(row.events)))
  return [{label:'Str%',value:rate(count(rows,'_is_strike'),rows.length),unit:'%'},
    {label:'Zone%',value:rate(count(rows,'_in_zone'),rows.length),unit:'%'},
    {label:'Swing%',value:rate(count(rows,'_is_swing'),rows.length),unit:'%'},
    {label:'O-Swing%',value:rate(count(out,'_is_swing'),out.length),unit:'%'},
    {label:'Whiff%',value:rate(count(rows,'_is_whiff'),count(rows,'_is_swing')),unit:'%'},
    {label:'AVG',value:abs.length?count(abs,'is_hit')/abs.length:null}]
}
export function pitchMix(rows:PitchRow[]) {
  const counts=new Map<string,number>()
  rows.forEach(row=>{const key=String(row.pitch_name);counts.set(key,(counts.get(key)||0)+1)})
  return [...counts].sort((a,b)=>b[1]-a[1]).map(([pitch,pitches])=>({pitch,pitches,rate:rows.length?pitches/rows.length:0}))
}
const panelLabels:Record<string,string>={called_strike:'未揮棒好球',swing_strike:'揮棒落空',in_play:'擊球進場',foul_ball:'界外球',pa_out:'出局',pa_hit:'安打',pa_home_run:'全壘打',pa_strikeout:'三振',ground_ball:'滾地球',fly_ball:'飛球',line_drive:'平飛球',popup:'內野高飛球',count_batter_ahead:'打者領先',count_pitcher_ahead:'投手領先',count_two_strikes:'兩好球'}
export function pitchPanels(rows:PitchRow[],dataset:PitchDataset|null,group:string,section:string):DisciplinePanel[] {
  return (dataset?.panel_specs||[]).filter(spec=>spec.group===group&&spec.section===section).map(spec=>{
    const subset=rows.filter(row=>(row.panel_tags as string[]).includes(spec.tag))
    return {key:spec.key,label:(panelLabels[spec.key]||spec.label)+(section==='count_swing'?'（揮棒）':''),
      rows:subset,pitches:subset.length,metrics:pitchPanelMetrics(subset),pitchMix:pitchMix(subset)}
  })
}
const pa=(rows:PitchRow[])=>new Set(rows.filter(r=>r.events&&r.events!=='truncated_pa').map(r=>`${r.game_pk}/${r.at_bat_number}`)).size
function disciplineRow(rows:PitchRow[],segment:string):PitchRow {
  const swings=count(rows,'_is_swing'),whiffs=count(rows,'_is_whiff'),out=rows.filter(row=>row._out_zone)
  return {Segment:segment,Pitches:rows.length,'Str%':round(rate(count(rows,'_is_strike'),rows.length)),
    'Zone%':round(rate(count(rows,'_in_zone'),rows.length)),'Swing%':round(rate(swings,rows.length)),
    'O-Swing%':round(rate(count(out,'_is_swing'),out.length)),'Whiff%':round(rate(whiffs,swings)),
    'Contact%':round(rate(swings-whiffs,swings)),'CSW%':round(rate(count(rows,'_is_called_strike')+whiffs,rows.length)),
    AVG:formattedAvg(rows),'HH%':round(rate(count(rows,'is_hard_hit'),count(rows,'is_in_play')))}
}
const table=(columns:string[],rows:PitchRow[]):TablePayload=>({columns:columns.map(key=>({key,label:key})),rows})
function splitRows(rows:PitchRow[],key:string) {
  const groups=new Map<string,PitchRow[]>()
  rows.forEach(row=>{const value=str(row[key]);if(value===missing)return;const group=groups.get(value)||[];group.push(row);groups.set(value,group)})
  return [...groups].sort((a,b)=>b[1].length-a[1].length)
}
export function pitchDetailTable(rows:PitchRow[],key:string):TablePayload {
  if(key==='discipline_summary')return table(['Segment','Pitches','Str%','Zone%','Swing%','O-Swing%','Whiff%','Contact%','CSW%','AVG','HH%'],rows.length?[disciplineRow(rows,'Overall'),...splitRows(rows,'pitch_name').map(([name,part])=>disciplineRow(part,name))].sort((a,b)=>Number(b.Pitches)-Number(a.Pitches)):[])
  const splits:Record<string,[string,string]>={stand_split:['stand','Stand'],count_split:['count','Count'],pitcher_hand_split:['p_throws','Pitcher Hand']}
  if(splits[key]){const [field,label]=splits[key]!;return table([label,'Pitches','PA','AVG','Str%','Zone%','Swing%','O-Swing%','Whiff%','HH%'],splitRows(rows,field).map(([name,part])=>{const row=disciplineRow(part,name);return {...row,[label]:name,PA:pa(part)}}))}
  if(key==='pitchers_faced')return table(['Pitcher','Pitches','PA','AVG','Whiff%'],splitRows(rows,'pitcher_display').map(([name,part])=>({Pitcher:name,Pitches:part.length,PA:pa(part),AVG:formattedAvg(part),'Whiff%':round(rate(count(part,'is_whiff'),count(part,'is_swing')))})))
  if(key==='pitch_mix')return table(['Pitch','Pitches','Usage%','AVG','Whiff%','HH%'],splitRows(rows,'pitch_name').map(([name,part])=>({Pitch:name,Pitches:part.length,'Usage%':round(rate(part.length,rows.length)),AVG:formattedAvg(part),'Whiff%':round(rate(count(part,'is_whiff'),count(part,'is_swing'))),'HH%':round(rate(count(part,'is_hard_hit'),count(part,'is_in_play')))})))
  if(key==='pitch_results')return table(['Pitch Result','Pitches','Pct'],splitRows(rows,'description').map(([name,part])=>({'Pitch Result':name,Pitches:part.length,Pct:round(rate(part.length,rows.length))})))
  if(key==='batted_ball'){const batted=rows.filter(row=>row.bb_type);return table(['Batted Ball','Pitches','Pct','AVG EV'],splitRows(batted,'bb_type').map(([name,part])=>({'Batted Ball':name,Pitches:part.length,Pct:round(rate(part.length,batted.length)),'AVG EV':round(pitchMeanEv(part))})))}
  return table([],[])
}
