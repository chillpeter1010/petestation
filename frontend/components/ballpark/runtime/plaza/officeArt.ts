import { pattern, randomStream } from './surfaces'

// Locally painted architectural finishes and illustrative diagrams. No player or statistical data.
export function walnutFinish() {
  return pattern(384,768,c=>{
    const rand=randomStream(1986)
    for(let i=0;i<8;i++) {
      const u=i*48
      const wash=c.createLinearGradient(u,0,u+48,0)
      wash.addColorStop(0,'#543322')
      wash.addColorStop(.1,'#83553a')
      wash.addColorStop(.9,i%3?'#71462f':'#935e40')
      wash.addColorStop(1,'#492d21')
      c.fillStyle=wash
      c.fillRect(u,0,48,768)
      for(let j=0;j<50;j++) {
        c.beginPath()
        const x=u+rand()*48,y=rand()*770
        c.strokeStyle=j%2?'#31160730':'#ffca8d26'
        c.moveTo(x,y)
        c.bezierCurveTo(x+3,y-130,x-4,y-180,x,y-450)
        c.stroke()
      }
    }
    c.fillStyle='#192832'
    c.fillRect(0,214,384,139)
    c.fillStyle='#d6af71'
    for(const y of [214,348]) c.fillRect(0,y,384,5)
    c.beginPath()
    c.moveTo(192,242); c.lineTo(233,283); c.lineTo(192,324); c.lineTo(151,283); c.closePath()
    c.strokeStyle='#f1d694'
    c.lineWidth=4
    c.stroke()
    c.fillRect(187,278,10,10)
  })
}

export function ballparkPrint(night:boolean) {
  return pattern(768,512,c=>{
    const rand=randomStream(1962)
    const sky=c.createLinearGradient(0,0,0,392)
    sky.addColorStop(0,night?'#08142a':'#406477')
    sky.addColorStop(.68,night?'#285371':'#efaa79')
    sky.addColorStop(1,'#f4c373')
    c.fillStyle=sky
    c.fillRect(0,0,768,512)
    if(night) for(let i=0;i<210;i++) {
      c.fillStyle=i%5?'#fff4caaa':'#fff6d9'
      c.fillRect(rand()*768,rand()*256,1+i%3,1+i%3)
    }
    c.fillStyle='#ffe7b0'
    c.beginPath();c.arc(522,134,night?36:67,0,Math.PI*2);c.fill()
    if(night) {
      c.strokeStyle='#ffe9ae'
      c.lineWidth=2
      c.beginPath();c.moveTo(122,155);c.lineTo(316,61);c.stroke()
      c.fillRect(119,153,6,6)
    }
    for(let i=0;i<49;i++) {
      const h=rand()*102
      c.fillStyle=i%2?'#1f3649':'#29455b'
      c.fillRect(i*16,330-h,19,h+6)
    }
    for(const s of [-1,1]) {
      c.fillStyle='#0b192c'
      c.fillRect(380+s*296,152,9,230)
      c.fillRect(332+s*296,127,104,42)
      c.fillStyle='#fff0bd'
      for(let j=0;j<3;j++) for(let i=0;i<8;i++) c.fillRect(338+s*296+i*12,133+j*11,8,8)
    }
    c.fillStyle='#101e30'
    c.beginPath();c.moveTo(0,212);c.quadraticCurveTo(384,391,768,212)
    c.lineTo(768,512);c.lineTo(0,512);c.fill()
    for(let i=0;i<620;i++) {
      const x=rand()*768
      c.fillStyle=i%3?'#6d8791':'#f6c378'
      c.fillRect(x,311-96*((x-384)/384)**2+rand()*57,4,2)
    }
    for(const [r,y,fill] of [[420,109,'#2b615c'],[203,71,'#d49153'],[132,46,'#417568']] as const) {
      c.fillStyle=fill
      c.beginPath();c.ellipse(384,452,r,y,0,0,Math.PI*2);c.fill()
    }
    c.strokeStyle='#ffedc9'
    c.lineWidth=3
    c.beginPath();c.moveTo(90,364);c.lineTo(384,484);c.lineTo(678,364);c.stroke()
    c.fillStyle='#102133'
    c.fillRect(0,453,768,59)
    c.fillStyle='#f6ddaa'
    c.font='bold 23px Georgia, serif'
    c.textAlign='center'
    c.fillText(night?'P E R   A S P E R A   A D   A S T R A':'D a P e t e r    /    B A L L P A R K',384,491)
  })
}

// Four graphic studies for the central corridor, in the palette of the adjoining suite.
export function galleryPrint(right:boolean,back:boolean) {
  return pattern(512,352,c=>{
    c.fillStyle=right?'#5e322c':'#123b45'
    c.fillRect(0,0,512,352)
    c.fillStyle='#efce8f'
    c.strokeStyle='#efce8f'
    c.lineWidth=3
    if(back) {
      c.translate(right?384:128,156)
      c.rotate(right?.5:-.5)
      c.fillStyle='#f0e1c6'
      c.beginPath();c.arc(0,0,184,0,2*Math.PI);c.fill()
      c.strokeStyle='#9e4032'
      for(const side of [-1,1]) {
        c.beginPath();c.arc(side*234,0,154,0,Math.PI*2);c.stroke()
        for(let i=-15;i<=15;i++) {
          const t=i*.087
          c.beginPath()
          c.moveTo(side*(234-143*Math.cos(t)),143*Math.sin(t))
          c.lineTo(side*(234-166*Math.cos(t+.04)),166*Math.sin(t+.04))
          c.stroke()
        }
      }
    } else {
      c.translate(right?341:171,302)
      for(let i=0;i<9;i++){
        c.beginPath();c.arc(0,0,139+i*14,-Math.PI*.75,-Math.PI*.25);c.stroke()
      }
      c.rotate(Math.PI*.25)
      c.strokeRect(-94,-94,94,94)
      for(const x of [-94,0]) for(const y of [-94,0]) c.fillRect(x-6,y-6,12,12)
    }
    c.resetTransform()
    c.fillStyle='#efce8f'
    c.font='bold 23px Georgia,serif'
    c.textAlign=right?'left':'right'
    c.fillText(back?'SEAMS':'DIAMOND',right?24:488,322)
  })
}

export function deskArt(kind:'rotation'|'lineup'|'relief'|'ledger'|'field') {
  return pattern(640,376,c=>{
    const light=kind==='rotation'||kind==='lineup'
    c.fillStyle=light?'#efe8d6':'#132d36'
    c.fillRect(0,0,640,376)
    c.fillStyle='#1b4246'
    c.fillRect(0,0,640,68)
    c.fillStyle='#f2d094'
    c.font='bold 30px sans-serif'
    c.fillText(({rotation:'先發輪值   /   ROTATION',lineup:'先發打線   /   LINEUP',relief:'牛棚調度   /   BULLPEN',
      ledger:'球隊薪資   /   PAYROLL',field:'BASEBALL   /   OPERATIONS'})[kind],26,45)
    if(kind==='rotation') {
      for(let i=0;i<28;i++) {
        const x=22+85*(i%7),y=88+68*Math.floor(i/7)
        c.fillStyle='#c6c3b2';c.fillRect(x,y,80,62)
        c.fillStyle='#fffcf0';c.fillRect(x+1,y+1,78,60)
        if(i%4!==2) {
          c.fillStyle=['#e1ad58','#618f91','#976c57'][i%3]
          c.fillRect(x+8,y+22,64,21)
        }
      }
    } else if(kind==='ledger') {
      c.lineWidth=42
      for(let i=0;i<4;i++) {
        c.strokeStyle=['#67b3ad','#e4b362','#cd7951','#497890'][i]
        c.beginPath();c.arc(182,220,95,i*Math.PI/2,i*Math.PI/2+1.47);c.stroke()
        c.fillStyle=c.strokeStyle;c.fillRect(368,126+i*54,30,24)
        c.fillStyle='#cadecf';c.fillRect(422,134+i*54,156,8)
      }
    } else {
      c.fillStyle='#327266';c.fillRect(22,85,340,271)
      c.strokeStyle='#f6dea7';c.lineWidth=3
      c.beginPath();c.moveTo(45,172);c.lineTo(192,326);c.lineTo(339,172);c.stroke()
      c.save();c.translate(192,244);c.rotate(Math.PI/4);c.strokeRect(-56,-56,112,112);c.restore()
      for(const [x,y] of [[192,244],[192,320],[272,232],[228,180],[112,232],[151,180],[87,148],[192,120],[294,148]]) {
        c.fillStyle='#e3c184';c.beginPath();c.arc(x,y,9,0,Math.PI*2);c.fill()
      }
      for(let i=0;i<9;i++) {
        c.fillStyle=light?'#cebea2':'#315060';c.fillRect(390,88+i*30,222,24)
        c.fillStyle=i%3===0?'#ce7349':'#e5ae54';c.fillRect(391,88+i*30,22,24)
      }
    }
  })
}
