<template>
  <details class="observation" @toggle="onToggle">
    <summary>裝置與效能觀察 · {{ mode }} {{ recording ? ' · 記錄中' : '' }}</summary>
    <p v-if="art">{{ artLabel }}<template v-if="artCost"> · 設定至首幀送出 {{ artCost.submitMs }} ms（含等待，非 GPU 耗時） · 像素比 {{ artCost.pixelRatio }} · {{ artCost.calls }} 次繪製 · {{ artCost.triangles }} 三角形</template></p>
    <p>資料等待 {{ loadMs ?? '—' }} ms（含快取） · 服務端計算 {{ serverMs ?? '—' }} ms · 回放傳輸 {{ transferKiB ?? '—' }} KiB</p>
    <p>開始後請播放或換球，再停止查看結果。只記錄播放中的動畫回呼間隔，排除球間等待。切到背景會停止。資料只留在本機。</p>
    <button type="button" @click="recording ? stop() : start()">{{ recording ? '停止觀察' : '開始觀察' }}</button>
    <template v-if="result">
      <p role="status">{{ result.samples }} 個間隔 · 中位數 {{ result.p50Ms ?? '—' }} ms · P95 {{ result.p95Ms ?? '—' }} ms · 超過 50 ms 共 {{ result.over50Ms }} 次</p>
      <p v-if="result.art">{{ result.art.label }} · 回放資料等待 {{ result.loadMs ?? '—' }} ms</p>
      <p v-if="prior?.art">前次 {{ prior.art.label }} · 資料等待 {{ prior.loadMs ?? '—' }} ms · 中位數 {{ prior.p50Ms ?? '—' }} ms · P95 {{ prior.p95Ms ?? '—' }} ms</p>
      <p>選球至下次動畫回呼 P95 {{ result.selectionP95Ms ?? '—' }} ms · {{ result.selections }} 次 · {{ result.modes.join(' / ') }}</p>
      <a :href="download" download="in-game-observation.json">下載本次 JSON</a>
    </template>
  </details>
</template>

<script setup lang="ts">
import { artQuality, artPreset, type ReplayArt, type ArtCost } from './replay3d/artSettings'
const props = defineProps<{
  art?:ReplayArt; artCost?:ArtCost
  row: Record<string,unknown> | null; loadMs?: number; requestStart?: number
  mode: string; view: string; rate: number; pitchKey: string; reason: string
}>()
const artLabel=computed(()=>{
  const a=props.art
  if(!a || artPreset(a)==='original')return '原版'
  const light={original:'原光',day:'日間',night:'夜間'}[a.lighting]
  return [light,artQuality(a),a.players?'人物':'',a.uniform?'球衣':'',a.gear?'裝備':'',a.field?'球場':'',
    {off:'無陰影',low:'低陰影',high:'高陰影'}[a.shadows]].filter(Boolean).join(' · ')
})
function currentArt(){
  return props.art?{label:artLabel.value,settings:{...props.art},cost:props.artCost}:undefined
}
let runArt:ReturnType<typeof currentArt>
const route = useRoute()
const recording = ref(false)
const serverMs = ref<number>(), transferKiB = ref<number>()
const intervals: number[] = [], selections: number[] = []
const modes = new Set<string>(), reasons = new Set<string>()
let started = 0, previous = 0, pending = 0
let heapStart: number | undefined
function pitchIdentity() {
  const row = props.row
  return { game: Number(row?.game_pk), pitcher: Number(row?.pitcher),
    pa: Number(row?.at_bat_number), pitch: Number(row?.pitch_number) }
}
type PitchIdentity = ReturnType<typeof pitchIdentity>
const pitches: { id: PitchIdentity; loadMs?: number; startSample: number }[] = []
const handoffs: { from: PitchIdentity; to: PitchIdentity; elapsedMs: number; loadMs?: number }[] = []
let handoff: { from: PitchIdentity; pitcher: number; pa: number; start: number; targetKey?: string } | undefined
let interrupted = 0
function cancelHandoff() {
  if (handoff) interrupted++
  handoff = undefined
}
function beginHandoff(pitcher: number, pa: number) {
  if (!recording.value) return
  cancelHandoff()
  handoff = { from: pitchIdentity(), pitcher, pa, start: performance.now() }
}
function expectPitch(key: string) {
  if (handoff) handoff.targetKey = key
}
const heap = () => (performance as Performance & {memory?:{usedJSHeapSize:number}}).memory?.usedJSHeapSize
function onToggle(event: Event) {
  if (!(event.target as HTMLDetailsElement).open) return
  refreshResource()
}
function refreshResource() {
  const suffix = '/games/' + props.row?.game_pk + '/pitchers/' + props.row?.pitcher + '/replay'
  const entry = (performance.getEntriesByType('resource') as PerformanceResourceTiming[]).find(item =>
    item.startTime >= (props.requestStart ?? 0) && item.name.split('?')[0].endsWith(suffix))
  serverMs.value = entry?.serverTiming?.find(item => item.name === 'replay')?.duration
  transferKiB.value = entry?.transferSize ? Math.round(entry.transferSize / 1024) : undefined
}
function markMode() {
  modes.add([props.mode,props.view,props.rate+'×'].join(' '))
  if (props.reason) reasons.add(props.reason)
}
function start() {
  prior.value=result.value
  runArt=currentArt()
  cancelAnimationFrame(pending)
  handoff = undefined
  interrupted = 0
  pitches.length = handoffs.length = 0
  intervals.length = selections.length = 0
  modes.clear()
  reasons.clear()
  markMode()
  result.value = undefined
  started = performance.now()
  heapStart = heap()
  previous = 0
  recording.value = true
}
function beginPitch() { previous = 0 }
function sample(time: number) {
  if (!recording.value) return
  if (!previous) {
    const id = pitchIdentity()
    pitches.push({ id, loadMs: props.loadMs, startSample: intervals.length })
    if (handoff) {
      if (props.pitchKey === handoff.targetKey && id.game === handoff.from.game &&
          id.pitcher === handoff.pitcher && id.pa === handoff.pa &&
          id.pitcher !== handoff.from.pitcher && id.pitch > 0 && (props.requestStart ?? -1) >= handoff.start) {
        handoffs.push({ from: handoff.from, to: id, loadMs: props.loadMs,
          elapsedMs: Math.round((performance.now() - handoff.start) * 10) / 10 })
        handoff = undefined
      } else cancelHandoff()
    }
  }
  if (previous && time > previous) intervals.push(time - previous)
  previous = time
  if (intervals.length >= 3600) stop()
}
defineExpose({beginPitch, sample, beginHandoff, expectPitch, cancelHandoff})
function percentile(values: number[], fraction: number) {
  if (!values.length) return null
  const ranked = [...values].sort((a,b) => a-b)
  return Number(ranked[Math.ceil(ranked.length*fraction)-1].toFixed(1))
}
function report() {
  const delays = handoffs.map(item => item.elapsedMs)
  return {
    schemaVersion: 2,
    art:runArt,
    pitches: [...pitches], handoffs: [...handoffs], interruptedHandoffs: interrupted,
    handoffP50Ms: percentile(delays,.5), handoffP95Ms: percentile(delays,.95),
    intervalsMs: intervals.map(value => Number(value.toFixed(3))),
    captured: new Date().toISOString(), build: import.meta.dev ? 'development' : 'production',
    path: route.path, game: props.row?.game_pk, pitcher: props.row?.pitcher,
    viewport: [innerWidth,innerHeight], dpr: devicePixelRatio, browser: navigator.userAgent,
    reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
    durationMs: Math.round(performance.now()-started), heapStart, heapEnd: heap(),
    loadMs: props.loadMs, serverMs: serverMs.value, transferKiB: transferKiB.value,
    modes: [...modes], reasons: [...reasons], samples: intervals.length,
    p50Ms: percentile(intervals,.5), p95Ms: percentile(intervals,.95),
    over50Ms: intervals.filter(value => value > 50).length,
    selections: selections.length, selectionP95Ms: percentile(selections,.95)
  }
}
const result = shallowRef<ReturnType<typeof report>>()
const prior = shallowRef<ReturnType<typeof report>>()
// Never pool intervals from two different shader or resolution settings.
watch(()=>props.art,()=>{if(recording.value)stop()},{deep:true})
watch(()=>props.artCost,cost=>{if(recording.value && runArt && cost)runArt.cost=cost})
const download = computed(() => 'data:application/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(result.value,null,2)))
function stop() {
  cancelAnimationFrame(pending)
  cancelHandoff()
  recording.value = false
  refreshResource()
  result.value = report()
}
watch(() => props.requestStart, () => {
  serverMs.value = transferKiB.value = undefined
})
watch(() => [props.mode,props.view,props.rate,props.reason], () => { if (recording.value) markMode() })
watch(() => props.pitchKey, () => {
  if (!recording.value) return
  cancelAnimationFrame(pending)
  const changed = performance.now()
  pending = requestAnimationFrame(() => selections.push(performance.now()-changed))
}, {flush:'sync'})
function visibility() { if (document.hidden && recording.value) stop() }
onMounted(() => document.addEventListener('visibilitychange',visibility))
onBeforeUnmount(() => {
  cancelAnimationFrame(pending)
  document.removeEventListener('visibilitychange',visibility)
})
</script>

<style scoped>
.observation{font-size:12px;line-height:1.6;color:var(--color-muted-text);font-variant-numeric:tabular-nums}
summary,button{cursor:pointer}
button,a{color:var(--color-primary);font-weight:750}
button{border:1px solid var(--color-border);border-radius:6px;padding:6px 10px;background:var(--color-surface)}
</style>
