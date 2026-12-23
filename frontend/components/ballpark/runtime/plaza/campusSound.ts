// Original synthesized park ambience. No media requests or timers.
export function createCampusSound() {
  let context: AudioContext | undefined
  let filter:BiquadFilterNode|undefined, gain:GainNode|undefined
  let enclosed=false
  function room(indoor:boolean) {
    enclosed=indoor
    if(!context || !filter || !gain) return
    filter.frequency.setTargetAtTime(indoor?460:10000,context.currentTime,.15)
    gain.gain.setTargetAtTime(indoor ? .32 : 1,context.currentTime,.12)
  }
  let source: AudioBufferSourceNode | undefined
  let night = false, low = false, paused = false
  function stop() {
    source?.stop()
    source?.disconnect()
    source = undefined
    gain?.disconnect()
    filter?.disconnect()
    filter=gain=undefined
    const old = context
    context = undefined
    if (old && old.state !== 'closed') void old.close().catch(() => {})
  }
  function render(ctx: AudioContext) {
    const rate = 22050, length = rate * 12
    const buffer = ctx.createBuffer(1, length, rate)
    const samples = buffer.getChannelData(0)
    const tau = Math.PI * 2
    let seed = 421, wind = 0, leaves = 0
    for (let i = 0; i < length; i++) {
      const t = i / rate
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0
      const noise = seed / 2147483648 - 1
      wind += (noise - wind) * .016
      leaves += (noise - leaves) * .21
      const breeze = .72 + .17 * Math.sin(tau * t / 6) + .11 * Math.sin(tau * t / 4)
      const fade = Math.min(1, t * 5, (12 - t) * 5)
      samples[i] = (wind * .14 + leaves * .018) * breeze * fade
    }
    function call(at: number, duration: number, frequency: number, sweep: number, strength: number) {
      for (let i = 0; i < duration * rate; i++) {
        const t = i / rate
        const envelope = Math.sin(Math.PI * t / duration) ** 2
        samples[Math.floor(at * rate) + i] += strength * envelope * Math.sin(tau * t * (frequency + sweep * t))
      }
    }
    if (!low) {
      if (night) {
        for (const at of [.85, 1.47, 2.13, 5.2, 5.87, 9.45, 10.1]) {
          for (let i = 0; i < 4; i++) call(at + i * .068, .049, 3120, 80, .006)
        }
      } else {
        for (const at of [1.42, 7.63]) {
          call(at, .19, 1550, 1600, .01)
          call(at + .24, .15, 2230, -2100, .008)
        }
      }
    }
    const next = ctx.createBufferSource()
    next.buffer = buffer
    next.loop = true
    if(!filter || !gain) {
      filter=ctx.createBiquadFilter()
      gain=ctx.createGain()
      gain.gain.value=0
      filter.connect(gain).connect(ctx.destination)
      room(enclosed)
    }
    next.connect(filter)
    next.start()
    source?.stop()
    source?.disconnect()
    source = next
  }
  async function enable() {
    let ctx: AudioContext | undefined
    try {
      ctx = context = new AudioContext()
      await ctx.resume()
      if (context !== ctx) return false
      render(ctx)
      if (paused) void ctx.suspend().catch(() => {})
      return true
    } catch {
      if (ctx === context) stop()
      return false
    }
  }
  function configure(dark: boolean, simple: boolean) {
    if (night === dark && low === simple) return
    night = dark
    low = simple
    if (context && source) render(context)
  }
  function pause() {
    paused = true
    if (context) void context.suspend().catch(() => {})
  }
  function resume() {
    paused = false
    if (context) void context.resume().catch(() => {})
  }
  return { enable, stop, configure, pause, resume, room }
}
