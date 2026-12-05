<template>
  <section class="pitch-filter-panel" aria-label="逐球篩選器">
    <header><strong>篩選條件</strong><button type="button" @click="model = emptyPitchFilters()">重設本組</button></header>
    <details v-for="group in groups" :key="group.key" :open="expanded === group.key" @toggle="onToggle(group.key, $event)">
      <summary>
        <span class="group-title">{{ group.label }}<small>{{ selectionLabel(group) }}</small></span>
        <button type="button" class="compare" :disabled="!group.options.length" @click.stop.prevent="emit('compare',group.key)">比對</button>
        <button type="button" :disabled="!group.options.length" @click.stop.prevent="selectAll(group)">全選／取消</button>
      </summary>
      <div class="options">
        <p v-if="group.reason" class="reason">{{ group.reason }}</p>
        <template v-else>
          <input v-if="group.options.length > 12" v-model="search[group.key]" type="search" :aria-label="`搜尋${group.label}`" placeholder="搜尋選項">
          <label v-for="option in visibleOptions(group)" :key="option.value"><input type="checkbox" :checked="selected(group.key).includes(option.value)" @change="toggle(group.key,option.value)"><span>{{ option.label }}</span></label>
          <button v-if="selected(group.key).length" type="button" @click="setValues(group.key,[])">清除此條件</button>
        </template>
      </div>
    </details>
    <details class="unavailable"><summary>出棒 Timing 九分類 · 暫不支援逐球篩選</summary><p class="reason">目前來源只有官方彙總比例，沒有逐球分類標籤。</p></details>
    <div class="dates"><label>開始日期<input v-model="startDate" type="date"></label><label>結束日期<input v-model="endDate" type="date"></label></div>
    <p v-if="model.startDate && model.endDate && model.startDate > model.endDate" role="alert" class="reason">開始日期晚於結束日期，目前沒有符合條件的球。</p>
    <button type="button" @click="model = {...model,startDate:'',endDate:''}">清除日期</button>
    <small>同組多選取聯集、不同組取交集；未選表示不限。篩選 {{ filteredTotal.toLocaleString() }}／{{ total.toLocaleString() }} 球。</small>
  </section>
</template>

<script setup lang="ts">
import { emptyPitchFilters, type FilterGroup, type FilterKey, type PitchFilters } from '~/utils/pitchFilterDataset'
const model = defineModel<PitchFilters>({required:true})
const props=defineProps<{groups:FilterGroup[];filteredTotal:number;total:number;focusGroup?:FilterKey|null}>()
const emit=defineEmits<{'compare':[key:FilterKey]}>()
const expanded=ref<FilterKey|null>(null)
const search=reactive<Partial<Record<FilterKey,string>>>({})
watch(()=>props.focusGroup,key=>{if(key)expanded.value=key})
const startDate=computed({get:()=>model.value.startDate,set:value=>model.value={...model.value,startDate:value}})
const endDate=computed({get:()=>model.value.endDate,set:value=>model.value={...model.value,endDate:value}})
const selected=(key:FilterKey)=>model.value.selections[key]||[]
const selectionLabel=(group:FilterGroup)=>!group.options.length?'未接入':selected(group.key).length?`已選 ${selected(group.key).length} 項`:'不限'
const visibleOptions=(group:FilterGroup)=>group.options.filter(option=>option.label.toLowerCase().includes((search[group.key]||'').toLowerCase()))
function setValues(key:FilterKey,values:string[]){model.value={...model.value,selections:{...model.value.selections,[key]:values}}}
function toggle(key:FilterKey,value:string){const values=new Set(selected(key));values.has(value)?values.delete(value):values.add(value);setValues(key,[...values])}
function selectAll(group:FilterGroup){setValues(group.key,selected(group.key).length===group.options.length?[]:group.options.map(option=>option.value))}
function onToggle(key:FilterKey,event:Event){if((event.target as HTMLDetailsElement).open)expanded.value=key;else if(expanded.value===key)expanded.value=null}
</script>

<style scoped>
.pitch-filter-panel{display:grid;gap:12px;min-width:0;color:var(--color-text)}header{display:flex;align-items:center;justify-content:space-between;gap:8px}details{border:1px solid var(--color-border-strong);border-radius:12px;background:var(--color-surface);overflow:hidden}summary{display:flex;align-items:center;gap:8px;padding:12px;cursor:pointer;list-style:none}summary:before{content:'▸';color:var(--color-muted-text)}details[open]>summary:before{content:'▾'}.group-title{flex:1;min-width:0;font-size:14px;font-weight:750}.group-title small{display:block;font-size:11px;font-weight:500;color:var(--color-muted-text);margin-top:3px}button{flex-shrink:0;padding:7px 9px;min-height:34px;border:1px solid var(--color-border-strong);border-radius:18px;background:transparent;color:var(--color-text);font-size:12px;cursor:pointer}.compare{border-color:var(--color-primary);color:var(--color-primary);white-space:nowrap}button:disabled{opacity:.4;cursor:default}.options{display:grid;gap:10px;padding:12px;border-top:1px solid var(--color-border);max-height:330px;overflow:auto}.options label{display:flex;gap:9px;align-items:center;font-size:13px;line-height:1.5}.options input[type=checkbox]{width:17px;height:17px;flex-shrink:0;accent-color:var(--color-primary)}input[type=search],input[type=date]{width:100%;min-width:0;box-sizing:border-box;padding:9px;border:1px solid var(--color-border-strong);color:var(--color-text);background:var(--color-plot-bg)}.dates{display:grid;gap:10px}.dates label{display:grid;gap:6px;font-size:13px}small,.reason{font-size:12px;line-height:1.65;color:var(--color-muted-text)}.reason{margin:0;padding:8px}.unavailable summary{font-size:12px}button:focus-visible,summary:focus-visible,input:focus-visible{outline:2px solid var(--color-primary);outline-offset:2px}
</style>
