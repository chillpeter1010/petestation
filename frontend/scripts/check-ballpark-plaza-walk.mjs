// Pure vector and timing contracts. No renderer, scene traversal, input devices or browser.
import assert from 'node:assert/strict'
import * as T from 'three'
import { buildSync } from 'esbuild'
import { fileURLToPath } from 'node:url'

const bundle = buildSync({
  stdin: {
    resolveDir: fileURLToPath(new URL('../components/ballpark/runtime/plaza/', import.meta.url)),
    contents: "export * from './playerMotion'; export * from './plazaWalk'; export * from './locomotion'; export * from './plazaSession'"
  },
  format: 'esm', bundle: true, write: false, external: ['three']
})
const script = bundle.outputFiles[0].text.replaceAll('"three"', JSON.stringify(import.meta.resolve('three')))
const { createPlazaWalk, createLocomotion, playerPace, entranceGate, entrances, arriveAtPlaza, plazaCheckpoint, start } =
  await import('data:text/javascript;base64,' + Buffer.from(script).toString('base64'))
const near = (a, b, tolerance = 1e-7) => assert.ok(Math.abs(a - b) < tolerance, [a,b].join(' != '))
const pi = Math.PI
const flat = { resolve(feet, dx, dz) { feet.x += dx; feet.z += dz } }
const frame = new T.Group()
frame.rotation.y = pi
frame.position.set(-20, 0, 24)
const eye = new T.Vector3(), target = eye.clone()
const azimuth = () => Math.atan2(eye.x - target.x, eye.z - target.z)
const controller = createPlazaWalk()
const clubhousePath = { feet: [0,0,11], yaw: -pi }
controller.reset(clubhousePath)
controller.follow(frame, eye, target, 0, true)
near(target.y, 1.13)
near(eye.y, 2.35)
near(Math.cos(azimuth()), -1)
const offset = eye.clone().sub(target)
const original = target.clone()
controller.key('KeyW', true)
for (let i = 0; i < 60; i++) {
  controller.move(1 / 60, azimuth(), flat)
  controller.follow(frame, eye, target, 1 / 60)
  near(eye.clone().sub(target).distanceTo(offset), 0)
}
const pivot = frame.localToWorld(controller.feet.clone())
assert.ok(original.z < target.z && target.z < pivot.z && pivot.z - target.z < .15)
controller.release()
controller.key('KeyW', true, true)
assert.equal(controller.move(.05, 0, flat).speed, 0)
assert.equal(controller.active, false)
assert.equal(controller.key('KeyR', true), false)
controller.reset()
assert.deepEqual(controller.snapshot(), start)

// Full-speed outputs must be independent of view azimuth, diagonal input and sample rate.
let cases = 0
for (const hz of [30, 60, 120]) for (const angle of [0, pi / 2, -pi / 2, -pi]) {
  for (const [codes, direction] of [[['KeyW'],0],[['KeyD'],-pi/2],[['KeyA'],pi/2],[['KeyS'],pi],[['KeyD','KeyW'],-pi/4]]) {
    const walk = createPlazaWalk(), motion = createLocomotion()
    const tick = () => walk.move(1 / hz, angle, flat)
    for (const key of codes) walk.key(key, true)
    for (let i = 0; i < hz; i++) tick()
    const start = walk.feet.clone()
    const a = tick()
    near(a.speed, playerPace.outside.walk)
    near((a.feet.x - start.x) * hz, Math.sin(angle + direction) * a.speed)
    near((a.feet.z - start.z) * hz, Math.cos(angle + direction) * a.speed)
    walk.follow(frame, eye, target, 0, true)
    near(Math.cos(azimuth() - a.yaw), 1)
    walk.key('ShiftLeft', true)
    for (let i = 0; i < hz * .6; i++) {
      const { speed, pose } = tick()
      near(motion.step(1 / hz, 'idle', speed, pose).speed, speed)
    }
    const sprint = tick()
    near(sprint.speed, playerPace.outside.sprint)
    assert.equal(sprint.pose.action, 'sprint')
    near(sprint.pose.cycles * sprint.pose.stride * hz, sprint.speed)
    for (const key of [...codes, 'ShiftLeft']) walk.key(key, false)
    const coast = tick().speed
    assert.ok(coast > 0 && coast < sprint.speed)
    for (let i = 0; i < hz; i++) tick()
    assert.equal(tick().speed, 0)
    cases++
  }
}
const pace = createPlazaWalk()
pace.key('KeyQ',true)
pace.key('KeyQ',true,true)
assert.ok(pace.jogging)
pace.key('KeyQ',false)
pace.key('KeyW',true)
const box = {left:-50,right:50,near:-50,far:50}
const indoors = () => pace.move(.02,0,flat,box)
for(let i=0;i<50;i++) indoors()
near(indoors().speed,playerPace.inside.run)
pace.key('ShiftLeft',true)
for(let i=0;i<50;i++) indoors()
near(indoors().speed,playerPace.inside.sprint)
pace.release()
assert.ok(!pace.active && pace.view===0)
pace.reset()
assert.ok(!pace.jogging)
const edge = createPlazaWalk()
edge.reset(clubhousePath)
edge.key('KeyW', true)
edge.key('KeyS', true)
assert.equal(edge.move(.05, pi, flat).speed, 0)
edge.key('KeyS', false)
edge.key('ShiftRight', true)
for (let i = 0; i < 100; i++) edge.move(.05, pi, flat)
near(edge.feet.z, .32)
near(edge.move(.05, pi, flat).speed, 0)
const oldYaw = edge.move(.01, pi, flat).yaw
const newYaw = edge.move(.01, 0, flat).yaw
near(Math.cos(newYaw - oldYaw), Math.cos(.10))
console.log({ directionAndRateCases: cases, camera: 'follow and reset', input: 'release, repeat, opposite, bounds' })

const gate = entranceGate()
const clear = () => true
for (const door of entrances) {
  const point = new T.Vector3(...door.center)
  assert.equal(gate.contact(point), door)
  assert.equal(gate.contact(point), undefined)
  assert.equal(gate.contact(point, true), door)
  gate.restore(point)
  assert.equal(gate.contact(point), undefined)
  gate.contact({ ...point, x: point.x + .77 })
  assert.equal(gate.contact(point), undefined)
  gate.contact({ ...point, x: point.x + 1 })
  assert.equal(gate.contact(point), door)
  assert.equal(gate.contact({ ...point, y: point.y + .6 }), undefined)

  const saved = plazaCheckpoint(41, { feet: door.center, yaw: 1.2 })
  const restored = arriveAtPlaza(41, JSON.parse(JSON.stringify(saved)), undefined, clear)
  near(new T.Vector3(...restored.feet).distanceTo(point), 0)
  near(restored.yaw, 1.2)
  near(frame.localToWorld(point).distanceTo(new T.Vector3(...saved.pose.feet)), 0)
  assert.deepEqual(arriveAtPlaza(41, saved, door.id, clear).feet, door.arrival)
  assert.deepEqual(arriveAtPlaza(41, saved, 'default', clear), start)
  assert.deepEqual(arriveAtPlaza(42, saved, undefined, clear), start)
  assert.deepEqual(arriveAtPlaza(41, saved, undefined, pose => pose === start), start)
  assert.equal(arriveAtPlaza(41, saved, undefined, () => false), null)
  for (const patch of [{ schema_version: 0 }, { world_revision: 'old' }, { room: 'clubhouse' },
    { pose: { feet: [33,0,0], yaw: 0 } }, { pose: { feet: [-20,0,13], yaw: Infinity } },
    { pose: { feet: [-20,2,13], yaw: 0 } }, { pose: { feet: [1,2] } }]) {
    assert.deepEqual(arriveAtPlaza(41, { ...saved, ...patch }, undefined, clear), start)
  }
}
console.log('Entrance re-arm, account-bound position, heading, explicit arrival and fallback:', entrances.length)
