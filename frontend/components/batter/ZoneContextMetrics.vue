<template>
  <section class="context-metrics" aria-label="所選情境數據及自訂資訊欄">
    <header><div><h3>{{ title }} · 情境數據</h3><p>{{ context.pitches }} 球 · {{ context.terminalPa }} 個終結打席 · {{ context.bbe }} BBE</p></div><div class="pin-controls"><span aria-live="polite">上方資訊欄 {{ selectedKeys.length }}/6</span><button type="button" @click="emit('reset')">預設六項</button><button type="button" @click="emit('clear')">清空</button></div></header>
    <p class="hint">點欄位名稱選入／移出上方資訊欄，最多六項。{{ selectedKeys.length>=6 ? '已滿六項，先取消一項再新增。' : '' }}</p>
    <div v-for="group in groups" :key="group" class="metric-group"><h4>{{ group }}</h4><div class="table-scroll"><table :style="{minWidth: (zoneMetrics.filter(m=>m.group===group).length*112)+'px'}"><thead><tr><th v-for="metric in zoneMetrics.filter(m=>m.group===group)" :key="metric.key" scope="col"><button type="button" :aria-pressed="selectedKeys.includes(metric.key)" :disabled="!selectedKeys.includes(metric.key)&&selectedKeys.length>=6" :title="metric.definition" @click="emit('toggle',metric.key)">{{ selectedKeys.includes(metric.key)?'✓ ':'' }}{{ metric.label }}</button></th></tr></thead><tbody><tr><td v-for="metric in zoneMetrics.filter(m=>m.group===group)" :key="metric.key">{{ formatZoneMetric(metric,context.values[metric.key]) }}{{ metric.format==='percent'&&context.values[metric.key]!=null?'%':'' }}</td></tr></tbody></table></div></div>
    <p class="definition">AVG／OBP／SLG／OPS、BB%／K%只計所選投球中的打席終結球。擊球型態與品質比例以全部所選BBE為分母；EV可用 {{ context.evSupport }}/{{ context.bbe }}、品質分類可用 {{ context.qualitySupport }}/{{ context.bbe }}。缺分母或完全無相關量測顯示 —。</p>
  </section>
</template>
<script setup lang="ts">
import {zoneMetrics,formatZoneMetric,type ZoneContext} from '~/utils/zoneContext'
defineProps<{context:ZoneContext;selectedKeys:string[];title:string}>()
const emit=defineEmits<{toggle:[key:string];reset:[];clear:[]}>()
const groups=[...new Set(zoneMetrics.map(m=>m.group))]
</script>
<style scoped>
.context-metrics{grid-template-columns:minmax(0,1fr);width:100%;max-width:100%;box-sizing:border-box;overflow:hidden}.metric-group,.table-scroll{min-width:0;max-width:100%}.table-scroll{width:100%;overscroll-behavior-x:contain}
.context-metrics{min-width:0;border-top:1px solid var(--color-border);padding:12px;display:grid;gap:12px}header{display:flex;align-items:start;justify-content:space-between;gap:10px;flex-wrap:wrap}h3{margin:0;font-size:15px}h4{margin:0 0 8px;font-size:13px;color:var(--color-muted-text)}p{margin:5px 0 0;font-size:12px;line-height:1.6;color:var(--color-muted-text)}.pin-controls{display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-size:12px}.pin-controls button{border:1px solid var(--color-border);padding:5px 8px;min-height:30px;background:var(--color-background);color:var(--color-text);cursor:pointer}.table-scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;table-layout:fixed}th,td{min-width:104px;width:104px;text-align:center;border-bottom:1px solid var(--color-border);padding:8px 4px;font-size:13px;font-variant-numeric:tabular-nums}th button{border:0;border-bottom:2px solid transparent;min-height:38px;width:100%;background:transparent;color:var(--color-muted-text);font:inherit;cursor:pointer}th button[aria-pressed=true]{border-color:var(--color-primary);color:var(--color-primary)}th button:disabled{opacity:.6;cursor:not-allowed}.definition{font-size:12px}
</style>
