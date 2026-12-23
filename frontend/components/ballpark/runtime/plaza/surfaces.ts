import * as T from 'three'

// Seeded material patterns are generated locally, without remote images or fonts.
export function randomStream(seed: number) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
}

export function pattern(width: number, height: number, paint: (ctx: CanvasRenderingContext2D) => void) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('Canvas texture unavailable')
  paint(ctx)
  const texture = new T.CanvasTexture(canvas)
  texture.colorSpace = T.SRGBColorSpace
  texture.wrapS = texture.wrapT = T.RepeatWrapping
  texture.anisotropy = 4
  return texture
}

export function surface(kind: 'grass' | 'clay' | 'paving' | 'brick') {
  const rand = randomStream(410)
  return pattern(512, 512, ctx => {
    ctx.fillStyle = { grass: '#69914b', clay: '#bb6840', paving: '#938e81', brick: '#b79075' }[kind]
    ctx.fillRect(0, 0, 512, 512)
    if (kind === 'grass') {
      ctx.fillStyle = '#2a552236'
      ctx.fillRect(0, 0, 256, 512)
    }
    if (kind === 'brick' || kind === 'paving') {
      const brick = kind === 'brick'
      const w = brick ? 64 : 128, h = brick ? 24 : 64
      const shades = brick ? ['#963e2c', '#a34b34', '#ae5138', '#964733', '#854232']
        : ['#d8cdba', '#d6cbb8', '#cec4b2', '#cfc7b8']
      const rows = Math.round(512 / h)
      for (let j = 0; j < rows; j++) for (let i = -1; i < 512 / w; i++) {
        ctx.fillStyle = shades[Math.floor(rand() * shades.length)]
        ctx.fillRect(i * w + j % 2 * w / 2, j * 512 / rows, w - 2, 512 / rows - 2)
      }
    }
    const image = ctx.getImageData(0, 0, 512, 512)
    const grain = { grass: 68, clay: 44, paving: 15, brick: 26 }[kind]
    for (let i = 0; i < image.data.length; i += 4) {
      const delta = (rand() - .5) * grain
      for (let c = 0; c < 3; c++) image.data[i + c] += delta
    }
    ctx.putImageData(image, 0, 0)
  })
}

export function fenceMesh() {
  return pattern(128, 128, ctx => {
    ctx.lineWidth = 5
    ctx.strokeStyle = '#384646'
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.lineTo(128, 128)
    ctx.moveTo(128, 0)
    ctx.lineTo(0, 128)
    ctx.stroke()
  })
}

export function campusSign(number: string, name: string, color: string) {
  return pattern(1024, 160, ctx => {
    ctx.fillStyle = color
    ctx.fillRect(0, 0, 1024, 160)
    ctx.fillStyle = '#f7b442'
    ctx.fillRect(0, 150, 1024, 10)
    ctx.fillRect(0, 0, 164, 150)
    ctx.fillStyle = '#13282c'
    ctx.font = '900 88px Arial, sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(number, 82, 108)
    ctx.fillStyle = '#fff7db'
    ctx.font = '900 96px Arial, sans-serif'
    ctx.fillText(name, 594, 109, 782)
  })
}

export function plazaSeal() {
  return pattern(1024, 1024, ctx => {
    ctx.translate(512, 512)
    ctx.fillStyle = '#193d3e'
    ctx.beginPath()
    ctx.arc(0, 0, 505, 0, Math.PI * 2)
    ctx.fill()
    ctx.strokeStyle = '#ecb755'
    for (const r of [480, 461, 360]) {
      ctx.lineWidth = r === 480 ? 14 : 5
      ctx.beginPath()
      ctx.arc(0, 0, r, 0, Math.PI * 2)
      ctx.stroke()
    }
    for (let i = 0; i < 4; i++) {
      ctx.fillStyle = '#f5dfaf'
      ctx.save()
      ctx.translate(0, -410)
      ctx.rotate(Math.PI / 4)
      ctx.fillRect(-19, -19, 38, 38)
      ctx.restore()
      ctx.rotate(Math.PI / 2)
    }
    ctx.save()
    ctx.rotate(Math.PI / 4)
    ctx.lineWidth = 9
    ctx.strokeRect(-225, -225, 450, 450)
    ctx.restore()
    ctx.font = 'italic 900 340px Georgia, serif'
    ctx.textAlign = 'center'
    ctx.fillText('D', -11, 112)
  })
}

export type HomeColors = { code: string; name: string; primary: string; accent: string }
export function homeMarquee(home?: HomeColors) {
  return pattern(1024, 192, ctx => {
    ctx.fillStyle = home?.primary ?? '#123c40'
    ctx.fillRect(0, 0, 1024, 192)
    ctx.fillStyle = home?.accent ?? '#efb355'
    ctx.fillRect(0, 0, 1024, 12)
    ctx.fillRect(0, 180, 1024, 12)
    ctx.font = 'italic 900 118px Arial, sans-serif'
    ctx.fillStyle = '#fff4dc'
    ctx.strokeStyle = '#13232f'
    ctx.lineWidth = 10
    ctx.textAlign = 'center'
    const title = home?.name.toUpperCase() ?? 'DaPeter'
    ctx.strokeText(title, 512, 138, 940)
    ctx.fillText(title, 512, 138, 940)
  })
}

export function homeFlag(home?: HomeColors) {
  return pattern(256, 384, ctx => {
    ctx.fillStyle = home?.primary ?? '#154346'
    ctx.fillRect(0, 0, 256, 384)
    ctx.fillStyle = home?.accent ?? '#e8b65b'
    for (const y of [18, 30, 344, 356]) ctx.fillRect(0, y, 256, 8)
    ctx.translate(128, 182)
    ctx.rotate(Math.PI / 4)
    ctx.fillRect(-83, -83, 166, 166)
    ctx.fillStyle = '#10232b'
    ctx.fillRect(-72, -72, 144, 144)
    ctx.strokeStyle = '#fff4d3'
    ctx.lineWidth = 3
    ctx.strokeRect(-78, -78, 156, 156)
    ctx.rotate(-Math.PI / 4)
    ctx.fillStyle = '#fff4d3'
    ctx.textAlign = 'center'
    ctx.font = '900 60px Arial, sans-serif'
    ctx.fillText(home?.code ?? 'DP', 0, 20, 136)
    ctx.font = 'bold 26px Arial, sans-serif'
    ctx.fillText('H O M E', 0, 140)
  })
}

export function waymark(number: string, name: string) {
  return pattern(512, 128, ctx => {
    ctx.fillStyle = '#223940'
    ctx.fillRect(0, 0, 512, 128)
    ctx.fillStyle = '#efc476'
    ctx.beginPath()
    ctx.moveTo(16, 84)
    ctx.lineTo(52, 33)
    ctx.lineTo(88, 84)
    ctx.lineTo(52, 66)
    ctx.fill()
    ctx.font = 'bold 60px Arial, sans-serif'
    ctx.fillText(number, 104, 85)
    ctx.fillStyle = '#f7eedc'
    ctx.font = 'bold 44px Arial, sans-serif'
    ctx.fillText(name, 198, 80, 292)
  })
}

export function skyGradient(night: boolean) {
  const sky = pattern(4, 256, ctx => {
    const gradient = ctx.createLinearGradient(0, 0, 0, 256)
    gradient.addColorStop(0, night ? '#030920' : '#4285c4')
    gradient.addColorStop(.4, night ? '#17254a' : '#96ceef')
    gradient.addColorStop(.51, night ? '#55445d' : '#ffebce')
    gradient.addColorStop(1, night ? '#172131' : '#bbbe9a')
    ctx.fillStyle = gradient
    ctx.fillRect(0, 0, 4, 256)
  })
  sky.wrapT = T.ClampToEdgeWrapping
  return sky
}

export function clubhouseSign() {
  return pattern(2048, 256, ctx => {
    ctx.fillStyle = '#112931'
    ctx.fillRect(0, 0, 2048, 256)
    ctx.fillStyle = '#ffb344'
    ctx.fillRect(0, 242, 2048, 14)
    ctx.save()
    ctx.translate(155, 122)
    ctx.rotate(Math.PI / 4)
    ctx.fillRect(-71, -71, 142, 142)
    ctx.restore()
    ctx.fillStyle = '#112931'
    ctx.font = 'italic 1000 114px Georgia, serif'
    ctx.fillText('D', 109, 162)
    ctx.fillStyle = '#fff3cf'
    ctx.font = '900 162px Arial, sans-serif'
    ctx.textAlign = 'center'
    const letters = 'CLUBHOUSE'
    for (let i = 0; i < letters.length; ++i) ctx.fillText(letters[i], 392 + 151 * i, 180)
    ctx.fillStyle = '#ffb344'
    ctx.font = 'bold 112px Arial, sans-serif'
    ctx.fillText('01', 1878, 160)
  })
}

export function scaleMark(height: number) {
  return pattern(256, 1024, ctx => {
    ctx.fillStyle = '#15262a'
    ctx.fillRect(0, 0, 256, 1024)
    ctx.fillStyle = '#ffb344'
    ctx.fillRect(0, 0, 256, 142)
    ctx.fillStyle = '#15262a'
    ctx.textAlign = 'center'
    ctx.font = 'bold 78px Arial, sans-serif'
    ctx.fillText(height.toFixed(2), 128, 85)
    ctx.font = 'bold 35px Arial, sans-serif'
    ctx.fillText('METRES', 128, 127)
    ctx.fillStyle = '#fff6db'
    for (let i = 0; i <= 15; i++) {
      const y = 1024 - 1024 * i / (height * 10)
      ctx.fillRect(0, y - 4, i % 5 === 0 ? 120 : 64, 8)
      if (i && i % 5 === 0) ctx.fillText((i / 10).toFixed(1), 183, y + 12)
    }
  })
}
