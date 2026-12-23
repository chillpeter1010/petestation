import { parkBench } from './furniture'
import * as T from 'three'
import { rooms3d, WORLD_3D } from '../world3d'
import { campusSign, clubhouseSign, fenceMesh, homeFlag, homeMarquee, pattern, plazaSeal,
  randomStream, scaleMark, skyGradient, surface, waymark, type HomeColors } from './surfaces'
import { paths, sites } from './campusPlan'
import { facility, stadium, type FacadePart } from './campusExterior'
import type { PlazaSolid } from './plazaPhysics'

// Local +Z points out of the clubhouse into the campus. The entry threshold
// is one metre behind the interaction centre in the A3 coordinate system.
export function plazaFrame() {
  const entry = rooms3d.campus.doors.clubhouse
  const frame = new T.Group()
  frame.position.fromArray(entry.center)
  frame.position.z += 1
  frame.rotation.y = Math.PI
  return frame
}

export function buildPlaza(frame: T.Group, solids: PlazaSolid[] = []) {
  const rand = randomStream(814)
  const block = new T.BoxGeometry()
  const bulbs = new T.BoxGeometry()
  const post = new T.CylinderGeometry(.5, .5, 1, 12)
  const crown = new T.DodecahedronGeometry(1, 1)
  const batches = new Map<T.BufferGeometry, { matrix: T.Matrix4; color: T.Color }[]>()
  function part(geometry: T.BufferGeometry, color: string, x: number, y: number, z: number,
    w: number, h: number, d: number, yaw = 0, tilt = 0) {
    const matrix = new T.Matrix4().makeRotationFromEuler(new T.Euler(tilt, yaw, 0, 'YXZ'))
    matrix.scale(new T.Vector3(w, h, d)).setPosition(x, y, z)
    if (!batches.has(geometry)) batches.set(geometry, [])
    batches.get(geometry)!.push({ matrix, color: new T.Color(color) })
  }
  const box = part.bind(null, block)
  const lamp = part.bind(null, bulbs)
  // Author simple collision volumes with the corresponding scenery, before instancing.
  function solid(x: number, y: number, z: number, w: number, h: number, d: number, round = false) {
    solids.push({ x, y, z, w, h, d, round })
  }
  function solidBox(color: string, x: number, y: number, z: number, w: number, h: number, d: number) {
    solid(x, y, z, w, h, d)
    box(color, x, y, z, w, h, d)
  }
  function pole(x: number, z: number, height: number, diameter: number, color = '#42504c') {
    part(post, color, x, height / 2, z, diameter, height, diameter)
    if (x >= -53 && x <= 13 && z >= -1 && z <= 49) solid(x, height / 2, z, diameter, height, diameter, true)
  }

  const plane = new T.PlaneGeometry()
  function panel(map: T.Texture, x: number, y: number, z: number, w: number, h: number,
    repeat = 0, horizontal = false, yaw = 0, floor = horizontal) {
    if (repeat) map.repeat.set(w / repeat, h / repeat)
    const material = new T.MeshStandardMaterial({ map, roughness: .91, side: T.DoubleSide })
    const mesh = new T.Mesh(plane, material)
    mesh.scale.set(w, h, 1)
    mesh.position.set(x, y, z)
    mesh.rotation.set(horizontal ? -Math.PI / 2 : 0, yaw, 0)
    if (floor) solid(x, y - .15, z, w, .3, h)
    mesh.receiveShadow = true
    frame.add(mesh)
    return mesh
  }

  const iron = '#243536', trim = '#f0dfbd', teal = '#104a49', gold = '#f3a837'
  const lawn = surface('grass')
  panel(lawn, 0, -.025, 0, 240, 240, 6, true)
  const paving = surface('paving')
  for (const [i, path] of paths.entries()) {
    const { x, y, z, w, d } = path
    panel(i ? paving.clone() : paving, x, y, z, w, d, 3.2, true)
  }
  const crest = panel(plazaSeal(), -20, .019, 24, 8, 8, 0, true, 0, false)
  crest.rotateZ(Math.PI)
  crest.material.alphaTest = .5
  // A segmented brass compass frames the seal. Longer keys mark the four main walks.
  for (let i = 0; i < 64; i++) {
    const angle = i * Math.PI / 32
    const x = Math.sin(angle), z = Math.cos(angle)
    box(i % 4 ? '#315350' : '#ce9849', -20 + x * 4.27, .016, 24 + z * 4.27,
      .39, .006, i % 16 ? .28 : .6, angle)
    if (i % 16 === 0) lamp('#f6bf69', -20 + x * 4.67, .017, 24 + z * 4.67, .13, .007, .13, angle + Math.PI / 4)
  }
  // Inlaid gate numbers point along the final approach, clear of the luminous rings.
  for (const site of sites) {
    const [x,,z] = site.center
    const depth = site.id === 'clubhouse' ? 6.6 : site.id === 'team-office' ? 6.8 : 4.8
    const marker = panel(waymark(site.number, site.sign), x + Math.sin(site.front) * depth,
      .021, z + Math.cos(site.front) * depth, 3.2, .8, 0, true, 0, false)
    marker.rotateZ(site.front)
  }
  // Cut the border at crossings so a continuous strip does not read as a curb.
  for (const side of [-1, 1]) {
    for (const [from, to] of [[-52, -43.25], [-37.75, -27.5], [-12.5, -2.75], [2.75, 12]]) {
      box('#946636', (from + to) / 2, .014, 24 + side * 2.35, to - from, .009, .16)
    }
    for (const x of [-40.5, 0]) for (const z of [24, 39]) {
      for (let i = -2; i <= 2; i++) {
        box('#e7d5b5', x + i * .84, .014, z + side * (z === 24 ? 3.15 : 2.41), .49, .009, .67)
      }
    }
    for (const z of [14.6, 33.4, 37.4]) {
      box('#d39c53', -20 + side * 2.7, .013, z, .29, .01, .29, Math.PI / 4)
    }
  }
  for (const side of [-1, 1]) {
    for (const offset of [4.95, 6.8]) {
      box('#b58848', -20 + side * offset, .014, 24, .08, .005, offset * 2)
      box('#b58848', -20, .014, 24 + side * offset, offset * 2 - .08, .005, .08)
    }
  }
  for (const side of [-1, 1]) {
    for (const [from, to] of [[0, 4], [7.2, 21.4], [26.6, 37], [41, 48]]) {
      for (const [axis, half] of [[0, 2.7], [-20, 3], [-40.5, 2.7]]) {
        const begin = axis === -20 && from === 26.6 ? 31.5 : from
        const end = axis === -20 && to === 21.4 ? 16.5 : to
        const z = (begin + end) / 2
        box('#b7a587', axis + side * (half + .03), .006, z, .1, .024, end - begin)
        box('#aa8060', axis + side * (half - .22), .006, z, .14, .01, end - begin)
      }
    }
  }

  const flags: T.MeshStandardMaterial[] = []
  const mainGate = sites.find(site => site.id === 'game')!.center
  const boardZ = mainGate[2] - .81
  for (const side of [-1, 1]) box(iron, mainGate[0] + side * 3.5, 14.67, boardZ + .26, .2, 1.4, .8)
  box(iron, mainGate[0], 16.12, boardZ, 11.15, 2.32, .31)
  const board = panel(homeMarquee(), mainGate[0], 16.12, boardZ - .17, 10.95, 2.05, 0, false, Math.PI)
  let flagMap = homeFlag()
  function flag(x: number, y: number, z: number, w: number, yaw: number) {
    flags.push(panel(flagMap, x, y, z, w, w * 1.5, 0, false, yaw).material)
  }
  function setHome(home?: HomeColors) {
    const next = homeFlag(home)
    const previous = board.material.map
    board.material.emissiveMap = board.material.map = homeMarquee(home)
    previous?.dispose()
    for (const material of flags) material.emissiveMap = material.map = next
    flagMap.dispose()
    flagMap = next
  }
  // All façades share the same door transforms as the entrance rings.
  for (const site of sites) {
    if (site.id === 'clubhouse') continue
    const { front, width, height, color, center } = site
    const nx = Math.round(Math.sin(front)), nz = Math.round(Math.cos(front))
    const x = center[0] - nx, z = center[2] - nz
    const local = (draw: typeof box): FacadePart => (tint, u, y, v, w, h, d, fixed, yaw = 0, pitch = 0) => {
      const px = x + nz * u + nx * v, pz = z - nx * u + nz * v
      draw(tint, px, y, pz, w, h, d, front + yaw, pitch)
      if (fixed) solid(px, y, pz, nx ? d : w, h, nx ? w : d)
    }
    const volume = local(box), glow = local(lamp)
    const main = site.id === 'game'
    const depth = main ? 14 : 7
    volume('#c6bc9f', 0, height / 2, -depth / 2, width, height, depth, true)
    volume(color, 0, height - .42, -depth / 2, width + .35, .9, depth + .5)
    volume(iron, 0, 1.68, .05, 4.7, 3.36, .2, true)
    for (const side of [-1, 1]) {
      volume('#315567', side * .83, 1.42, .17, 1.58, 2.76, .08)
      volume(trim, side * .22, 1.35, .24, .045, .65, .06)
      if (main) flag(x + side * 9, 6.11, z - .45, 1.43, front)
    }
    volume(iron, 0, 3.09, .95, 7.25, .18, 2.1, true)
    volume(gold, 0, 3.1, 2.025, 7.25, .07, .055)
    const signSize = main ? 11 : 6.4
    panel(campusSign(site.number, site.sign, color), x + nx * .41, main ? 6.18 : 3.82,
      z + nz * .41, signSize, signSize * 5 / 32, 0, false, front)
    if (main) stadium(volume, glow)
    else facility(site, volume, glow)
  }

  // Clubhouse: recessed two-storey glazing, brick piers, pale coping and a steel canopy.
  solid(0, 3, -4, 20.6, 6, 8.44)
  solid(0, 1.67, .25, 2.85, 3.34, .34)
  box('#874a36', 0, 2.85, -4.2, 20, 5.7, 8)
  panel(surface('brick'), 0, 2.85, -.19, 20, 5.7, 2.5)
  box(iron, 0, 5.74, -4.1, 20.5, .25, 8.55)
  box(trim, 0, 5.89, -4.1, 20.6, .08, 8.65)
  box('#dbc6a5', 0, .28, -.13, 20, .56, .2)
  for (const x of [-8, -4.6, 4.6, 8]) {
    for (const y of [1.94, 4.48]) {
      const h = y > 3 ? 1.36 : 1.94
      box(iron, x, y, -.105, 2.58, h, .18)
      for (const offset of [-.8, 0, .8]) {
        box('#305465', x + offset, y, 0, .74, h - .16, .045)
        box('#71959b', x + offset, y + h * .25, .026, .74, h * .32, .014)
      }
      box(trim, x, y - h / 2, .015, 2.8, .095, .4)
    }
  }
  for (const x of [-9.78, -6.32, -2.81, 2.81, 6.32, 9.78]) {
    box('#9c4e37', x, 2.85, -.02, .4, 5.7, .42)
    box(trim, x, .44, .05, .52, .88, .52)
  }
  box(teal, 0, 3, -.02, 5.25, 6, .38)
  for (let i = -13; i <= 13; i++) box(iron, i * .19, 4.66, .2, .055, 2.9, .1)
  box(iron, 0, 5.02, .36, 7.72, 1.1, .24)
  panel(clubhouseSign(), 0, 5.02, .49, 7.58, .95)
  lamp('#ffdc93', 0, 3.27, 2.16, 6.45, .065, .095)
  for (const side of [-1, 1]) {
    flag(side * 6.32, 4.12, .3, 1.1, 0)
    box(iron, side * 6.32, 4.98, .23, 1.34, .06, .28)
  }
  solidBox(iron, 0, 3.48, 1.12, 6.8, .22, 2.5)
  box(gold, 0, 3.48, 2.39, 6.75, .055, .045)
  box('#a46838', 0, 3.335, 1.12, 6.6, .07, 2.4)
  for (let i = 0; i < 3; i++) {
    solidBox('#d6c5a9', 0, .4 - i * .16, .79 + i * .38, 4.9, .16, 1.58 + i * .76)
    box('#8c7f68', 0, (3 - i) * .16 - .035, 1.59 + i * .76, 4.88, .025, .02)
  }
  for (const side of [-1, 1]) {
    solidBox(iron, side * 2.61, 1.68, 2.1, .16, 3.36, .16)
    box('#172930', side * .71, 1.88, .23, 1.4, 2.8, .13)
    box('#36545a', side * .71, 1.98, .3, 1.24, 2.38, .04)
    box('#bac7b9', side * .18, 1.67, .37, .048, .8, .06)
    for (const z of [1.2, 2.9]) pole(side * 2.28, z, 1.68 - z * .2, .047, iron)
    solid(side * 2.28, .72, 2.05, .07, 1.44, 2.06)
    box(iron, side * 2.28, 1.28, 2.05, .065, .062, 2.04, 0, .2)
    for (const x of [5.6, 8.6]) {
      solid(x * side, .56, .89, 2.99, 1.12, 1.3)
      box('#b3a38b', x * side, .22, .89, 2.84, .46, 1.2)
      for (let j = -2; j <= 2; ++j) part(crown, '#487443', x * side + j * .52, .67, .89, .48, .48, .47)
    }
  }

  // Park furniture, bollard lights and the full-height scale reference.
  function bench(x: number, z: number, side: number) {
    parkBench({box,solid},x,z,side)
  }
  bench(4.48, 5.6, 1)
  bench(-4.48, 5.6, -1)
  for (const x of [-3, 3]) for (const z of [8.2, 13, 17.8, 20.7]) {
    pole(x, z, .77, .14, iron)
    lamp('#ffdf96', x, .63, z, .15, .15, .15)
  }
  const height = WORLD_3D.actorHeight
  solidBox(iron, 3.3, height / 2, 4.5, .45, height, .12)
  panel(scaleMark(height), 3.3, height / 2, 4.57, .45, height)
  box(iron, 3.3, .04, 4.5, .62, .08, .55)


  // Bullpen with chalk, a padded backstop and woven side fencing.
  // The gate slides behind the fixed mesh. Keep the approach level on both sides.
  const gateX = -11, gateZ = 20.5, opening = 2.4, gateHeight = 2.38
  function net(x:number, y:number, z:number, width:number, height:number, yaw=0) {
    const mesh = panel(fenceMesh(), x, y, z, width, height, .22, false, yaw)
    mesh.material.transparent = true
    mesh.material.depthWrite = false
    return mesh
  }
  for (const side of [-1, 1]) {
    const x = gateX + side * 3
    solid(x, 1.53, gateZ, 3.6, 3.06, .42)
    net(x, 1.65, gateZ, 3.6, 2.7)
    box(teal, x, .15, gateZ, 3.6, .32, .13)
    for (const offset of [0, -1.8]) pole(x + side * offset, gateZ, 3.05, .11, teal)
  }
  box(teal, gateX, 3, gateZ, 9.6, .08, .12)
  solidBox(iron, gateX, 2.42, gateZ - .08, 5.3, .08, .28)
  panel(campusSign('08', 'PRACTICE', teal), gateX, 2.73, gateZ + .08, 3.9, .61)
  solid(gateX, 2.73, gateZ + .08, 3.9, .61, .08)
  const gate = new T.Group()
  gate.position.set(gateX, 0, gateZ - .16)
  frame.add(gate)
  gate.add(net(0, 1.33, 0, opening, 2.04))
  const paint = new T.MeshStandardMaterial({color:teal, roughness:.73})
  const accent = new T.MeshStandardMaterial({color:gold, roughness:.58})
  function rail(x:number, y:number, w:number, h:number, material=paint) {
    const bar = new T.Mesh(block, material)
    bar.scale.set(w, h, .08)
    bar.position.set(x, y, 0)
    gate.add(bar)
  }
  for (const side of [-1,1]) rail(side * (opening / 2 - .04), 1.19, .08, gateHeight)
  rail(0, .16, opening, .28)
  rail(0, .32, opening, .04, accent)
  rail(0, 2.34, opening, .08)
  solids.push({ x:gateX, y:gateHeight/2, z:gate.position.z, w:opening, h:gateHeight, d:.08, round:false,
    slide:{cx:gateX, cz:gate.position.z, alongX:true, dx:opening+.08, dz:0,
      place:(x,z)=>gate.position.set(x,0,z)} })
  panel(surface('clay'), -11, 0, 10.5, 9.5, 20, 4, true)
  const chalk = '#fff6db'
  box(chalk, -11, .015, 18.2, .61, .03, .15)
  box(chalk, -11, .012, 3.1, .43, .024, .22)
  box(chalk, -11, .01, 3, .295, .02, .295, Math.PI / 4)
  for (const side of [-1, 1]) {
    const x = -11 + side * .95
    for (const edge of [-1, 1]) {
      box(chalk, x + edge * .59, .005, 3.1, .05, .01, 1.85)
      box(chalk, x, .005, 3.1 + edge * .9, 1.16, .01, .05)
    }
    const fenceX = -11 + side * 4.8
    solid(fenceX, 1.53, 10.5, .13, 3.06, 20)
    net(fenceX, 1.65, 10.5, 20, 2.7, Math.PI / 2)
    for (let i = 0; i <= 8; i++) pole(fenceX, .5 + i * 2.5, 3.05, .085, teal)
    box(teal, fenceX, 3, 10.5, .09, .08, 20)
    box(teal, fenceX, .15, 10.5, .13, .32, 20)
  }
  solid(-11, 1.48, .5, 9.7, 2.96, .27)
  for (let i = 0; i < 12; i++) box(teal, -15.4 + .8 * i, 1.45, .5, .78, 2.9, .25)
  box(gold, -11, 2.92, .5, 9.7, .09, .27)
  for (const x of [-18, 12]) {
    pole(x, 1.6, 13, .29)
    box(iron, x, 12.6, 1.6, 3.7, 1.58, .24, 0, .24)
    for (let i = -2; i <= 2; i++) for (const dy of [-.35, .35]) {
      lamp('#fff0bc', x + i * .72, 12.55 + dy, 1.85 + dy * .24, .56, .55, .15, 0, .24)
    }
  }

  function tree(x: number, z: number, size: number) {
    pole(x, z, size * .75, size * .067, '#64503c')
    for (let i = 0; i < 5; i++) {
      const radius = (.23 + rand() * .11) * size
      part(crown, i === 4 ? '#64893a' : rand() > .5 ? '#426935' : '#305c39',
        x + Math.sin(i * 1.57) * size * .19, size * (.6 + i * .058),
        z + Math.cos(i * 1.57) * size * .19, radius, radius * 1.2, radius)
    }
  }
  for (const z of [4, 12, 35, 44]) tree(10 + rand(), z, 5 + rand() * 2)
  for (const x of [-47, -34, -27, -6, 6]) for (const z of [10, 16, 31, 35]) {
    if (x === -6 && z < 21) continue
    tree(x + rand() * .7, z, 4.1 + rand() * 1.45)
  }
  // Keep a clear north/south spine and the practice gate approach unobstructed.
  for (const [x, z] of [[-26, 18.3], [-26, 29.7], [-14, 29.7], [-36, 14], [-36, 32], [4.5, 32]]) {
    solidBox('#c4b89d', x, .19, z, 1.48, .4, 2.88)
    box('#674b39', x, .406, z, 1.32, .035, 2.73)
    for (let i = 0; i < 9; i++) {
      const px = x + (rand() - .5) * .81, pz = z - 1.14 + i * .285
      part(crown, i % 2 ? '#557f42' : '#346447', px, .55, pz, .36, .22 + rand() * .24, .39)
      part(crown, i % 3 ? '#ffc566' : '#e87640', px, .88, pz, .085, .075, .09)
    }
    bench(x + (x < -20 ? 1.14 : -1.14), z, x < -20 ? -1 : 1)
  }
  const lamps = [[-23.5, 12], [-16.5, 12], [-23.5, 34], [-16.5, 34],
    [-23.5, 42], [-16.5, 42], [-37.2, 9], [-43.8, 19], [-37.2, 28], [-43.8, 36],
    [-30, 20.8], [-30, 27.2], [-8.5, 27.2], [3.4, 20.8], [-3.4, 35], [3.4, 28]]
  for (const [x, z] of lamps) {
    pole(x, z, 3.8, .125, iron)
    part(post, iron, x, .28, z, .28, .58, .28)
    box(iron, x, 3.72, z, .48, .14, .48)
    lamp('#fff1b6', x, 3.98, z, .32, .44, .32)
    box(iron, x, 4.24, z, .56, .11, .56)
    box(gold, x, 4.31, z, .28, .05, .28)
    if (Math.abs(x + 20) === 3.5) {
      const sign = x < -20 ? 1 : -1
      const bx = x + sign * .47
      box(iron, bx, 3.42, z, 1.03, .055, .055)
      flag(bx, 2.83, z, .75, z < 24 ? 0 : Math.PI)
    }
  }
  for (let i = 0; i < 58; i++) {
    const angle = i * Math.PI * 2 / 58
    const radius = 48 + rand() * 10
    tree(-20 + radius * Math.cos(angle), 24 + radius * Math.sin(angle), 6 + rand() * 8)
  }
  const luminous = new T.MeshBasicMaterial()
  for (const [geometry, items] of batches) {
    const material = geometry === bulbs ? luminous : new T.MeshStandardMaterial({ roughness: .84 })
    const group = new T.InstancedMesh(geometry, material, items.length)
    items.forEach(({ matrix, color }, i) => {
      group.setMatrixAt(i, matrix)
      group.setColorAt(i, color)
    })
    group.receiveShadow = group.castShadow = geometry !== bulbs
    frame.add(group)
  }

  const sky = new T.MeshBasicMaterial({ map: skyGradient(false), side: T.BackSide, fog: false })
  frame.add(new T.Mesh(new T.SphereGeometry(155, 32, 24), sky))
  const ambient = new T.HemisphereLight(0xfffaff, 0xdfc7aa, 1.58)
  frame.add(ambient)
  const sun = new T.DirectionalLight(0xffe4bc, 2.32)
  sun.position.set(-55, 47.5, 54)
  sun.target.position.set(-20, 0, 24)
  Object.assign(sun.shadow.camera, { left: -43, right: 43, top: 43, bottom: -43, near: .5, far: 120 })
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias = .03
  sun.shadow.bias = -.00025
  sun.shadow.autoUpdate = false
  frame.add(sun, sun.target)
  // One instanced light pool for all streetlamps, including the shadow-free profile.
  const falloff = pattern(128, 128, ctx => {
    const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
    gradient.addColorStop(0, '#ffe1a4aa')
    gradient.addColorStop(.55, '#f4af5644')
    gradient.addColorStop(1, '#e1882800')
    ctx.fillStyle = gradient
    ctx.fillRect(0, 0, 128, 128)
  })
  const pools = new T.InstancedMesh(plane, new T.MeshBasicMaterial({ map: falloff, transparent: true,
    blending: T.AdditiveBlending, depthWrite: false, opacity: .45 }), lamps.length)
  lamps.forEach(([x,z], i) => pools.setMatrixAt(i, new T.Matrix4().makeRotationX(-Math.PI / 2)
    .scale(new T.Vector3(6.4, 6.4, 1)).setPosition(x, .029, z)))
  frame.add(pools)
  const accents = [[-20, 5.8, 43.8], [-20, 4.8, 24], [0, 3, 4.4]].map(([x,y,z]) => {
    const light = new T.PointLight(0xffcd86, 32, 13, 1.8)
    light.position.set(x, y, z)
    frame.add(light)
    return light
  })
  let dark = false
  function setLighting(night: boolean, quality: 'low' | 'medium' | 'high') {
    if (dark !== night) {
      const previous = sky.map
      sky.map = skyGradient(night)
      previous?.dispose()
      dark = night
    }
    ambient.color.set(night ? 0x9abafb : 0xfffaff)
    ambient.groundColor.set(night ? 0x95748c : 0xdfc7aa)
    ambient.intensity = night ? 1.19 : 1.58
    sun.color.set(night ? 0xc3daff : 0xffe4bc)
    sun.intensity = night ? .93 : 2.32
    sun.position.set(night ? 14 : -55, 47.5, night ? -6 : 54)
    sun.shadow.needsUpdate = true
    luminous.color.setScalar(night ? 1.65 : .84)
    for (const material of [board.material, ...flags]) {
      material.emissiveMap = material.map
      material.emissive.setScalar(night ? .5 : 0)
    }
    pools.visible = night
    const count = !night || quality === 'low' ? 0 : quality === 'medium' ? 1 : 3
    accents.forEach((light, i) => { light.visible = i < count })
  }
  setLighting(false, 'low')
  return { sun, setHome, setLighting }
}
