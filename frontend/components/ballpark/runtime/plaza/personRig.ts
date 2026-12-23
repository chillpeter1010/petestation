import * as T from 'three'
import type { MotionFrame } from './locomotion'

export type PersonPose = 'stand' | 'raise' | 'curl' | 'bend' | 'squat'
const sides = ['l', 'r'] as const
const trunk = ['root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head']
const limb = (side: string, ...names: string[]) => names.map(name => name + '_' + side)
const chains = [trunk]
for (const side of sides) {
  chains.push(['spine_03', ...limb(side, 'clavicle', 'upperarm', 'lowerarm', 'hand')])
  chains.push(['pelvis', ...limb(side, 'thigh', 'calf', 'foot', 'ball', 'ball_leaf')])
}
const mainJoints = new Set(chains.flat().filter(name => name !== 'root'))
for (const side of sides) for (const finger of ['index', 'middle', 'pinky', 'ring', 'thumb']) {
  chains.push(limb(side, 'hand', finger + '_01', finger + '_02', finger + '_03', finger + '_04_leaf'))
}

function rigBones(model: T.Group) {
  const bones = new Map<string, T.Bone>()
  let skeleton: T.Skeleton | undefined
  model.traverse(mesh => {
    if (!(mesh instanceof T.SkinnedMesh)) return
    if (skeleton && mesh.skeleton !== skeleton) throw new Error('Expected one shared person skeleton')
    skeleton = mesh.skeleton
    // Bounds cached from the standing pose do not cover raised arms or a lowered head.
    mesh.frustumCulled = false
  })
  if (!skeleton) throw new Error('Missing person skeleton')
  for (const bone of skeleton.bones) bones.set(bone.name, bone)
  if (bones.size !== 65 || skeleton.bones.length !== bones.size) throw new Error('Unexpected joint count')
  for (const chain of chains) {
    for (const [i, name] of chain.entries()) {
      if (!bones.has(name) || (i && bones.get(name)!.parent !== bones.get(chain[i - 1]))) {
        throw new Error('Invalid joint chain at ' + name)
      }
    }
  }
  return bones
}

// Two instanced meshes, only allocated if the user asks to see the major joints.
function jointGuide(model: T.Group, bones: Map<string, T.Bone>) {
  const joints = [...mainJoints].map(name => bones.get(name)!)
  const links = joints.filter(b => b.parent && mainJoints.has(b.parent.name))
  const style = { depthTest: false, depthWrite: false, transparent: true, fog: false }
  const dots = new T.InstancedMesh(new T.SphereGeometry(.012, 10, 8),
    new T.MeshBasicMaterial({ ...style, color: 0xffb233 }), joints.length)
  const lines = new T.InstancedMesh(new T.CylinderGeometry(.004, .004, 1, 6),
    new T.MeshBasicMaterial({ ...style, color: 0x83f5ff }), links.length)
  dots.renderOrder = 12
  lines.renderOrder = 11
  dots.frustumCulled = lines.frustumCulled = false
  model.add(lines, dots)
  const up = new T.Vector3(0, 1, 0)
  const temp = new T.Object3D()
  return (visible: boolean) => {
    dots.visible = lines.visible = visible
    if (!visible) return
    const inverse = model.matrixWorld.clone().invert()
    const point = (node: T.Object3D) => new T.Vector3().setFromMatrixPosition(node.matrixWorld).applyMatrix4(inverse)
    joints.forEach((bone, i) => dots.setMatrixAt(i, new T.Matrix4().makeTranslation(point(bone))))
    links.forEach((bone, i) => {
      const start = point(bone.parent!), end = point(bone)
      temp.position.lerpVectors(start, end, .5)
      temp.scale.y = start.distanceTo(end)
      temp.quaternion.setFromUnitVectors(up, end.sub(start).normalize())
      temp.updateMatrix()
      lines.setMatrixAt(i, temp.matrix)
    })
    dots.instanceMatrix.needsUpdate = lines.instanceMatrix.needsUpdate = true
  }
}

// B1 shares one indexed surface across the body and four clothing materials.
// Refit only this loaded instance. Preserve each posed point and its shading
// when changing weights, including vertices along the cut material boundaries.
function fitGarmentWeights(model: T.Group, bones: Map<string, T.Bone>) {
  const skin = new Map<string, T.BufferGeometry>()
  model.traverse(node => {
    if (node instanceof T.SkinnedMesh && !Array.isArray(node.material)) skin.set(node.material.name, node.geometry)
  })
  const surface = skin.get('skin')!
  const { position, normal, skinIndex, skinWeight } = surface.attributes
  for (const name of ['uniform_jersey', 'uniform_cuff', 'uniform_pants', 'socks']) {
    const a = skin.get(name)?.attributes
    if (!a || position !== a.position || normal !== a.normal || skinWeight !== a.skinWeight || skinIndex !== a.skinIndex) {
      throw new Error('Person garment seam mismatch')
    }
  }

  const joints = [...bones.keys()]
  const index = (name: string) => joints.indexOf(name)
  const rig = model.getObjectByName('Armature')!
  const inverse = rig.matrixWorld.clone().invert()
  const { skeleton } = model.getObjectByProperty('isSkinnedMesh', true) as T.SkinnedMesh
  const transforms = skeleton.bones.map((b, i) => inverse.clone().multiply(b.matrixWorld).multiply(skeleton.boneInverses[i]))
  function blend(i: number) {
    const sum = new T.Matrix4()
    sum.elements.fill(0)
    for (let j = 0; j < 4; j++) {
      const values = transforms[skinIndex.getComponent(i, j)].elements
      const weight = skinWeight.getComponent(i, j)
      for (let k = 0; k < 16; k++) sum.elements[k] += values[k] * weight
    }
    return sum
  }

  // Join UV duplicates in the shoulder neighbourhood before filtering influences.
  // Otherwise each side of a split could acquire a different pose.
  const groups = new Map<string, Set<number>>()
  const neighbours = new Map<number, Set<number>>()
  const faces = skin.get('uniform_jersey')!.index!.array
  for (let f = 0; f < faces.length; f += 3) {
    for (let k = 0; k < 3; k++) {
      const i = faces[f + k]
      if (position.getY(i) <= 1.31) continue
      if (!neighbours.has(i)) {
        const key = [position.getX(i), position.getY(i), position.getZ(i)].join(',')
        if (!groups.has(key)) groups.set(key, new Set())
        neighbours.set(i, groups.get(key)!)
      }
      neighbours.get(i)!.add(faces[f + (k + 1) % 3]).add(faces[f + (k + 2) % 3])
    }
  }
  const original = skinWeight.clone(), originalIndex = skinIndex.clone()
  // A few inner-thigh points cross the midline. Preserve anatomical ownership
  // before the symmetric hip blend replaces the authored influences.
  const thighSides = new Int8Array(position.count)
  const leftThigh = index('thigh_l'), rightThigh = index('thigh_r')
  const bindPositions = position.clone()
  const smooth = T.MathUtils.smoothstep
  for (let i = 0; i < position.count; i++) {
    const p = new T.Vector3().fromBufferAttribute(position, i)
    const side = p.x > 0 ? 'l' : 'r'
    const u = Math.abs(p.x)
    let indices: number[], weights: number[]
    if (neighbours.has(i) && p.y > 1.31 && p.y < 1.56 && u > .09 && u < .29) {
      const mix = .6 * smooth(u, .09, .15) * smooth(p.y, 1.31, 1.385) * (1 - smooth(p.y, 1.52, 1.56))
      const influence = new Map<number, number>()
      const add = (id: number, w: number) => influence.set(id, (influence.get(id) ?? 0) + w)
      for (let k = 0; k < 4; k++) add(skinIndex.getComponent(i, k), (1 - mix) * skinWeight.getComponent(i, k))
      // A sharp change across a short shoulder edge stretches more than the
      // same weight change over a long edge. Cap the falloff at 1 cm.
      const around = neighbours.get(i)!
      let total = 0
      const nearby = Array.from(around, v => {
        const strength = 1 / Math.max(.0001, new T.Vector3().fromBufferAttribute(bindPositions, v).distanceToSquared(p))
        total += strength
        return { v, strength }
      })
      for (const { v, strength } of nearby) for (let k = 0; k < 4; k++) {
        add(originalIndex.getComponent(v, k), mix * original.getComponent(v, k) * strength / total)
      }
      const top = [...influence].sort((a, b) => b[1] - a[1]).slice(0, 4)
      const sum = top.reduce((s, pair) => s + pair[1], 0)
      indices = [0, 0, 0, 0]
      weights = [0, 0, 0, 0]
      top.forEach(([id, w], k) => { indices[k] = id; weights[k] = w / sum })
    } else if (p.y > 1.25 && u >= .29 && u < .56) {
      const elbow = smooth(u, .31, .515)
      indices = [index('upperarm_' + side), index('lowerarm_' + side), 0, 0]
      weights = [1 - elbow, elbow, 0, 0]
    } else if (p.y > .38 && p.y < .73) {
      const knee = smooth(p.y, .405, .685)
      indices = [index('thigh_' + side), index('calf_' + side), 0, 0]
      weights = [knee, 1 - knee, 0, 0]
    } else if (p.y >= .73 && p.y < 1.11) {
      let balance = 0
      for (let j = 0; j < 4; j++) {
        const id = originalIndex.getComponent(i, j)
        if (id === leftThigh) balance += original.getComponent(i, j)
        if (id === rightThigh) balance -= original.getComponent(i, j)
      }
      thighSides[i] = Math.sign(balance)
      const hip = smooth(p.y, .775, 1.045)
      const back = smooth(p.y, .95, 1.19)
      const left = smooth(p.x, -.055, .055)
      indices = [index('pelvis'), index('spine_01'), index('thigh_l'), index('thigh_r')]
      weights = [hip * (1 - back), hip * back, (1 - hip) * left, (1 - hip) * (1 - left)]
    } else continue

    const old = blend(i)
    skinIndex.setXYZW(i, indices[0], indices[1], indices[2], indices[3])
    skinWeight.setXYZW(i, weights[0], weights[1], weights[2], weights[3])
    const correction = blend(i).invert().multiply(old)
    const n = new T.Vector3().fromBufferAttribute(normal, i).transformDirection(correction)
    p.applyMatrix4(correction)
    position.setXYZ(i, p.x, p.y, p.z)
    normal.setXYZ(i, n.x, n.y, n.z)
  }
  return thighSides
}

export function createPersonRig(model: T.Group, fittedSides?: Int8Array) {
  const bones = rigBones(model)
  const bone = (name: string) => bones.get(name)!
  model.updateWorldMatrix(true, true)
  // Crowd instances share one fitted geometry but have independent bone hierarchies.
  const thighSides = fittedSides ?? fitGarmentWeights(model, bones)
  const orientation = model.getWorldQuaternion(new T.Quaternion())
  // Model-space flexion axes expressed in each parent at the accepted B1 stance.
  // This keeps left/right correct even when the campus frame faces world -Z.
  const rest = new Map([...bones].map(([name, b]) => [name, {
    rotation: b.quaternion.clone(),
    basis: b.parent!.getWorldQuaternion(new T.Quaternion()).invert().multiply(orientation)
  }]))
  const pelvis = bone('pelvis')
  const origin = pelvis.position.clone()
  const head = () => model.worldToLocal(bone('Head').getWorldPosition(new T.Vector3()))
  const headStart = head()
  const ankle = () => bone('root').worldToLocal(bone('foot_l').getWorldPosition(new T.Vector3()))
  const planted = ankle()
  let guide: ReturnType<typeof jointGuide> | undefined
  const x = new T.Vector3(1, 0, 0), z = new T.Vector3(0, 0, 1)
  const y = new T.Vector3(0, 1, 0)
  const rotation = new T.Quaternion(), temp = new T.Quaternion()
  const point = (name: string) => model.worldToLocal(bone(name).getWorldPosition(new T.Vector3()))
  const hip = point('thigh_l'), knee = point('calf_l'), foot = point('foot_l')
  const upper = Math.hypot(hip.y - knee.y, hip.z - knee.z)
  const lower = Math.hypot(knee.y - foot.y, knee.z - foot.z)
  const upperRest = Math.atan2(hip.z - knee.z, hip.y - knee.y)
  const lowerRest = Math.atan2(knee.z - foot.z, knee.y - foot.y)
  const rootInverse = bone('root').matrixWorld.clone().invert().multiply(model.matrixWorld)
  const shift = new T.Vector3()
  const zero = new T.Vector3().applyMatrix4(rootInverse)
  const startRotation = model.quaternion.clone()

  function restore() {
    for (const [name, base] of rest) bone(name).quaternion.copy(base.rotation)
    pelvis.position.copy(origin)
    model.quaternion.copy(startRotation)
  }
  function rotate(name: string, q: T.Quaternion) {
    const basis = rest.get(name)!.basis
    temp.copy(basis).invert()
    bone(name).quaternion.premultiply(q.premultiply(basis).multiply(temp))
  }
  function flex(name: string, axis: T.Vector3, radians: number) {
    rotate(name, rotation.setFromAxisAngle(axis, radians))
  }
  function finish(showBones: boolean) {
    model.updateMatrixWorld(true)
    if (showBones && !guide) guide = jointGuide(model, bones)
    guide?.(showBones)
    return head().sub(headStart)
  }

  function animate(frame: MotionFrame, showBones: boolean, restPose?: {
    sit:number; seatHeight:number; stretch:number; glance:number
    lean?:number; lift?:number; hand?:'l'|'r'; grip?:number; reach?:number; freeReach?:number
  }) {
    restore()
    const { left, right, swing, run, weight, twist, inhale } = frame
    const player = frame.player
    const sprint = player?.sprint ?? 0, brake = player?.brake ?? 0
    const adjust = restPose?.hand || restPose?.sit ? 0 : player?.adjust ?? 0
    const reaching = Math.max(restPose?.reach ?? 0, restPose?.freeReach ?? 0)
    frame.drop += .093 * reaching
    const sit = restPose?.sit ?? 0, stretch = restPose?.stretch ?? player?.stretch ?? 0
    // Retreat over the seat while both ankle targets stay at the approach point.
    const retreat = sit * (upper + .024)
    if (sit && restPose) {
      frame.drop = sit * (hip.y - restPose.seatHeight - .085)
      left.z += retreat
      right.z += retreat
    }
    model.rotateY(frame.yaw)
    // Two-link IK in the sagittal plane. Rotate the whole plane about Z for lateral weight transfer.
    const leg = (side: number, target: typeof left) => {
      const width = (foot.x - hip.x) * side
      // Use the actual ankle offset from the model pivot to lock the stance foot through yaw.
      const radius = foot.x * side + target.width
      const dx = radius * Math.cos(target.yaw) + foot.z * Math.sin(target.yaw) - hip.x * side - frame.shift
      const dz = foot.z * Math.cos(target.yaw) - radius * Math.sin(target.yaw) - hip.z + target.z
      const reach = Math.sqrt(Math.max(0, (upper + lower) ** 2 + width ** 2 - dx ** 2 - dz ** 2))
      return { width, dx, dz, minDrop: hip.y - foot.y - target.y - reach }
    }
    const l = leg(1, left), r = leg(-1, right)
    // Ease into the reach limit to avoid snapping the knee straight mid-stride.
    // Keep a little flexion before heel strike, especially at running speed.
    const reachLimit = Math.max(l.minDrop, r.minDrop) + weight * (.002 + .009 * run)
    const margin = .014 * weight
    const drop = Math.max(frame.drop, reachLimit) + (margin
      ? Math.max(0, margin - Math.abs(frame.drop - reachLimit)) ** 2 / (4 * margin) : 0)
    pelvis.position.add(shift.set(frame.shift, -drop, -retreat).applyMatrix4(rootInverse).sub(zero))
    const lean = reaching * .56 + weight * (.058 + run * .15 + .075 * sprint + .105 * (player?.drive ?? 0))
      - .115 * brake + sit*(.12 + .85*(1-sit) - .34*(restPose?.lean??0))
    if (player) {
      // Lean into a moving turn and lead with the gaze. Keep the camera independent of spine motion.
      flex('spine_01', z, -.16 * player.bank)
      flex('spine_02', y, .085 * player.bank)
      flex('Head', y, player.glance + .15 * player.bank + .20 * player.pivot)
      flex('Head', x, .23 * adjust)
      flex('spine_03', x, .055 * adjust)
    }
    flex('spine_01', x, lean - .012 * inhale)
    flex('spine_02', y, twist * .65)
    flex('spine_03', y, twist * .35)
    flex('spine_03', x, -.011 * inhale)
    flex('neck_01', x, -lean * .76 + .018 * inhale)
    flex('Head', y, -twist * .78 + .008 * inhale + (restPose?.glance ?? 0))
    if (stretch) flex('spine_02',z,stretch*.11)
    for (const side of sides) {
      const sign = side === 'l' ? 1 : -1
      const { dx, dz, width } = sign > 0 ? l : r
      const target = sign > 0 ? left : right
      const dy = hip.y - foot.y - target.y - drop
      const height = Math.sqrt(dy * dy + dx * dx - width * width)
      const roll = Math.atan2(dx, dy) - Math.atan2(width, height)
      const distance = Math.hypot(height, dz)
      const angle = Math.atan2(-dz, height)
      const bend = (a: number, b: number) => Math.acos(T.MathUtils.clamp(
        (distance * distance + a * a - b * b) / (2 * distance * a), -1, 1))
      const thigh = angle - bend(upper, lower) - upperRest
      const calf = angle + bend(lower, upper) - lowerRest
      flex('thigh_' + side, x, thigh)
      flex('thigh_' + side, z, roll)
      flex('calf_' + side, x, calf - thigh)
      // Cancel the leg rotation before applying the authored heel and toe roll.
      flex('foot_' + side, x, target.pitch)
      flex('foot_' + side, y, target.yaw)
      flex('foot_' + side, z, -roll)
      flex('foot_' + side, x, -calf)
      const active = restPose?.hand === side
      const grip = active ? restPose?.grip ?? 0 : 0
      const reach = active ? restPose?.reach ?? 0 : restPose?.freeReach ?? 0
      const use = Math.max(grip, reach)
      const arm = swing * sign * (1 - use * .83)
      flex('clavicle_' + side, z, sign * (.018 * inhale + .036 * weight))
      const upperAngle = weight * (.09 + run * .16 + sprint * .04) - .24*sit - .12*brake
      flex('upperarm_' + side, x, arm * (.34 + run * .29 + sprint * .16)
        + upperAngle * (1-use) - lean - .12*grip*(1-reach) - .55*reach)
      flex('lowerarm_' + side, x, (-weight * (.25 + run * .81 + sprint * .19)
        + .12 * arm - .91*sit - .86*stretch) * (1-use) - 1.24*grip*(1-reach) - .18*reach)
      if (use) {
        flex('upperarm_' + side, z, sign * .09 * use)
        flex('hand_' + side, x, .15 * grip)
        for (const finger of ['index','middle','ring','pinky']) {
          flex(finger+'_01_'+side,z,-sign*.42*grip)
          flex(finger+'_02_'+side,z,-sign*.68*grip)
          flex(finger+'_03_'+side,z,-sign*.41*grip)
        }
        flex('thumb_01_'+side,x,-.34*grip)
      }
      if (stretch) {
        flex('upperarm_' + side, z, sign * (player ? .78 : .32) * stretch)
        if (player) flex('clavicle_' + side, z, sign * .11 * stretch)
      }
      if (adjust && side === 'l') {
        // Bring the left hand inward toward the shirt hem, then release it.
        flex('upperarm_l', x, .16 * adjust)
        flex('lowerarm_l', x, -.98 * adjust)
        flex('lowerarm_l', y, -.67 * adjust)
        flex('hand_l', x, -.27 * adjust)
      }
      flex('hand_' + side, x, -.08 * weight)
    }
    if(restPose?.lift && restPose.hand) liftHand(restPose.hand,restPose.lift)
    return finish(showBones).add(headStart).applyAxisAngle(y, frame.yaw).sub(headStart)
  }

  function apply(pose: PersonPose, amount: number, showBones: boolean) {
    // Restore authored rotations, not skeleton.pose() which gives the source T-pose.
    restore()
    const t = Number.isFinite(amount) ? T.MathUtils.clamp(amount, 0, 1) : 0
    function turn(name: string, axis: T.Vector3, degrees: number) {
      const localAxis = axis.clone().applyQuaternion(rest.get(name)!.basis)
      bone(name).quaternion.premultiply(new T.Quaternion().setFromAxisAngle(localAxis, T.MathUtils.degToRad(degrees * t)))
    }

    const hinge = pose === 'bend'
    const squat = pose === 'squat'
    if (hinge || squat) {
      const lean = hinge ? 30 : 18
      turn('pelvis', x, lean)
      turn('spine_01', x, hinge ? 7 : 3)
      turn('spine_02', x, hinge ? 6 : 2)
      turn('neck_01', x, hinge ? -12 : -10)
      turn('Head', x, -8)
      for (const side of sides) {
        // Counter-rotate at hip and ankle so shoe orientation stays fixed.
        turn('thigh_' + side, x, -lean - (squat ? 41 : 0))
        turn('calf_' + side, x, squat ? 64 : 0)
        turn('foot_' + side, x, squat ? -23 : 0)
        turn('upperarm_' + side, x, hinge ? -48 : -62)
        turn('lowerarm_' + side, x, squat ? -24 : 0)
      }
      // Symmetric chains have the same displacement. Correct it in root space.
      pelvis.position.add(planted.clone().sub(ankle()))
    } else if (pose === 'raise' || pose === 'curl') {
      const lift = pose === 'raise'
      for (const side of sides) {
        const sign = side === 'l' ? 1 : -1
        turn('clavicle_' + side, z, sign * (lift ? 9 : 2))
        turn('upperarm_' + side, z, sign * (lift ? 58 : 4))
        turn('lowerarm_' + side, x, lift ? 10 : -78)
        turn('hand_' + side, x, lift ? -6 : -12)
      }
    }
    return finish(showBones)
  }
  // Sample the posed palm in world space. Follows wrist roll, character scale and either hand.
  const across = new T.Vector3(), along = new T.Vector3()
  function gripPoint(side:'l'|'r', out:T.Vector3) {
    const pos=(joint:string,v:T.Vector3)=>v.setFromMatrixPosition(bone(joint+'_'+side).matrixWorld)
    pos('middle_01',out)
    pos('index_01',across).sub(pos('pinky_01',along))
    pos('hand',along).sub(out)
    across.cross(along).normalize()
    const thumb = pos('thumb_02',along).sub(out)
    return out.addScaledVector(across,thumb.dot(across)>0 ? .045 : -.045)
  }
  // Converge on a point in front of the mouth from the existing grip pose.
  // Solve in the parent's frame so left/right, world rotation and breathing stay independent.
  const goal=new T.Vector3(), pivot=new T.Vector3(), a=new T.Vector3(), b=new T.Vector3()
  const parentRotation=new T.Quaternion()
  function liftHand(side:'l'|'r',weight:number) {
    model.updateMatrixWorld(true)
    gripPoint(side,a)
    goal.copy(head()).add(shift.set(0,.033,.19))
    model.localToWorld(goal).lerp(a,1-weight)
    for(let i=0;i<7;i++) {
      for(const name of ['lowerarm_','upperarm_']) {
        const joint=bone(name+side)
        pivot.setFromMatrixPosition(joint.matrixWorld)
        joint.parent!.getWorldQuaternion(parentRotation).invert()
        gripPoint(side,a).sub(pivot).applyQuaternion(parentRotation).normalize()
        b.subVectors(goal,pivot).applyQuaternion(parentRotation).normalize()
        joint.quaternion.premultiply(rotation.setFromUnitVectors(a,b))
        joint.updateMatrixWorld(true)
      }
    }
  }
  return { apply, animate, thighSides, gripPoint }
}
