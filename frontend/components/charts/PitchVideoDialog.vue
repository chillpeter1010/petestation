<template>
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay class="pitch-video-dialog-overlay" />
      <DialogContent class="pitch-video-dialog-content" :data-stable-page="preserveScroll || undefined"
        @open-auto-focus="focusOnOpen" @close-auto-focus="restoreFocus">
        <div class="pitch-video-dialog-header">
          <div>
            <DialogTitle class="pitch-video-dialog-title">{{ sourceTitle || title }}</DialogTitle>
            <DialogDescription :class="description ? 'pitch-video-dialog-description' : 'pitch-video-dialog-hidden'">{{ description || 'Selected pitch video' }}</DialogDescription>
          </div>
          <DialogClose as-child><button ref="closeButton" type="button" class="pitch-video-dialog-close" aria-label="關閉影片"><X :size="20" /></button></DialogClose>
        </div>
        <slot name="selection" />
        <PitchVideoPlayer v-if="open && (url || !preserveScroll)" :key="url" :url="url" autoplay @title="sourceTitle = $event" />
        <p v-else-if="open" class="pitch-video-dialog-empty" role="status">這球未提供影片</p>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<script setup lang="ts">
import { X } from '@lucide/vue'
import { DialogClose, DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import PitchVideoPlayer from '~/components/charts/PitchVideoPlayer.vue'
const props=withDefaults(defineProps<{url:string;title:string;description?:string;preserveScroll?:boolean;returnFocus?:HTMLElement}>(),{description:''})
const open=defineModel<boolean>('open',{required:true})
const sourceTitle=ref('')
const closeButton = ref<HTMLButtonElement>()
let opener: HTMLElement | SVGElement | null = null

watch(open, value => {
  if (!props.preserveScroll || !value) return
  const element = document.activeElement
  opener = element instanceof HTMLElement || element instanceof SVGElement ? element : null
}, { flush: 'sync' })

function focusOnOpen(event: Event) {
  if (!props.preserveScroll || !closeButton.value) return
  event.preventDefault()
  closeButton.value.focus({ preventScroll: true })
}

function restoreFocus(event: Event) {
  if (!props.preserveScroll) return
  event.preventDefault()
  const target = opener?.isConnected && opener !== document.body ? opener : props.returnFocus
  target?.focus({ preventScroll: true })
  if (document.activeElement !== target) props.returnFocus?.focus({ preventScroll: true })
  opener = null
}
watch([()=>props.url,open],()=>{sourceTitle.value=''})
</script>

<style scoped>
.pitch-video-dialog-overlay{position:fixed;inset:0;z-index:1100;background:rgb(0 0 0 / 78%);backdrop-filter:blur(6px)}
.pitch-video-dialog-content{position:fixed;z-index:1101;left:50%;top:50%;transform:translate(-50%,-50%);width:min(1120px,calc(100vw - 32px));max-height:calc(100dvh - 32px);overflow:auto;display:grid;gap:20px;padding:24px;border:1px solid var(--color-primary);border-radius:var(--radius-lg,20px);background:#000;color:var(--color-text);box-shadow:0 24px 80px rgb(0 0 0 / 55%)}
.pitch-video-dialog-header{display:flex;justify-content:space-between;align-items:flex-start;gap:20px}
.pitch-video-dialog-title{margin:0;font-size:clamp(20px,3vw,34px);line-height:1.2;color:var(--color-text)}
.pitch-video-dialog-description{margin:8px 0 0;font-size:14px;color:var(--color-muted-text)}
.pitch-video-dialog-close{display:grid;place-items:center;flex-shrink:0;width:40px;height:40px;border:1px solid var(--color-border);border-radius:var(--radius-sm,10px);background:#000;color:var(--color-text);cursor:pointer}
.pitch-video-dialog-hidden{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.pitch-video-dialog-content :deep(.pitch-video-player){border-radius:var(--radius-md,12px)}
.pitch-video-dialog-empty{margin:0;padding:32px;text-align:center;color:var(--color-muted-text)}
@media(max-width:600px){.pitch-video-dialog-content{padding:16px;gap:14px}}
</style>
