// CPU-only checks for the preview accessories and the shared, skinned surface.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { createHash } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import { buildSync } from 'esbuild'
import * as T from 'three'

const root = new URL('../../', import.meta.url)
const plaza = 'frontend/components/ballpark/runtime/plaza/'
const sources = ['appearance', 'uniform', 'headwear', 'look', 'personRig'].map(name => plaza + name + '.ts')
sources.push('frontend/config/ballparkUniform.ts', 'frontend/config/mlbTeams.ts')
const bundle = buildSync({
  stdin: { resolveDir: fileURLToPath(root), loader: 'ts', contents: `
    export * from './${plaza}appearance'
    export * from './${plaza}look'
    export * from './${plaza}uniform'
    export { ballparkTeamPalette } from './frontend/config/ballparkUniform'
    export { MLB_TEAMS } from './frontend/config/mlbTeams'` },
  alias: { '~': fileURLToPath(new URL('frontend', root)) },
  format: 'esm', write: false, bundle: true, external: ['three']
})
const script = bundle.outputFiles[0].text.replaceAll('"three"', JSON.stringify(import.meta.resolve('three')))
const { createAppearance, initialLook, readLook, ballparkTeamPalette, MLB_TEAMS, kitColors, cuts, builds, faces } =
  await import('data:text/javascript;base64,' + Buffer.from(script).toString('base64'))

export function checkAppearance(scene, rig, meshes, manifest) {
  const saved = { ...initialLook(), version: 1, team: 'NYY', cap: false, jaw: -100, nose: 100 }
  const known = team => !!ballparkTeamPalette(team)
  assert.deepEqual({ ...readLook(saved, known), version: 1 }, saved)
  for (const bad of [null, { version: 1 }, { ...saved, version: 2 }, { ...saved, team: 'bad' },
    { ...saved, cap: 1 }, { ...saved, hair: 7 }, { ...saved, eyes: 2 }, { ...saved, face: -1 }]) {
    assert.equal(readLook(bad, known), null)
  }
  const base = { ...initialLook(), primary: '#155658', accent: '#efa63a' }
  const apply = createAppearance(scene, rig.thighSides)
  const surface = meshes.find(m => m.material.name === 'skin')
  const kit = meshes.find(m => m.material.name === 'uniform_jersey')
  const head = scene.getObjectByName('Head')
  const gear = head.getObjectByName('park-headwear')
  const localAnchor = gear.matrix.clone()
  const vertices = surface.geometry.attributes.position
  const original = vertices.array.slice()
  apply({ ...base, build: 0 })
  const sides = new Set()
  for (const i of meshes.find(m => m.material.name === 'uniform_pants').geometry.index.array) {
    const side = rig.thighSides[i], y = original[3 * i + 1]
    if (y > .76 && y < .83 && original[3 * i] * side < 0) {
      assert.ok(vertices.getX(i) * side > 0, 'Lean inner thigh crosses the centre line')
      sides.add(side)
    }
  }
  assert.equal(sides.size, 2)
  assert.equal(MLB_TEAMS.length, 30)
  for (const team of MLB_TEAMS) {
    const [primary, accent] = ballparkTeamPalette(team.code)
    for (const away of [false, true]) {
      const style = { ...base, team: team.code, primary, accent, away }
      const palette = kitColors(style)
      assert.equal(palette.trim, away ? primary : accent)
      assert.equal(palette.cloth, away ? '#c4ced4' : primary)
      assert.notEqual(palette.letters, palette.cloth)
    }
  }
  assert.equal(ballparkTeamPalette('constructor'), undefined)
  let variants = 0
  for (const cap of [true, false]) for (const hair of cuts.keys()) {
    apply({ ...base, cap, hair })
    assert.equal(Boolean(gear.getObjectByName('cap-bill')), cap)
    assert.equal(Boolean(gear.getObjectByName('hair-base')), Boolean(hair))
    for (const m of gear.children) {
      const { position, normal } = m.geometry.attributes
      assert.ok(position.array.every(Number.isFinite) && normal.array.every(Number.isFinite), m.name)
      assert.ok(m.geometry.index.array.every(i => i < position.count))
    }
    variants++
  }
  const poses = ['stand','raise','curl','bend','squat']
  const bodyWidths = new Set(), jawWidths = new Set()
  const affected = [...new Set([...kit.geometry.index.array, ...surface.geometry.index.array,
    ...meshes.find(m => m.material.name === 'uniform_pants').geometry.index.array])]
  let samples = 0
  for (const build of builds.keys()) for (const face of faces.keys()) {
    const direction = face % 2 ? 100 : -100
    apply({ ...base, face, build, longPants: build % 2 === 1, eyes: direction, brow: direction,
      mouth: direction, cheek: direction, jaw: direction, nose: direction, beard: face % 4 })
    assert.equal(kit.geometry.attributes.position, vertices)
    assert.ok(surface.geometry.attributes.normal.array.every(Number.isFinite))
    for (const pose of poses) {
      rig.apply(pose, 1, false)
      const inverse = scene.matrixWorld.clone().invert()
      const p = new T.Vector3()
      let width = 0, chin = 0
      for (const i of affected) {
        surface.getVertexPosition(i, p).applyMatrix4(surface.matrixWorld).applyMatrix4(inverse)
        assert.ok(Number.isFinite(p.lengthSq()) && p.lengthSq() < 4)
        if (pose === 'stand' && p.y > 1 && p.y < 1.09 && Math.abs(p.x) < .224) width = Math.max(width, p.z)
        if (pose === 'stand' && p.y > 1.59 && p.y < 1.63 && p.z > .02) chin = Math.max(chin, p.x)
      }
      if (pose === 'stand') {
        bodyWidths.add(width.toFixed(5))
        jawWidths.add(chin.toFixed(5))
      }
      assert.ok(gear.matrix.equals(localAnchor))
      samples++
    }
  }
  assert.equal(bodyWidths.size, builds.length)
  assert.equal(jawWidths.size, faces.length)
  apply(base)
  rig.apply('stand', 0, false)
  assert.deepEqual(vertices.array, original)
  for (const part of ['upper-l', 'upper-r', 'outsole-l', 'outsole-r']) {
    const shoe = meshes.find(m => m.name === 'cleat-' + part)
    const bounds = new T.Box3().setFromBufferAttribute(shoe.geometry.attributes.position)
    assert.ok(Math.abs(bounds.min.z + .146) < .001 && Math.abs(bounds.max.z - .151) < .001, part)
  }
  const shader = { ...T.ShaderLib.standard, uniforms: {} }
  surface.material.onBeforeCompile(shader)
  assert.ok(shader.vertexShader.includes('vFace = facePosition') && shader.fragmentShader.includes('float chin'))
  const leg = { ...T.ShaderLib.standard, uniforms: {} }
  meshes.find(m => m.material.name === 'socks').material.onBeforeCompile(leg)
  assert.ok(leg.vertexShader.includes('vLeg = legPosition') && leg.fragmentShader.includes('float seamZ'))
  assert.ok(T.ShaderLib.standard.fragmentShader.includes('#include <map_fragment>'))
  const report = {
    id: 'park-preview-kit-v1', generated_at: new Date().toISOString(), three: T.REVISION,
    base: manifest.runtime, sha256: manifest.sha256, geometry: 'Original procedural DaPeter hat, hair, clothing inputs and vertex deformations over B1/B2',
    author: 'Petehub', inherited_license: manifest.license, source_url: manifest.source_url,
    base_manifest: 'data/sample/petehub_ballpark_person_v1.json', skeleton: 'park-person-rig-v1',
    units: 'metres, local +Z front. Headwear anchored at Head in B1 standing pose.',
    export: 'Runtime Three.js geometry, single tier. One 2048 x 1024 sRGB jersey atlas. No additional external images, fonts or animation clips.',
    sources_sha256_lf: Object.fromEntries(sources.map(path => [path, createHash('sha256').update(
      fs.readFileSync(new URL(path, root), 'utf8').replaceAll('\\r\\n', '\\n')).digest('hex')])),
    numeric_checks: { team_color_pairs: MLB_TEAMS.length, hair_cap: variants, body_face_pose: samples },
    scope: 'No image decoding, canvas text, shader compilation, visual or performance validation.'
  }
  if (process.argv.includes('--record-look')) fs.writeFileSync(new URL('data/sample/petehub_ballpark_appearance_v1.json', root), JSON.stringify(report, null, 2) + '\n')
  console.log(report.numeric_checks)
}
