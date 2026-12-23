import type { InteriorKit } from './amenities'

// Local metres, origin on the floor. Mirror x by side for the bench and rack.
export const finishes = {
  oak:     { color:'#926748', roughness:.68, metalness:0 },
  steel:   { color:'#243536', roughness:.63, metalness:.52 },
  glass:   { color:'#91afba', roughness:.21, metalness:.18 },
  fabric:  { color:'#244d4e', roughness:.94, metalness:0 },
  leather: { color:'#895137', roughness:.56, metalness:0 }
} as const
export const signage = { width:512, height:128, lettering:'#fff7e6', trim:'#f1b954', marker:'#ffd477' } as const
export const furniture = {
  bench: { id:'park-bench-v1', size:[.55,.94,2.35], solid:[.55,.92,2.35], front:'-X',
    seat:[-.25,.487,0], hand:[-.22,.487,.27], feet:[-.73,0,0], finishes:['oak','steel'] },
  desk: { id:'office-desk-v1', size:[3.18,.825,1.054], solid:[3.04,.818,.95], front:'+Z',
    seat:[0,.51,-1.44], hand:[0,.825,-.34], feet:[0,0,-.94], finishes:['oak','steel','leather','fabric'] },
  rack: { id:'catcher-rack-v1', size:[1.24,2.58,5.18], solid:[.85,2.58,5.18], front:'-X',
    seat:null, hand:[-.64,1.34,0], feet:[-1.24,0,0], finishes:['steel','oak','leather','fabric'] }
} as const

type Kit = Pick<InteriorKit,'box'|'solid'>
export function parkBench({box,solid}:Kit,x:number,z:number,side:number,simple=false) {
  const [w,h,d]=furniture.bench.solid
  solid(x,h/2,z,w,h,d)
  for (const dz of [-.85,.85]) {
    box(finishes.steel.color,x,.21,z+dz,.48,.42,.08)
    box(finishes.steel.color,x+side*.23,.61,z+dz,.06,.61,.08)
  }
  if (simple) {
    box('#b97137',x,.455,z,.55,.064,d)
    box('#a55c2d',x+side*.215,.735,z,.065,.4,d)
    return
  }
  for (let j=0;j<4;j++) {
    box('#b97137',x-.21+j*.14,.455,z,.125,.064,d)
    box('#a55c2d',x+side*.215,.58+j*.105,z,.065,.09,d)
  }
}

export function officeDesk({box,solid}:Kit, x:number,z:number, mat:string, wood?:InteriorKit['solid']) {
  const [w,h,d]=furniture.desk.solid
  solid(x,h/2,z,w,h,d)
  if (wood) wood(x,.434,z+.14,2.98,.676,.5)
  else box('#604433',x,.434,z+.14,2.98,.676,.5)
  for(const dx of [-1.35,1.35]) box('#142835',x+dx,.36,z,.24,.72,.9)
  box('#d2a362',x,.735,z,3.14,.03,1.027)
  box(finishes.oak.color,x,.786,z,3.18,.078,1.054)
  box(mat,x,.83,z-.1,.91,.01,.49)
}

export function catcherRack({box,round,tint,solid}:Pick<InteriorKit,'box'|'round'|'tint'|'solid'>,
  rack:number,s:number,pad?:InteriorKit['box']) {
  const [w,h,d]=furniture.rack.solid
  solid(rack,h/2,0,w,h,d)
  box(finishes.steel.color,rack,h/2,0,w,h,d)
  for(const dz of [-1.7,0,1.7]) {
    box('#78593d',rack-s*.45,1.3,dz,.07,2.25,1.56)
    box('#855335',rack-s*.55,.58,dz,.44,.085,1.56)
    if(!pad) {
      box(finishes.leather.color,rack-s*.64,.83,dz,.31,.44,.5)
      box(tint,rack-s*.56,1.6,dz,.16,.64,.61)
      continue
    }
    pad(finishes.leather.color,rack-s*.64,.83,dz,.31,.44,.5)
    for(let i=-2;i<=2;i++) round('#985b33',rack-s*.66,1.04-i*i*.013,dz+i*.092,.091,.24,.09)
    for(let i=0;i<5;i++) box(finishes.fabric.color,rack-s*.56,1.34+i*.13,dz,.16,.115,.4+i*.063)
    pad(tint,rack-s*.61,2.1,dz,.35,.36,.36)
    for(const y of [2,2.08,2.16]) box('#f0dfbf',rack-s*.8,y,dz,.032,.018,.35)
  }
}
