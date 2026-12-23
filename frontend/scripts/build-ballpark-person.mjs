// Rebuild from the local, editable CC0 glTF. The source and In game GLB are read-only.
// node frontend/scripts/build-ballpark-person.mjs [--check]
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import fs from 'node:fs'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const root = new URL('../../', import.meta.url)
const source = 'output/ballpark/f2-character-source-v1/'
const target = 'frontend/assets/ballpark/characters3d/park-person-v1.glb'
const record = 'data/sample/petehub_ballpark_person_v1.json'
const read = path => fs.readFileSync(new URL(path, root))
const hash = data => createHash('sha256').update(data).digest('hex')
const original = JSON.parse(read('data/sample/petehub_replay_actor_manifest_v1.json'))
const sourceHashes = {}
function load(filename) {
  const bytes = read(source + filename)
  sourceHashes[filename] = hash(bytes)
  assert.equal(sourceHashes[filename], original.source_hashes[filename], filename)
  return bytes
}

load('LICENSE-Quaternius.txt')
const g = JSON.parse(load('actor-base-v1.gltf').toString('utf8'))
let bin = load(g.buffers[0].uri)
const height = 1.80
// Width and depth factors from sole to crown. Keep the cranium, hands and
// footwear at their original aspect ratio. Shift wrists instead of shortening fingers.
const sections = [
  [0, 1, 1], [.26, 1, 1], [.65, .93, .95], [.98, .87, .86],
  [1.14, .81, .78], [1.34, .84, .77], [1.48, .85, .84], [1.56, .94, .94], [1.6, 1, 1]
]
function shape(x, y, z) {
  const i = sections.findIndex(row => row[0] > y)
  if (i <= 0) return [x, y, z]
  const a = sections[i - 1], b = sections[i]
  const t = T.MathUtils.smootherstep(y, a[0], b[0])
  const width = T.MathUtils.lerp(a[1], b[1], t)
  const depth = T.MathUtils.lerp(a[2], b[2], t)
  const arm = T.MathUtils.smoothstep(Math.abs(x), .21, .41)
  const side = Math.sign(x)
  return [T.MathUtils.lerp(x * width, x - side * .036, arm),
    T.MathUtils.lerp(y, 1.455 + (y - 1.455) * .87, arm * (1 - T.MathUtils.smoothstep(Math.abs(x), .47, .66))),
    T.MathUtils.lerp(z * depth, z, arm)]
}

function floats(id, size) {
  const accessor = g.accessors[id], view = g.bufferViews[accessor.bufferView]
  assert.equal(accessor.componentType, 5126)
  assert.equal(view.byteStride ?? size * 4, size * 4)
  return new Float32Array(bin.buffer, bin.byteOffset + (view.byteOffset ?? 0) + (accessor.byteOffset ?? 0), accessor.count * size)
}

// Work in the original T-pose. +Y on the outstretched arms becomes the
// outside of the lowered sleeves. Use the undressed station to exclude ribs.
// station, vertical offset, thickness, depth, fore/aft offset (metres)
const sleeve = [
  [.210, 0, 1, 1, 0], [.241, -.006, .97, .98, .002],
  [.271, .007, .91, .97, .005], [.307, .030, .93, .94, .009],
  [.350, .025, .92, .91, .013], [.393, .024, .89, .89, .014],
  [.431, .004, .86, .86, .012], [.466, -.006, .82, .85, .009],
  [.495, -.009, .77, .86, .007], [.530, -.004, .86, .93, .003],
  [.575, 0, 1, 1, 0]
]
function fit(x, y, z, station) {
  const p = shape(x, y, z)
  const i = sleeve.findIndex(row => row[0] > station)
  if (i <= 0 || y < 1.25) return p
  const a = sleeve[i - 1], b = sleeve[i]
  const t = (station - a[0]) / (b[0] - a[0])
  function sample(k) {
    const left = sleeve[Math.max(0, i - 2)][k], right = sleeve[Math.min(sleeve.length - 1, i + 1)][k]
    const u = (b[k] - left) * .5, v = (right - a[k]) * .5
    return a[k] + t * (u + t * (3 * (b[k] - a[k]) - 2 * u - v + t * (2 * (a[k] - b[k]) + u + v)))
  }
  p[1] = 1.445 + (p[1] - 1.445) * sample(2) + sample(1)
  p[2] = -.065 + (p[2] + .065) * sample(3) + sample(4)
  return p
}

const body = g.meshes.find(m => m.name === 'BaseballMaleSkinned').primitives[0].attributes
const undressed = floats(23, 3) // retained Quaternius source POSITION, before the garment fit
const positions = new Set()
for (const mesh of g.meshes) for (const p of mesh.primitives) {
  const { POSITION: id, NORMAL: normal } = p.attributes
  if (positions.has(id)) continue
  positions.add(id)
  const XYZ = floats(id, 3), normals = floats(normal, 3)
  const box = new T.Box3()
  const step = .0001
  for (let i = 0; i < XYZ.length; i += 3) {
    const x = XYZ[i], y = XYZ[i + 1], z = XYZ[i + 2]
    const station = id === body.POSITION ? Math.abs(undressed[i]) : 0
    const point = new T.Vector3(...fit(x, y, z, station))
    // Transform original split normals by the local Jacobian of the fitted surface.
    const basis = new T.Matrix4().makeBasis(
      new T.Vector3(...fit(x + step, y, z, station + Math.sign(x) * step)).sub(point).divideScalar(step),
      new T.Vector3(...fit(x, y + step, z, station)).sub(point).divideScalar(step),
      new T.Vector3(...fit(x, y, z + step, station)).sub(point).divideScalar(step))
    assert.ok(basis.determinant() > 0)
    new T.Vector3().fromArray(normals, i).applyNormalMatrix(new T.Matrix3().getNormalMatrix(basis)).toArray(normals, i)
    point.toArray(XYZ, i)
    box.expandByPoint(new T.Vector3().fromArray(XYZ, i))
  }
  Object.assign(g.accessors[id], { min: box.min.toArray(), max: box.max.toArray() })
  delete g.accessors[normal].min
  delete g.accessors[normal].max
}

// Retain the inherited hierarchy, names, and vertex weights. Move existing
// bind landmarks with the same function as the mesh before posing the arms.
const nodes = g.nodes.map(n => {
  const o = new T.Object3D()
  o.name = n.name
  if (n.translation) o.position.fromArray(n.translation)
  if (n.scale) o.scale.fromArray(n.scale)
  if (n.rotation) o.quaternion.fromArray(n.rotation)
  return o
})
g.nodes.forEach((n, i) => n.children?.forEach(c => nodes[i].add(nodes[c])))
const armature = nodes[g.scenes[0].nodes[0]]
armature.updateMatrixWorld(true)
const skin = g.skins[0]
const offsets = floats(skin.inverseBindMatrices, 16)
const landmarks = nodes.map(o => new T.Vector3(...shape(...o.getWorldPosition(new T.Vector3()).toArray())))
armature.traverse(o => {
  const i = nodes.indexOf(o)
  const j = skin.joints.indexOf(i)
  if (j < 0) return
  o.position.copy(o.parent.worldToLocal(landmarks[i].clone()))
  g.nodes[i].translation = o.position.toArray()
  o.updateWorldMatrix(true, false)
  o.matrixWorld.clone().invert().toArray(offsets, j * 16)
})
const axisX = new T.Vector3(1, 0, 0), axisZ = new T.Vector3(0, 0, 1)
function pose(name, axis, degrees) {
  const o = armature.getObjectByName(name)
  const parent = o.parent.getWorldQuaternion(new T.Quaternion())
  const delta = new T.Quaternion().setFromAxisAngle(axis, T.MathUtils.degToRad(degrees))
  o.quaternion.premultiply(parent.clone().invert().multiply(delta).multiply(parent)).normalize()
  g.nodes[nodes.indexOf(o)].rotation = o.quaternion.toArray()
}
for (const [side, sign] of [['l', 1], ['r', -1]]) {
  pose('upperarm_' + side, axisZ, -sign * 72)
  pose('lowerarm_' + side, axisZ, -sign * 16)
  pose('lowerarm_' + side, axisX, -18)
  pose('hand_' + side, axisX, 10)
  for (const [i, digit] of ['index', 'middle', 'ring', 'pinky'].entries()) {
    pose(digit + '_01_' + side, axisZ, -sign * (6 + i * 2))
    pose(digit + '_02_' + side, axisZ, -sign * (10 + i * 3))
    pose(digit + '_03_' + side, axisZ, -sign * 7)
  }
}

// Cut the actual indexed surface, retaining one shared seam on both materials.
// Planes are defined on the standing body so bent sleeves still have even bands.
function tailor() {
  armature.updateMatrixWorld(true)
  const bones = skin.joints.map((id, j) => nodes[id].matrixWorld.clone()
    .multiply(new T.Matrix4().fromArray(offsets, j * 16)))
  const parts = g.meshes.flatMap(m => m.primitives).filter(p => p.attributes.POSITION === body.POSITION)
  const readArray = id => {
    const a = g.accessors[id], v = g.bufferViews[a.bufferView]
    const Type = { 5121: Uint8Array, 5123: Uint16Array, 5126: Float32Array }[a.componentType]
    assert.ok(!a.byteOffset && !v.byteStride)
    return new Type(bin.buffer, bin.byteOffset + v.byteOffset, v.byteLength / Type.BYTES_PER_ELEMENT)
  }
  const arrays = Object.fromEntries(Object.entries(body).map(([name, id]) => [name, [...readArray(id)]]))
  const { POSITION: xyz, NORMAL: normals, JOINTS_0: joints, WEIGHTS_0: weights } = arrays
  function transform(i) {
    const m = new T.Matrix4()
    m.elements.fill(0)
    for (let j = 4 * i; j < 4 * i + 4; j++) {
      const values = bones[joints[j]].elements
      for (let k = 0; k < 16; k++) m.elements[k] += weights[j] * values[k]
    }
    return m
  }
  const posed = Array.from({ length: xyz.length / 3 }, (_, i) =>
    new T.Vector3().fromArray(xyz, i * 3).applyMatrix4(transform(i)))
  const cuts = new Map()
  function split(a, b, t, plane) {
    const key = [plane, Math.min(a, b), Math.max(a, b)].join(':')
    if (cuts.has(key)) return cuts.get(key)
    const id = posed.length
    cuts.set(key, id)
    const influence = new Map()
    for (const [i, fraction] of [[a, 1 - t], [b, t]]) {
      for (let j = i * 4; j < i * 4 + 4; j++) {
        influence.set(joints[j], (influence.get(joints[j]) ?? 0) + fraction * weights[j])
      }
    }
    const top = [...influence.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 4)
    const total = top.reduce((sum, entry) => sum + entry[1], 0)
    assert.ok(total > 0)
    for (let k = 0; k < 4; k++) {
      joints.push(top[k]?.[0] ?? 0)
      weights.push((top[k]?.[1] ?? 0) / total)
    }
    // Invert the blended skin matrix once, so the new point stays on the
    // original posed edge even where adjacent vertices use different bones.
    const point = posed[a].clone().lerp(posed[b], t)
    posed.push(point)
    const matrix = transform(id)
    assert.ok(matrix.determinant() > .01)
    xyz.push(...point.clone().applyMatrix4(matrix.invert()).toArray())
    const normal = new T.Vector3().fromArray(normals, a * 3)
      .lerp(new T.Vector3().fromArray(normals, b * 3), t).normalize()
    normals.push(...normal.toArray())
    for (const uv of [arrays.TEXCOORD_0, arrays.TEXCOORD_1]) {
      for (let k = 0; k < 2; k++) uv.push(T.MathUtils.lerp(uv[2 * a + k], uv[2 * b + k], t))
    }
    return id
  }

  const buckets = new Map(parts.map(p => [g.materials[p.material].name, []]))
  function emit(poly, name) {
    const out = buckets.get(name)
    for (let j = 2; j < poly.length; j++) out.push(poly[0], poly[j - 1], poly[j])
  }
  function cut(poly, plane, distance, material) {
    const below = [], above = []
    for (let k = 0; k < poly.length; k++) {
      const a = poly[k], b = poly[(k + 1) % poly.length]
      const da = distance(posed[a]), db = distance(posed[b])
      if (da <= 0) below.push(a)
      if (da >= 0) above.push(a)
      if (da * db < 0) {
        const id = split(a, b, da / (da - db), plane)
        below.push(id)
        above.push(id)
      }
    }
    emit(below, material)
    return above
  }
  const cuff = p => p.y - .24 * (p.z + .06)
  for (const part of parts) {
    const idx = readArray(part.indices)
    for (let k = 0; k < idx.length; k += 3) {
      let poly = [...idx.subarray(k, k + 3)]
      // Use the extended-arm rest coordinates to distinguish hands from hips.
      if (poly.every(i => Math.abs(undressed[i * 3]) > .32 && undressed[i * 3 + 1] > 1.25)) {
        poly = cut(poly, 'wrist', p => cuff(p) - 1.174, 'skin')
        poly = cut(poly, 'sleeve', p => cuff(p) - 1.215, 'uniform_cuff')
        emit(poly, 'uniform_jersey')
      } else {
        poly = cut(poly, 'sock', p => p.y - .33, 'socks')
        poly = cut(poly, 'waist', p => p.y - .99, 'uniform_pants')
        poly = cut(poly, 'collar', p => p.y - 1.56, 'uniform_jersey')
        emit(poly, 'skin')
      }
    }
  }
  // Repack only the changed buffer views. All five primitives still refer
  // to identical position, normal, UV and skin accessors at every join.
  const updated = new Map()
  function replace(id, values, count) {
    const a = g.accessors[id]
    const typed = new (readArray(id).constructor)(values)
    a.count = count
    updated.set(a.bufferView, Buffer.from(typed.buffer))
  }
  assert.ok(posed.length < 65536)
  for (const [name, id] of Object.entries(body)) replace(id, arrays[name], posed.length)
  for (const part of parts) {
    const indices = buckets.get(g.materials[part.material].name)
    assert.ok(indices.length)
    replace(part.indices, indices, indices.length)
  }
  const box = new T.Box3().setFromArray(new Float32Array(xyz))
  Object.assign(g.accessors[body.POSITION], { min: box.min.toArray(), max: box.max.toArray() })
  const packed = []
  let offset = 0
  for (const [id, view] of g.bufferViews.entries()) {
    const data = updated.get(id) ?? bin.subarray(view.byteOffset, view.byteOffset + view.byteLength)
    const padding = (4 - data.length % 4) % 4
    packed.push(data, Buffer.alloc(padding))
    Object.assign(view, { byteOffset: offset, byteLength: data.length })
    offset += data.length + padding
  }
  bin = Buffer.concat(packed)
  return cuts.size
}
const seamVertices = tailor()

// Plain practice kit. Preserve the original face and eye UVs and image bytes.
const colors = {
  uniform_jersey: '#155658', uniform_cuff: '#efa63a', uniform_pants: '#d3d4ca',
  socks: '#152c32', cleats: '#172328', cleat_outsole: '#f0e5cd', cleat_laces: '#dce4dc'
}
for (const m of g.materials) {
  const pbr = m.pbrMetallicRoughness
  if (colors[m.name]) pbr.baseColorFactor = [...new T.Color(colors[m.name]).toArray(), 1]
  if (m.name === 'eyes') pbr.roughnessFactor = .32
  if (m.name === 'hair') {
    // Keep the eyebrow alpha silhouette without the grey tint or gloss.
    m.alphaMode = 'MASK'
    pbr.baseColorFactor = [0, 0, 0, 1]
    pbr.roughnessFactor = 1
    m.extensions = { KHR_materials_unlit: {} }
    g.extensionsUsed = [...new Set([...(g.extensionsUsed ?? []), 'KHR_materials_unlit'])]
  }
}
delete g.animations
g.asset.generator = 'Petehub park-person-v1'
g.extras = { id: 'park-person-v1', height_m: height, forward: '+Z', source_url: original.source_url }
g.scenes[0].name = 'park-person-v1'

// Structural parse only. Do not decode images or initialize a renderer.
globalThis.ProgressEvent ??= class extends Event {
  constructor(type, init) { super(type); Object.assign(this, init) }
}
async function measure(json, bytes) {
  const data = structuredClone(json)
  data.buffers = [{ byteLength: bytes.length, uri: 'data:application/octet-stream;base64,' + bytes.toString('base64') }]
  delete data.images
  delete data.textures
  for (const m of data.materials) delete m.pbrMetallicRoughness.baseColorTexture
  const { scene, animations } = await new GLTFLoader().parseAsync(JSON.stringify(data), '')
  assert.equal(animations.length, 0)
  scene.updateMatrixWorld(true)
  const bounds = new T.Box3()
  const point = new T.Vector3()
  let triangles = 0
  const seams = new Map(), owners = new Map()
  scene.traverse(mesh => {
    if (!mesh.isMesh) return
    assert.ok(mesh.isSkinnedMesh)
    assert.equal(mesh.skeleton.bones.length, 65)
    const index = mesh.geometry.index
    const name = mesh.material.name
    if (name === 'hair') {
      assert.ok(mesh.material.isMeshBasicMaterial && mesh.material.alphaTest > 0)
      assert.equal(mesh.material.color.getHex(), 0)
    }
    triangles += index.count / 3
    // Only count referenced vertices. Skin and clothing share the same attributes.
    for (const i of new Set(index.array)) {
      mesh.getVertexPosition(i, point).applyMatrix4(mesh.matrixWorld)
      assert.ok(point.toArray().every(Number.isFinite))
      bounds.expandByPoint(point)
      if (!['skin', 'uniform_jersey', 'uniform_cuff', 'uniform_pants', 'socks'].includes(name)) continue
      if (owners.has(i)) {
        const key = [owners.get(i), name].sort().join('/')
        if (!seams.has(key)) seams.set(key, [])
        seams.get(key).push(key.includes('cuff') ? point.y - .24 * point.z : point.y)
      }
      owners.set(i, name)
    }
  })
  assert.equal(seams.size, 5)
  for (const [key, values] of seams) {
    assert.ok(values.length > 20 && Math.max(...values) - Math.min(...values) < .00001, key)
  }
  const joint = name => scene.getObjectByName(name).getWorldPosition(new T.Vector3())
  return { bounds, triangles, joint }
}
const initial = await measure(g, bin)
const scale = height / initial.bounds.getSize(new T.Vector3()).y
// The root wraps the entire skin and skeleton together. No per-mesh scaling.
g.nodes.push({ name: 'park_origin', scale: [scale, scale, scale],
  translation: [0, -initial.bounds.min.y * scale, 0], children: g.scenes[0].nodes })
g.scenes[0].nodes = [g.nodes.length - 1]
const chunks = [bin]
let length = bin.length
function align() {
  const padding = (4 - length % 4) % 4
  if (padding) chunks.push(Buffer.alloc(padding))
  length += padding
}
for (const image of g.images) {
  align()
  const bytes = load(image.uri)
  delete image.uri
  image.bufferView = g.bufferViews.push({ buffer: 0, byteOffset: length, byteLength: bytes.length }) - 1
  chunks.push(bytes)
  length += bytes.length
}
align()
g.buffers = [{ byteLength: length }]
const json = Buffer.from(JSON.stringify(g))
const padded = Buffer.concat([json, Buffer.alloc((4 - json.length % 4) % 4, 32)])
const words = (...values) => {
  const out = Buffer.alloc(4 * values.length)
  values.forEach((v, i) => out.writeUInt32LE(v, i * 4))
  return out
}
const glb = Buffer.concat([words(0x46546c67, 2, 28 + padded.length + length, padded.length, 0x4e4f534a),
  padded, words(length, 0x004e4942), ...chunks])
assert.equal(glb.readUInt32LE(8), glb.length)
const { bounds, triangles, joint } = await measure(JSON.parse(glb.subarray(20, 20 + padded.length)), glb.subarray(28 + padded.length))
const round = n => {
  const value = Number(n.toFixed(5))
  return Object.is(value, -0) ? 0 : value
}
const size = bounds.getSize(new T.Vector3()).toArray().map(round)
const span = (a, b) => round(joint(a).distanceTo(joint(b)))
const metrics = { size_m: size, ground_m: round(bounds.min.y), shoulder_joint_span_m: span('upperarm_l', 'upperarm_r'),
  wrist_m: joint('hand_l').toArray().map(round), head_joint_m: round(joint('Head').y) }
assert.ok(Math.abs(metrics.ground_m) < 1e-5)
assert.equal(size[1], height)
assert.ok(triangles > original.triangles && seamVertices > 0)
assert.ok(size[0] > .49 && size[0] < .82 && size[2] < .48)
for (const side of ['l', 'r']) {
  const wrist = joint('hand_' + side)
  assert.ok(wrist.y > .85 && wrist.y < 1.06 && Math.abs(wrist.x) > .21 && Math.abs(wrist.x) < .35)
  assert.ok(joint('middle_04_leaf_' + side).y < wrist.y)
}
const manifest = {
  id: g.extras.id, version: 1, revision: 2, author: 'Quaternius / Petehub', source_url: original.source_url,
  license: original.license, license_file: source + 'LICENSE-Quaternius.txt',
  editable_source: source + 'actor-base-v1.gltf', source_hashes: sourceHashes,
  builder: 'frontend/scripts/build-ballpark-person.mjs',
  recipe_sha256_lf: hash(fs.readFileSync(new URL(import.meta.url), 'utf8').replaceAll('\r\n', '\n')),
  tools: { node: process.version, three: T.REVISION },
  modifications: 'Fit torso, upper arms and bind landmarks. Relax fingers. Cut shared seams on the posed body. Interpolate skin weights at new vertices. Black masked eyebrows. No replay clips.',
  seam_vertices: seamVertices,
  runtime: target, sha256: hash(glb), bytes: glb.length, triangles, ...metrics,
  space: 'metres, Y up, local +Z front, origin at ground between feet',
  skeleton: 'Quaternius inherited 65 joints, fitted bind, static pose only', clips: [],
  lod: 'single mesh tier, embedded original PNGs, no geometry compression'
}
if (process.argv.includes('--check')) {
  const saved = JSON.parse(read(record))
  assert.ok(read(target).equals(glb))
  const { built_at, tools, ...contract } = saved
  const { tools: current, ...expected } = manifest
  assert.deepEqual(contract, expected)
} else {
  fs.writeFileSync(new URL(target, root), glb)
  fs.writeFileSync(new URL(record, root), JSON.stringify({ ...manifest, built_at: new Date().toISOString() }, null, 2) + '\n')
}
console.log({ triangles, bytes: glb.length, ...metrics })
