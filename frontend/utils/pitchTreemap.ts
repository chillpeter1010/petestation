export type TreemapDimension = 'pitch'|'count'|'batted_direction'|'quality'
export const treemapPitchHand=(row:Record<string,unknown>)=>['R','L'].includes(String(row.p_throws))?String(row.p_throws):'Unknown'
export const filterTreemapHands=(rows:Record<string,unknown>[],hands:string[])=>hands.length===3&&['R','L','Unknown'].every(h=>hands.includes(h))?rows:rows.filter(row=>hands.includes(treemapPitchHand(row)))
export type PitchTile = {key:string;count:number;rate:number;x:number;y:number;width:number;height:number}
export const treemapDimensions: {key:TreemapDimension;label:string}[] = [{key:'pitch',label:'球種'},{key:'count',label:'Count 球數'},{key:'batted_direction',label:'擊球型態 × 方向'},{key:'quality',label:'擊球品質'}]
export const qualityLabels:Record<string,string> = {'1':'軟弱擊球 Weak','2':'打到上緣 Topped','3':'打到下緣 Under','4':'小飛球／扎實 Flare/Burner','5':'紮實擊球 Solid','6':'甜蜜點 Barrel'}
export function treemapLabel(key:string,dimension:TreemapDimension){
  if(key==='Unknown')return {pitch:'未知球種',count:'球數缺值',batted_direction:'型態／方向缺值',quality:'品質未追蹤'}[dimension]
  if(dimension==='count')return `${key}（壞球－好球）`
  if(dimension==='quality')return qualityLabels[key]||key
  if(dimension==='batted_direction'){const [type,direction]=key.split('|');return `${({ground_ball:'滾地球',fly_ball:'飛球',line_drive:'平飛球',popup:'內野高飛'} as Record<string,string>)[type!]||type} · ${({Pull:'拉打',Straight:'中間',Oppo:'反方向'} as Record<string,string>)[direction!]||direction}`}
  return key
}
export function treemapGroup(row:Record<string,unknown>,dimension:TreemapDimension):string|null {
  if(dimension==='pitch'){const value=row.pitch_name || row.pitch_type;return value && !['null','None','nan','-'].includes(String(value))?String(value):'Unknown'}
  if(dimension==='count')return /^[0-3]-[0-2]$/.test(String(row.count))?String(row.count):'Unknown'
  if(row.is_in_play!==true)return null
  if(dimension==='quality')return qualityLabels[String(row.launch_speed_angle)]?String(row.launch_speed_angle):'Unknown'
  return ['ground_ball','fly_ball','line_drive','popup'].includes(String(row.bb_type))&&['Pull','Straight','Oppo'].includes(String(row.batted_direction))?`${row.bb_type}|${row.batted_direction}`:'Unknown'
}
export function selectTreemapRows(rows:Record<string,unknown>[],dimension:TreemapDimension,key:string|null){return key===null?rows:rows.filter(row=>treemapGroup(row,dimension)===key)}

/** Binary treemap. All filtered pitches count, including missing coordinates/types. */
export function buildPitchTreemap(rows:Record<string,unknown>[],dimension:TreemapDimension='pitch'):PitchTile[] {
  const counts=new Map<string,number>()
  for(const row of rows){const key=treemapGroup(row,dimension);if(key!==null)counts.set(key,(counts.get(key)||0)+1)}
  const items=[...counts].map(([key,count])=>({key,count})).sort((a,b)=>b.count-a.count||a.key.localeCompare(b.key))
  const eligible=items.reduce((sum,item)=>sum+item.count,0)
  const tiles:PitchTile[]=[]
  function split(group:typeof items,x:number,y:number,width:number,height:number){
    const total=group.reduce((n,item)=>n+item.count,0)
    if(!total)return
    if(group.length===1){const item=group[0]!;tiles.push({...item,rate:item.count/eligible,x,y,width,height});return}
    let sum=0,best=Infinity,index=1,left=0
    for(let i=0;i<group.length-1;i++){sum+=group[i]!.count;const error=Math.abs(total/2-sum);if(error<best){best=error;index=i+1;left=sum}}
    const ratio=left/total
    if(width>=height){split(group.slice(0,index),x,y,width*ratio,height);split(group.slice(index),x+width*ratio,y,width*(1-ratio),height)}
    else{split(group.slice(0,index),x,y,width,height*ratio);split(group.slice(index),x,y+height*ratio,width,height*(1-ratio))}
  }
  split(items,0,0,1000,280)
  return tiles
}
