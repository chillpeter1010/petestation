// Source data only. No renderer, movement simulation or browser.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import * as T from 'three'
import fs from 'node:fs'
import ts from 'typescript'

const read = path => fs.readFileSync(new URL(path, import.meta.url), 'utf8')
const runtime = name => read('../components/ballpark/runtime/' + name + '.ts')
function moduleUrl(source) {
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 }
  })
  return 'data:text/javascript;base64,' + Buffer.from(outputText).toString('base64')
}
const kit = JSON.parse(read('../assets/ballpark/scenes/scene-kit-v4.json'))
const catalog = runtime('interactionCatalog')
  .replace("import kit from '~/assets/ballpark/scenes/scene-kit-v4.json'", 'const kit=' + JSON.stringify(kit))
  .replace("from './sceneGeometry'", "from '" + moduleUrl(runtime('sceneGeometry')) + "'")
const { roomInteractions } = await import(moduleUrl(catalog))
const { WORLD_3D, rooms3d, validPose3d, resolveArrival3d, inTrigger3d } = await import(moduleUrl(runtime('world3d')))
const ids = Object.keys(rooms3d)
const legacyActions = {
  roster: 'clubhouse/player-list', coach: 'team-office/coach-workspace', manager: 'team-office/gm-workspace',
  lab: 'training-lab/lab-directory', recommendations: 'video-game-room/recommended-screen'
}
assert.deepEqual([...ids].sort(), Object.keys(kit.scenes).sort())
let doors = 0, aliases = 0, objects = 0
const clear = () => true
for (const id of ids) {
  const room = rooms3d[id]
  const portals = kit.scenes[id].portals
  const actions = roomInteractions(id, true).map(o => o.id)
  assert.deepEqual(Object.keys(room.objects).map(key => id + '/' + key).sort(), actions.sort(), id)
  objects += actions.length
  assert.deepEqual([...Object.keys(room.doors), ...Object.keys(room.aliases ?? {})].sort(),
    portals.map(p => p.id).sort(), id)
  const centers = [...Object.values(room.objects), ...Object.values(room.doors).map(d => d.center)]
  for (const [i, feet] of centers.entries()) {
    assert.ok(validPose3d(room, { feet, yaw: 0 }), id)
    for (const other of centers.slice(i + 1)) {
      assert.ok(Math.hypot(feet[0] - other[0], feet[2] - other[2]) > 2 * WORLD_3D.triggerRadius, id)
    }
  }
  for (const pose of [room.spawn, ...Object.values(room.doors).map(d => d.arrival)]) {
    assert.ok(validPose3d(room, pose), id)
    assert.ok(!centers.some(c => inTrigger3d(pose.feet, c)), id + ' arrival within trigger')
  }
  for (const portal of portals) {
    if (!portal.target.room) {
      const alias = room.aliases[portal.id]
      assert.ok(Object.hasOwn(room.objects, alias))
      assert.equal(id + '/' + alias, legacyActions[portal.id])
      aliases++
      continue
    }
    const target = room.doors[portal.id].target
    assert.deepEqual(target, { spawn: 'default', ...portal.target })
    const dest = rooms3d[target.room]
    const expected = target.spawn === 'default' ? dest.spawn : dest.doors[target.spawn].arrival
    assert.deepEqual(resolveArrival3d(target.room, target.spawn, null, 12, clear), expected)
    doors++
  }
  // Directed connectivity, including every route back from the courtyard.
  const seen = new Set([id])
  for (const src of seen) for (const door of Object.values(rooms3d[src].doors)) seen.add(door.target.room)
  assert.equal(seen.size, ids.length, id)
}

const pose = { feet: [1, 0, 3], yaw: 0.25 }
const save = { schema_version: 1, world_revision: WORLD_3D.revision, account_id: 12, room: 'campus', pose }
const arrive = (saved, spawn, allowed = clear) => resolveArrival3d('campus', spawn, saved, 12, allowed)
const campus = rooms3d.campus
assert.deepEqual(arrive(save), pose)
assert.deepEqual(arrive(save, 'clubhouse'), campus.doors.clubhouse.arrival)
assert.deepEqual(arrive(save, 'default'), campus.spawn)
assert.deepEqual(arrive(save, '__proto__'), campus.spawn)
assert.deepEqual(arrive(save, undefined, p => p !== pose), campus.spawn)
assert.equal(arrive(save, 'clubhouse', () => false), null)
for (const patch of [
  { account_id: 18 }, { schema_version: 2 }, { world_revision: kit.asset_version }, { room: 'clubhouse' },
  { pose: { x: 870, y: 881, facing: 'south' } }, { pose: { ...pose, yaw: Infinity } },
  ...[[0, 0], [0, 1, 0], [NaN, 0, 0], [32, 0, 0], [0, 0, -24]].map(feet => ({ pose: { ...pose, feet } }))
]) assert.deepEqual(arrive({ ...save, ...patch }), campus.spawn)
console.log('Metric plan validated:', { rooms: ids.length, doors, aliases, objects })

// Build only the numeric scene graph. Leave texture pixels, WebGL and input to manual review.
const manifest = JSON.parse(read('../../data/sample/petehub_ballpark_3d_plaza_v1.json'))
const planUrl = moduleUrl(runtime('plaza/campusPlan')
  .replace("from '../world3d'", "from '" + moduleUrl(runtime('world3d')) + "'"))
const { sites, paths, entrances, destinations, convert, start } = await import(planUrl)
assert.deepEqual(sites.map(s => s.id).sort(), Object.keys(campus.doors).sort())
assert.deepEqual(convert(start), campus.spawn)
assert.equal(new Set(entrances.map(e => e.object)).size, 8)
assert.equal(new Set(destinations.map(d => d.id)).size, 9)
for (const s of sites) {
  const world = convert({ feet: s.center, yaw: s.front })
  const [x,,z] = campus.doors[s.id].center
  assert.ok(Math.hypot(x - world.feet[0], z - world.feet[2]) <= .101, s.id)
}
for (const e of entrances) {
  assert.ok(roomInteractions(e.room).some(obj => obj.id === e.object), e.object)
}
const connected = new Set([paths[0]])
for (const a of connected) for (const b of paths) {
  if (Math.abs(a.x - b.x) < (a.w + b.w) / 2 && Math.abs(a.z - b.z) < (a.d + b.d) / 2) connected.add(b)
}
assert.equal(connected.size, paths.length)
for (const [i, d] of destinations.entries()) {
  assert.equal(Number(d.number), i + 1)
  const [x,,z] = d.pose.feet
  assert.ok(validPose3d(campus, convert(d.pose), [-.06, .54]), d.id)
  assert.ok(paths.some(p => Math.abs(x - p.x) <= p.w / 2 && Math.abs(z - p.z) <= p.d / 2), d.id)
  assert.ok(!entrances.some(e => inTrigger3d(d.pose.feet, e.center)), d.id)
  if (d.id !== 'plaza') {
    const yaw = Math.atan2(d.center[0] - x, d.center[2] - z)
    assert.ok(Math.cos(d.pose.yaw - yaw) > .999, d.id)
  }
}
console.log('Campus plan:', { paths: connected.size, entrances: entrances.length, destinations: destinations.length })
assert.equal(manifest.world_revision, WORLD_3D.revision)
for (const [name, hash] of Object.entries(manifest.source_sha256_lf)) {
  const text = runtime('plaza/' + name).replaceAll('\r\n', '\n')
  assert.equal(createHash('sha256').update(text).digest('hex'), hash, name)
}
const three = import.meta.resolve('three')
const patterns = runtime('plaza/surfaces')
  .replace("from 'three'", "from '" + three + "'")
  .replace(/  const canvas = document[\s\S]+?return texture/, '  return new T.Texture()')
const interiorUrl = moduleUrl(runtime('plaza/interiorPlan')
  .replace("from '../world3d'", "from '" + moduleUrl(runtime('world3d')) + "'"))
const { interiorNames, isInterior, indoorArrival, indoorPose, stationsFor, nearbyStation, lockerZ } = await import(interiorUrl)
const dividerUrl=moduleUrl(runtime('plaza/roomDividers').replace("from 'three'", "from '"+three+"'"))
const { officeWalls }=await import(dividerUrl)
const officeArtUrl=moduleUrl(runtime('plaza/officeArt').replace("from './surfaces'", "from '"+moduleUrl(patterns)+"'"))
const furnitureUrl=moduleUrl(runtime('plaza/furniture'))
const {furniture,finishes,signage}=await import(furnitureUrl)
assert.deepEqual(furniture,manifest.art.objects)
assert.deepEqual(finishes,manifest.art.materials)
assert.deepEqual(signage,manifest.art.signage)
const withFurniture=src=>src.replace("from './furniture'", "from '"+furnitureUrl+"'")
const courtUrl=moduleUrl(withFurniture(runtime('plaza/courtyard')))
const propsUrl=moduleUrl(runtime('plaza/courtProps').replace("from 'three'", "from '"+three+"'"))
const officeUrl=moduleUrl(withFurniture(runtime('plaza/buildOffice'))
  .replace("from 'three'", "from '"+three+"'")
  .replace("from './roomDividers'", "from '"+dividerUrl+"'")
  .replace("from './surfaces'", "from '"+moduleUrl(patterns)+"'")
  .replace("from './officeArt'", "from '"+officeArtUrl+"'"))
const { buildInterior } = await import(moduleUrl(withFurniture(runtime('plaza/buildInterior'))
  .replace("from './courtyard'", "from '"+courtUrl+"'")
  .replace("from './courtProps'", "from '"+propsUrl+"'")
  .replace("from './buildOffice'", "from '"+officeUrl+"'")
  .replace("from './amenities'", "from '" + moduleUrl(runtime('plaza/amenities')) + "'")
  .replace("from 'three'", "from '" + three + "'")
  .replace("from './surfaces'", "from '" + moduleUrl(patterns) + "'")
  .replace("from './interiorPlan'", "from '" + interiorUrl + "'")))
const { plazaCheckpoint, arriveAtPlaza } = await import(moduleUrl(runtime('plaza/plazaSession')
  .replace("from './campusPlan'", "from '" + planUrl + "'")
  .replace("from './interiorPlan'", "from '" + interiorUrl + "'")
  .replace("from '../world3d'", "from '" + moduleUrl(runtime('world3d')) + "'")))
assert.ok(!isInterior('__proto__') && !isInterior('campus') && !isInterior('game-center'))
assert.deepEqual(Object.keys(interiorNames).sort(), [...manifest.interiors.rooms].sort())
assert.ok(isInterior('training-lab') && isInterior('video-game-room'))
assert.deepEqual(roomInteractions('video-game-room').map(row => row.kind), ['videos','videos','unavailable'])
const roomStats = {}
const { crewFor }=await import(moduleUrl(runtime('plaza/crewPlan')))
const { navigation, stops, officeSeats, seatsFor, workArea }=await import(moduleUrl(withFurniture(runtime('plaza/npcPaths'))
  .replace("from './campusPlan'", "from '" + planUrl + "'")))
function checkCrew(room, solids, stations) {
  const seats=seatsFor(room)
  assert.equal(seats.length,manifest.interactions.player_seats[room??'campus']??0)
  assert.equal(new Set(seats.map(s=>s.x+','+s.z)).size,seats.length)
  for(const point of seats) {
    assert.ok(Number.isFinite(point.yaw) && point.seat>.4 && point.seat<.65)
    if(!room) continue
    assert.ok(solids.every(s=>s.y+s.h/2<=0 || s.y-s.h/2>=WORLD_3D.actorHeight ||
      Math.abs(point.x-s.x)>s.w/2+WORLD_3D.actorRadius || Math.abs(point.z-s.z)>s.d/2+WORLD_3D.actorRadius),
      room+' seat clearance '+JSON.stringify(point))
  }
  for(const a of stops[room??'campus'].filter(p=>p.seat)) {
    assert.ok(seats.some(s=>s.x===a.x && s.z===a.z && a.yaw===s.yaw && a.seat===s.seat))
  }
  if(room==='team-office') {
    const panels=solids.filter(s=>s.slide)
    assert.deepEqual(crewFor(room).map(g=>g.desk),['coach-workspace','gm-workspace'])
    assert.equal(stops[room].length,0)
    assert.equal(officeSeats.length,2)
    for(const a of officeSeats) {
      assert.equal(a.activity,'seat')
      assert.ok(solids.some(b=>b.x===a.x && Math.abs(b.z-a.z-.5)<.01 && b.w===.68))
    }
    assert.equal(officeWalls.filter(w=>w.opening).length,4)
    assert.equal(panels.length,8)
    for (const w of officeWalls.filter(w=>w.opening)) {
      const along=w.axis==='x', u=w.opening.center
      const pair=panels.filter(({slide:s})=>s.cx===-(along?u:w.at) && s.cz===-(along?w.at:u))
      assert.equal(pair.length,2)
      assert.equal(pair[0].slide.dx+pair[1].slide.dx,0)
      assert.equal(pair[0].slide.dz+pair[1].slide.dz,0)
      assert.ok(pair.every(({slide:s})=>Math.hypot(s.dx,s.dz)>=w.opening.width/2))
    }
    return
  }
  const nav=navigation(room,solids,stations)
  const label=room??'campus'
  const skipped=stops[label].filter(p=>!nav.sites.includes(p))
  const isolated=nav.sites.filter(s=>!nav.route(nav.sites[0],s).length)
  if (skipped.length || isolated.length) console.log(label,{skipped,isolated})
  assert.equal(skipped.length+isolated.length,0,label)
  for(const i of crewFor(room).keys()) {
    const allowed=workArea(room,i)
    const sites=nav.sites.filter(allowed)
    assert.ok(sites.length>=2,label)
    assert.ok(sites.every(s=>nav.route(sites[0],s,[],allowed).length),label+' work area')
  }
  console.log(label,'crew anchors',nav.sites.length)
}
for (const room of Object.keys(interiorNames)) {
  const plan = rooms3d[room]
  const gate = entrances.find(d => d.id === plan.doors.return.target.spawn)
  if(room==='clubhouse-smoking-area') {
    assert.deepEqual(plan.doors.return.target,{room:'clubhouse',spawn:'smoking-door'})
    assert.equal(rooms3d.clubhouse.doors['smoking-door'].target.room,room)
    assert.deepEqual(crewFor(room),[])
  } else assert.equal(gate.room, room)
  const frame = new T.Group()
  const { stations, solids, setRoster, baseball } = buildInterior(frame, room, true)
  const fixtures=solids.filter(s=>s.fixture)
  assert.equal(!!baseball,room==='clubhouse')
  if(baseball) assert.equal(baseball.parent,frame)
  const count=room==='clubhouse'?manifest.interactions.shutters:room==='team-office'?manifest.interactions.drawers:0
  assert.equal(fixtures.length,count)
  assert.equal(new Set(fixtures.map(s=>s.fixture.key)).size,count)
  for(const {fixture:f} of fixtures) {
    assert.ok(!f.open && f.progress===0)
    if(f.travel) assert.ok(stations.some(s=>s.key===f.key))
    else assert.match(f.key,/^locker-([0-9]|[12][0-9]|3[01])$/)
  }
  const regular = stationsFor(room, false)
  checkCrew(room,solids,stations)
  const publicCounts={'training-lab':6,'video-game-room':4,'team-office':9,clubhouse:7,'clubhouse-smoking-area':3,'pitcher-mound':13,'batting-cages':5}
  assert.equal(regular.length,publicCounts[room])
  if(room==='team-office') {
    const visible=new T.Group()
    buildInterior(visible,room,false)
    assert.equal(visible.children.length,frame.children.length)
  }
  for (const point of [plan.spawn.feet, ...Object.values(plan.doors).map(d=>d.arrival.feet), ...stations.map(s => s.center)]) {
    const [x,,z] = point
    const clear = solids.every(s => s.y+s.h/2 <= 0 || s.y-s.h/2 >= WORLD_3D.actorHeight ||
      Math.abs(x+s.x) > s.w/2 + WORLD_3D.actorRadius || Math.abs(z+s.z) > s.d/2 + WORLD_3D.actorRadius)
    assert.ok(clear, room + ' reserved footprint ' + point)
  }
  assert.ok(!regular.some(s => s.key === 'admin-frame'))
  assert.equal(stations.length - regular.length, room === 'team-office' ? 1 : 0)
  for (const item of roomInteractions(room, true)) {
    assert.ok(stations.some(s => room + '/' + s.key === item.id), item.id)
  }
  assert.equal(stations.filter(s => /^(catcher|battery)-/.test(s.key)).length, room === 'pitcher-mound' ? 6 : 0)
  for (const [i, station] of stations.entries()) {
    const [x,y,z] = station.center
    assert.ok(validPose3d(plan, {feet: station.center, yaw:0}))
    assert.equal(nearbyStation(stations, {x:-x,y,z:-z})?.key, station.key)
    for (const other of stations.slice(i + 1)) {
      assert.ok(Math.hypot(other.center[0]-x, other.center[2]-z) > WORLD_3D.triggerRadius*2)
    }
  }
  const restored = { feet:[1, .008, -3], yaw:.7 }
  const save = plazaCheckpoint(41, restored, room)
  assert.deepEqual(indoorArrival(room, 41, save, undefined, clear), restored)
  assert.deepEqual(indoorArrival(room, 42, save, undefined, clear), indoorPose(plan.spawn))
  assert.deepEqual(indoorArrival(room, 41, save, 'return', clear), indoorPose(plan.doors.return.arrival))
  assert.deepEqual(indoorArrival(room, 41, save, undefined, p => p.yaw !== .7), indoorPose(plan.spawn))
  assert.equal(indoorArrival(room, 41, save, undefined, () => false), null)
  if(room==='clubhouse-smoking-area') {
    assert.deepEqual(indoorArrival('clubhouse',41,save,'smoking-door',clear),
      indoorPose(rooms3d.clubhouse.doors['smoking-door'].arrival))
  } else assert.deepEqual(arriveAtPlaza(41, save, 'exit-' + gate.id, clear), {feet:gate.arrival, yaw:gate.front})
  if (room === 'clubhouse') {
    for (let i=0;i<32;i++) assert.equal(nearbyStation(stations,{ x:i<16?10:-10,y:0,z:-lockerZ(i) }).locker,i)
    for(let i=16;i<32;i++) assert.ok(Math.abs(lockerZ(i)+5)>1.2+.52)
    setRoster([{ id:42, name:'Test', number:'42' }])
    setRoster([])
  }
  for (const { x,y,z,w,h,d } of solids) assert.ok([x,y,z,w,h,d].every(Number.isFinite) && Math.min(w,h,d)>0)
  let parts = 0
  frame.traverse(node => {
    if (!node.isInstancedMesh) return
    const matrix = new T.Matrix4()
    for (let i=0;i<node.count;i++) {
      node.getMatrixAt(i,matrix)
      assert.ok(matrix.elements.every(Number.isFinite) && matrix.determinant()>0)
    }
    parts += node.count
  })
  if(['team-office','pitcher-mound','clubhouse-smoking-area'].includes(room)) {
    const simple=buildInterior(new T.Group(),room,true,true)
    const id=room==='team-office'?'desk':room==='pitcher-mound'?'rack':'bench'
    const [w,h,d]=furniture[id].solid
    const anchors=rows=>rows.filter(s=>s.w===w && s.h===h && s.d===d).map(s=>[s.x,s.y,s.z])
    assert.deepEqual(anchors(simple.solids), anchors(solids))
    const expected={desk:[[6.6,.409,5.45],[-6.6,.409,5.45]],rack:[[11.45,1.29,0],[-11.45,1.29,0]],bench:[[5,.46,3]]}
    assert.equal(JSON.stringify(anchors(solids)),JSON.stringify(expected[id]))
  }
  roomStats[room] = [stations.length, solids.length, parts]
}
console.log('Room plans [stations incl. exit/admin, fixed descriptors, instances]:', roomStats)
const geometry = withFurniture(runtime('plaza/buildPlaza'))
  .replace("from './campusExterior'", "from '" + moduleUrl(runtime('plaza/campusExterior')) + "'")
  .replace("from './campusPlan'", "from '" + planUrl + "'")
  .replace("from 'three'", "from '" + three + "'")
  .replace("from '../world3d'", "from '" + moduleUrl(runtime('world3d')) + "'")
  .replace("from './surfaces'", "from '" + moduleUrl(patterns) + "'")
const { plazaFrame, buildPlaza } = await import(moduleUrl(geometry))
const frame = plazaFrame()
const solids = []
const { sun, setHome, setLighting } = buildPlaza(frame, solids)
checkCrew(undefined,solids,[])
const identityMaterials = frame.children.map(node => node.material).filter(m => m?.emissiveMap)
assert.equal(identityMaterials.length, 11)
const oldTextures = new Set(identityMaterials.map(m => m.map))
assert.equal(oldTextures.size, 2)
let disposed = 0
for (const map of oldTextures) map.addEventListener('dispose', () => disposed++)
setHome({ code: 'NYY', name: 'Yankees', primary: '#0c2340', accent: '#c4ced4' })
assert.equal(disposed, 2)
assert.ok(identityMaterials.every(m => m.map === m.emissiveMap && !oldTextures.has(m.map)))
setHome()
for (const [quality, count] of [['low', 0], ['medium', 1], ['high', 3]]) {
  setLighting(true, quality)
  assert.equal(frame.children.filter(n => n.isPointLight && n.visible).length, count)
  assert.ok(sun.intensity < 1)
  setLighting(false, quality)
  assert.equal(frame.children.filter(n => n.isPointLight && n.visible).length, 0)
  assert.ok(sun.intensity > 2)
}
for (const { x, y, z, w, h, d, round } of solids) {
  assert.ok([x, y, z, w, h, d].every(Number.isFinite) && Math.min(w, h, d) > 0)
  if (round) assert.equal(w, d)
}
const steps = solids.filter(s => s.w === 4.9 && s.h === .16)
assert.deepEqual(steps.map(s => Math.round((s.y + s.h / 2) * 100)), [48, 32, 16])
assert.deepEqual(steps.map(s => Math.round((s.z + s.d / 2) * 100)), [158, 234, 310])
assert.equal(solids.filter(s => s.d === 20 && s.h === 3.06).length, 2)
const practice = entrances.find(e => e.id === 'practice')
const gates = solids.filter(s => s.slide)
assert.equal(gates.length, 1)
const [practiceGate] = gates
assert.equal(practiceGate.x, practice.center[0])
assert.ok(practice.center[2] < practiceGate.z && practiceGate.z < practice.arrival[2])
assert.ok(practiceGate.slide.alongX && practiceGate.slide.dx >= practiceGate.w && practiceGate.h > WORLD_3D.actorHeight)
const ends = solids.filter(s => s.h === 3.06 && s.z === 20.5)
assert.equal(ends.length, 2)
for (const end of ends) {
  assert.ok(Math.abs(Math.abs(end.x - practiceGate.x) - (practiceGate.w + end.w) / 2) < 1e-6)
  assert.ok(Math.abs(Math.abs(end.x - practiceGate.x) + end.w / 2 - 4.8) < 1e-6)
}
assert.equal(solids.filter(s => s.d === 2.35 && s.h === .92).length, 8)
console.log('Fixed solid descriptors:', solids.length)
frame.updateMatrixWorld(true)
const entry = new T.Vector3().fromArray(campus.doors.clubhouse.center)
assert.ok(frame.localToWorld(new T.Vector3(0, 0, 1)).distanceTo(entry) < 1e-6)
assert.ok(sun.shadow.camera.far > sun.position.distanceTo(sun.target.position))
let instances = 0
let marker = false
frame.traverse(node => {
  assert.ok(node.matrixWorld.elements.every(Number.isFinite))
  if (node instanceof T.Mesh && node.scale.x === .45 && node.scale.y === WORLD_3D.actorHeight) {
    marker = node.position.y === WORLD_3D.actorHeight / 2
  }
  if (!(node instanceof T.InstancedMesh)) return
  instances += node.count
  const m = new T.Matrix4()
  for (let i = 0; i < node.count; i++) {
    node.getMatrixAt(i, m)
    assert.ok(m.elements.every(Number.isFinite) && m.determinant() > 0)
  }
})
assert.ok(marker && instances > 0)
const { createRuntimeLoadGate } = await import(moduleUrl(runtime('runtimeGuards')))
const gate = createRuntimeLoadGate()
const old = gate.start()
const latest = gate.start()
assert.ok(old.aborted && !gate.isCurrent(old) && gate.isCurrent(latest))
gate.cancel()
assert.ok(latest.aborted && !gate.isCurrent(latest))
console.log('Plaza data validated:', { instances, marker, revision: manifest.version })

// Numeric samples and resource ownership only. No playback or sound device.
const audioSource = runtime('plaza/campusSound').replace('new AudioContext()', 'new SampleSink()')
const sink = `
export const buffers = []
export const counters = { started: 0, stopped: 0, released: 0, suspended: 0, resumed: 0 }
class SampleSink {
  currentTime=0
  createGain() { return {gain:{setTargetAtTime(){}},connect(){},disconnect(){}} }
  createBiquadFilter() { return {frequency:{setTargetAtTime(){}},connect(node){return node},disconnect(){}} }
  createBuffer(channels, length, rate) {
    const samples = new Float32Array(length)
    buffers.push(samples)
    return { getChannelData: () => samples }
  }
  createBufferSource() {
    return { connect() {}, disconnect() {}, start() { counters.started++ }, stop() { counters.stopped++ } }
  }
  async suspend() { counters.suspended++ }
  async resume() { counters.resumed++ }
  async close() { counters.released++ }
}`
const { createCampusSound, buffers, counters } = await import(moduleUrl(audioSource + sink))
const sound = createCampusSound()
assert.equal(buffers.length, 0)
assert.ok(await sound.enable())
sound.room(true)
sound.room(false)
sound.configure(true, false)
sound.configure(true, true)
sound.configure(true, true)
sound.pause()
sound.resume()
sound.stop()
sound.stop()
assert.equal(buffers.length, 3)
for (const samples of buffers) {
  assert.equal(samples.length, 22050 * 12)
  assert.ok(samples.every(x => Number.isFinite(x) && Math.abs(x) < 1))
  assert.ok(samples.some(x => x !== 0))
}
assert.ok(buffers[0].some((x,i) => x !== buffers[1][i]))
assert.ok(buffers[1].some((x,i) => x !== buffers[2][i]))
assert.deepEqual(counters, { started: 3, stopped: 3, released: 1, suspended: 1, resumed: 2 })
console.log('Ambient sample profiles, suspension and cleanup:', counters)
const {renderRecord,records}=await import(moduleUrl(runtime('plaza/clubRadio')))
const hashes=new Set()
for(const song of records) {
  const samples=renderRecord({createBuffer(_,length,rate){
    assert.equal(rate,22050)
    const data=new Float32Array(length)
    return {getChannelData:()=>data}
  }},song).getChannelData(0)
  assert.ok(samples.every(x=>Number.isFinite(x)&&Math.abs(x)<1))
  for(let bar=0;bar<16;bar++) {
    const start=Math.floor(bar*samples.length/16)
    assert.ok(samples.subarray(start,start+10000).some(x=>Math.abs(x)>.1))
  }
  hashes.add(createHash('sha256').update(samples).digest('hex'))
}
assert.equal(hashes.size,4)
console.log('Original radio scores:',hashes.size)
