import type {ManualDraft,ManualPitch,ManualRequest,ManualView} from '~/types/similarity'
export const manualPath='/pitcher-similarity-manual'
export const manualPitchNames:Record<string,string>={FF:'四縫線',SI:'伸卡',FT:'二縫線',FC:'卡特',FS:'指叉',CH:'變速',SL:'滑球',ST:'橫掃',CU:'曲球',KC:'彈指曲球',SV:'滑曲',FO:'叉球',KN:'蝴蝶球',EP:'小便球',SC:'螺旋球',FA:'未細分速球'}
export const freshManualPitch=(pitch_type='FF'):ManualPitch=>({pitch_type,hb:8,ivb:16,velocity:94,usage_pct:null,rpm:null,spin_direction:null,direction_deviation:null,arm_angle:null,extension:null})
export const defaultManualDraft=(year=2026):ManualDraft=>({year,hand:'R',feature_set:'core',match_mode:'shape',hand_mode:'same',length_unit:'in',speed_unit:'mph',extension_unit:'ft',spin_convention:'savant',usage_mode:'equal',pitches:[freshManualPitch()]})
export const defaultManualView=():ManualView=>({candidateId:null,selectedPitch:'FF',team:'All',role:'All',search:'',topN:10})
const finite=(n:unknown):n is number=>typeof n==='number'&&Number.isFinite(n)
export const toInches=(n:number,unit:'in'|'cm')=>unit==='cm'?n/2.54:n
export const fromInches=(n:number,unit:'in'|'cm')=>unit==='cm'?n*2.54:n
export function manualErrors(d:ManualDraft):string[]{
  const errors:string[]=[]
  if(![2021,2022,2023,2024,2025,2026].includes(d.year))errors.push('年度必須是2021–2026。')
  if(!['R','L'].includes(d.hand)||!['core','spin','pose','spin_pose'].includes(d.feature_set)||!['shape','named'].includes(d.match_mode)||!['same','arm_side'].includes(d.hand_mode))errors.push('模式或手別無效。')
  if(!['in','cm'].includes(d.length_unit)||!['mph','kmh'].includes(d.speed_unit)||!['ft','cm'].includes(d.extension_unit)||!['savant','statcast_axis'].includes(d.spin_convention)||!['equal','explicit'].includes(d.usage_mode))errors.push('單位或輸入格式無效。')
  if(!Array.isArray(d.pitches)||d.pitches.length<1||d.pitches.length>8)return [...errors,'請保留1–8種球路。']
  if(new Set(d.pitches.map(p=>p.pitch_type)).size!==d.pitches.length)errors.push('球種不可重複。')
  let usage=0
  for(const p of d.pitches){
    const label=p.pitch_type||'球路'
    if(!Object.hasOwn(manualPitchNames,p.pitch_type))errors.push(`${label}：球種無效。`)
    if(!finite(p.hb)||!finite(p.ivb)||Math.abs(toInches(p.hb,d.length_unit))>60+1e-8||Math.abs(toInches(p.ivb,d.length_unit))>60+1e-8)errors.push(`${label}：HB／IVB需在±60英寸以內。`)
    const mph=finite(p.velocity)?p.velocity/(d.speed_unit==='kmh'?1.609344:1):NaN
    if(!finite(mph)||mph<20-1e-8||mph>120+1e-8)errors.push(`${label}：球速需在20–120 mph以內。`)
    for(const [key,min,max] of [['rpm',0,6000],['spin_direction',-720,720],['direction_deviation',0,180],['arm_angle',-90,180]] as const){const v=p[key];if(v!==null&&(!finite(v)||v<min||v>max))errors.push(`${label}：${key}超過輸入範圍。`)}
    if(p.extension!==null&&(!finite(p.extension)||p.extension<0||p.extension/(d.extension_unit==='cm'?30.48:1)>12+1e-8))errors.push(`${label}：Extension需在0–12 ft以內。`)
    const keys=d.feature_set==='spin'?['rpm','spin_direction','direction_deviation']:d.feature_set==='pose'?['arm_angle','extension']:d.feature_set==='spin_pose'?['rpm','spin_direction','direction_deviation','arm_angle','extension']:[]
    for(const key of keys)if(!finite(p[key as keyof ManualPitch]))errors.push(`${label}：此模式缺少 ${key}。`)
    if(d.usage_mode==='explicit'){if(!finite(p.usage_pct)||p.usage_pct<=0||p.usage_pct>100)errors.push(`${label}：使用比例必須大於0且不超過100%。`);else usage+=p.usage_pct}
    else if(p.usage_pct!==null)errors.push('等權模式不可夾帶個別使用比例。')
  }
  if(d.usage_mode==='explicit'&&Math.abs(usage-100)>1e-6)errors.push(`使用比例合計須為100%，目前為${usage.toFixed(4)}%。`)
  return [...new Set(errors)]
}
export function manualRequest(d:ManualDraft):ManualRequest{const errors=manualErrors(d);if(errors.length)throw new Error(errors.join(' '));return JSON.parse(JSON.stringify(d)) as ManualRequest}
export function parseManualQuery(q:Record<string,unknown>){
  const year=Number(q.year),fallback=defaultManualDraft([2021,2022,2023,2024,2025,2026].includes(year)?year:2026)
  let draft=fallback,error=''
  if(q.manual!==undefined){try{
    if(typeof q.manual!=='string'||q.manual.length>12000)throw Error()
    const raw=JSON.parse(q.manual)
    if(!raw||!Array.isArray(raw.pitches)||raw.pitches.length>8||Object.keys(raw).some(k=>!Object.hasOwn(fallback,k)))throw Error()
    const pitches=raw.pitches.map((p:ManualPitch)=>{const empty=freshManualPitch(p.pitch_type);if(Object.keys(p).some(k=>!Object.hasOwn(empty,k)))throw Error();return {...empty,...p}})
    draft={...fallback,...raw,pitches};if(manualErrors(draft).length)throw Error()
  }catch{draft=fallback;error='分享設定無效或不完整；請按重設後再操作。'}}
  const candidate=Number(q.candidate_id)
  const view:ManualView={candidateId:Number.isSafeInteger(candidate)&&candidate>0?candidate:null,selectedPitch:typeof q.pitch==='string'?q.pitch:draft.pitches[0]!.pitch_type,
    team:String(q.team||'All').slice(0,16),role:['All','SP','RP','Mixed'].includes(String(q.role))?String(q.role):'All',search:String(q.search||'').slice(0,100),topN:[5,10,15,20,25,30].includes(Number(q.top_n))?Number(q.top_n):10}
  if(!draft.pitches.some(p=>p.pitch_type===view.selectedPitch))view.selectedPitch=draft.pitches[0]!.pitch_type
  return {draft,view,error}
}
export function manualShareQuery(draft:ManualDraft,view:ManualView){return{year:String(draft.year),manual:JSON.stringify(draft),candidate_id:view.candidateId?String(view.candidateId):undefined,pitch:view.selectedPitch,team:view.team,role:view.role,search:view.search||undefined,top_n:String(view.topN)}}
export function changeManualUnits(d:ManualDraft,key:'length_unit'|'speed_unit'|'extension_unit'|'spin_convention',unit:string){
  const old=d[key];if(old===unit)return
  if(key==='length_unit'&&['in','cm'].includes(unit)){for(const p of d.pitches)for(const f of ['hb','ivb'] as const)if(finite(p[f]))p[f]=fromInches(toInches(p[f],d.length_unit),unit as 'in'|'cm');d.length_unit=unit as 'in'|'cm'}
  if(key==='speed_unit'&&['mph','kmh'].includes(unit)){for(const p of d.pitches)if(finite(p.velocity))p.velocity=unit==='kmh'?p.velocity*1.609344:p.velocity/1.609344;d.speed_unit=unit as 'mph'|'kmh'}
  if(key==='extension_unit'&&['ft','cm'].includes(unit)){for(const p of d.pitches)if(finite(p.extension))p.extension=unit==='cm'?p.extension*30.48:p.extension/30.48;d.extension_unit=unit as 'ft'|'cm'}
  if(key==='spin_convention'&&['savant','statcast_axis'].includes(unit)){for(const p of d.pitches)if(finite(p.spin_direction))p.spin_direction=(p.spin_direction+(unit==='statcast_axis'?180:-180)+720)%360;d.spin_convention=unit as 'savant'|'statcast_axis'}
}
// xMidYMid meet mapping, shared by pointer handlers and source-only numerical tests.
export function manualPointer(clientX:number,clientY:number,rect:{left:number;top:number;width:number;height:number},extent:number){
  const scale=Math.min(rect.width/600,rect.height/430);if(!(scale>0))return null
  const x=(clientX-rect.left-(rect.width-600*scale)/2)/scale,y=(clientY-rect.top-(rect.height-430*scale)/2)/scale
  return {hb:Math.max(-60,Math.min(60,(x-65)/500*2*extent-extent)),ivb:Math.max(-60,Math.min(60,(365-y)/340*2*extent-extent))}
}
