<template>
  <section class="pitch-treemap" aria-label="篩選後投球分類分布">
    <header><div class="treemap-heading"><h3>情境 Treemap</h3><span>{{ eligibleCount.toLocaleString() }} {{ isBatted ? 'BBE' : '球' }}<template v-if="isBatted">／篩選 {{ scopedRows.length }} 球</template></span></div>
      <div class="hand-filter" role="group" aria-label="Treemap投手左右手"><span>對戰投手</span><label v-for="hand in handOptions" :key="hand.value"><input type="checkbox" :checked="pitchHands.includes(hand.value)" @change="toggleHand(hand.value)">{{ hand.label }}</label><small>未勾選任何項目＝0球</small></div>
      <div class="view-tabs" role="group" aria-label="Treemap分類"><button v-for="view in treemapDimensions" :key="view.key" type="button" :aria-pressed="dimension===view.key" @click="emit('update:dimension',view.key)">{{ view.label }}</button></div>
      <button v-if="selectedKey" type="button" class="clear-selection" @click="emit('select',null)">清除區塊選取</button>
    </header>
    <template v-if="tiles.length">
      <ul class="tiles" aria-label="各區塊面積代表本分類可用樣本的比例">
        <li v-for="tile in tiles" :key="tile.key" :class="{active:selectedKey===tile.key}" :style="tileStyle(tile)">
          <button type="button" class="tile-button" :title="description(tile)" :aria-label="description(tile)" :aria-pressed="selectedKey===tile.key" @click="emit('select',selectedKey===tile.key?null:tile.key)"><strong>{{ label(tile.key) }}</strong><span>{{ tile.count.toLocaleString() }} {{ isBatted ? 'BBE' : '球' }} · {{ (tile.rate*100).toFixed(1) }}%</span></button>
        </li>
      </ul>
      <ul class="tile-legend"><li v-for="tile in tiles" :key="tile.key"><button type="button" :aria-pressed="selectedKey===tile.key" @click="emit('select',selectedKey===tile.key?null:tile.key)"><i :style="{background:color(tile.key)}" /><span>{{ label(tile.key) }} · {{ tile.count }}（{{ (tile.rate*100).toFixed(1) }}%）</span></button></li></ul>
    </template>
    <p v-else>{{ isBatted ? '目前篩選條件沒有擊球進場事件。' : '目前篩選條件沒有投球。' }}</p>
    <slot />
  </section>
</template>
<script setup lang="ts">
import {buildPitchTreemap,treemapLabel,treemapDimensions,filterTreemapHands,treemapPitchHand,type TreemapDimension,type PitchTile} from '~/utils/pitchTreemap'
import {getPitchColor} from '~/utils/pitchColors'
import {pitchLabels} from '~/utils/pitchFilterDataset'
const props=withDefaults(defineProps<{rows:Record<string,unknown>[];dimension?:TreemapDimension;selectedKey?:string|null;pitchHands?:string[]}>(),{dimension:'pitch',selectedKey:null,pitchHands:()=>['R','L','Unknown']})
const emit=defineEmits<{'update:dimension':[value:TreemapDimension];select:[key:string|null];'update:pitchHands':[value:string[]]}>()
const scopedRows=computed(()=>filterTreemapHands(props.rows,props.pitchHands))
const handOptions=computed(()=>[{value:'R',label:'右投 RHP'},{value:'L',label:'左投 LHP'},...(props.rows.some(row=>treemapPitchHand(row)==='Unknown')?[{value:'Unknown',label:'手別缺值'}]:[])])
function toggleHand(hand:string){const selected=new Set(props.pitchHands.filter(h=>handOptions.value.some(option=>option.value===h)));if(selected.has(hand))selected.delete(hand);else selected.add(hand);emit('update:pitchHands',[...selected])}
const tiles=computed(()=>buildPitchTreemap(scopedRows.value,props.dimension))
const eligibleCount=computed(()=>tiles.value.reduce((n,t)=>n+t.count,0))
const isBatted=computed(()=>['batted_direction','quality'].includes(props.dimension))
const label=(key:string)=>props.dimension==='pitch'?(pitchLabels[key]||treemapLabel(key,props.dimension)):treemapLabel(key,props.dimension)
const palette=['#577590','#43aa8b','#b08968','#9b5de5','#f8961e','#4d908e','#e76f51','#277da1','#bc8a3c','#607d8b','#7f5539','#00a6a6']
const color=(key:string)=>props.dimension==='pitch'?getPitchColor(key):key==='Unknown'?'#8b949e':palette[[...key].reduce((sum,c)=>sum+c.charCodeAt(0),0)%palette.length]
const description=(tile:PitchTile)=>`${label(tile.key)}：${tile.count} ${isBatted.value?'BBE':'球'}，占本圖 ${eligibleCount.value} ${isBatted.value?'BBE':'球'}的 ${(tile.rate*100).toFixed(1)}%；點選更新情境數據並突顯Zone投球`
const tileStyle=(tile:PitchTile)=>({left:`${tile.x/10}%`,top:`${tile.y/2.8}%`,width:`${tile.width/10}%`,height:`${tile.height/2.8}%`,background:color(tile.key)})
</script>
<style scoped>
.hand-filter{display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px}.hand-filter label{display:flex;align-items:center;gap:5px;font-size:13px;cursor:pointer}.hand-filter input{accent-color:var(--color-primary)}.hand-filter small{font-size:12px;color:var(--color-muted-text)}
.pitch-treemap{max-width:100%;box-sizing:border-box;overflow:hidden}
.pitch-treemap > header{display:grid}.treemap-heading{display:flex;justify-content:space-between;gap:10px;align-items:center}.view-tabs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px}.view-tabs button,.clear-selection{border:1px solid var(--color-border);background:var(--color-background);color:var(--color-muted-text);padding:7px;min-height:36px;cursor:pointer;font-size:12px}.view-tabs button[aria-pressed=true]{background:var(--color-primary);color:#111;border-color:var(--color-primary)}.clear-selection{justify-self:start}.tile-button{display:flex;flex-direction:column;justify-content:center;gap:4px;width:100%;height:100%;min-width:0;border:0;padding:0;background:transparent;color:inherit;text-shadow:inherit;text-align:left;cursor:pointer}.tiles li.active{outline:3px solid white;outline-offset:-4px;z-index:1}.tile-button:focus-visible{outline:2px solid white;outline-offset:2px}.tile-legend button{display:flex;align-items:center;gap:6px;min-height:28px;border:1px solid transparent;background:transparent;color:inherit;font:inherit;padding:2px;cursor:pointer}.tile-legend button[aria-pressed=true]{border-color:var(--color-primary);color:var(--color-foreground)}
.pitch-treemap{min-width:0;border:1px solid var(--color-border);background:var(--color-surface)}header{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px;border-bottom:1px solid var(--color-border)}h3{margin:0;font-size:15px;color:var(--color-foreground)}header span,p{font-size:12px;color:var(--color-muted-text)}p{padding:12px;margin:0}.tiles{position:relative;height:220px;margin:10px;padding:0;list-style:none}.tiles li{position:absolute;box-sizing:border-box;min-width:0;border:2px solid var(--color-surface);padding:9px;overflow:hidden;display:flex;flex-direction:column;justify-content:center;gap:4px;color:white;text-shadow:0 1px 3px #000,0 0 5px #000}.tiles strong,.tiles span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:13px}.tiles span{font-size:12px}.tiles li:focus-visible{outline:2px solid var(--color-primary);outline-offset:-3px;z-index:1}.tile-legend{display:flex;flex-wrap:wrap;gap:7px 14px;margin:0;padding:0 12px 12px;list-style:none}.tile-legend li{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--color-muted-text)}i{width:8px;height:8px;flex-shrink:0;border-radius:50%}
</style>
