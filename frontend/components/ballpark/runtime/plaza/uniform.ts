import * as T from 'three'
import type { StyledLook } from './look'

function contrast(color: string) {
  const c = new T.Color(color)
  return c.r * .213 + c.g * .715 + c.b * .072 > .36 ? '#101923' : '#fffaf0'
}

export function kitColors(look: StyledLook) {
  const cloth = look.away ? '#c4ced4' : look.primary
  const pants = look.away ? '#b8c0c8' : '#ebeae2'
  return { cloth, pants, letters: contrast(cloth), trim: look.away ? look.primary : look.accent }
}

// The trouser stripe is registered to the outside of each leg in bind space.
// Roll it down over the calf for long pants or reveal the two sock bands.
export function legTrim(pants: T.SkinnedMesh, socks: T.SkinnedMesh) {
  const trim = { value: new T.Color() }, long = { value: 0 }
  for (const mesh of [pants, socks]) {
    const material = mesh.material as T.MeshStandardMaterial
    mesh.geometry.setAttribute('legPosition', mesh.geometry.attributes.position.clone())
    material.onBeforeCompile = shader => {
      shader.uniforms.stripeColor = trim
      shader.uniforms.longPants = long
      shader.vertexShader = 'attribute vec3 legPosition; varying vec3 vLeg;\n' + shader.vertexShader
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n vLeg = legPosition;')
      shader.fragmentShader = 'uniform vec3 stripeColor; uniform float longPants; varying vec3 vLeg;\n' +
        shader.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
          float seamZ = mix(-.09, -.01, smoothstep(.2, .7, vLeg.y));
          float line = smoothstep(.118, .14, abs(vLeg.x)) * (1.0 - smoothstep(.005,.007,abs(vLeg.z - seamZ)));
          float band = 1.0 - smoothstep(.005,.007,abs(abs(vLeg.y - .279) - .013));
          float mark = (vLeg.y < .33 && longPants < .5) ? band : line;
          diffuseColor.rgb = mix(diffuseColor.rgb, stripeColor, mark);`)
    }
  }
  return (look: StyledLook) => {
    trim.value.set(look.away ? look.primary : look.accent)
    long.value = look.longPants ? 1 : 0
  }
}

// The two halves share the same vertical scale. Project in the original fitted
// bind space so that folds, pose changes and body variations carry the print.
export function createShirt(mesh: T.SkinnedMesh, canvas: HTMLCanvasElement) {
  canvas.width = 2048
  canvas.height = 1024
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('Jersey canvas unavailable')
  const texture = new T.CanvasTexture(canvas)
  texture.colorSpace = T.SRGBColorSpace
  texture.anisotropy = 4
  const mat = mesh.material as T.MeshStandardMaterial
  mat.map = texture
  mat.color.set(0xffffff)
  mesh.geometry.setAttribute('printPosition', mesh.geometry.attributes.position.clone())
  mat.onBeforeCompile = shader => {
    shader.vertexShader = 'attribute vec3 printPosition; varying vec3 vPrint;\n' + shader.vertexShader
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vPrint = printPosition;')
    shader.fragmentShader = 'varying vec3 vPrint;\n' + shader.fragmentShader
      .replace('#include <map_fragment>', `
        float front = step(0.0, vPrint.z);
        float u = clamp(vPrint.x / 0.62, -0.49, 0.49);
        float v = clamp((vPrint.y - 0.96) / 0.62, 0.005, 0.995);
        vec2 kitUV = vec2(mix(0.75 - u * 0.5, 0.25 + u * 0.5, front), v);
        diffuseColor *= texture2D(map, kitUV);
      `)
  }
  mat.needsUpdate = true
  mat.roughness = .88

  return (look: StyledLook) => {
    const { cloth, letters, trim, pants } = kitColors(look)
    ctx.fillStyle = cloth
    ctx.fillRect(0, 0, 2048, 1024)
    ctx.lineJoin = 'round'
    if (look.stripes) {
      ctx.fillStyle = letters + '52'
      for (let x = 0; x < 2048; x += 48) ctx.fillRect(x, 0, 3, 1024)
    }
    // Placket, piping, buttons and collar.
    ctx.fillStyle = '#00000036'
    ctx.fillRect(496, 166, 32, 762)
    ctx.fillStyle = trim
    for (const x of [491, 529]) ctx.fillRect(x, 166, 5, 750)
    for (let y = 231; y < 900; y += 110) {
      ctx.fillStyle = '#00000064'
      ctx.beginPath()
      ctx.arc(514, y + 3, 11, 0, Math.PI * 2)
      ctx.fill()
      ctx.fillStyle = '#eee9da'
      ctx.beginPath()
      ctx.arc(512, y, 9, 0, Math.PI * 2)
      ctx.fill()
      ctx.fillStyle = '#414042'
      for (const x of [509, 515]) ctx.fillRect(x - 1, y - 2, 3, 4)
    }
    for (const x of [512, 1536]) {
      ctx.beginPath()
      ctx.moveTo(x - 189, -10)
      ctx.quadraticCurveTo(x - 146, 109, x, x === 512 ? 192 : 109)
      ctx.quadraticCurveTo(x + 146, 109, x + 189, -10)
      ctx.strokeStyle = trim
      ctx.lineWidth = 32
      ctx.stroke()
      ctx.strokeStyle = letters
      ctx.lineWidth = 6
      ctx.stroke()
    }

    // Waistband follows exactly the same skin as the hem.
    ctx.fillStyle = pants
    ctx.fillRect(0, 892, 2048, 132)
    ctx.fillStyle = '#20232a'
    ctx.fillRect(0, 903, 2048, 54)
    ctx.fillStyle = '#555659'
    ctx.fillRect(0, 906, 2048, 3)
    ctx.fillStyle = pants
    for (const x of [250, 386, 638, 774, 1274, 1440, 1632, 1798]) ctx.fillRect(x - 12, 897, 24, 70)
    ctx.strokeStyle = '#dad6c3'
    ctx.lineWidth = 8
    ctx.strokeRect(474, 906, 76, 48)
    ctx.fillStyle = '#dad6c3'
    ctx.fillRect(507, 927, 43, 6)
    // Subtle woven grain at close range.
    ctx.fillStyle = '#ffffff0a'
    for (let i = 0; i < 2048; i += 5) ctx.fillRect(i, 0, 1, 1024)
    texture.needsUpdate = true
  }
}

// Reshape the shared heel outline once per loaded model, never on palette changes.
export function fitHeels(meshes: T.SkinnedMesh[]) {
  for (const mesh of meshes) {
    if (!/^cleat-(upper|outsole)-[lr]$/.test(mesh.name)) continue
    const geometry = mesh.geometry
    const position = geometry.attributes.position
    const center = mesh.name.endsWith('-l') ? .131 : -.131
    for (let i = 0; i < position.count; i++) {
      const x = position.getX(i), y = position.getY(i), z = position.getZ(i)
      const rear = T.MathUtils.smoothstep(-z, .035, .15)
      const taper = rear * (.12 + .075 * T.MathUtils.smoothstep(y, .022, .09))
      position.setX(i, x + (center - x) * taper)
      position.setZ(i, z + .012 * rear)
    }
    position.needsUpdate = true
    geometry.computeVertexNormals()
  }
}

export function dressKit(meshes: T.SkinnedMesh[], look: StyledLook) {
  const { pants, trim } = kitColors(look)
  const upper = look.shoes === 'team' ? look.primary : look.shoes === 'white' ? '#f5f4ea' : '#171a20'
  const colors: Record<string, string> = {
    uniform_cuff: trim, uniform_pants: pants, socks: look.longPants ? pants : look.primary,
    cleats: upper, cleat_laces: contrast(upper), cleat_outsole: look.accent, cleat_studs: '#5f6266'
  }
  for (const mesh of meshes) {
    const material = mesh.material as T.MeshStandardMaterial
    if (colors[material.name]) material.color.set(colors[material.name])
    if (material.name === 'cleats') material.roughness = .43
  }
}
