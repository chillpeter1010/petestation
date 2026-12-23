// Kept outside Replay3DInput so changing the look never seeks or reframes a pitch.
export type ArtCost={submitMs:number;calls:number;triangles:number;pixelRatio:number}
export type ReplayArt = {
  lighting:'original'|'day'|'night'
  pixelCap:1|1.25|1.5
  players:boolean
  uniform:boolean
  gear:boolean
  field:boolean
  shadows:'off'|'low'|'high'
}

export const originalArt:Readonly<ReplayArt>={lighting:'original',pixelCap:1.5,players:false,uniform:false,gear:false,field:false,shadows:'off'}
export const dayArt:Readonly<ReplayArt>={lighting:'day',pixelCap:1.5,players:true,uniform:true,gear:true,field:true,shadows:'high'}
export const qualityOptions=['精簡','標準','精細'] as const
export type Quality=typeof qualityOptions[number]
export function qualityArt(quality:Quality,lighting:ReplayArt['lighting']):ReplayArt{
  if(quality==='精簡')return {...originalArt,lighting,pixelCap:1}
  if(quality==='標準')return {...dayArt,lighting,pixelCap:1.25,players:false,shadows:'low'}
  return {...dayArt,lighting}
}
export function artQuality(settings:ReplayArt){
  return qualityOptions.find(q=>{
    const preset=qualityArt(q,settings.lighting)
    return (Object.keys(preset) as (keyof ReplayArt)[]).every(k=>settings[k]===preset[k])
  })??'自訂'
}

export function artPreset(settings:ReplayArt){
  const {lighting,pixelCap,players,uniform,gear,field,shadows}=settings
  if(lighting!=='original' && artQuality(settings)==='精細')return lighting
  if(lighting==='original' && pixelCap===1.5 && !players && !uniform && !gear && !field && shadows==='off')return 'original'
  return 'custom'
}
