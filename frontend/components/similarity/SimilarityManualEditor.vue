<template>
  <section class="editor">
    <h3>拖曳假想球路 · HB／IVB</h3><p>點選球種後拖曳；方向鍵每次0.25 in，Shift＋方向鍵每次1 in。圖採原始捕手視角，單位為英寸。</p>
    <svg ref="chart" viewBox="0 0 600 430" role="group" aria-label="手動球形編輯器" @pointermove="move" @pointerup="end" @pointercancel="end" @lostpointercapture="end">
      <g v-for="tick in ticks" :key="tick"><line :x1="x(tick)" y1="25" :x2="x(tick)" y2="365" stroke="#273244" /><line x1="65" :y1="y(tick)" x2="565" :y2="y(tick)" stroke="#273244" /><text :x="x(tick)" y="386" text-anchor="middle">{{ tick }}</text><text x="54" :y="y(tick)+4" text-anchor="end">{{ tick }}</text></g>
      <line :x1="x(0)" y1="25" :x2="x(0)" y2="365" stroke="#8295b0" /><line x1="65" :y1="y(0)" x2="565" :y2="y(0)" stroke="#8295b0" />
      <g v-for="p in points" :key="p.pitch_type"><circle :cx="x(p.hb)" :cy="y(p.ivb)" :r="p.pitch_type===selectedPitch?11:8" :fill="getPitchColor(p.pitch_type)" :stroke="p.pitch_type===selectedPitch?'#fff':'#efa633'" stroke-width="3" tabindex="0" role="button" :aria-label="`${p.pitch_type}，HB ${p.hb.toFixed(2)}，IVB ${p.ivb.toFixed(2)} 英寸，可用方向鍵移動`" @pointerdown="start($event,p.pitch_type)" @focus="emit('select',p.pitch_type)" @keydown="keyboard($event,p)"><title>{{ p.pitch_type }} · HB {{ p.hb.toFixed(2) }} in · IVB {{ p.ivb.toFixed(2) }} in · 假想輸入</title></circle><text :x="x(p.hb)+14" :y="y(p.ivb)-10">{{ p.pitch_type }}</text></g>
      <text x="315" y="418" text-anchor="middle">水平位移 HB（in）</text><text transform="translate(17,195) rotate(-90)" text-anchor="middle">誘導垂直位移 IVB（in）</text>
    </svg><p>拖曳期間只更新本機輸入，放開後合併查詢；不會每移動一個像素都請求後端。</p>
  </section>
</template>
<script setup lang="ts">
import type {ManualDraft} from '~/types/similarity'
import {manualPointer,toInches} from '~/utils/similarityManual'
import {getPitchColor} from '~/utils/pitchColors'
const props=defineProps<{draft:ManualDraft;selectedPitch:string}>(),emit=defineEmits<{move:[type:string,hb:number,ivb:number];select:[type:string];dragging:[value:boolean]}>()
const chart=ref<SVGSVGElement|null>(null),drag=ref<string|null>(null),lockedExtent=ref(30)
const points=computed(()=>props.draft.pitches.flatMap(p=>typeof p.hb==='number'&&Number.isFinite(p.hb)&&typeof p.ivb==='number'&&Number.isFinite(p.ivb)?[{pitch_type:p.pitch_type,hb:toInches(p.hb,props.draft.length_unit),ivb:toInches(p.ivb,props.draft.length_unit)}]:[]))
const extent=computed(()=>drag.value?lockedExtent.value:Math.ceil(Math.max(25,...points.value.flatMap(p=>[Math.abs(p.hb)+5,Math.abs(p.ivb)+5]))/5)*5)
const ticks=computed(()=>Array.from({length:7},(_,i)=>Math.round((-1+i/3)*extent.value)))
const x=(v:number)=>65+(v+extent.value)/(2*extent.value)*500,y=(v:number)=>365-(v+extent.value)/(2*extent.value)*340
function start(event:PointerEvent,type:string){if(event.button!==0||drag.value)return;event.preventDefault();lockedExtent.value=extent.value;drag.value=type;(event.currentTarget as Element).setPointerCapture(event.pointerId);emit('select',type);emit('dragging',true)}
function move(event:PointerEvent){if(!drag.value||!chart.value)return;const point=manualPointer(event.clientX,event.clientY,chart.value.getBoundingClientRect(),extent.value);if(point)emit('move',drag.value,point.hb,point.ivb)}
function end(){if(!drag.value)return;drag.value=null;emit('dragging',false)}
function keyboard(event:KeyboardEvent,p:{pitch_type:string;hb:number;ivb:number}){const step=event.shiftKey?1:.25;const delta:Record<string,[number,number]>={ArrowLeft:[-step,0],ArrowRight:[step,0],ArrowUp:[0,step],ArrowDown:[0,-step]};const d=delta[event.key];if(!d)return;event.preventDefault();emit('move',p.pitch_type,Math.max(-60,Math.min(60,p.hb+d[0])),Math.max(-60,Math.min(60,p.ivb+d[1])))}
onBeforeUnmount(end)
</script>
<style scoped>
.editor{min-width:0}.editor h3{font-size:16px}.editor p{color:#aabbce;font-size:12px}.editor svg{width:100%;height:auto;display:block;touch-action:none;user-select:none}.editor svg text{fill:#b8cce3;font-size:12px;pointer-events:none}.editor circle{cursor:grab}.editor circle:focus-visible{outline:2px solid #efa633;outline-offset:4px}
</style>
