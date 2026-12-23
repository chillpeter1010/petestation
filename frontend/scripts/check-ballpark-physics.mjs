// Pure WASM and vector contracts over synthetic primitives. No plaza scene, actor or renderer.
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'
import { buildSync } from 'esbuild'
import * as T from 'three'

const entry = new URL('../components/ballpark/runtime/plaza/plazaPhysics.ts', import.meta.url)
const { outputFiles } = buildSync({
  entryPoints: [fileURLToPath(entry)], format: 'esm', bundle: true, write: false,
  external: ['three', '@dimforge/rapier3d-compat']
})
const source = outputFiles[0].text
  .replaceAll('"three"', JSON.stringify(import.meta.resolve('three')))
  .replaceAll('"@dimforge/rapier3d-compat"', JSON.stringify(import.meta.resolve('@dimforge/rapier3d-compat')))
const { loadPlazaPhysics } = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'))
const signal = new AbortController().signal
const box = (x, y, z, w, h, d) => ({ x, y, z, w, h, d, round: false })
const floor = box(0, -.5, 0, 32, 1, 32)
const cancelled = new AbortController()
cancelled.abort()
await assert.rejects(loadPlazaPhysics([], cancelled.signal), { name: 'AbortError' })
const [flat, incline] = await Promise.all([
  loadPlazaPhysics([floor, box(0, 1, 2, 4, 2, .2), box(1, .08, 0, 1, .16, 1)], signal),
  loadPlazaPhysics([{ ...box(0, -.1, 0, 10, .2, 10), pitch: -Math.PI / 12 }], signal)
])
try {
  assert.ok(flat.safe({ feet: [0, 0, 0] }))
  assert.ok(flat.safe({ feet: [1, .16, 0] }))
  assert.ok(!flat.safe({ feet: [0, .3, 0] }))
  assert.ok(!flat.safe({ feet: [0, 0, 2] }))
  for (const [world, x, expected] of [[flat, 0, 0], [flat, 1, .16], [incline, 0, .015]]) {
    const point = new T.Vector3(x, .35, 0)
    world.reset()
    for (let i = 0; i < 40; i++) world.resolve(point, 0, 0, 1 / 60)
    assert.ok(!world.airborne && Math.abs(point.y - expected) < .01)
  }
  const frame = new T.Group()
  frame.rotation.y = Math.PI
  frame.position.set(-20, 0, 24)
  const fixed = new T.Vector3(), eye = new T.Vector3()
  const camera = new T.PerspectiveCamera(54, 16 / 9, .12, 220)
  const distance = () => frame.worldToLocal(eye.clone()).z
  const aim = z => frame.localToWorld(camera.position.set(0, 1.13, z))
  aim(5)
  const desired = camera.position.clone()
  assert.ok(flat.avoid(frame, fixed, camera, eye, 0))
  assert.ok(distance() > 1.5 && distance() < 1.9 && desired.equals(camera.position))
  aim(-5)
  flat.avoid(frame, fixed, camera, eye, .05)
  assert.ok(distance() < -1.9 && distance() > -5)
  for (let i = 0; i < 30; i++) flat.avoid(frame, fixed, camera, eye, .05)
  assert.ok(Math.abs(distance() + 5) < 1e-6)
  aim(5)
  assert.equal(flat.avoid(frame, new T.Vector3(0, 0, 1.5), camera, eye, 0), false)
  flat.resetView()
  aim(-5)
  assert.ok(flat.avoid(frame, fixed, camera, eye, 0))
  assert.ok(eye.distanceTo(camera.position) < 1e-6)
} finally {
  flat.dispose()
  flat.dispose()
  incline.dispose()
}
console.log('Rapier numeric contracts: initialization, cancellation, support, tilt, sweep, recovery and release')
