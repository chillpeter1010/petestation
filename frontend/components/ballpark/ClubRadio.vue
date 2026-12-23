<template>
  <BallparkOverlay v-if="open" title="休息室音響" origin="CLUB RADIO" team="DaPeter" @close="emit('close')">
    <div class="radio">
      <section class="deck">
        <small>{{ playing ? 'ON AIR' : 'STANDBY' }}　/　{{ current.bpm }} BPM</small>
        <h3>{{ current.title }}</h3>
        <p>{{ current.style }} · DaPeter 原創配樂</p>
        <div class="controls">
          <button @click="skip(-1)">上一首</button>
          <button class="play" :disabled="loading" @click="playing ? pause() : play(current)">{{ loading ? '啟動中' : playing ? '暫停' : '播放' }}</button>
          <button @click="skip(1)">下一首</button>
        </div>
        <div class="controls">
          <button :aria-pressed="muted" @click="muted=!muted">{{ muted ? '解除靜音' : '靜音' }}</button>
          <input v-model.number="volume" type="range" min="0" max="100" aria-label="音樂音量">
          <output>{{ volume }}%</output>
        </div>
        <p role="status">{{ notice || '免訂閱 · 關閉面板後繼續播放，離開休息室淡出。' }}</p>
        <p v-if="storageError" role="status">偏好無法儲存，本次仍可播放。</p>
      </section>
      <section>
        <div class="controls" aria-label="曲庫">
          <button v-for="tab in tabs" :key="tab" :aria-pressed="page===tab" @click="page=tab">{{ tab }}</button>
        </div>
        <ClubCharts v-if="page==='國際榜單'" />
        <template v-else>
          <p>{{ page==='我的歌單' ? '依加入順序循環，可調整順序。' : '點選曲名播放本頁曲目。收藏與歌單只存在這台裝置。' }}</p>
          <p v-if="!list.length">從「原創曲庫」加入第一首歌。</p>
          <div v-for="(song,i) in list" :key="song.id" class="track">
            <button class="title" :aria-current="current===song" @click="playList(song)">{{ i+1 }}　{{ song.title }}</button>
            <button v-if="page==='我的歌單'" :disabled="!i" :aria-label="'上移'+song.title" @click="move(i)">↑</button>
            <button :aria-label="'收藏'+song.title" :aria-pressed="favorites.includes(song.id)" @click="toggle(favorites,song.id)">{{ favorites.includes(song.id)?'★':'☆' }}</button>
            <button :aria-pressed="playlist.includes(song.id)" @click="toggle(playlist,song.id)">{{ playlist.includes(song.id)?'移出歌單':'加入歌單' }}</button>
          </div>
        </template>
      </section>
    </div>
  </BallparkOverlay>
</template>

<script setup lang="ts">
import { createRadio, records } from './runtime/plaza/clubRadio'
import { stereo } from './runtime/plaza/interiorPlan'
import type { HudState } from './runtime/plaza/plazaSession'
import ClubCharts from './ClubCharts.vue'

const props=defineProps<{open:boolean; account:number; hud?:HudState; interrupted:boolean}>()
const emit=defineEmits<{close:[]}>()
const tabs=['原創曲庫','收藏','我的歌單','國際榜單'] as const
type Tab=typeof tabs[number]
type Song=typeof records[number]
const page=ref<Tab>('原創曲庫'), queue=ref<Tab>(page.value)
const favorites=ref<string[]>([]), playlist=ref<string[]>([])
const current=shallowRef(records[0]), playing=ref(false), loading=ref(false)
const volume=ref(42), muted=ref(false), notice=ref(''), storageError=ref(false)
const key='petehub.ballpark.radio.v1:'+props.account
const radio=createRadio(()=>skip(1))
function songs(tab:Tab) {
  if(tab==='原創曲庫'||tab==='國際榜單') return records
  return (tab==='收藏'?favorites:playlist).value.map(id=>records.find(s=>s.id===id)!)
}
const list=computed(()=>songs(page.value))
function toggle(ids:string[],id:string) {
  const i=ids.indexOf(id)
  if(i<0) ids.push(id)
  else ids.splice(i,1)
}
function move(i:number) {
  const ids=playlist.value
  if(i>0) ids.splice(i-1,2,ids[i],ids[i-1])
}
let request=0
function pause() {
  request++
  radio.pause()
  playing.value=loading.value=false
}
async function play(song:Song) {
  if(props.interrupted || document.hidden) return
  const id=++request
  current.value=song
  notice.value=''
  loading.value=true
  playing.value=false
  try {
    const ok=await radio.play(song)
    if(id===request) playing.value=ok
  } catch {
    if(id===request) {
      radio.pause()
      notice.value='音訊無法啟動，請確認裝置的音效權限後重試。'
    }
  } finally { if(id===request) loading.value=false }
}
function playList(song:Song) {
  queue.value=page.value
  void play(song)
}
function skip(step:number) {
  let items=songs(queue.value)
  if(!items.length) { queue.value='原創曲庫'; items=records }
  const i=items.indexOf(current.value)
  void play(items[i<0 ? (step>0?0:items.length-1) : (i+step+items.length)%items.length])
}
watchEffect(()=>{
  const pos=props.hud
  const distance=pos ? Math.hypot(pos.x+stereo[0],pos.z+stereo[2]-1.35) : 0
  radio.level(muted.value ? 0 : (volume.value/100) / (1+Math.max(0,distance-2)**2/32))
})
watch(()=>props.interrupted,value=>{ if(value) pause() })
function media(event:Event) { if(event.target instanceof HTMLVideoElement) pause() }
function restoreIds(value:unknown) {
  return Array.isArray(value) ? [...new Set(value.filter((id):id is string=>records.some(s=>s.id===id)))] : []
}
const events=new AbortController()
onMounted(()=>{
  try {
    const saved=JSON.parse(localStorage.getItem(key)??'null')
    if(saved?.version===1 && saved.account===props.account) {
      favorites.value=restoreIds(saved.favorites)
      playlist.value=restoreIds(saved.playlist)
      if(Number.isInteger(saved.volume) && saved.volume>=0 && saved.volume<=100) volume.value=saved.volume
      muted.value=saved.muted===true
    }
  } catch { storageError.value=true }
  const {signal}=events
  document.addEventListener('play',media,{signal,capture:true})
  document.addEventListener('visibilitychange',()=>{ if(document.hidden) pause() },{signal})
  window.addEventListener('pagehide',pause,{signal})
  window.addEventListener('blur',pause,{signal})
})
watch([favorites,playlist,volume,muted],()=>{
  try {
    localStorage.setItem(key,JSON.stringify({version:1,account:props.account,favorites:favorites.value,
      playlist:playlist.value,volume:volume.value,muted:muted.value}))
    storageError.value=false
  } catch { storageError.value=true }
},{deep:true})
onBeforeUnmount(()=>{ request++;events.abort();radio.dispose() })
</script>

<style scoped>
.radio{display:grid;grid-template-columns:minmax(300px,2fr) 3fr;gap:24px;color:#fff7eb}
.deck{align-self:start;padding:24px;border-radius:12px;background:linear-gradient(145deg,#16433f,#101c21);border:1px solid #51746f}
h3{font-size:clamp(22px,3vw,36px);margin:16px 0 4px}
p{font-size:14px;line-height:1.6;color:#d3dedd}
small,.title[aria-current=true]{color:#ffca7a}
.controls,.track{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:12px 0}
.track{border-top:1px solid #ffffff28;padding-top:10px}
input,.title{min-width:70px;flex:1;accent-color:#ffba50;text-align:left}
button{border:1px solid #71807d;border-radius:7px;padding:9px 13px;min-height:42px;background:#0a1216;color:white;cursor:pointer}
button[aria-pressed=true],button:hover{border-color:#ffbe63;color:#ffd189}
button:focus-visible{outline:3px solid #ffca7a}
button:disabled{opacity:.48}
.play,.play:hover{color:#101618;background:#ffba50;font-weight:700;min-width:84px}
@media(max-width:820px){.radio{grid-template-columns:1fr;gap:8px}.deck{padding:14px}button{padding:7px}}
</style>
