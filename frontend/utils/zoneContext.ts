import {pitchSummary,type PitchRow} from './pitchFilterDataset'
import type {MetricItem} from '../types/api'

export type ZoneMetric = {key:string;label:string;group:string;format:'count'|'rate'|'percent'|'ratio';definition:string}
const metric=(key:string,label:string,group:string,format:ZoneMetric['format'],definition:string):ZoneMetric=>({key,label,group,format,definition})
export const zoneMetrics:ZoneMetric[]=[
  metric('pitches','投球數','基礎數據','count','所選情境的逐球列數，包含缺座標投球'),
  metric('pa','終結打席 PA','基礎數據','count','所選投球中出現打席結果的不同game/PA；不把曾出現此類投球的整個打席全部納入'),
  metric('ab','打數 AB','基礎數據','count','所選打席終結球的既有is_ab旗標'),
  metric('hits','安打 H','基礎數據','count','所選打席終結球的既有is_hit旗標'),
  metric('hr','全壘打 HR','基礎數據','count','所選打席終結球中的home_run'),
  metric('avg','打擊率 AVG','基礎數據','rate','H / AB，沿用既有Personal計算'),
  metric('obp','上壘率 OBP','基礎數據','rate','(H+BB+HBP)/(AB+BB+HBP+SF)，只計選中終結球'),
  metric('slg','長打率 SLG','基礎數據','rate','安打總壘打數 / AB，只計選中終結球'),
  metric('ops','OPS','基礎數據','rate','未四捨五入OBP+SLG'),
  metric('bb_pct','保送率 BB%','基礎數據','percent','BB / 所選終結打席'),
  metric('k_pct','三振率 K%','基礎數據','percent','SO / 所選終結打席'),
  metric('bbe','擊球數 BBE','擊球型態','count','所選投球中的is_in_play數'),
  ...(['ground_ball','fly_ball','line_drive','popup'] as const).map((key,i)=>metric(key+'_pct',['滾地球 GB%','飛球 FB%','平飛球 LD%','內野高飛 PU%'][i]!,'擊球型態','percent','此擊球型態 / 全部所選BBE；未分類不補入其他型態')),
  metric('air_pct','空中球 AIR%','擊球型態','percent','(FB+LD+PU) / 全部所選BBE'),
  metric('gb_fb','滾飛比 GB/FB','擊球型態','ratio','GB / FB；FB為0則缺值'),
  metric('hard_hit_pct','強勁擊球 Hard-Hit%','擊球型態','percent','EV>=95mph的BBE / 全部BBE；完全無EV量測時缺值'),
  metric('zone_pct','好球帶比例 Zone%','本壘板紀律','percent','沿用Personal is_zone / 全部投球'),
  metric('str_pct','好球率 Str%','本壘板紀律','percent','沿用Personal is_strike / 全部投球'),
  metric('csw_pct','CSW%','本壘板紀律','percent','(共同旗標called strike+whiff) / 全部投球'),
  metric('swing_pct','出棒率 Swing%','本壘板紀律','percent','沿用Personal is_swing / 全部投球'),
  metric('whiff_pct','揮空率 Whiff%','本壘板紀律','percent','沿用Personal is_whiff / is_swing；含擦棒分類沿既有契約'),
  metric('chase_pct','追打率 Chase%','本壘板紀律','percent','共同discipline旗標的區外出棒 / 有效區外投球；缺位置不當區外'),
  metric('contact_pct','觸球率 Contact%','本壘板紀律','percent','(共同旗標swings-whiffs) / swings'),
  metric('z_swing_pct','區內出棒 Z-Swing%','本壘板紀律','percent','共同discipline區內出棒 / 區內投球'),
  metric('z_contact_pct','區內觸球 Z-Contact%','本壘板紀律','percent','共同discipline區內(swings-whiffs) / 區內swings'),
  metric('o_contact_pct','區外觸球 O-Contact%','本壘板紀律','percent','共同discipline區外(swings-whiffs) / 區外swings'),
  ...(['Weak','Topped','Under','Flare/Burner','Solid','Barrel'] as const).map((label,i)=>metric(`quality_${i+1}_pct`,label+'%','Statcast 擊球品質六分類','percent','此launch_speed_angle分類 / 全部所選BBE；完全無分類量測時缺值'))
]
export const defaultZoneMetrics=['pitches','zone_pct','swing_pct','str_pct','whiff_pct','avg']
export function sanitizeZoneMetrics(keys:unknown):string[]{return Array.isArray(keys)?[...new Set(keys.filter((key):key is string=>typeof key==='string'&&zoneMetrics.some(m=>m.key===key)))].slice(0,6):[...defaultZoneMetrics]}
const number=(v:unknown)=>v===null||v===undefined||v===''?null:Number.isFinite(Number(v))?Number(v):null
const count=(rows:PitchRow[],key:string)=>rows.reduce((n,r)=>n+Number(r[key]===true),0)
const percent=(n:number,d:number)=>d?n/d*100:null

export function buildZoneContext(rows:PitchRow[]){
  const values:Record<string,number|null>=Object.fromEntries(pitchSummary(rows).map(m=>[m.key,m.value as number|null]))
  const terminal=new Map<string,PitchRow>()
  rows.forEach((r,index)=>{if(!r.events||r.events==='truncated_pa')return;const key=r.game_pk!=null&&r.at_bat_number!=null?`${r.game_pk}/${r.at_bat_number}`:`row-${index}`;const previous=terminal.get(key);if(!previous||Number(r.pitch_number)>Number(previous.pitch_number))terminal.set(key,r)})
  const ends=[...terminal.values()],pa=ends.length,ab=count(ends,'is_ab'),hits=count(ends,'is_hit'),bb=count(ends,'is_walk'),so=count(ends,'is_strikeout')
  const hbp=ends.filter(r=>r.events==='hit_by_pitch').length,sf=ends.filter(r=>['sac_fly','sac_fly_double_play'].includes(String(r.events))).length
  const tb=ends.reduce((n,r)=>n+(({single:1,double:2,triple:3,home_run:4} as Record<string,number>)[String(r.events)]||0),0)
  const obpDenom=ab+bb+hbp+sf,obp=obpDenom?(hits+bb+hbp)/obpDenom:null,slg=ab?tb/ab:null
  Object.assign(values,{pa,ab,hits,hr:ends.filter(r=>r.events==='home_run').length,avg:ab?hits/ab:null,obp,slg,ops:obp===null||slg===null?null:obp+slg,bb_pct:percent(bb,pa),k_pct:percent(so,pa)})
  const batted=rows.filter(r=>r.is_in_play===true),bbe=batted.length
  const types=['ground_ball','fly_ball','line_drive','popup'].map(type=>batted.filter(r=>r.bb_type===type).length)
  types.forEach((n,i)=>values[['ground_ball_pct','fly_ball_pct','line_drive_pct','popup_pct'][i]!]=percent(n,bbe))
  const evSupport=batted.filter(r=>number(r.launch_speed)!==null).length,qualitySupport=batted.filter(r=>[1,2,3,4,5,6].includes(Number(r.launch_speed_angle))).length
  Object.assign(values,{bbe,air_pct:percent(types[1]!+types[2]!+types[3]!,bbe),gb_fb:types[1]?types[0]!/types[1]:null,hard_hit_pct:evSupport?percent(count(batted,'is_hard_hit'),bbe):null})
  for(let i=1;i<=6;i++)values[`quality_${i}_pct`]=qualitySupport?percent(batted.filter(r=>number(r.launch_speed_angle)===i).length,bbe):null
  const inZone=rows.filter(r=>r._in_zone===true),outZone=rows.filter(r=>r._out_zone===true)
  const swings=count(rows,'_is_swing'),whiffs=count(rows,'_is_whiff'),zSwings=count(inZone,'_is_swing'),oSwings=count(outZone,'_is_swing')
  Object.assign(values,{csw_pct:percent(count(rows,'_is_called_strike')+whiffs,rows.length),chase_pct:percent(oSwings,outZone.length),contact_pct:percent(swings-whiffs,swings),z_swing_pct:percent(zSwings,inZone.length),z_contact_pct:percent(zSwings-count(inZone,'_is_whiff'),zSwings),o_contact_pct:percent(oSwings-count(outZone,'_is_whiff'),oSwings)})
  return {values,pitches:rows.length,terminalPa:pa,bbe,evSupport,qualitySupport}
}
export type ZoneContext=ReturnType<typeof buildZoneContext>
export function formatZoneMetric(metric:ZoneMetric,value:number|null|undefined){if(value==null||!Number.isFinite(value))return '—';return metric.format==='count'?value.toLocaleString():value.toFixed(metric.format==='rate'?3:metric.format==='ratio'?2:1)}
export function zoneSummary(context:ZoneContext,keys:string[]):MetricItem[]{return sanitizeZoneMetrics(keys).map(key=>{const m=zoneMetrics.find(m=>m.key===key)!;return {key,label:m.label,value:formatZoneMetric(m,context.values[key]),unit:m.format==='percent'&&context.values[key]!=null?'%':undefined}})}
