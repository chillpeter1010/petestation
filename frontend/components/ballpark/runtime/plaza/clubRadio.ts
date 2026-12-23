// Original instrumental scores. MIDI pitch numbers only, no samples or media URLs.
export const records = [
  { id:'first-light', title:'第一班接駁車', style:'晨間電琴', bpm:88, roots:[50,55,52,57], tune:[0,7,12,11,7,4,2,7], swing:.09 },
  { id:'bullpen', title:'牛棚午後', style:'切分貝斯', bpm:106, roots:[45,48,43,50], tune:[7,10,12,15,12,7,5,3], swing:.035 },
  { id:'rain-delay', title:'雨停之前', style:'慢拍和弦', bpm:72, roots:[48,45,41,43], tune:[16,12,7,4,9,7,4,2], swing:0 },
  { id:'under-lights', title:'第九局的燈', style:'夜場合成器', bpm:120, roots:[41,43,45,48], tune:[12,7,9,12,16,19,16,14], swing:.015 }
]
type RecordSide = typeof records[number]
export function renderRecord(ctx:AudioContext,song:RecordSide) {
  const rate=22050, beat=60/song.bpm, bars=16
  const buffer=ctx.createBuffer(1,Math.ceil(rate*beat*bars*4),rate)
  const out=buffer.getChannelData(0), tau=Math.PI*2
  function note(start:number,pitch:number,beats:number,gain:number,tone:number) {
    const offset=Math.floor(start*beat*rate), count=Math.min(Math.floor(beats*beat*rate),out.length-offset)
    const step=tau*440*2**((pitch-69)/12)/rate
    for(let i=0;i<count;i++) {
      const env=Math.min(1,i/180,(count-i)/640)*Math.exp(-3*i/count)
      out[offset+i]+=gain*env*(Math.sin(step*i)+tone*Math.sin(step*i*2.003))
    }
  }
  let seed=song.bpm
  for(let bar=0;bar<bars;bar++) {
    const at=bar*4, root=song.roots[bar%4]
    const minor=[45,50,52].includes(root)
    for(const interval of [0,minor?3:4,7,minor?10:11]) {
      note(at,root+interval,3.85,.064,.18)
      if(bar%4!==3) note(at+2.5,root+interval,.85,.04,.22)
    }
    note(at,root-12,1.8,.18,.15)
    note(at+2,root-(bar%2?5:12),1.65,.16,.15)
    for(let k=0;k<8;k++) {
      const time=at+k/2+(k%2?song.swing:0)
      if((k+bar)%3 && (bar<12||k%2===0)) {
        const index=(k+Math.floor(bar/4)*2)%8
        note(time,60+song.tune[index],k%2 ? .42:.72,.092,.27)
      }
      const offset=Math.floor(time*beat*rate)
      for(let i=0;i<2700 && offset+i<out.length;i++) {
        const t=i/rate
        seed=(Math.imul(seed,1664525)+1013904223)>>>0
        const hiss=seed/2147483648-1
        out[offset+i]+=hiss*(k%4===2 ? .073:.021)*Math.exp(-t*(k%4===2?32:105))
        if(k%4===0) out[offset+i]+=.19*Math.sin(tau*(54*t+.96*(1-Math.exp(-t*72))))*Math.exp(-t*27)
      }
    }
  }
  return buffer
}

// One active source per room. A paused track keeps an offset, never a running background loop.
export function createRadio(ended:()=>void) {
  let ctx:AudioContext|undefined, bus:GainNode|undefined, source:AudioBufferSourceNode|undefined
  let song:RecordSide|undefined, offset=0, start=0, generation=0, volume=0
  function level(value:number) {
    volume=value
    if(ctx && bus) bus.gain.setTargetAtTime(value,ctx.currentTime,.06)
  }
  function pause() {
    generation++
    if(source && ctx) {
      const old=source
      offset=Math.max(0,ctx.currentTime-start)
      old.onended=null
      old.stop()
      old.disconnect()
      source=undefined
    }
  }
  async function play(next:RecordSide) {
    pause()
    const ticket=generation
    if(!ctx) {
      ctx=new AudioContext()
      bus=ctx.createGain()
      bus.connect(ctx.destination)
    }
    const audio=ctx
    await audio.resume()
    if(ticket!==generation || !bus) return false
    if(audio.state!=='running') throw new Error('Audio unavailable')
    const buffer=renderRecord(audio,next)
    if(song!==next || offset>=buffer.duration) offset=0
    song=next
    source=audio.createBufferSource()
    source.buffer=buffer
    source.connect(bus)
    bus.gain.cancelScheduledValues(audio.currentTime)
    bus.gain.setValueAtTime(0,audio.currentTime)
    level(volume)
    source.onended=()=>{
      if(ticket!==generation) return
      source?.disconnect()
      source=undefined
      offset=0
      ended()
    }
    start=audio.currentTime-offset
    source.start(0,offset)
    return true
  }
  function dispose() {
    generation++
    const audio=ctx, active=source, output=bus
    ctx=bus=source=undefined
    if(!audio) return
    const release=()=>{
      active?.disconnect()
      output?.disconnect()
      void audio.close().catch(()=>{})
    }
    if(active && output && audio.state==='running') {
      const now=audio.currentTime
      output.gain.cancelScheduledValues(now)
      output.gain.setValueAtTime(output.gain.value,now)
      output.gain.linearRampToValueAtTime(0,now+.09)
      active.onended=null
      active.stop(now+.1)
      setTimeout(release,120)
    } else release()
  }
  return {play,pause,level,dispose}
}
