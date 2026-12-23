<template>
  <dialog ref="dialog" aria-labelledby="campus-title" @cancel.prevent="emit('close')" @keydown="shortcut">
    <header>
      <div><small>DaPeter · BALLPARK</small><h2 id="campus-title">園區地圖</h2></div>
      <button type="button" autofocus @click="emit('close')">關閉 · Esc</button>
    </header>
    <div class="layout">
      <figure>
        <svg viewBox="-4 -5 72 58" aria-label="園區道路、入口編號與目前位置" role="img">
          <rect x="-4" y="-5" width="72" height="58" rx="2" fill="#112a27"/>
          <rect width="64" height="48" fill="#1a4036"/>
          <rect v-for="(p,i) in paths" :key="i" :x="12-p.x-p.w/2" :y="48-p.z-p.d/2"
            :width="p.w" :height="p.d" fill="#627167"/>
          <rect x="18.25" y="27.5" width="9.5" height="20" fill="#935f42" stroke="#c39065" stroke-width=".2"/>
          <g v-for="s in sites" :key="s.id" :transform="position(s.center, s.front)">
            <rect :x="-s.width/2" y="1" :width="s.width" height="4" :fill="s.color"/>
            <path d="M-3 1h6" stroke="#edd296" stroke-width=".55"/>
          </g>
          <path d="M32 17.5 38.5 24 32 30.5 25.5 24Z" fill="none" stroke="#dcc482" stroke-width=".35"/>
          <g v-for="d in destinations" :key="d.id" :transform="position(d.center)" aria-hidden="true">
            <circle r="2.65" :fill="active === d.id ? '#fff' : '#efc572'" stroke="#101612" stroke-width=".38"/>
            <text y=".85" text-anchor="middle" font-size="2.45" font-weight="800" fill="#121810">{{ d.number }}</text>
          </g>
          <g :transform="position(pose.feet, pose.yaw)" stroke="#062622" stroke-width=".32" fill="#61f8e7">
            <circle r="1.03"/>
            <path d="M0-2.8 1-1.4H-1Z"/>
          </g>
        </svg>
        <figcaption><span>● 你的位置</span>數字鍵 1–9 快速移動</figcaption>
      </figure>
      <div class="list" role="group" aria-label="快速移動">
        <button v-for="d in destinations" :key="d.id" type="button"
          @focus="active = d.id" @mouseenter="active = d.id" @blur="active = ''" @mouseleave="active = ''"
          @click="emit('travel', d.id)">
          <kbd>{{ d.number }}</kbd>{{ d.name }}
        </button>
      </div>
    </div>
    <nav class="replay-links" aria-label="In game 快速移動">
      <strong>In game</strong>
      <button type="button" @click="emit('replay','game')">主球場 · 選場次</button>
      <button type="button" @click="emit('replay','west')">西牛棚 · 選投手</button>
      <button type="button" @click="emit('replay','east')">東牛棚 · 選投手</button>
    </nav>
    <p v-if="failed" role="alert">此處暫時無法抵達，請選其他地點。</p>
  </dialog>
</template>

<script setup lang="ts">
import type { Pose } from './runtime/world3d'
import { destinations, paths, sites } from './runtime/plaza/campusPlan'

defineProps<{ pose: Pose; failed: boolean }>()
const emit = defineEmits<{ close: []; travel: [id: string]; replay: [lane:'game'|'west'|'east'] }>()
const dialog = ref<HTMLDialogElement>()
const active = ref('')
function position([x,,z]: Pose['feet'], yaw = 0) {
  return `translate(${12 - x} ${48 - z}) rotate(${-yaw * 180 / Math.PI})`
}
function shortcut(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return
  if (event.repeat) { event.preventDefault(); return }
  if (event.code === 'KeyM') emit('close')
  else if (/^[1-9]$/.test(event.key)) emit('travel', destinations[Number(event.key) - 1].id)
  else return
  event.preventDefault()
}
onMounted(() => dialog.value?.showModal())
onBeforeUnmount(() => dialog.value?.close())
</script>

<style scoped>
.replay-links { display:flex; align-items:center; gap:8px; flex-wrap:wrap; padding-top:16px; margin-top:14px; border-top:1px solid #39433e; }
.replay-links strong{color:#efc572;margin-right:auto}
dialog { width: min(52rem, 94vw); max-height: 92dvh; padding: clamp(14px, 3vw, 28px); background: #101312; color: white; border: 1px solid #536057; border-radius: 16px; }
dialog::backdrop { background: #020605b8; }
header, figcaption, button { display: flex; align-items: center; justify-content: space-between; }
header { margin-bottom: 18px; }
small, kbd { color: #efc572; font: 700 .78rem/1.4 monospace; letter-spacing: .08em; }
h2, figure { margin: 0; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 13rem; gap: 20px; align-items: center; }
svg { display: block; width: 100%; }
figcaption { padding-top: 10px; color: #bbc7bf; font-size: .85rem; }
span { color: #61f8e7; }
.list { display: grid; gap: 5px; }
button { background: #202623; color: white; border: 1px solid #39433e; border-radius: 7px; padding: 9px 14px; cursor: pointer; }
.list button { justify-content: flex-start; gap: 14px; }
button:hover, button:focus-visible { border-color: #efc572; background: #32372f; }
@media (max-width: 680px) {
  .layout { grid-template-columns: 1fr; gap: 12px; }
  .list { grid-template-columns: repeat(2, 1fr); }
  .list button { padding: 9px 5px; gap: 6px; font-size: .82rem; }
}
</style>
