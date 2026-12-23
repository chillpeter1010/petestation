import { boardPlacement, bowlPoint, deckLift, fenceHeight, PARK_BOARD, PARK_WALL, type ReplayVenue } from './replayContract'

export type XYZ=[number,number,number]
export type Surface='看板'|'座席'|'屋頂'|'倉庫'|'陽台'|'池畔'|'水面'|'看台'
export type Block={center:XYZ;size:XYZ;yaw:number;color:number;surface?:Surface;detail?:boolean}
const {centreZ,radius}=PARK_WALL
export const concourse=[[71,3.4],[72,3.5],[80,7.5],[80,10],[78,10],[78,10.6],[88,16],[88,17]]
export const fascia=[[77.95,9.95],[77.95,10.62]]
export const canopy=[[87,16.7],[87,17],[80,17.6],[80,17.4]]

// Scenery is approximate. Only match verified snapshots, never display names.
export function feature(v?:ReplayVenue){
  if(v?.year!==2026 || !v.heights)return
  switch(v.venueId){
    case 2680:return 'warehouse'
    case 3:return 'monster'
    case 15:return 'pool'
  }
}
export function openDeck(v:ReplayVenue|undefined,c:number){
  const id=feature(v)
  return id==='warehouse' ? c>=-188 && c<=-144 : id==='pool' && c>=48 && c<=88
}

export function parkPoint(v:ReplayVenue|undefined,c:number,r:number=radius){
  const a=c*Math.PI/720
  const p=v?bowlPoint(v,c,r):{x:r*Math.sin(a),z:-r*Math.cos(a)}
  return {x:p.x,z:p.z+centreZ}
}

export function seatBlock(v:ReplayVenue|undefined,j:number,row:number,lift=deckLift(v,358-j*4)):Block|undefined{
  const upper=row>=9,r=(upper?78.6:72.4)+(row%9)*.88
  const y=(upper?10.95:3.85)+(row%9)*(upper?.59:.46)
  if(!v){
    const a=j*Math.PI/32
    return {center:[r*Math.sin(a),y,centreZ+r*Math.cos(a)],size:[2*r*Math.tan(Math.PI/64)-.78,.45,.92],yaw:a,color:0,surface:'座席'}
  }
  const c=358-j*4
  if(openDeck(v,c))return
  const a=parkPoint(v,c-2,r),b=parkPoint(v,c+2,r)
  return {center:[(a.x+b.x)/2,y+lift,(a.z+b.z)/2],
    size:[Math.max(.2,Math.hypot(b.x-a.x,b.z-a.z)-.15),.45,.92],
    yaw:Math.atan2(a.z-b.z,b.x-a.x),color:0,surface:'座席'}
}

export function boardBlock(v?:ReplayVenue):Block{
  const {y,z}=boardPlacement(v),{width,height,trim,thickness}=PARK_BOARD
  return {center:[0,y,z+.01],size:[width+2*trim,height+2*trim,thickness+.02],yaw:0,color:0,surface:'看板'}
}

// Local X follows the wall toward right field, positive depth points away from home.
export function landmarks(v?:ReplayVenue){
  const parts:Block[]=[]
  const id=feature(v)
  if(!id || !v)return parts
  function facade(left:number,right:number){
    const a=parkPoint(v,left),b=parkPoint(v,right)
    const length=Math.hypot(b.x-a.x,b.z-a.z)
    const co=(b.x-a.x)/length,si=(a.z-b.z)/length
    function box(x:number,y:number,d:number,w:number,h:number,depth:number,color:number,surface?:Surface,detail=false){
      // Keep the painted facade, plates and inning numerals within the
      // projecting wall cap instead of extending the fence into fair territory.
      if(id==='monster'){d*=.08;depth*=.08}
      parts.push({center:[a.x+x*co-d*si,y,a.z-x*si-d*co],size:[w,h,depth],yaw:Math.atan2(si,co),color,surface,detail})
    }
    return {box,length}
  }
  if(id==='warehouse'){
    const {box,length:w}=facade(-180,-144)
    const brick=0x974c36,iron=0x26353a,stone=0xe0b98d
    box(w/2,8,8.8,w,16,11,brick,'倉庫')
    box(w/2,16.15,8.8,w+.55,.3,11.55,0x3a4546,'屋頂')
    box(.08,8.25,1.54,.2,16.5,3.55,0xffcc33,'倉庫')
    for(const end of [.18,w-.18])box(end,8,3.15,.36,16,.34,0x71392c)
    for(let floor=0;floor<4;floor++){
      const y=2+floor*3.95
      box(w/2,y+1.66,3.16,w,.19,.4,stone)
      for(let col=0;col<8;col++){
        const x=(col+.5)*w/8
        box(x,y,3.17,1.38,2.2,.28,iron)
        box(x,y-.02,3,1.12,1.97,.1,(col+floor)%4===0?0xd89f57:0x47606a,undefined,true)
        box(x,y,2.92,.07,2,.1,iron,undefined,true)
        box(x,y+.26,2.92,1.2,.085,.1,iron,undefined,true)
        box(x,y+1.17,3,1.65,.16,.37,stone,undefined,true)
      }
      if(!floor)continue
      box(w/2,y-1.35,2.04,w-.75,.28,2.65,iron,'陽台')
      box(w/2,y-.29,.8,w-.8,.1,.1,stone,'陽台')
      for(let i=0;i<=20;i++)box(.43+i*(w-.86)/20,y-.82,.8,.065,1,.07,iron,undefined,true)
    }
    for(const d of [3.3,14.2])box(w/2,16.64,d,w,.66,.24,brick,'屋頂')
    for(let i=0;i<5;i++)box(w/2,16.45+i*.28,6+i*.88,w-2,.36,.85,0x425764,'座席')
  }else if(id==='monster'){
    const green=0x19533f,cream=0xf4e5bd
    // Follow individual chords right up to the measured high-wall break.
    for(let c=-180;c< -34;c+=2){
      const {box,length}=facade(c,c+2)
      const h=fenceHeight(v,c+1)
      box(length/2,h/2,-.022,length+.015,h,.044,green)
      box(length/2,h-.21,-.056,length+.015,.14,.065,cream)
      if(c%6===0)box(0,h/2,-.052,.055,h-.45,.055,0x376c51,undefined,true)
    }
    const {box,length}=facade(-173,-128)
    const x=length/2
    box(x,2.65,-.16,19,4.5,.12,0x113f33)
    for(const y of [.56,1.83,3.1,4.65])box(x,y,-.24,18.65,.06,.045,cream)
    for(let i=0;i<13;i++){
      const left=x-6.5+i*1.2
      box(left,2.6,-.24,.045,4.1,.045,cream)
      if(i===12)break
      for(const y of [1.2,2.46])box(left+.6,y,-.25,.9,.91,.04,0x102f28)
      // Fixed inning headings only. Blank slots never invent historical scores.
      const glyph=['010010010010010','111001111100111','111001111001111','101101111001001','111100111001111',
        '111100111101111','111001010010010','111101111101111','111101111001111','110101110101101','101101111101101','111100110100111'][i]
      for(let k=0;k<15;k++)if(glyph[k]==='1')box(left+.45+k%3*.15,4.2-Math.floor(k/3)*.16,-.3,.145,.15,.06,cream,undefined,true)
    }
    for(const y of [1.2,2.46])box(x-7.95,y,-.26,2.1,.26,.07,cream)
    const ladder=facade(-63,-59).box
    for(const xx of [.2,.77])ladder(xx,6.1,-.13,.06,10,.12,cream)
    for(let i=0;i<27;i++)ladder(.49,1.3+i*.36,-.14,.56,.04,.09,cream,undefined,true)
  }else{
    const {box,length:w}=facade(48,88)
    const x=w/2,stone=0xdcbf94,tile=0x247a88
    box(x,1.12,6.4,w,2.24,12.6,stone,'池畔')
    box(x,2.32,5.5,15,.16,7.4,tile,'池畔')
    box(x,2.46,5.5,14.5,.12,6.9,0x29c4d0,'水面')
    for(const d of [1.88,9.12])box(x,2.54,d,15.3,.23,.32,0xf5e6c5,'池畔')
    for(const side of [-1,1]){
      box(x+side*7.45,2.54,5.5,.36,.23,7.4,0xf5e6c5,'池畔')
      for(let i=0;i<3;i++)box(x+side*9,2.5,3+i*2.4,1.7,.52,1.15,0x864231,'池畔')
    }
    for(let i=0;i<30;i++)box(x+Math.sin(i*32)*6.2,2.525,5.5+Math.cos(i*5)*3,.3+i%4*.15,.008,.045,0x9cf3e9,undefined,true)
    for(let i=0;i<5;i++)box(x,2.52+i*.48,10+i*.83,w,.55,.9,0x286469,'座席')
    box(x,2.9,.35,w,.09,.09,0xf6e5cf,'池畔')
    for(let i=0;i<=18;i++)box(i*w/18,2.54,.35,.065,.7,.065,0x33434a,undefined,true)
  }
  return parts
}
