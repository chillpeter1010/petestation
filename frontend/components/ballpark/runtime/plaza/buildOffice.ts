import { officeDesk } from './furniture'
import * as T from 'three'
import { pattern, randomStream } from './surfaces'
import { deskArt, galleryPrint, ballparkPrint, walnutFinish } from './officeArt'
import { partitions, officeWalls } from './roomDividers'
import type { InteriorKit } from './amenities'
import type { PlazaSolid } from './plazaPhysics'

const oak='#926748', walnut='#604433', ink='#142835', brass='#d2a362', linen='#e9dfc7'
const petrol='#244d4e', leather='#895137', sides=[-1,1]
const ceiling=3.65

export function buildOffice(group:T.Group, solids:PlazaSolid[], kit:InteriorKit & {ball:InteriorKit['box']},
  panel:(map:T.Texture,x:number,y:number,z:number,w:number,h:number,angle?:number)=>T.Mesh,
  label:(title:string,tint:string,sub?:string)=>T.Texture, simple=false) {
  const {box,lit,fixed,round,solid}=kit
  const walnutMap=walnutFinish()
  const woodMaterial=new T.MeshStandardMaterial({map:walnutMap,roughness:.68})
  const woodGeometry=new T.BoxGeometry()
  function wood(x:number,y:number,z:number,w:number,h:number,d:number) {
    const obj=new T.Mesh(woodGeometry,woodMaterial)
    obj.position.set(x,y,z)
    obj.scale.set(w,h,d)
    group.add(obj)
  }
  // Set the flooring flush with the underlying room floor. Draw the joints as part of the material.
  const floor=pattern(1024,1024,c=>{
    const rand=randomStream(88)
    for(let x=0;x<1024;x+=32) {
      for(let y=-256+Math.floor(rand()*256);y<1024;y+=256) {
        c.fillStyle=['#8c6950','#845c44','#926b50','#78553f'][Math.floor(rand()*4)]
        c.fillRect(x,y,32,256)
        c.fillStyle='#1c121240';c.fillRect(x,y,1,256);c.fillRect(x,y,32,1)
        for(let i=0;i<34;i++) {
          c.fillStyle=i%2?'#efcf9a1c':'#341c121c'
          c.fillRect(x+rand()*32,y+rand()*110,1,rand()*140)
        }
      }
    }
  })
  floor.repeat.set(4,3)
  panel(floor,0,.002,0,24,20).rotation.x=-Math.PI/2
  fixed('#e1d8bf',0,ceiling+.1,0,24,.2,20)
  function rug(x:number,z:number,w:number,d:number,color:string) {
    box(color,x,.009,z,w,.009,d)
    for(const s of sides) {
      box('#ab926b',x+s*(w/2-.11),.016,z,.021,.004,d-.2)
      box('#ab926b',x,.016,z+s*(d/2-.11),w-.2,.004,.021)
    }
  }
  rug(0,.05,3.96,19.25,'#1e3a45')
  const contact=pattern(128,128,c=>{
    const g=c.createRadialGradient(64,64,5,64,64,64)
    g.addColorStop(0,'#140d06ab');g.addColorStop(.7,'#130c0645');g.addColorStop(1,'#140c0500')
    c.fillStyle=g;c.fillRect(0,0,128,128)
  })
  function shadow(x:number,z:number,w:number,d:number) {
    const obj=panel(contact,x,.022,z,w,d)
    obj.rotation.x=-Math.PI/2
    const mat=obj.material as T.MeshBasicMaterial
    mat.transparent=true
    mat.alphaTest=0
    mat.depthWrite=false
  }
  function light(x:number,z:number,w:number) {
    box(ink,x,ceiling-.056,z,w+.1,.1,.37)
    lit('#ffefd2',x,ceiling-.116,z,w,.036,.26)
  }
  for(const s of sides) {
    fixed('#d9cdb6',s*12.12,ceiling/2,0,.24,ceiling,20)
    fixed('#dbd3c1',0,ceiling/2,s*10.12,24,ceiling,.24)
    for (const y of [.09,3.52]) {
      box(ink,s*11.96,y,0,.09,.18,20)
      box(ink,0,y,s*9.96,24,.18,.09)
    }
    for(const z of [-7.8,-4.95,-2.1,3.02,5.28,8.25]) {
      const wid=z<0?2.48:1.94
      box(ink,s*11.92,2.1,z,.12,2.04,wid)
      lit('#a9c6cf',s*11.84,2.1,z,.038,1.88,wid-.14)
      for(let j=0;j<8;j++) box('#dad7c5',s*11.78,2.99-.135*j,z,.064,.048,wid-.1)
      box(ink,s*11.74,2.08,z,.05,1.95,.055)
      box(oak,s*11.78,1.05,z,.37,.076,wid+.08)
    }
    for(const z of [-8.13,-3.28,.4,3.95,8.39]) light(s*7,z,3.34)
    for(const z of [-7,-3.5,.4,4,8.4]) light(s*1.22,z,1.33)
    const lamp=new T.PointLight(s<0?0xffdfb3:0xffce8e,8,6,2)
    lamp.position.set(s*6.6,3.2,-5.6)
    group.add(lamp)
  }
  partitions(group,solids,kit,officeWalls,ceiling,walnutMap,(en,zh,x,z,angle)=>{
    panel(label(en,ink,zh),x,3.04,z,1.99,.58,angle)
  })

  function framed(map:T.Texture,x:number,y:number,z:number,w:number,h:number) {
    box(walnut,x,y,z,w+.115,h+.115,.088)
    box(brass,x,y,z+.049,w+.062,h+.062,.02)
    box(linen,x,y,z+.065,w,h,.021)
    panel(map,x,y,z+.08,w-.065,h-.065)
  }
  const day=ballparkPrint(false)
  const diamond=deskArt('field')
  const ledger=deskArt('ledger')
  // Back wall seen through the central gallery.
  wood(0,1.76,-9.91,4.35,3.42,.12)
  framed(day,0,1.84,-9.77,2.74,1.84)
  panel(label('DaPeter',ink,'BASEBALL OPERATIONS'),0,3.03,-9.74,2.44,.54)
  for(const s of sides) {
    for(let j=0;j<9;j++) box(oak,s*(1.58+j*.074),1.74,-9.75,.042,3.43,.076)
    panel(label(s<0?'01   /   MANAGER':'02   /   GENERAL MANAGER',ink,s<0?'←   總教練室':'總管室   →'),
      s*3.55,1.66,-.866,1.75,.445)
    panel(label(s<0?'03   /   BRIEFING':'04   /   ANALYTICS',ink,s<0?'會議室   ↖':'↗   分析室'),
      s*3.52,1.78,6.58,1.64,.418)
    for(const z of [-7.75,-4.08]) {
      const x=s*2.09
      box(brass,x,1.69,z,.063,1.19,1.72)
      panel(galleryPrint(s>0,z<-5),x-s*.046,1.69,z,1.64,1.12,-s*Math.PI/2)
    }
  }
  function plant(x:number,z:number) {
    shadow(x,z,1.05,1.05)
    solid(x,.46,z,.52,.92,.52)
    round('#cbbda0',x,.285,z,.5,.57,.5)
    round('#382f26',x,.574,z,.46,.018,.46)
    for(let i=0;i<9;i++) {
      const theta=2.4*i
      for(let j=0;j<3;j++){
        const r=.06+j*.066
        kit.ball(['#38745b','#507c56','#2b5946'][i%3],x+Math.sin(theta)*r,.69+j*.17+(i%4)*.054,z+Math.cos(theta)*r,.11,.42,.19,theta)
      }
    }
  }
  function chair(x:number,z:number,facing:number,color:string) {
    shadow(x,z,1.04,.96)
    solid(x,.54,z,.68,1.08,.65)
    round(ink,x,.23,z,.084,.43,.084)
    for(const s of sides) {
      box(ink,x,.06,z,.63,.056,.06,s*.78)
      box(ink,x+s*.305,.55,z,.044,.29,.46)
      box(color,x+s*.305,.705,z,.066,.047,.47)
    }
    box(color,x,.453,z,.6,.115,.56)
    box(color,x,.817,z-facing*.28,.59,.703,.1)
    box(ink,x,.817,z-facing*.345,.47,.57,.04)
  }
  function computer(x:number,z:number,art:T.Texture,face=1) {
    box(ink,x,.846,z,.37,.036,.22)
    box('#48525a',x,1,z,.09,.29,.085)
    box(ink,x,1.197,z,.84,.51,.061)
    panel(art,x,1.2,z+face*.033,.787,.456,face>0?0:Math.PI)
    box('#343940',x,.843,z+face*.28,.5,.037,.16)
    for(let i=0;i<4;i++) box('#afb4ad',x,.865,z+face*(.224+i*.036),.456,.009,.012)
    kit.ball(ink,x+face*.339,.862,z+face*.28,.071,.048,.111)
  }
  function cabinet(x:number,z:number,w:number,caption:string,subtitle:string) {
    solid(x,.53,z,w,1.06,.58)
    wood(x,.515,z,w,1.03,.57)
    box(walnut,x,1.04,z,w+.08,.062,.64)
    const drawer=new T.Group()
    group.add(drawer)
    function piece(color:string,y:number,offset:number,width:number,h:number,d:number) {
      const part=new T.Mesh(woodGeometry,new T.MeshStandardMaterial({color}))
      part.scale.set(width,h,d)
      part.position.set(0,y,offset)
      drawer.add(part)
    }
    const width=w/3-.044
    piece('#795039',.84,0,width,.284,.035)
    piece(brass,.871,.032,.16,.028,.035)
    piece(walnut,.736,-.17,width-.02,.055,.34)
    piece(linen,.812,-.17,width-.10,.107,.264)
    piece(petrol,.872,-.164,width-.094,.018,.255)
    const travel=.34
    function place(amount:number) { drawer.position.set(x,0,z+.288+travel*amount) }
    place(0)
    solids.push({x:-x,y:.84,z:-z-.303,w:width,h:.284,d:.068,round:false,
      fixture:{key:caption==='TRANSACTIONS'?'gm-trades':'gm-contracts',open:false,progress:0,travel,place}})
    for(const i of [-1,0,1]) for(let j=0;j<3;j++) {
      if (!i && j===2) continue
      box('#795039',x+i*w/3,.22+j*.31,z+.288,w/3-.044,.284,.035)
      box(brass,x+i*w/3,.251+j*.31,z+.32,.16,.028,.035)
    }
    box(ink,x,1.19,z+.14,.98,.26,.06)
    panel(label(caption,ink,subtitle),x,1.19,z+.173,.95,.245)
    for(let i=0;i<5;i++) box([ink,brass,petrol][i%3],x+.69+i*.071,1.255,z,.063,.369,.226)
  }

  // Executive suites. Desks face the visitor, staff sit on the far side.
  for(const s of sides) {
    const x=s*6.6
    const coach=s<0
    const color=coach?petrol:leather
    rug(x,-5.7,5.8,4.54,coach?'#285052':'#514140')
    shadow(x,-5.45,4.5,2.55)
    officeDesk(kit,x,-5.45,color,simple?undefined:wood)
    computer(x+.84,-5.41,coach?diamond:ledger,-1)
    box(ink,x,.946,-5.029,1.16,.236,.052)
    panel(label(coach?'MANAGER':'GENERAL MANAGER',ink,coach?'總教練':'總管'),x,.944,-4.998,1.14,.231)
    for(let j=0;j<3;j++) box(j===2?linen:petrol,x-.71,.843+j*.024,-5.52,.35,.02,.44,j*.056)
    round(brass,x-1.24,.85,-5.43,.235,.044,.235)
    round(brass,x-1.24,1.08,-5.43,.034,.44,.034)
    round('#d7b37c',x-1.24,1.35,-5.43,.39,.226,.39)
    lit('#ffde92',x-1.24,1.225,-5.43,.21,.023,.216)
    chair(x,-6.89,1,ink)
    solid(x,.42,-6.33,.66,.84,.61)
    for(const side of sides) chair(x+side*1.24,-3.74,-1,color)
    plant(s*11.12,-2.07)
    // Inset shelves with books and trophy.
    const bx=s*6.67
    fixed(walnut,bx,1.19,-9.64,2.34,2.38,.58)
    for(let j=0;j<3;j++){
      box(ink,bx,.48+j*.68,-9.34,2.14,.58,.03)
      box(oak,bx,.174+j*.68,-9.22,2.25,.065,.32)
      for(let i=0;i<6;i++) {
        const h=.325+.047*((i+j)%4)
        box([petrol,leather,linen,ink][(i+j)%4],bx-.89+i*.102,.21+j*.68+h/2,-9.22,.093,h,.24)
        box(brass,bx-.89+i*.102,.304+j*.68,-9.092,.08,.018,.012)
      }
      if(j!==2) kit.ball(linen,bx+.64,.315+j*.68,-9.21,.208,.208,.208)
    }
    round(brass,bx+.43,1.73,-9.22,.091,.338,.091)
    round(brass,bx+.43,1.93,-9.22,.32,.21,.32)
    round(ink,bx+.43,1.61,-9.22,.349,.087,.349)
  }
  framed(deskArt('rotation'),-9.55,1.65,-9.89,2.55,1.55)
  framed(deskArt('lineup'),-3.95,1.65,-9.89,2.54,1.55)
  cabinet(3.95,-9.51,2.54,'TRANSACTIONS','交易紀錄')
  cabinet(10.23,-5.68,2.58,'CONTRACTS','合約與薪資')
  // Identical wall art for everyone. Only the station catalogue knows who can interact.
  framed(ballparkPrint(true),9.45,1.66,-9.89,.9,.6)
  box(brass,9.45,2.184,-9.788,.584,.058,.151)
  lit('#ffdea5',9.45,2.146,-9.77,.52,.018,.12)

  // Meeting room, presentation wall and a clear spot in front of the table.
  framed(deskArt('relief'),-7,1.81,2.018,2.77,1.53)
  shadow(-7,4.98,6,2.81)
  solid(-7,.415,4.98,4.4,.83,1.15)
  for(const x of [-8.5,-5.5]) box(ink,x,.38,4.98,.26,.76,.86)
  box(oak,-7,.786,4.98,4.43,.088,1.18)
  box(ink,-7,.84,4.98,2.47,.027,.2)
  for(const x of [-8.54,-7,-5.46]) {
    chair(x,5.94,-1,petrol)
    if (x!==-7) chair(x,4.03,1,petrol)
    box(linen,x,.842,5.29,.36,.012,.26,.12)
  }
  // Analysis room with a shared monitor rail.
  fixed(ink,7,.39,2.99,5.9,.78,.84)
  box(oak,7,.79,2.99,6,.07,.92)
  for(const i of [-1,0,1]) {
    computer(7+i*1.92,2.92,i===0?ledger:diamond)
    if(i) chair(7+i*1.92,4.05,-1,ink)
  }
  panel(label('PAYROLL',ink,'薪資分析'),7,.57,3.422,1.1,.29)
  for(const s of sides) {
    // Reception counter on the left. A low waiting bench on the right.
    if(s<0) {
      fixed(walnut,-6,.51,7.84,3.5,1.02,.86)
      box(ink,-6,1.044,7.84,3.64,.063,.92)
      panel(label('DaPeter',ink,'球團辦公室'),-6,.61,8.285,1.76,.465)
      box(brass,-6,.181,8.285,3.48,.025,.036)
    } else {
      fixed(petrol,6,.24,7.21,3.52,.48,.985)
      box(petrol,6,.68,6.8,3.53,.72,.214)
      for(const dx of [-1,0,1]) box('#415e58',6+dx,.511,7.28,.967,.13,.761)
      framed(day,6,1.94,6.635,1.73,1.14)
    }
    plant(s*9.3,7.8)
  }
  box(ink,0,1.405,9.878,2.98,2.81,.148)
  for(const s of sides) {
    wood(s*.709,1.355,9.733,1.38,2.71,.12)
    box(brass,s*.151,1.2,9.62,.047,.48,.089)
  }
  panel(label('EXIT',petrol,'返回園區'),0,3.044,9.7,1.54,.436,Math.PI)
}
