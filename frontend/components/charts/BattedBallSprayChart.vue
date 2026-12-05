<template>
  <section class="spray-chart" aria-label="逐球擊球分布圖">
    <header v-if="!minimal"><strong>{{ fieldName || '通用參考場地' }}</strong><div class="controls" aria-label="圖表縮放與平移"><button type="button" aria-label="放大" @click="zoom=Math.min(3,zoom+.25)">＋</button><button type="button" aria-label="縮小" @click="zoom=Math.max(1,zoom-.25)">－</button><button type="button" aria-label="向左平移" @click="panX-=40/zoom">←</button><button type="button" aria-label="向右平移" @click="panX+=40/zoom">→</button><button type="button" aria-label="向上平移" @click="panY-=40/zoom">↑</button><button type="button" aria-label="向下平移" @click="panY+=40/zoom">↓</button><button type="button" @click="reset">重設</button></div></header>
    <svg :viewBox="sprayViewBox(zoom,panX,panY)" role="group" aria-label="以本壘為原點、英尺為單位的擊球分布；圓點可選取">
      <g transform="scale(1 -1)" aria-hidden="true">
        <path v-if="outline" :d="outline" class="field" />
        <path v-else d="M0 0L-282.843 282.843A400 400 0 0 0 282.843 282.843Z" class="field generic" />
        <path d="M0 0L-109.602 109.602A155 155 0 0 0 109.602 109.602Z" class="infield" />
        <path :d="`M0 0L${bases[0]!.x} ${bases[0]!.y}L0 ${bases[1]!.y}L${bases[2]!.x} ${bases[2]!.y}Z`" class="diamond" />
        <path d="M-290 290L0 0L290 290" class="foul-lines" />
        <circle cx="0" cy="60.5" r="9" class="mound" />
        <path v-if="showGuides" d="M-113.881 425L0 0L113.881 425" class="direction-lines" />
        <rect v-for="base in bases" :key="base.name" :x="base.x-2" :y="base.y-2" width="4" height="4" fill="#f4f4eb" :transform="`rotate(45 ${base.x} ${base.y})`" />
        <path d="M-2 -1L0 -3L2 -1V2H-2Z" fill="#fff" />
      </g>
      <g v-if="showGuides" class="direction-labels" aria-hidden="true"><text x="-202" y="-324">{{ referenceStand === 'L' ? '反方向' : '拉打' }}</text><text x="0" y="-440">中間方向</text><text x="202" y="-324">{{ referenceStand === 'L' ? '拉打' : '反方向' }}</text></g>
      <g v-if="outline && dimensions" class="wall-labels" aria-hidden="true"><text x="-258" y="-232">{{ dimension('distance_lf_line') }} ft</text><text x="0" y="-415">{{ dimension('distance_cf') }} ft</text><text x="258" y="-232">{{ dimension('distance_rf_line') }} ft</text></g>
      <g v-for="point in visiblePoints" :key="point.selected_key">
        <circle :cx="point.x_ft!" :cy="-point.y_ft!" :r="selectedKey === point.selected_key ? 6 : 3.8" :fill="colorForSpray(point)" :class="{selected:selectedKey===point.selected_key}" class="event-dot" />
        <circle :cx="point.x_ft!" :cy="-point.y_ft!" r="8" class="hit-area" role="button" tabindex="0" :aria-label="`${point.game_date} ${sprayEventLabels[point.events] || point.events}，選取逐球資訊`" @mouseenter="emit('preview',point)" @mouseleave="emit('preview',null)" @focus="emit('preview',point)" @blur="emit('preview',null)" @click="emit('select',point)" @keydown.enter.prevent="emit('select',point)" @keydown.space.prevent="emit('select',point)"><title>{{ point.game_date }} · {{ sprayEventLabels[point.events] || point.events }} · EV {{ point.launch_speed ?? '—' }} mph · LA {{ point.launch_angle ?? '—' }}°</title></circle>
      </g>
    </svg>
    <p v-if="!visiblePoints.length" class="empty">此條件沒有可繪製的官方英尺圖點；缺點仍保留在每球明細。</p>
    <footer><span v-for="item in legend" :key="item.key"><i :style="{background:sprayColors[item.key]}" />{{ item.label }}</span></footer>
    <small v-if="showGuides && !minimal">{{ referenceStand === 'L' ? '左打' : '右打' }}視覺參考線（±15°）；分類依官方逐球標籤，兩者可能不完全一致。</small>
  </section>
</template>
<script setup lang="ts">
import type {SprayEvent} from '~/types/spray'
import {sprayBases,sprayColors,sprayEventLabels,colorForSpray,hasSprayPoint,sprayViewBox} from '~/utils/sprayChart'
const props=defineProps<{points:SprayEvent[];outline:string|null;dimensions:Record<string,number>|null;selectedKey:string|null;showGuides:boolean;referenceStand:'R'|'L';minimal?:boolean;fieldName?:string}>()
const emit=defineEmits<{'select':[point:SprayEvent];'preview':[point:SprayEvent|null]}>()
const zoom=ref(1),panX=ref(0),panY=ref(0),bases=sprayBases()
const visiblePoints=computed(()=>props.points.filter(hasSprayPoint))
const legend=[{key:'single',label:'一壘安打'},{key:'double',label:'二壘安打'},{key:'triple',label:'三壘安打'},{key:'home_run',label:'全壘打'},{key:'out',label:'出局'},{key:'other',label:'其他'}]
const dimension=(key:string)=>props.dimensions?.[key]!=null?Math.round(props.dimensions[key]!):'—'
function reset(){zoom.value=1;panX.value=0;panY.value=0}
watch(()=>props.outline,reset)
</script>
<style scoped>
.spray-chart{min-width:0;border:1px solid var(--color-border);background:var(--color-surface)}header{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:12px;border-bottom:1px solid var(--color-border);font-size:14px}.controls{display:flex;gap:5px;flex-wrap:wrap}button{min-height:30px;padding:4px 8px;border:1px solid var(--color-border-strong);background:var(--color-background);color:var(--color-text);cursor:pointer}svg{display:block;width:100%;height:auto;max-height:700px;overflow:hidden}.field{fill:#153c36;stroke:#abd2c5;stroke-width:2}.generic{stroke-dasharray:7 5;fill:#142e2b}.infield{fill:#75533a;opacity:.8}.diamond{fill:#285e44;stroke:#e1d8ba;stroke-width:.9}.mound{fill:#a4774c}.foul-lines{fill:none;stroke:#efeee1;stroke-width:1.1}.direction-lines{fill:none;stroke:#eca630;stroke-width:1.2;stroke-dasharray:6 5;opacity:.8}text{fill:var(--color-muted-text);text-anchor:middle;font-size:12px}.direction-labels text{fill:#f1bd68;font-size:12px}.event-dot{stroke:#071215;stroke-width:1}.selected{stroke:#fff;stroke-width:2.5}.hit-area{fill:transparent;cursor:pointer}.hit-area:focus-visible{stroke:var(--color-primary);outline:none;stroke-width:2}footer{display:flex;flex-wrap:wrap;gap:10px 16px;padding:12px;border-top:1px solid var(--color-border)}footer span{display:flex;align-items:center;gap:6px;font-size:12px}i{width:10px;height:10px;border-radius:50%;border:1px solid #bbb}small,.empty{display:block;margin:0;padding:10px 12px;font-size:12px;line-height:1.6;color:var(--color-muted-text)}
</style>
