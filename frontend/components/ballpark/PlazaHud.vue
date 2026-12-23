<template>
  <aside v-if="!hidden && hud" class="hud" aria-label="即時導覽">
    <div class="radar">
      <svg :viewBox="room ? '-13 -11 26 22' : '-54 -50 68 52'" role="img" aria-label="金點為設施，白色箭頭為人物，藍綠扇形為視角">
        <g v-if="!room">
          <rect x="-52" y="-48" width="64" height="48" fill="#21413b"/>
          <rect v-for="(p,i) in paths" :key="i" :x="-p.x-p.w/2-40" :y="-p.z-p.d/2"
            :width="p.w" :height="p.d" fill="#58706c"/>
          <g v-for="d in destinations" :key="d.id" :transform="`translate(${-d.center[0]-40} ${-d.center[2]})`">
            <circle r="2.7" fill="#edc580" stroke="#101615" stroke-width=".4"/>
            <text y="1" text-anchor="middle" font-size="2.95" font-weight="800" fill="#101615">{{ Number(d.number) }}</text>
          </g>
        </g>
        <g v-else>
          <g v-if="room===courtyard">
            <rect x="-8" y="-8" width="16" height="16" fill="#21413b" stroke="#8baba3" stroke-width=".18"/>
            <path d="M-7 -5H-3V-1H-7Z M-5 -4V-2" fill="#365550" stroke="#9bcfc1" stroke-width=".22"/>
            <rect x="2" y="-5" width="4" height="4" fill="#695639" stroke="#dca553" stroke-width=".14"/>
          </g>
          <rect v-else x="-12" y="-10" width="24" height="20" fill="#1d3937" stroke="#8baba3" stroke-width=".18"/>
          <g v-if="room!==courtyard" fill="none" stroke="#849894" stroke-width=".25">
            <g v-for="s in [-1,1]" :key="s" :transform="`scale(${s} 1)`">
              <path v-if="room==='team-office'" d="M2.25 -10V-1H5.45 M7.75 -1H12 M12 1.8H2.25V3.09 M2.25 5.15V6.45H12"/>
              <path v-else-if="room==='clubhouse'" :d="(s===1 ? 'M11.1 -9.5V-6.4 M11.1 -3.7V9.82' : 'M11.1 -8V8')+' M6 -4.8V-1.6 M6 1.6V4.8 M0 -.8H1.5V.8H0'" stroke-width=".55"/>
              <path v-else-if="room==='pitcher-mound'" d="M7.35 -5.8V5.8 M4.25 -5.8V5.8"/>
              <path v-else-if="room==='batting-cages'" d="M7.2 -5.8V5.8 M2.8 -5.8V5.8"/>
              <path v-else-if="room==='training-lab'" d="M1.7 -7V9 M5 4H10V8H5Z"/>
              <path v-else d="M1.8 -1.6H5.45 M0 -9H3.6" stroke-width=".65"/>
            </g>
          </g>
          <circle v-for="s in points" :key="s.key" :cx="s.center[0]" :cy="s.center[2]" r=".39" fill="#efc276"/>
          <path :d="room===courtyard ? 'M-1.2 7.7H1.2' : 'M-1.2 9.7H1.2'" stroke="#70f1db" stroke-width=".55"/>
        </g>
        <g :transform="`translate(${-hud.x-(room ? 0 : 40)} ${-hud.z}) scale(${room ? .43 : 1})`">
          <path :transform="`rotate(${-hud.camera*deg})`" d="M0 0L-5 -9Q0 -12 5 -9Z" fill="#69f0d8" fill-opacity=".45"/>
          <path :transform="`rotate(${-hud.yaw*deg})`" d="M0 -3.3L2.25 2.25 0 1.3 -2.25 2.25Z" fill="white" stroke="#081810" stroke-width=".52"/>
        </g>
      </svg>
      <div>{{ area }} <kbd>M</kbd></div>
    </div>
    <div class="actions" role="status">
      <span v-if="hud.message">{{ hud.message }}</span>
      <span v-if="hud.held">持球中　<kbd>G</kbd> 放回</span>
      <span v-if="hud.primary || station"><kbd>E</kbd> {{ hud.primary || station }}</span>
      <span v-if="hud.extra"><kbd>F</kbd> {{ hud.extra }}</span>
    </div>
  </aside>
  <dialog ref="menu" aria-label="暫停選單" @cancel.prevent="emit('resume')" @keydown.stop="shortcut">
    <small>DaPeter　 /　 BALLPARK</small>
    <h2>遊戲暫停</h2>
    <button autofocus @click="emit('resume')">繼續遊戲 <kbd>Esc</kbd></button>
    <button @click="emit('map')">園區地圖 <kbd>M</kbd></button>
    <button @click="emit('toggle')">{{ hidden ? '顯示' : '隱藏' }}小地圖與提示 <kbd>H</kbd></button>
    <button @click="emit('reset')">回到起點 <kbd>0</kbd></button>
    <p>WASD 移動 · Q 走跑 · Shift 衝刺<br> E 互動 · F 操作 · G 放回 · 空白鍵起身</p>
  </dialog>
</template>

<script setup lang="ts">
import { destinations, paths } from './runtime/plaza/campusPlan'
import { courtyard, interiorNames, stationsFor, type Interior } from './runtime/plaza/interiorPlan'
import type { HudState } from './runtime/plaza/plazaSession'
const deg = 180 / Math.PI
const props = defineProps<{ room?: Interior; hud?: HudState; station?: string; hidden: boolean; paused: boolean }>()
const emit = defineEmits<{resume: []; toggle: []; map: []; reset: []}>()
const points = computed(() => props.room ? stationsFor(props.room,false).filter(s=>s.key!=='return' && s.key!=='future-minigames') : [])
const area = computed(() => {
  if (!props.room) return '園區廣場'
  if (props.room !== 'team-office' || !props.hud) return interiorNames[props.room]
  const { x,z } = props.hud
  if (z < -6.45) return '門廳'
  if (Math.abs(x)>2.25 && z>1) return x>0?'總教練室':'總管室'
  if (Math.abs(x)>2.25 && z< -1.8) return x>0?'會議室':'分析室'
  return '球團辦公室'
})
const menu = ref<HTMLDialogElement>()
function shortcut(e:KeyboardEvent) {
  if (e.repeat || e.altKey || e.ctrlKey || e.metaKey || e.isComposing) return
  if (e.code==='KeyH') emit('toggle')
  else if (e.code==='KeyM') emit('map')
  else if (e.key==='0') emit('reset')
  else return
  e.preventDefault()
}
watchEffect(() => {
  const el = menu.value
  if (!el) return
  if (props.paused && !el.open) el.showModal()
  else if (!props.paused && el.open) el.close()
}, {flush:'post'})
onBeforeUnmount(()=>menu.value?.close())
</script>

<style scoped>
.hud { position:absolute; inset:auto 16px 16px; display:flex; align-items:flex-end; justify-content:space-between; gap:8px; pointer-events:none; }
.radar,.actions span,dialog { background:rgba(10,18,19,.92); color:#faf6ee; border:1px solid #ffffff38; box-shadow:0 4px 16px #0004; }
.radar { width:clamp(116px,15vw,178px); flex:none; border-radius:12px; padding:5px; }
svg { display:block; width:100%; }
.radar div,.actions span,button { display:flex; gap:8px; align-items:center; }
.radar div { padding:2px 5px; justify-content:space-between; font-size:12px; }
.actions { display:grid; justify-items:end; gap:4px; font-size:14px; }
.actions span { padding:6px 10px; border-radius:7px; }
kbd { color:#ffda91; border:1px solid #ac905f; padding:1px 5px; border-radius:4px; font:600 12px system-ui; }
dialog { width:min(22rem,92vw); border-radius:14px; padding:24px; }
dialog::backdrop { background:#010606a3; }
small { color:#efc277; letter-spacing:.11em; }
h2 { margin:6px 0 18px; }
button { justify-content:space-between; width:100%; text-align:left; padding:10px 12px; margin-top:6px; color:white; background:#1e2a2b; border:1px solid #485253; border-radius:6px; cursor:pointer; }
button:focus-visible,button:hover { outline:1px solid #efc277; }
p { font-size:13px; line-height:1.8; margin-bottom:0; color:#bccac7; }
@media(max-width:600px),(max-height:580px) {
  .hud { inset:auto 7px 7px; }
  .radar { width:104px; }
  .actions span { font-size:12px; padding:4px 6px; }
}
</style>
