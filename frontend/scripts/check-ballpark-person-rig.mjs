// CPU-only GLB and skeletal checks. No WebGL, browser, images or interaction.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import fs from 'node:fs'
import ts from 'typescript'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const read = path => fs.readFileSync(new URL('../../' + path, import.meta.url))
const manifest = JSON.parse(read('data/sample/petehub_ballpark_person_v1.json'))
const bytes = read(manifest.runtime)
assert.equal(createHash('sha256').update(bytes).digest('hex'), manifest.sha256)
const n = bytes.readUInt32LE(12)
const data = JSON.parse(bytes.subarray(20, 20 + n))
const bin = bytes.subarray(28 + n)
data.buffers = [{ byteLength: bin.length, uri: 'data:application/octet-stream;base64,' + bin.toString('base64') }]
delete data.images
delete data.textures
for (const m of data.materials) delete m.pbrMetallicRoughness.baseColorTexture
globalThis.ProgressEvent ??= class extends Event {
  constructor(type, init) { super(type); Object.assign(this, init) }
}
const { scene } = await new GLTFLoader().parseAsync(JSON.stringify(data), '')
if (process.argv.includes('--crew')) {
  const {checkCrew}=await import('./check-ballpark-crew.mjs')
  await checkCrew((await new GLTFLoader().parseAsync(JSON.stringify(data),'')).scene)
}
const recipe = 'frontend/components/ballpark/runtime/plaza/personRig.ts'
const text = read(recipe).toString('utf8').replaceAll('\r\n', '\n')
const src = text.replace("'three'", "'" + import.meta.resolve('three') + "'")
const { outputText } = ts.transpileModule(src, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 }
})
const { createPersonRig } = await import('data:text/javascript;base64,' + Buffer.from(outputText).toString('base64'))
scene.updateMatrixWorld(true)
const meshes = []
scene.traverse(node => { if (node.isSkinnedMesh) meshes.push(node) })
const body = meshes.find(m => m.material.name === 'skin')
const position = (mesh, i) => mesh.getVertexPosition(i, new T.Vector3()).applyMatrix4(mesh.matrixWorld)
const reference = Array.from({ length: body.geometry.attributes.position.count }, (_, i) => position(body, i))
const rig = createPersonRig(scene)
const campus = new T.Group()
campus.position.set(-20, 0, 24)
campus.rotation.y = Math.PI
campus.add(scene)
scene.position.set(1.65, .006, 5.85)
campus.updateMatrixWorld(true)
const inverse = scene.matrixWorld.clone().invert()
const local = (mesh, i) => position(mesh, i).applyMatrix4(inverse)
const joint = name => scene.getObjectByName(name).getWorldPosition(new T.Vector3()).applyMatrix4(inverse)
const footStart = ['foot_l', 'foot_r', 'ball_l', 'ball_r'].map(joint)
const counts = new Set()
for (const mesh of meshes) {
  const { skinWeight: w, skinIndex: idx } = mesh.geometry.attributes
  if (counts.has(w)) continue
  counts.add(w)
  for (let i = 0; i < w.count; i++) {
    let sum = 0
    for (let k = 0; k < 4; k++) {
      const value = w.getComponent(i, k)
      assert.ok(value >= 0 && value <= 1 && idx.getComponent(i, k) < 65)
      sum += value
    }
    assert.ok(Math.abs(sum - 1) < 1e-5)
  }
}

let drift = 0, footDrift = 0, samples = 0
const peakStretch = {}
const names = ['uniform_jersey', 'uniform_cuff', 'uniform_pants', 'socks']
const clothing = meshes.filter(mesh => names.includes(mesh.material.name))
assert.equal(clothing.length, 4)
for (const pose of ['raise', 'curl', 'bend', 'squat', 'stand']) {
  for (const t of pose === 'stand' ? [0] : [0, .25, .5, .75, 1]) {
    const offset = rig.apply(pose, t, t === .5)
    samples++
    assert.ok(offset.toArray().every(Number.isFinite))
    const points = reference.map((p, i) => {
      const q = local(body, i)
      assert.ok(q.toArray().every(Number.isFinite))
      if (!t) drift = Math.max(drift, q.distanceTo(p))
      return q
    })
    for (const mesh of clothing) {
      const indices = mesh.geometry.index.array
      const name = mesh.material.name
      for (const i of new Set(indices)) assert.ok(local(mesh, i).distanceTo(points[i]) < 1e-6)
      for (let f = 0; f < indices.length; f += 3) for (let j = 0; j < 3; j++) {
        const a = indices[f + j], b = indices[f + (j + 1) % 3]
        const length = reference[a].distanceTo(reference[b])
        if (length < .004) continue
        const ratio = points[a].distanceTo(points[b]) / length
        peakStretch[name] = Math.max(peakStretch[name] ?? 0, ratio)
      }
    }
    const feet = ['foot_l', 'foot_r', 'ball_l', 'ball_r'].map(joint)
    feet.forEach((p, i) => { footDrift = Math.max(footDrift, p.distanceTo(footStart[i])) })
    if (t === 1) {
      if (pose === 'raise') assert.ok(joint('hand_l').x > .6 && joint('hand_r').x < -.6)
      if (pose === 'curl') assert.ok(joint('hand_l').y > joint('lowerarm_l').y)
      if (pose === 'bend') assert.ok(joint('Head').z > .3)
      if (pose === 'squat') assert.ok(joint('pelvis').y < .85 && joint('calf_l').z > .1)
    }
  }
}
console.log({ samples, standDriftM: drift, footDriftM: footDrift, peakStretch })
assert.ok(drift < .00001 && footDrift < .00001)
assert.ok(peakStretch.uniform_pants < 1.6 && peakStretch.uniform_jersey < 2.9)

if (process.argv.includes('--appearance')) {
  const { checkAppearance } = await import('./check-ballpark-appearance.mjs')
  checkAppearance(scene, rig, meshes, manifest)
}

if (process.argv.includes('--motion')) {
  const path = 'frontend/components/ballpark/runtime/plaza/locomotion.ts'
  const source = read(path).toString('utf8').replaceAll('\r\n', '\n')
  const js = ts.transpileModule(source.replace("'three'", "'" + import.meta.resolve('three') + "'"), {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 }
  }).outputText
  const { createLocomotion, gaits } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'))
  const motion = createLocomotion()
  const studs = meshes.filter(m => m.name.startsWith('cleat-stud-'))
  assert.equal(studs.length, 16)
  const dt = .01
  let minY = Infinity, maxWalkY = 0, maxRunY = 0, turnDrift = 0, frames = 0, loopError = 0
  const anchors = ['foot_l','foot_r','ball_l','ball_r','calf_l','calf_r','hand_l','hand_r','Head']
  const points = () => anchors.map(joint)
  function advance(gait) {
    const sample = motion.step(dt, gait)
    rig.animate(sample, false)
    const feet = points()
    assert.ok(feet.every(p => Number.isFinite(p.lengthSq())))
    let h = Infinity
    for (const shoe of studs) for (let i = 0; i < shoe.geometry.attributes.position.count; i++) {
      h = Math.min(h, local(shoe, i).y)
    }
    minY = Math.min(minY, h)
    if (sample.speed <= gaits.walk.speed) maxWalkY = Math.max(maxWalkY, h)
    else maxRunY = Math.max(maxRunY, h)
    frames++
    return feet
  }
  for (const gait of ['idle', 'walk', 'run', 'walk', 'idle']) {
    for (let i = 0; i < 80; i++) advance(gait)
    const before = points()
    for (let i = 0; i < Math.round(gaits[gait].seconds / dt); i++) advance(gait)
    points().forEach((p, i) => { loopError = Math.max(loopError, p.distanceTo(before[i])) })
    rig.animate(motion.step(0, gait), true)
    points().forEach((p, i) => assert.ok(p.distanceTo(before[i]) < .00001))
  }
  let minAnkleSpacing = Infinity
  for (const direction of [1, -1]) {
    motion.turn(direction)
    for (let i = 0; i < 96; i++) {
      const previous = points()
      const after = advance('idle')
      const support = (i < 32 || i >= 64) === (direction > 0) ? 1 : 0
      minAnkleSpacing = Math.min(minAnkleSpacing, Math.hypot(after[0].x - after[1].x, after[0].z - after[1].z))
      for (const j of [support, support + 2]) turnDrift = Math.max(turnDrift, previous[j].distanceTo(after[j]))
    }
    assert.ok(!motion.turning)
  }
  assert.ok(Math.abs(motion.step(0, 'idle').yaw) < .00001)
  for (let i = 0; i < 100; i++) advance('run')
  motion.turn(1)
  for (let i = 0; i < 230; i++) advance('run')
  const final = motion.step(0, 'run')
  assert.equal(final.yaw, Math.PI / 2)
  assert.equal(final.speed, gaits.run.speed)
  // Sample the free-walk pose layer on the fixed rig. No controller, scene physics or inputs.
  const playerSource = path.replace('locomotion.ts', 'playerMotion.ts')
  const layer = read(playerSource).toString('utf8').replaceAll('\r\n', '\n')
  const playerJS = ts.transpileModule(layer.replace("'three'", "'" + import.meta.resolve('three') + "'"), {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 }
  }).outputText
  const {createPlayerMotion, playerPace} = await import('data:text/javascript;base64,'+Buffer.from(playerJS).toString('base64'))
  const player = createPlayerMotion(), cycle = createLocomotion()
  const actions = new Set()
  let poseSamples = 0, minStud = Infinity, sprintFlight = 0
  function samplePose(speed, indoors = false, turn = 0, reduced = false) {
    const pose = player.advance(dt, speed, speed * dt, turn, speed > 0, indoors, reduced)
    actions.add(pose.action)
    assert.ok(Math.abs(pose.cycles * pose.stride - speed*dt) < 1e-8)
    const sample = cycle.step(dt,'idle',speed,pose)
    rig.animate(sample,false)
    assert.ok(points().every(p=>Number.isFinite(p.lengthSq())))
    poseSamples++
    let height = Infinity
    for (const shoe of studs) for (let i=0;i<shoe.geometry.attributes.position.count;i++) {
      height = Math.min(height,local(shoe,i).y)
    }
    minStud = Math.min(minStud,height)
    if (speed === playerPace.outside.sprint) sprintFlight = Math.max(sprintFlight,height)
    return pose
  }
  for (const indoors of [false,true]) {
    const pace = indoors ? playerPace.inside : playerPace.outside
    for(const v of [pace.walk,pace.run,pace.sprint]) {
      for(let i=0;i<110;i++) samplePose(v, indoors)
      samplePose(v,indoors,.05)
    }
    for(let i=0;i<50;i++) samplePose(pace.sprint*(1-i/50),indoors)
    samplePose(0,indoors)
    player.reset()
    cycle.reset()
    assert.equal(player.view,0)
  }
  // Probe the three idle envelopes and the reduced motion fallback.
  for (const second of [5,12,19]) {
    player.reset()
    player.advance(second,0,0,0,false,false,false)
    samplePose(0)
    const quiet = samplePose(0,false,0,true)
    assert.ok(!quiet.glance && !quiet.stretch && !quiet.adjust)
  }
  assert.ok(minStud > -.001 && sprintFlight > .01)
  assert.deepEqual([...actions].sort(),['adjust','brake','idle','look','run','sprint','start','stretch','turn','walk'])
  // World grip follows either posed hand, even with a rotated parent. No walking or scene physics.
  const grips = []
  for (const hand of ['l','r']) for (const [sit,grip,reach] of [[0,0,1],[0,1,0],[1,1,0]]) {
    const pose = {sit,seatHeight:.57,stretch:0,glance:0,hand,grip,reach}
    rig.animate(cycle.step(0,'idle',0),false,pose)
    const point=rig.gripPoint(hand,new T.Vector3()).applyMatrix4(inverse)
    assert.ok(Number.isFinite(point.lengthSq()))
    assert.ok(Math.abs(point.distanceTo(joint('middle_01_'+hand))-.045)<.00001)
    assert.ok(hand==='l'?point.x>0:point.x<0)
    if(reach) {
      assert.ok(Math.abs(Math.abs(point.x)-.226)<.012 && Math.abs(point.z-.57)<.012)
      assert.ok(Math.abs(point.y+.008-.947)<.018)
    }
    grips.push([hand,sit,grip,reach,...point.toArray().map(v=>+v.toFixed(4))])
  }
  const gripSamples = grips.length
  let courtSamples=0
  for(const hand of ['l','r']) for(const lift of [0,.25,.5,.75,1]) {
    rig.animate(cycle.step(0,'idle',0),false,{hand,sit:0,seatHeight:.487,grip:1,lift,stretch:0,glance:0})
    const palm=rig.gripPoint(hand,new T.Vector3()).applyMatrix4(inverse)
    assert.ok(Number.isFinite(palm.lengthSq()))
    if(lift===1) {
      const target=joint('Head').add(new T.Vector3(0,.033,.19))
      console.log('Court palm target error (m)',hand,palm.distanceTo(target),target.toArray())
      assert.ok(palm.distanceTo(target)<.012)
    }
    courtSamples++
  }
  for(const lean of [0,.5,1]) {
    rig.animate(cycle.step(0,'idle',0),false,{sit:1,seatHeight:.487,lean,stretch:0,glance:0})
    assert.ok(Number.isFinite(joint('Head').lengthSq()))
    courtSamples++
  }
  console.log('Grip anchors [hand, seated, grip, reach, x, y, z]',grips)
  const checks = { frames, minY, maxWalkY, maxRunY, turnDrift, loopError, minAnkleSpacing, poseSamples, gripSamples, courtSamples, minStud, sprintFlight }
  console.log(checks)
  assert.ok(minY > -.001 && maxWalkY < .005 && maxRunY > .01)
  assert.ok(loopError < .00001 && turnDrift < .0001 && minAnkleSpacing > .16)
  rig.apply('stand', 0, false)
  if (process.argv.includes('--record')) {
    const report = {
      id: 'park-locomotion-v1', generated_at: new Date().toISOString(), three: T.REVISION,
      skeleton: 'park-person-rig-v1', glb_sha256: manifest.sha256, gaits,
      player: { source: playerSource, sha256_lf: createHash('sha256').update(layer).digest('hex'),
        speeds_m_s: playerPace, actions: [...actions].sort() },
      source: path, sha256_lf: createHash('sha256').update(source).digest('hex'),
      rig_sha256_lf: createHash('sha256').update(text).digest('hex'),
      provenance: 'Petehub procedural gait over B1 Quaternius CC0 model. No imported clips.',
      units: 'Metres, seconds, local +Z forward, feet at origin. No root translation. Three-step 90 degree turn.',
      checks, dt, scope: 'CPU joint and stud samples only, no visual, interaction or device acceptance.'
    }
    fs.writeFileSync(new URL('../../data/sample/petehub_ballpark_locomotion_v1.json', import.meta.url),
      JSON.stringify(report, null, 2) + '\n')
  }
}

if (process.argv.includes('--record')) {
  const report = {
    id: 'park-person-rig-v1', generated_at: new Date().toISOString(), tools: { node: process.version, three: T.REVISION },
    asset_manifest: 'data/sample/petehub_ballpark_person_v1.json', asset_revision: manifest.revision,
    glb_sha256: manifest.sha256, recipe, recipe_sha256_lf: createHash('sha256').update(text).digest('hex'),
    source: manifest.source_url, author: manifest.author, license: manifest.license,
    skeleton: body.skeleton.bones.map(b => [b.name, b.parent.name]),
    coordinates: manifest.space, starting_pose: 'B1 revision 2 standing, distinct from bind T-pose',
    deformation: 'Shared skin. Up to four influences. Shoulder neighbourhood, elbow, hip and knee weights adjusted once per instance.',
    root_motion: false, clips: [], poses: ['stand', 'raise', 'curl', 'bend', 'squat'],
    shoe_anchor: 'Ankle and ball joints fixed in model space for symmetric bends',
    source_check: { samples, max_stand_drift_m: drift, max_foot_joint_drift_m: footDrift,
      max_edge_ratio_min_length_4mm: peakStretch },
    scope: 'CPU geometry only. No visual or device acceptance.'
  }
  fs.writeFileSync(new URL('../../data/sample/petehub_ballpark_person_rig_v1.json', import.meta.url),
    JSON.stringify(report, null, 2) + '\n')
}
