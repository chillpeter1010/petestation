import * as T from 'three'
import type { StyledLook } from './look'

// Local metres in the approved neutral stance. Group is attached to Head once.
// Batch the panels and locks by finish instead of allocating one mesh per strand.
const tau = Math.PI * 2
const V = T.Vector3
type Surface = (u: number, v: number) => T.Vector3
class Panels {
  xyz: number[] = []
  faces: number[] = []
  grid(w: number, h: number, point: Surface) {
    const start = this.xyz.length / 3
    for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) {
      const p = point(i / w, j / h)
      this.xyz.push(p.x, p.y, p.z)
      if (!i || !j) continue
      const d = start + j * (w + 1) + i, a = d - w - 2
      this.faces.push(a, d - 1, d, a, d, a + 1)
    }
  }
  cord(curve: (t: number) => T.Vector3, radius: number, taper = 0, segments = 14) {
    const path = new T.CatmullRomCurve3(Array.from({ length: segments + 1 }, (_, i) => curve(i / segments)))
    const frames = path.computeFrenetFrames(segments, false)
    this.grid(6, segments, (u, v) => {
      const j = Math.round(v * segments), r = radius * (1 - taper * v * v)
      return path.getPointAt(v).addScaledVector(frames.normals[j], r * Math.cos(tau * u))
        .addScaledVector(frames.binormals[j], r * Math.sin(tau * u))
    })
  }
  finish(group: T.Group, name: string, color: string, roughness = .86) {
    if (!this.faces.length) return
    const geo = new T.BufferGeometry()
    geo.setAttribute('position', new T.Float32BufferAttribute(this.xyz, 3))
    geo.setIndex(this.faces)
    geo.computeVertexNormals()
    const mesh = new T.Mesh(geo, new T.MeshStandardMaterial({ color, roughness, side: T.DoubleSide }))
    mesh.name = name
    mesh.castShadow = mesh.receiveShadow = true
    group.add(mesh)
  }
}

function makeCap(group: T.Group, primary: string, trim: string) {
  const shell = new Panels(), stitches = new Panels(), bill = new Panels()
  const dome = (angle: number, t: number) => {
    const polar = Math.max(.001, t) * Math.PI / 2
    const radius = Math.pow(Math.sin(polar), .78) * (1 + .006 * Math.cos(6 * angle))
    return new V(.086 * radius * Math.sin(angle), 1.722 + .104 * Math.cos(polar) + .007 * t * Math.cos(angle),
      -.004 + .111 * radius * Math.cos(angle))
  }
  shell.grid(60, 16, (u, v) => dome(tau * u, v))
  const brim = (u: number, v: number) => {
    const x = 2 * u - 1
    return new V(x * (.078 + .006 * Math.sin(Math.PI * v)),
      1.729 - .012 * x * x - .014 * v * v, .091 - .053 * x * x + (.086 + .006 * x * x) * v)
  }
  bill.grid(32, 6, brim)
  bill.grid(32, 6, (u, v) => brim(1 - u, v).add(new V(0, -.004, 0)))
  for (const side of [0, 1]) bill.grid(8, 1, (u, v) => brim(side, u).add(new V(0, -.004 * v, 0)))
  stitches.grid(32, 1, (u, v) => brim(u, 1).add(new V(0, -.004 * v, 0)))
  for (let k = 0; k < 6; k++) {
    const angle = tau * (k + .5) / 6
    shell.cord(t => dome(angle, t), .0014)
  }
  stitches.cord(t => dome(tau * t, .993), .0016, 0, 60)
  stitches.grid(14, 6, (u, v) => new V(.007 * Math.cos(u * tau) * Math.sin(v * Math.PI),
    1.826 + .004 * Math.cos(v * Math.PI), -.004 + .007 * Math.sin(u * tau) * Math.sin(v * Math.PI)))
  // Raised DaPeter monogram follows the curvature of the front panel.
  const badge = (x: number, y: number) => dome((x + .12 * y) / .086, .737 - y / .154).add(new V(0, 0, .002))
  stitches.cord(t => badge(-.009, .033 * (t - .5)), .0028)
  stitches.cord(t => badge(-.011 + .025 * Math.sin(Math.PI * t), .0165 * Math.cos(Math.PI * t)), .0028)
  shell.finish(group, 'cap-panels', primary)
  stitches.finish(group, 'cap-trim', trim)
  bill.finish(group, 'cap-bill', primary, .72)
}

function makeHair(group: T.Group, style: number, color: string, cap: boolean) {
  if (!style) return
  const scalp = new Panels(), locks = new Panels()
  const volume = cap ? .002 : [0, .003, .012, .022, .021, .018, .016][style]
  const drop = [0, 0, .008, .005, .024, .076, .167][style]
  const hair = (a: number, t: number) => {
    const front = Math.cos(a), side = Math.sin(a)
    const nape = T.MathUtils.smoothstep(-front, -.14, .68)
    const fringe = T.MathUtils.smoothstep(front, .36, .9)
    const wave = Math.sin(13 * a + 3 * t) * .002 + Math.cos(7 * a) * .0018
    const tilt = style === 3 ? .012 * side : 0
    const length = (1.58 - fringe * .48 + nape * .75 + tilt * 8 + wave * 8) * t
    const bulge = volume * (1 + .09 * Math.sin(19 * a + t * 4))
    const spread = (drop * .17 + .006) * nape * t ** 4
    const radius = Math.sin(Math.min(length, 1.95))
    const y = 1.701 + (.105 + bulge) * Math.cos(length) - drop * nape * t ** 4
    return new V((.079 + bulge + spread) * side * radius + tilt * (1 - t),
      y, -.006 + (.108 + bulge + spread) * front * radius)
  }
  // When capped, remove the entire upper volume and keep only the visible nape.
  const edge = (a: number, t: number) => {
    const p = hair(a, t)
    if (!cap && style === 1) {
      // The skull is fuller above both temples than a perfect ellipsoid.
      // Keep the hairline fixed and add clearance only near the crown.
      const crown = T.MathUtils.smoothstep(p.y, 1.718, 1.766)
      p.x *= 1 + .092 * crown
      p.z += (p.z + .006) * .038 * crown
      p.y += .003 * crown
    }
    if (cap && p.y > 1.715) {
      const squash = T.MathUtils.smoothstep(p.y, 1.715, 1.746)
      p.x *= 1 - .22 * squash
      p.z *= 1 - .22 * squash
      p.y = Math.min(p.y, 1.749)
    }
    return p
  }
  scalp.grid(72, 20, (u, v) => edge(tau * u, v))
  if (style > 1) {
    const count = style === 4 ? 78 : 56
    for (let k = 0; k < count; k++) {
      const a = k * tau / count
      if (cap && Math.cos(a) > .42) continue
      const start = cap ? .69 : .08 + .34 * (.5 + .5 * Math.sin(k * 9))
      const end = .97 + .062 * Math.sin(k * 7)
      locks.cord(t => {
        const phase = style === 4 ? .064 * Math.sin(18 * t + k) : .016 * Math.sin(t * 6 + k)
        const sweep = style === 3 ? -.98 : style === 6 ? .12 : .32
        return edge(a + sweep * (1 - t) + phase, T.MathUtils.lerp(start, end, t))
      }, (cap ? .003 : style === 4 ? .009 : .0055), .93, style === 4 ? 22 : 13)
    }
  }
  scalp.finish(group, 'hair-base', color, .8)
  locks.finish(group, 'hair-locks', '#' + new T.Color(color).multiplyScalar(1.32).getHexString(), .61)
}

export function replaceHeadwear(group: T.Group, look: StyledLook, color: string, trim: string) {
  for (const child of group.children) {
    if (child instanceof T.Mesh) {
      child.geometry.dispose()
      child.material.dispose()
    }
  }
  group.clear()
  if (look.cap) makeCap(group, look.primary, trim)
  makeHair(group, look.hair, color, look.cap)
}
