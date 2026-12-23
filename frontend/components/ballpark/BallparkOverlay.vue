<template>
  <Teleport to="body">
    <div class="ballpark-overlay" :class="{'park-theatre':stadium}" @click.self="emit('close')">
      <section ref="dialog" role="dialog" aria-modal="true" aria-labelledby="ballpark-panel-title" tabindex="-1" @keydown="trapKeys">
        <header><div><small>{{ origin }} · {{ team || 'MLB' }}</small><h2 id="ballpark-panel-title">{{ title }}</h2></div><button ref="closeButton" type="button" @click="emit('close')">{{ stadium?'← 園區':'Close · Esc' }}</button></header>
        <div v-if="loadError" class="panel-error" role="alert">
          <p>{{ loadError }}</p>
          <button type="button" @click="reload">重新載入球場</button>
          <button type="button" @click="emit('close')">回到廣場</button>
        </div>
        <slot v-else />
      </section>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
const props=defineProps<{ title: string; origin: string; team: string; stadium?:boolean }>()
const emit=defineEmits<{close:[]}>()
const loadError=ref('')
// Keep the walk session mounted if a stadium chunk fails to load.
onErrorCaptured((error, instance, info) => {
  if (!props.stadium || (info !== 'async component loader' && !info.endsWith('#runtime-13'))) return
  const parent = instance?.$parent?.$options.__name
  const stage = !parent || parent === 'BallparkOverlay' ? '主球場' : '球場回放（' + parent + '）'
  console.error('[Ballpark]', stage, error)
  loadError.value = stage + '載入失敗' + (error instanceof Error ? ' · ' + error.message : '')
  return false
})
function reload() { window.location.reload() }
const dialog=ref<HTMLElement|null>(null), closeButton=ref<HTMLButtonElement|null>(null)
let previous: HTMLElement|null=null, overflow=''
onMounted(() => {
  previous=document.activeElement instanceof HTMLElement ? document.activeElement : null
  overflow=document.body.style.overflow
  document.body.style.overflow='hidden'
  closeButton.value?.focus({preventScroll:true})
})
onBeforeUnmount(() => {
  document.body.style.overflow=overflow
  if (previous?.isConnected) previous.focus({preventScroll:true})
})
function trapKeys(event: KeyboardEvent) {
  // R/C/WASD stay in the form; only Escape and Tab belong to this dialog.
  if(event.key==='Escape') { event.preventDefault();event.stopPropagation();emit('close');return }
  if(event.key!=='Tab')return
  const elements=Array.from(dialog.value?.querySelectorAll<HTMLElement>('button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), iframe, [tabindex="0"]') || []).filter(el=>el.getClientRects().length>0)
  const first=elements[0],last=elements.at(-1)
  if (!first) {event.preventDefault();dialog.value?.focus();return}
  if(event.shiftKey && (document.activeElement===first || document.activeElement===dialog.value)) {event.preventDefault();last?.focus()}
  else if(!event.shiftKey && (document.activeElement===last || document.activeElement===dialog.value)) {event.preventDefault();first.focus()}
}
</script>

<style scoped>
.panel-error{display:grid;justify-items:center;align-content:center;gap:12px;height:100%;padding:24px;color:white;overflow-wrap:anywhere}
.panel-error button{padding:10px 16px;background:#efa937;color:#16120c;border:0;border-radius:6px;cursor:pointer}
.ballpark-overlay{position:fixed;inset:0;z-index:900;display:grid;place-items:center;padding:20px;background:rgb(0 0 0 / 78%)}
section{width:min(1400px,96vw);max-height:94dvh;overflow:auto;overscroll-behavior:contain;padding:22px;border:1px solid #d99a38;border-radius:14px;color:var(--color-foreground,#f6f0dd);background:var(--color-background,#121923);box-shadow:0 20px 80px #0008}
header{display:flex;justify-content:space-between;align-items:start;gap:20px;margin-bottom:20px}h2{margin:4px 0}small{color:#d7ac63}
button{min-height:44px;padding:8px 16px;border:1px solid #d99a38;border-radius:7px;background:#000;color:#fff3db;cursor:pointer;white-space:nowrap}
button:focus-visible{outline:3px solid #ffbd53;outline-offset:3px}
@media(max-width:600px){.ballpark-overlay{padding:6px}section{padding:12px;width:100%;max-height:98dvh}}
.park-theatre{padding:0;background:#06141b}
.park-theatre>section{position:relative;width:100%;height:100dvh;max-height:none;min-width:0;border:0;border-radius:0;padding:0;overflow:hidden;background:#06141b}
.park-theatre>section>header{position:absolute;left:max(10px,env(safe-area-inset-left));top:calc(7px + env(safe-area-inset-top));z-index:51;margin:0}
.park-theatre>section>header>div{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.park-theatre>section>header button{background:transparent;color:#fff;border:1px solid #ffffff40;font-size:12px;padding:5px 9px;min-height:32px}
</style>
