import type { InteriorKit } from './amenities'
import { parkBench, finishes } from './furniture'

const steel=finishes.steel.color, sand='#e3c99c', pine='#134743', amber='#edb961'
type Kit = InteriorKit & {ball:InteriorKit['box']}
export function buildCourt({box,round,fixed,solid,lit,plaque,ball}:Kit,simple:boolean) {
  fixed('#b7ac99',0,-.12,0,16,.24,16)
  for(let i=-7;i<=7;i++) {
    box('#948b7c',i,.001,0,.016,.002,16)
    box('#948b7c',0,.001,i,16,.002,.016)
  }
  // Brick clubhouse facade, privacy slats, planted border and skyline.
  fixed('#8a5040',0,2.5,8.12,16,5,.24)
  fixed(steel,0,.78,-8.09,16,1.56,.18)
  box(pine,0,1.53,-8,16,.16,.23)
  for (let i=-10;i<=10;i++) {
    const h=2+Math.sin(i*7.3)
    box('#617882',i*2,h/2,-18-Math.cos(i),2.1,h+1,3)
    if(!simple) for(const dx of [-.55,0,.55]) lit('#f5d694',i*2+dx,h,-16.45-Math.cos(i),.25,.32,.06)
  }
  for(const s of [-1,1]) {
    fixed(pine,8.1*s,1,0,.2,2,16)
    for(let i=-19;i<=19;i++) box('#94633d',s*7.97,1.52,i*.4,.12,2.8,.27)
    fixed('#45615b',s*4,.32,-7.1,7.76,.64,1.22)
    for(let i=0;i<10;i++) {
      const x=s*(.55+i*.76), h=1.2+.23*(i%3)
      round('#594332',x,.95,-7.1,.1,1.4,.1)
      ball(i%2?'#397054':'#527b46',x,h,-7.1,1.22,1.48,1.14)
      if(i%3===1) ball('#376649',x,h+1,-7.1,1.64,1.53,1.46)
    }
    box(steel,s*.62,1.41,7.89,1.235,2.82,.2)
    box(finishes.glass.color,s*.62,1.64,7.77,1.06,2,.06)
    box(amber,s*.17,1.19,7.7,.066,.59,.07)
    for(const x of [2.75,5.75]) {
      box(steel,s*x,2,7.92,2.48,2.24,.14)
      box('#52717b',s*x,2,7.82,2.27,2.04,.08)
      box(sand,s*x,2,7.74,.065,2.05,.06)
      lit('#ffe7b7',s*x,2.94,7.73,2.15,.08,.07)
    }
    for(const z of [-4.85,-1.15]) fixed(steel,-5+s*1.92,1.58,z,.14,3.16,.14)
    box(sand,-5+s*1.92,3.16,-3,.2,.22,4.3)
  }
  fixed(pine,-5,3.31,-3,4.5,.14,4.4)
  for(let i=-6;i<=6;i++) box('#94633d',-5+i*.34,3.15,-3,.12,.15,4.32)
  lit('#ffedc5',-5,3.04,-3,.14,.05,2.64)
  parkBench({box,solid},-5,-3,-1,simple)
  fixed(pine,-4,.55,0,.78,1.1,.55)
  box(steel,-4,.9,.285,.56,.3,.08)
  round('#86bccc',-4,1.37,0,.39,.54,.39)
  round(sand,-4,1.67,0,.4,.06,.4)
  plaque('WATER','飲水站',pine,-4,1.96,0,1.46,.36)
  // The ash receptacle sits in a separate, marked bay.
  box('#806956',4,.006,-3,4,.008,4)
  for(const s of [-1,1]) {
    box(amber,4+s*1.96,.014,-3,.05,.008,4)
    box(amber,4,.014,-3+s*1.96,4,.008,.05)
  }
  round(steel,4,.42,-3.65,.32,.84,.32)
  round('#abb6ac',4,.866,-3.65,.42,.086,.42)
  round('#393831',4,.915,-3.65,.32,.015,.32)
  solid(4,.46,-3.65,.42,.92,.42)
  fixed(steel,4,1,-4.85,.09,2,.09)
  plaque('SMOKING AREA','指定吸菸區','#654332',4,2,-4.78,2.31,.56)
}

export function buildStereo({box,fixed,disc,lit,plaque}:InteriorKit,x:number,z:number) {
  const at=z-1.35
  fixed('#73472e',x,.46,at,2.64,.92,.72)
  box(steel,x,.99,at,2.7,.14,.76)
  for(const s of [-1,1]) {
    box('#293734',x+s*.97,1.47,at,.64,.82,.55)
    for(const [h,r] of [[1.32,.42],[1.72,.18]]) {
      disc('#121b22',x+s*.97,h,at+.29,r,r,.055)
      disc('#b48c54',x+s*.97,h,at+.33,r*.32,r*.32,.04)
    }
    disc(sand,x+s*.46,1.23,at+.28,.13,.13,.06)
  }
  box('#202729',x,1.24,at,1.21,.36,.5)
  lit('#86efd4',x,1.26,at+.26,.57,.08,.026)
  plaque('CLUB RADIO','休息室音響',pine,x,1.65,at+.24,1.18,.31)
}
