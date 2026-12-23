import type { Station } from './interiorPlan'

type Piece = (color:string, x:number, y:number, z:number, w:number, h:number, d:number, turn?:number) => void
export type InteriorKit = {
  box: Piece; lit: Piece; round: Piece; disc: Piece; fixed: Piece; tint: string; stations: Station[]
  solid(x:number, y:number, z:number, w:number, h:number, d:number): void
  plaque(title:string, subtitle:string, color:string, x:number, y:number, z:number, w:number, h:number): void
  marker(x:number, z:number): void
}

const steel = '#83949b', ink = '#101e2b', gold = '#efb951', ivory = '#ede3c6'
const sides = [-1, 1]

export function furnishTrainingLab({ box, lit, disc, fixed, solid, tint, stations, marker, plaque }: InteriorKit) {
  const mint = '#72e7c6'
  // Rubber tile floor, marked sprint strip and a clear cross aisle between the stations.
  for (let i=-11; i<=11; i++) box('#2d3941',i,.002,0,.014,.003,20)
  for (let i=-9; i<=9; i++) box('#2d3941',0,.002,i,24,.003,.014)
  box(tint,0,.006,1.2,3.4,.006,16.8)
  for (const side of sides) {
    box(ivory,side*1.62,.012,1.2,.044,.004,16.8)
    for (let i=-6;i<=9;i++) box(mint,side*1.45,.012,i,.28,.004,.046)
    for (const z of [-8.9,-2.5,3.8,9]) {
      box(ink,side*11.63,2.5,z,.32,5,.35)
      lit(mint,side*11.45,2.6,z,.025,3.9,.073)
    }
  }
  // Two lifting platforms, racks, plates, benches and open space in front of the benches.
  for (const x of [-7.6,7.6]) {
    box(ink,x,.009,6.3,5.2,.012,4.4)
    box('#ae8155',x,.018,6.3,2.1,.009,4.12)
    for (const s of sides) {
      box(steel,x+s*.83,1.18,7.2,.11,2.36,.14)
      box(steel,x+s*.83,.1,7.2,.16,.14,1.1)
      for (let j=0;j<3;j++) {
        const px=x+s*(1.04+j*.115), size=.68-j*.09
        disc([tint,ink,gold][j],px,1.46,7.03,.106,size,size)
        box(steel,px,1.46,7.03,.111,.12,.12)
      }
      box(steel,x,.27,5.93+s*.57,.58,.44,.1)
    }
    box(ink,x,2.3,7.2,1.74,.09,.1)
    box(steel,x,1.46,7.03,2.98,.052,.052)
    solid(x,1.18,7.23,3,2.36,1.13)
    fixed('#20333a',x,.5,5.93,.61,.16,1.48)
    solid(x,.22,5.93,.61,.44,1.48)
  }
  for (const { key, name, sign, center:[x,,z] } of stations) {
    if (key === 'return') continue
    marker(x,z)
    const hub = key === 'lab-directory', at = z-1.52, w = hub ? 4.9 : 3.3
    fixed(ink,x,.47,at,w,.94,.94)
    box(steel,x,.96,at,w+.08,.075,1)
    box(tint,x,.48,at+.48,w-.15,.73,.04)
    lit(mint,x,.82,at+.51,w-.25,.029,.03)
    fixed(ink,x,1.97,at-.23,w,1.99,.19)
    plaque(sign,name,tint,x,2.46,at-.12,w-.16,.78)
    box('#183943',x,1.55,at-.12,w-.16,.9,.023)
    // Schematic strike zone and a flight path, with no simulated research values.
    for (const j of [-1.5,-.5,.5,1.5]) {
      box(ivory,x-w*.28+j*.18,1.55,at-.09,.012,.66,.014)
      box(ivory,x-w*.28,1.55+j*.22,at-.09,.55,.012,.014)
    }
    for (let i=0;i<=16;i++) {
      const u=i/16
      lit(i===16 ? gold : mint,x+w*(.38-u*.66),1.8+.21*u-.6*u*u,at-.07,.058,.054,.022)
    }
    box(ink,x,1.02,at+.22,.72,.045,.28)
    for (let i=0;i<3;i++) box(steel,x,1.048,at+.15+i*.065,.62,.012,.036)
  }
}

export function furnishGameRoom({ box, lit, round, disc, ball, fixed, solid, tint, stations, marker, plaque }: InteriorKit & {ball: Piece}) {
  const aqua = '#5cd9dc', pink = '#f88ca4', wood = '#935333'
  for (const side of sides) {
    lit(side<0?aqua:pink,side*11.82,2.51,0,.06,.055,19.7)
    // Leave the centre aisle open from the entrance to the screen.
    const x = side*3.65
    box('#382a40',x,.013,-2.55,4.3,.012,4.6)
    fixed('#372439',x,.2,-1.68,3.63,.4,1.14)
    fixed(tint,x,.74,-1.2,3.63,.92,.27)
    for (let j=-1;j<=1;j++) {
      box('#935474',x+j*1.02,.49,-1.8,.99,.18,.85)
      box('#76435f',x+j*1.02,.87,-1.41,.99,.62,.24)
    }
    for (const s of sides) fixed(tint,x+s*1.68,.59,-1.73,.29,.43,1.03)
    fixed(ink,x,.21,-3.91,1.94,.42,.76)
    box(wood,x,.45,-3.91,2.04,.08,.84)
    round(ivory,x+.6,.59,-3.87,.15,.2,.15)
    round('#a74048',x+.6,.6,-3.87,.155,.11,.155)
    // Speaker towers framing the theatre wall.
    fixed(ink,side*4.35,1.32,-9, .88,2.64,.7)
    for (const y of [.63,1.43,2.17]) {
      disc('#445263',side*4.35,y,-8.65,.6,.58,.2)
      disc(ink,side*4.35,y,-8.58,.43,.44,.18)
    }
  }
  for (const {key, name, sign, center:[x,,z]} of stations) {
    if (key==='return') continue
    if (key!=='future-minigames') marker(x,z)
    if (key==='recommended-screen') {
      fixed(ink,x,1.58,z-2,7.35,2.94,.44)
      lit('#152740',x,1.61,z-1.76,7.12,2.61,.04)
      for (const s of sides) for (let j=0;j<4;j++) {
        lit(j===0 ? gold : aqua,x+s*(2.57+j*.22),1.6,z-1.72,.084,1.74-j*.34,.025)
      }
      plaque(sign,name,tint,x,1.67,z-1.7,4.76,1.28)
      lit(pink,x,.44,z-1.71,6.88,.038,.03)
    } else if (key==='video-library') {
      fixed(wood,x,1.28,z-1.55,3.78,2.56,.64)
      for (let j=0;j<4;j++) {
        box(ink,x,.36+j*.47,z-1.22,3.59,.42,.03)
        for (let i=0;i<27;i++) {
          const px=x+(i-13)*.129
          box([tint,ivory,ink,'#b65255','#237883'][(i+3*j)%5],px,.34+j*.47,z-1.16,.115,.37,.1)
          box(gold,px,.43+j*.47,z-1.098,.088,.024,.02)
        }
      }
      plaque(sign,name,ink,x,2.28,z-1.19,3.5,.53)
    } else if (key==='future-minigames') {
      for (const j of [-1,0,1]) {
        const px=x+j*1.22, color=[pink,gold,aqua][j+1]
        fixed(ink,px,1.02,z-1.55,1.08,2.04,.74)
        box('#273446',px,1.47,z-1.17,.88,.72,.035)
        for (const s of sides) lit(color,px+s*.49,1.47,z-1.15,.035,.99,.03)
        fixed(tint,px,.98,z-1.03,1.08,.16,.38)
        round(steel,px-.24,1.16,z-1.02,.038,.2,.038)
        ball(color,px-.24,1.28,z-1.02,.113,.108,.113)
        for (let i=0;i<3;i++) round(color,px+.1+i*.1,1.08,z-1.02,.082,.054,.082)
      }
      fixed(ink,x,2.37,z-1.55,3.69,.67,.74)
      plaque(sign,name,tint,x,2.37,z-1.16,3.59,.6)
    }
  }
  // Billiards and refreshments are scenery only.
  fixed(wood,-6,.85,5.6,3.54,.22,1.93)
  solid(-6,.37,5.6,3.4,.74,1.82)
  box('#17634f',-6,.97,5.6,3.29,.04,1.69)
  for (const s of sides) {
    for (const edge of sides) box(ink,-6+s*1.42,.37,5.6+edge*.69,.28,.74,.28)
    for (const j of [-1,0,1]) round(ink,-6+j*1.59,1,5.6+s*.8,.17,.035,.17)
  }
  ball(ivory,-6.84,1.042,5.6,.103,.103,.103)
  for (let j=0;j<4;j++) for (let i=0;i<=j;i++) {
    ball([gold,pink,ink,aqua][(i+j)%4],-5.54+j*.105,1.042,5.6+(i-j/2)*.119,.103,.103,.103)
  }
  for (const x of [6.5,8.15]) {
    const color=x===6.5?'#a44c4b':'#1e5968'
    fixed(color,x,1.25,8.85,1.58,2.5,1.01)
    plaque('DaPeter','',color,x,2.24,8.32,1.42,.36)
    box(ink,x,1.46,8.32,1.36,1.13,.07)
    for (let j=0;j<3;j++) {
      for (let i=-3;i<=3;i++) round([pink,gold,aqua][j],x+i*.17,1.13+j*.34,8.25,.126,.22,.11)
      lit(ivory,x,1+j*.34,8.22,1.25,.018,.035)
    }
    box(ink,x,.48,8.32,1,.32,.06)
  }
}
