import { courtProps } from './courtProps'
import { buildCourt, buildStereo } from './courtyard'
import { catcherRack, finishes, signage } from './furniture'
import * as T from 'three'
import { buildOffice } from './buildOffice'
import { pattern, fenceMesh, skyGradient } from './surfaces'
import { furnishTrainingLab, furnishGameRoom, type InteriorKit } from './amenities'
import { lockerZ, stationsFor, indoorLimits, interiorNames, type Interior, type LockerName } from './interiorPlan'
import type { PlazaSolid } from './plazaPhysics'

const ink = '#142632', brass = '#e1aa53', cream = '#f0dfbf', walnut = '#855335'
const palettes = {
  'clubhouse-smoking-area': ['#134743','#b7ac99','COURTYARD'],
  clubhouse: ['#124442', '#714633', 'CLUBHOUSE'],
  'team-office': ['#183c58', '#554942', 'TEAM OFFICE'],
  'pitcher-mound': ['#185545', '#34614b', 'BULLPEN'],
  'batting-cages': ['#833727', '#3b5947', 'BATTING CAGES'],
  'training-lab': ['#10625f', '#364751', 'TRAINING LAB'],
  'video-game-room': ['#583858', '#704836', 'GAME ROOM']
} as const

function lettering(title: string, tint: string, sub = '') {
  return pattern(signage.width, signage.height, ctx => {
    ctx.fillStyle = tint
    ctx.fillRect(0,0,512,128)
    ctx.fillStyle = signage.trim
    ctx.fillRect(0,0,512,5)
    ctx.fillRect(0,123,512,5)
    ctx.textAlign = 'center'
    ctx.font = '900 52px Arial, sans-serif'
    ctx.fillStyle = signage.lettering
    ctx.fillText(title,256,sub ? 62 : 82,480)
    if (sub) {
      ctx.font = 'bold 34px sans-serif'
      ctx.fillStyle = '#f8d291'
      ctx.fillText(sub,256,106,482)
    }
  })
}

// Authored in the A3 room frame. Rotate the entire room once for the existing walk controller.
export function buildInterior(group: T.Group, room: Interior, admin: boolean, simple=false) {
  group.rotation.y = Math.PI
  const stations = stationsFor(room, admin)
  const bounds = indoorLimits(room)
  const [tint, floor, title] = palettes[room]
  const court = room === 'clubhouse-smoking-area'
  const club = room === 'clubhouse', office = room === 'team-office', pen = room === 'pitcher-mound'
  const training = pen || room === 'batting-cages'
  const lab = room === 'training-lab', lounge = room === 'video-game-room'
  const solids: PlazaSolid[] = []
  const block = new T.BoxGeometry(), light = new T.BoxGeometry(), cylinder = new T.CylinderGeometry(.5,.5,1,16)
  const plane = new T.PlaneGeometry()
  // Only split the five authored finishes, keeping each material instanced.
  const materials=new Map<T.BufferGeometry,T.MeshStandardMaterialParameters>()
  const blocks=new Map<string,T.BufferGeometry>()
  if(!simple) for(const {color,roughness,metalness} of Object.values(finishes)) {
    const shape=block.clone()
    materials.set(shape,{roughness,metalness})
    blocks.set(color,shape)
  }
  const batches = new Map<T.BufferGeometry, { matrix: T.Matrix4; color: T.Color }[]>()
  function part(shape: T.BufferGeometry, color: string, x: number, y: number, z: number,
    w: number, h: number, d: number, turn = 0) {
    if(shape===block) shape=blocks.get(color)??block
    const matrix = new T.Matrix4().makeRotationY(turn).scale(new T.Vector3(w,h,d)).setPosition(x,y,z)
    if (!batches.has(shape)) batches.set(shape, [])
    batches.get(shape)!.push({ matrix, color: new T.Color(color) })
  }
  const box = part.bind(null, block), lit = part.bind(null, light), round = part.bind(null, cylinder)
  function solid(x: number,y: number,z: number,w: number,h: number,d: number) {
    solids.push({ x: -x, y, z: -z, w, h, d, round: false })
  }
  function fixed(color: string,x: number,y: number,z: number,w: number,h: number,d: number) {
    box(color,x,y,z,w,h,d)
    solid(x,y,z,w,h,d)
  }
  function panel(map: T.Texture, x: number,y: number,z: number,w: number,h: number, angle = 0) {
    const material = new T.MeshBasicMaterial({ map, side: T.DoubleSide, alphaTest: .3 })
    const mesh = new T.Mesh(plane, material)
    mesh.position.set(x,y,z)
    mesh.scale.set(w,h,1)
    mesh.rotation.y = angle
    group.add(mesh)
    return mesh
  }
  // A clear ceiling and continuous wall volumes keep the camera inside the room.
  if (!court) fixed(floor,0,-.12,0,24,.24,20)
  if (!office && !court) {
    fixed('#222e36',0,5.83,0,24,.26,20)
    for (const side of [-1,1]) {
      if (club && side===1) {
        // Side opening spans z -6.2 to -3.8. A closed glazed door replaces the wall here.
        for(const [z,d] of [[-8.1,3.8],[3.1,13.8]]) {
          fixed('#ced3c9',12.12,2.85,z,.24,5.7,d)
          box(tint,11.96,1.2,z,.08,2.4,d)
        }
        fixed(ink,12.12,4.2,-5,.24,3,2.4)
        fixed(ink,11.96,1.35,-5,.14,2.7,2.4)
        for (const edge of [-1,1]) {
          box(finishes.glass.color,11.86,1.51,-5+edge*.59,.07,2.07,1.06)
          box(brass,11.77,1.25,-5+edge*.16,.07,.62,.06)
        }
        panel(lettering('COURTYARD',tint,'休息室庭院'),11.6,3,-5,2.34,.58,-Math.PI/2)
      } else {
        fixed('#ced3c9',side*12.12,2.85,0,.24,5.7,20)
        box(tint,side*11.96,1.2,0,.08,2.4,20)
      }
      fixed('#d5d3c5',0,2.85,side*10.12,24,5.7,.24)
      box(tint,0,1.2,side*9.96,24,2.4,.08)
      box(brass,0,2.44,side*9.94,24,.08,.1)
      box(ink,side*11.92,4.96,0,.2,1.46,20)
      box(ink,0,4.96,side*9.9,24,1.46,.2)
      for (let i=-4; i<=4; i++) {
        box(ink,side*11.88,3.45,i*2.16,.17,1.58,2.08)
        box('#63869a',side*11.78,3.46,i*2.16,.065,1.38,1.94)
        box('#acc9cf',side*11.73,3.98,i*2.16,.05,.17,1.92)
      }
    }
    for (let z=-8;z<=8;z+=4) {
      box('#495460',0,5.38,z,24,.42,.24)
      for (const x of [-8,0,8]) lit('#fff1c5',x,5.13,z,5.1,.075,.21)
    }
    if (!training && !lab) {
      for (let i=-23;i<=23;i++) box('#392f2a',i*.5,.001,0,.012,.002,20)
      for (let i=-4;i<=4;i++) box('#463732',0,.001,i*2.2,24,.002,.015)
      box(tint,0,.005,1.4,4.8,.006,16.84)
      for (const side of [-1,1]) box(brass,side*2.28,.009,1.4,.052,.005,16.84)
    }
    panel(lettering(title,tint,interiorNames[room]),0,4.07,-9.73,3.48,.84)
    box(ink,0,1.58,9.83,3.6,3.16,.17)
    for (const side of [-1,1]) {
      box('#44636c',side*.82,1.49,9.72,1.53,2.88,.09)
      box(brass,side*.16,1.35,9.64,.058,.6,.08)
    }
    panel(lettering('EXIT','#155442','返回園區'),0,3.58,9.7,2.68,.7,Math.PI)
  }
  const ring = pattern(128,128,ctx => {
    for (const radius of [51,58]) {
      ctx.strokeStyle = signage.marker
      ctx.lineWidth = radius === 51 ? 3 : 5
      ctx.beginPath()
      ctx.arc(64,64,radius,0,Math.PI*2)
      ctx.stroke()
    }
  })
  function marker(x: number,z: number) {
    panel(ring,x,.032,z,.93,.93).rotation.x = -Math.PI/2
  }
  const plaques: T.MeshBasicMaterial[] = []
  function setRoster(players: LockerName[]) {
    plaques.forEach((mat,i) => {
      const p = players[i]
      const old = mat.map
      mat.map = lettering(p?.name || 'DaPeter', ink, p ? p.number ? '#'+p.number : 'CLUBHOUSE' : 'LOCKER '+(i+1))
      old?.dispose()
    })
  }
  let baseball:T.Group|undefined
  if (club) {
    // Each locker has its own retracting shutter. One batch for the entire bank.
    const shutterMap=pattern(128,256,c=>{
      c.fillStyle=tint
      c.fillRect(0,0,128,256)
      for(let i=0;i<256;i+=16) {
        c.fillStyle='#0c1a20'; c.fillRect(0,i,128,2)
        c.fillStyle='#ffffff25'; c.fillRect(0,i+2,128,1)
      }
      c.fillStyle=brass; c.fillRect(36,232,56,6)
      c.fillStyle=ink; c.fillRect(39,237,50,4)
    })
    const shutters=new T.InstancedMesh(block,new T.MeshStandardMaterial({map:shutterMap}),32)
    group.add(shutters)
    const matrix=new T.Matrix4()
    for (let i=0;i<32;i++) {
      const s = i<16 ? -1 : 1, z = lockerZ(i)
      function place(amount:number) {
        const height=1.61*(1-.96*amount)
        shutters.setMatrixAt(i,matrix.makeScale(.06,height,.934).setPosition(s*10.59,2.275-height/2,z))
        shutters.instanceMatrix.needsUpdate=true
      }
      place(0)
      solids.push({x:-s*10.59,y:1.47,z:-z,w:.06,h:1.61,d:.934,round:false,
        fixture:{key:'locker-'+i,open:false,progress:0,travel:0,place}})
      fixed(walnut,s*11.36,1.4,z,1.03,2.8,1.035)
      box('#3f322c',s*10.83,1.52,z,.05,1.58,.9)
      box(tint,s*10.77,1.57,z,.08,1.06,.59)
      box(tint,s*10.76,1.9,z,.11,.38,.88)
      box(cream,s*10.7,2.03,z,.05,.07,.22)
      for (const edge of [-1,1]) box(brass,s*10.7,1.88,z+edge*.41,.05,.38,.045)
      fixed('#c18a54',s*10.65,.56,z,.5,.13,1.03)
      box(ink,s*10.8,.26,z,.14,.43,.91)
      box(brass,s*10.7,.31,z,.07,.04,.22)
      plaques.push(panel(lettering('DaPeter',ink,'LOCKER '+(i+1)),s*10.79,2.55,z,1,.33,-s*Math.PI/2).material)
    }
    for (const s of [-1,1]) for (const z of [-3.2,3.2]) {
      fixed('#ad7445',s*6,.49,z,.82,.16,3.25)
      for (const edge of [-1,1]) box(ink,s*6,.21,z+edge*1.28,.73,.42,.2)
      solid(s*6,.21,z,.82,.42,3.25)
    }
    fixed(ink,0,.36,0,2.84,.72,1.54)
    box(walnut,0,.77,0,3.02,.12,1.7)
    // One physical ball stays owned by this room even while held. Its home is the brass stand.
    marker(.31,1.47)
    round(ink,.31,.855,.63,.21,.047,.21)
    round(brass,.31,.893,.63,.097,.038,.097)
    baseball=new T.Group()
    baseball.position.set(.31,.947,.63)
    group.add(baseball)
    baseball.add(new T.Mesh(new T.SphereGeometry(.037,24,16),new T.MeshStandardMaterial({color:'#fffae9'})))
    const stitch=new T.MeshStandardMaterial({color:'#9a3329'})
    for(const side of [-1,1]) {
      const points=Array.from({length:32},(_,i)=>{
        const a=i*Math.PI/16, y=side*(.018+.008*Math.cos(2*a)), r=Math.sqrt(.037**2-y*y)
        return new T.Vector3(Math.cos(a)*r,y,Math.sin(a)*r)
      })
      baseball.add(new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(points,true),48,.001,4,true),stitch))
    }
    for (const x of [-3.65,3.65]) {
      fixed(tint,x,.41,0,1.06,.82,2.82)
      box('#32615a',x,.96,0,.21,.88,2.82)
    }
  }
  if (training) {
    const mesh = fenceMesh()
    mesh.repeat.set(9,3)
    const ball = new T.SphereGeometry(.037, 10, 8)
    const pad = new T.SphereGeometry(.5,16,10)
    for (const s of [-1,1]) {
      const lane = s*(pen ? 5.8 : 5)
      const width = pen ? 3.1 : 4.4
      box(pen ? '#b16b47' : '#2f6650',lane,.007,0,width,.012,13)
      for (const edge of [-1,1]) {
        const x = lane + edge * width/2
        box(cream,x,.018,0,.045,.009,13)
        // Leave both end aprons open, including access to the In game terminals.
        if (pen && edge!==s) continue
        panel(mesh,x,1.87,0,11.6,3.74,Math.PI/2)
        solid(x,1.87,0,.1,3.74,11.6)
        box(ink,x,3.77,0,.12,.12,11.7)
        box(tint,x,.18,0,.15,.36,11.7)
        for (let i=-2;i<=2;i++) round(ink,x,1.88,i*2.9,.12,3.76,.12)
      }
      if (pen) {
        round('#945338',lane,.046,-3.7,2.24,.075,2.24)
        box(cream,lane,.1,-3.7,.62,.038,.15)
        // Equipment display only. No triggers for the unpublished defensive tools.
        catcherRack({box,round,solid,tint},s*11.45,s,simple?undefined:part.bind(null,pad))
        // Freestanding target at the receiving end, with a stitched strike-zone outline.
        fixed(ink,lane,1.08,6.36,1.42,2.16,.14)
        for (const edge of [-1,1]) {
          box(cream,lane+edge*.29,1.1,6.27,.025,.83,.024)
          box(cream,lane,1.1+edge*.415,6.27,.6,.025,.024)
        }
      } else {
        fixed(ink,lane,.61,-4.4,.8,1.22,.75)
        round(brass,lane,1.26,-4.4,.62,.22,.62)
        box('#dad4b5',lane,.37,4.95,.44,.04,.44)
        for (const dx of [-.62,.62]) {
          for (const dz of [-.89,.89]) box(cream,lane+dx,.022,3.2+dz,.94,.009,.046)
          for (const edge of [-.47,.47]) box(cream,lane+dx+edge,.022,3.2,.045,.009,1.8)
        }
        fixed(walnut,s*10.92,.47,0,.66,.94,3.44)
        for (let i=-4;i<=4;i++) {
          round('#d5a771',s*10.92,1.28,i*.34,.072,.82,.072)
          round(ink,s*10.92,1.71,i*.34,.098,.07,.098)
        }
      }
      for (let i=0;i<6;i++) part(ball,cream,lane+.64+(i%2)*.1,.061,-3.9+Math.floor(i/2)*.105,.99,.99,.99)
      box(cream,lane,.029,3.2,.43,.023,.43)
      box(cream,lane,.026,3.35,.3,.02,.3,Math.PI/4)
    }
  }

  if (lab || lounge || office || court || club) {
    const disc = cylinder.clone()
    if (lab) disc.rotateZ(Math.PI/2)
    else disc.rotateX(Math.PI/2)
    const kit: InteriorKit = { box, lit, round, fixed, solid, tint, stations, marker, disc: part.bind(null, disc),
      plaque(title, subtitle, color, x, y, z, w, h) {
        panel(lettering(title, color, subtitle), x, y, z, w, h)
      }
    }
    if (club) {
      const [x,,z]=stations.find(s=>s.key==='stereo')!.center
      buildStereo(kit,x,z)
    } else if (lab) furnishTrainingLab(kit)
    else {
      const furniture={ ...kit, ball: part.bind(null, new T.SphereGeometry(.5,12,8)) }
      if(court) buildCourt(furniture,simple)
      else if (office) buildOffice(group,solids,furniture,panel,lettering,simple)
      else furnishGameRoom(furniture)
    }
  }
  if (court) panel(lettering('CLUBHOUSE',tint,'返回休息室'),0,3.2,7.78,2.4,.61,Math.PI)
  for (const station of stations) {
    const { key, sign, name, center: [x,,z] } = station
    if ((lab || lounge) && key !== 'return') continue
    if (key === 'admin-frame') continue
    marker(x,z)
    if (court || office || key==='smoking-door' || key==='stereo') continue
    if (key === 'return') continue
    if (key.endsWith('-lockers')) {
      const side=key==='north-lockers'?-1:1
      panel(lettering(sign,tint,name),side*10.79,3.17,0,2.16,.54,-side*Math.PI/2)
      continue
    }
    if (key==='mirror') {
      fixed(ink,x,1.35,z-1.5,1.64,2.7,.21)
      box('#91afba',x,1.32,z-1.38,1.42,2.44,.055)
      panel(lettering(sign,tint,name),x,2.76,z-1.33,1.9,.52)
      continue
    }
    // The name lives on the equipment. Keep the approach ring and original object action.
    const catcher = key.startsWith('catcher-') || key.startsWith('battery-')
    const width = club ? 3.16 : catcher ? 1.2 : 1.39
    const face = z>4 ? -1 : 1
    const at = z-face*(catcher ? 1.12 : 1.42)
    const heading=face<0 ? Math.PI : 0
    const cabinet=key.endsWith('directory') || key==='catcher-locker' || club
    const board=key.endsWith('board') || key.endsWith('comparison')
    const finish=cabinet ? walnut : '#364b52'
    solid(x,.48,at,width,.96,.62)
    if(cabinet) {
      box(finish,x,.46,at,width,.92,.58)
      for(const side of [-1,1]) {
        box('#573927',x+side*width*.244,.47,at+face*.297,width*.47,.8,.045)
        box(brass,x+side*.075,.55,at+face*.334,.026,.174,.035)
      }
      for(let j=0;j<4;j++) box([ink,tint,cream,brass][j],x+width*.33-j*.072,1.148,at,.064,.34,.25)
    } else {
      for(const s of [-1,1]) for(const t of [-1,1]) {
        round(ink,x+s*width*.412,.494,at+t*.215,.055,.88,.055)
        box(ink,x+s*width*.412,.059,at+t*.215,.11,.118,.13)
      }
      box(finish,x,.24,at,width*.94,.062,.52)
      for(let j=-1;j<=1;j++) box(j===0?tint:ink,x+j*.29,.368,at,.277,.204,.433)
    }
    box(cabinet ? '#b28255' : finish,x,.937,at,width,.082,.67)
    const size=club?1.57:board?1.29:.96
    const height=board?1.52:1.275
    box(ink,x,1.124,at,.072,.336,.088)
    fixed(board?'#946740':ink,x,height,at,size,board ? .719:.45,.079)
    panel(lettering(sign,board?tint:ink,name),x,height,at+face*.045,size-.054,board ? .46:.326,heading)
    if(board) box(cream,x,height-.288,at+face*.047,size*.86,.035,.025)
    if(!cabinet) box(ink,x,1.004,at+face*.207,.582,.044,.182)
    else box(cream,x-.15,.996,at+face*.14,.324,.031,.225,.08)
  }
  for (const [shape, pieces] of batches) {
    const material = shape===light ? new T.MeshBasicMaterial() : new T.MeshStandardMaterial(materials.get(shape)??{ roughness: .8 })
    const batch = new T.InstancedMesh(shape, material, pieces.length)
    pieces.forEach((p,i) => { batch.setMatrixAt(i,p.matrix); batch.setColorAt(i,p.color) })
    group.add(batch)
  }
  const fill=new T.HemisphereLight(0xfff9ea,0xe5c4aa,1.83)
  group.add(fill)
  const keyLight = new T.DirectionalLight(0xffeed5,1.76)
  keyLight.position.set(4,9,5)
  group.add(keyLight, keyLight.target)
  const sky=court ? new T.MeshBasicMaterial({side:T.BackSide}) : undefined
  if(sky) group.add(new T.Mesh(new T.SphereGeometry(64,24,16),sky))
  let dark:boolean|undefined
  function setNight(value:boolean) {
    if(!sky || dark===value) return
    dark=value
    sky.map?.dispose()
    sky.map=skyGradient(value)
    sky.needsUpdate=true
    fill.intensity=value ? .91:1.83
    keyLight.intensity=value ? .52:1.76
    keyLight.color.set(value?0x86baff:0xffeed5)
  }
  return { solids, stations, bounds, setRoster, baseball, setNight, props:court?courtProps(group):undefined }
}
