import * as T from 'three'
import { hairColors, type StyledLook } from './look'
import { createShirt, dressKit, fitHeels, legTrim } from './uniform'
import { replaceHeadwear } from './headwear'

const smooth = T.MathUtils.smoothstep
const bell = (x: number, center: number, radius: number) => 1 - smooth(Math.abs(x - center), 0, radius)
// Jaw width, cheek width and chin drop. The forehead remains fitted to the cap.
const profiles = [[0, 0, 0], [-.07, -.05, .009], [.12, .09, -.006], [.21, .035, .003], [-.12, .06, .005]]
// Chest, waist, leg and upper arm circumference adjustments.
const shapes = [[-.14, -.13, -.12, -.14], [-.07, -.035, -.06, -.09], [0, 0, 0, 0],
  [.12, .048, .09, .15], [.10, .23, .115, .10]]

function deform(x: number, y: number, z: number, look: StyledLook, out: T.Vector3, thighSide: number) {
  const u = Math.abs(x)
  out.set(x, y, z)
  if (y > 1.563) {
    const [jaw, cheek, drop] = profiles[look.face]
    const front = smooth(z, -.032, .049)
    const chin = bell(y, 1.609, .071) * smooth(y, 1.563, 1.592)
    const cheeks = bell(y, 1.662, .047)
    const eye = bell(y, 1.694, .031) * smooth(u, 0, .025)
    const lip = bell(y, 1.622, .019) * (1 - smooth(u, .025, .045))
    const bridge = bell(y, 1.656, .039) * (1 - smooth(u, .009, .024))
    out.x += front * (x * (chin * (jaw + look.jaw * .0011) + cheeks * (cheek + look.cheek * .00085)
      + lip * look.mouth * .0015) + Math.sign(x) * eye * look.eyes * .000042)
    out.y += front * (-chin * drop + bell(y, 1.716, .021) * look.brow * .000048)
    out.z += front * (bridge * look.nose * .000084 + cheeks * smooth(u, .02, .054) * look.cheek * .00004)
  } else if (y > .135) {
    const [chest, waist, leg, arm] = shapes[look.build]
    const torso = smooth(y, .785, .984) * (1 - smooth(y, 1.416, 1.562))
    const shoulder = smooth(u, .17, .29) * smooth(y, 1.19, 1.32)
    const forearm = 1 - smooth(u, .41, .65)
    const girth = T.MathUtils.lerp(waist, chest, smooth(y, 1.08, 1.39)) * torso * (1 - shoulder)
    const calf = look.longPants ? .39 * bell(y, .219, .126) : 0
    const limb = (leg * smooth(y, .19, .45) + calf) * (1 - smooth(y, .785, .98))
    const side = leg < 0 && thighSide ? thighSide : Math.sign(x)
    out.x += x * girth + (x - side * .11) * limb
    out.z += z * girth + (z + .075) * limb
    // The arms extend along X in bind space. Shift the relaxed hands clear of wider hips.
    out.y += shoulder * ((y - 1.45) * arm * forearm + Math.max(waist, chest) * .14)
    out.z += shoulder * (z + .064) * arm * forearm
    if (look.build === 0) {
      // Round the shoulder cap into the sleeve without lowering the neckline.
      const crest = smooth(u, .104, .169) * (1 - smooth(u, .214, .286))
      out.y -= crest * Math.max(0, y - 1.48) * .50
      out.z -= crest * smooth(y, 1.43, 1.515) * (z + .054) * .08
      // Taper the inside of the thigh towards the crotch, not across it.
      out.x += side * .009 * bell(y, .778, .064) * (1 - smooth(u, .012, .07))
    }
  }
  return out
}

function shapeEditor(mesh: T.SkinnedMesh, sides?: Int8Array) {
  const { position, normal } = mesh.geometry.attributes
  const base = position.clone(), n0 = normal.clone()
  const v = new T.Vector3(), dx = v.clone(), dy = v.clone(), dz = v.clone()
  const basis = new T.Matrix4(), matrix = new T.Matrix3(), step = .0001
  return (look: StyledLook) => {
    for (let i = 0; i < base.count; i++) {
      const x = base.getX(i), y = base.getY(i), z = base.getZ(i)
      const side = sides?.[i] ?? 0
      deform(x, y, z, look, v, side)
      position.setXYZ(i, v.x, v.y, v.z)
      deform(x + step, y, z, look, dx, side).sub(v).divideScalar(step)
      deform(x, y + step, z, look, dy, side).sub(v).divideScalar(step)
      deform(x, y, z + step, look, dz, side).sub(v).divideScalar(step)
      matrix.getNormalMatrix(basis.makeBasis(dx, dy, dz))
      v.fromBufferAttribute(n0, i).applyNormalMatrix(matrix)
      normal.setXYZ(i, v.x, v.y, v.z)
    }
    position.needsUpdate = normal.needsUpdate = true
  }
}

function complexion(mesh: T.SkinnedMesh) {
  const mat = mesh.material as T.MeshStandardMaterial
  const beard = { value: 0 }, tint = { value: new T.Color() }
  mesh.geometry.setAttribute('facePosition', mesh.geometry.attributes.position.clone())
  mat.onBeforeCompile = shader => {
    shader.uniforms.beardStyle = beard
    shader.uniforms.beardColor = tint
    shader.vertexShader = 'attribute vec3 facePosition; varying vec3 vFace;\n' + shader.vertexShader
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vFace = facePosition;')
    shader.fragmentShader = 'uniform float beardStyle; uniform vec3 beardColor; varying vec3 vFace;\n' +
      shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
        if (beardStyle > 0.5 && vFace.y > 1.57 && vFace.y < 1.70 && vFace.z > 0.0) {
          float x = abs(vFace.x);
          float chin = 1.0 - smoothstep(1.607, 1.616, vFace.y);
          float whisker = (1.0 - smoothstep(.024,.034,x)) * (1.0-smoothstep(.003,.007,abs(vFace.y-1.632+x*.17)));
          float jaw = smoothstep(.018,.048,x) * (1.0-smoothstep(.067,.077,x)) *
            (1.0-smoothstep(1.610,1.621,vFace.y - x*.46));
          float mask = max(max(chin, whisker), jaw);
          if (beardStyle == 2.0) mask *= 1.0-smoothstep(.019,.032,x);
          mask *= smoothstep(.0,.037,vFace.z) * smoothstep(1.576,1.599,vFace.y);
          float grain = fract(sin(dot(floor(vFace.xy * 1100.0), vec2(15.7,78.3))) * 2134.1);
          float density = beardStyle == 1.0 ? .28 : .81;
          diffuseColor.rgb = mix(diffuseColor.rgb, beardColor * (.75 + .55 * grain), mask * (density + .16 * grain));
        }`)
  }
  const shades = [[1.96, 2.42, 2.68], [1.48, 1.64, 1.76], [1, 1, 1], [.71, .62, .57], [.43, .35, .30], [.235, .196, .174]]
  return (look: StyledLook) => {
    const [r, g, b] = shades[look.tone]
    mat.color.setRGB(r, g, b)
    beard.value = look.beard
    tint.value.set(hairColors[look.hairColor])
  }
}

// Initialize once after B2 fitting, before attaching the model to the campus.
export function createAppearance(model: T.Group, thighSides: Int8Array, canvas?: HTMLCanvasElement) {
  const meshes: T.SkinnedMesh[] = []
  model.traverse(node => { if (node instanceof T.SkinnedMesh) meshes.push(node) })
  const find = (name: string) => meshes.find(m => !Array.isArray(m.material) && m.material.name === name)!
  const skin = find('skin')
  fitHeels(meshes)
  const updateTone = complexion(skin)
  const updateTrim = legTrim(find('uniform_pants'), find('socks'))
  // Body, sleeves, pants and socks share the same attribute storage.
  const editors = [shapeEditor(skin, thighSides), shapeEditor(find('hair')), shapeEditor(find('eyes'))]
  const print = canvas ? createShirt(find('uniform_jersey'), canvas) : undefined
  const accessories = new T.Group()
  accessories.name = 'park-headwear'
  model.add(accessories)
  model.getObjectByName('Head')!.attach(accessories)
  let shapeKey = '', capKey = '', printKey = ''
  return (look: StyledLook) => {
    const shape = [look.face, look.build, look.longPants, look.eyes, look.brow, look.jaw, look.cheek, look.mouth, look.nose].join('/')
    if (shape !== shapeKey) {
      for (const edit of editors) edit(look)
      shapeKey = shape
    }
    const cap = [look.cap, look.hair, look.hairColor, look.primary, look.accent].join('/')
    if (cap !== capKey) {
      replaceHeadwear(accessories, look, hairColors[look.hairColor], look.accent)
      capKey = cap
    }
    const kit = JSON.stringify([look.primary, look.accent, look.stripes, look.away])
    if (kit !== printKey) {
      print?.(look)
      printKey = kit
    }
    dressKit(meshes, look)
    updateTrim(look)
    updateTone(look)
  }
}
