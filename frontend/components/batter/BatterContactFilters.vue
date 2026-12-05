<template>
  <label class="contact-filter"><span>Pitch Hand</span><CheckboxDropdown v-model="pitcherHand" :options="[{value:'R',label:'RHP'},{value:'L',label:'LHP'}]" /></label>
  <details class="contact-filter contact-details">
    <summary>Batted Ball · {{ battedBall==='All'?'All':battedBall }}</summary>
    <div class="filter-content">
      <label><input type="checkbox" :checked="battedBall==='All'" @change="battedBall='All'">All</label>
      <fieldset v-for="group in battedGroups" :key="group.label"><legend>{{ group.label }}</legend>
        <label v-for="option in group.options" :key="option" :class="{unavailable:group.direction && !directionAvailable}"><input type="checkbox" :disabled="group.direction && !directionAvailable" :checked="selected.includes(option)" @change="toggle(option)">{{ option }}</label>
      </fieldset>
      <small>方向使用 Savant 官方逐球分類；同組多選取聯集，不同組取交集。缺少方向標籤的球不納入方向篩選；整季表格維持官方彙總。</small>
      <small v-if="!directionAvailable">此年份的官方逐球方向資料尚未收集完成，方向篩選暫停用。</small>
    </div>
  </details>
  <details class="contact-filter contact-details">
    <summary>Timing · 9 classes</summary>
    <div class="filter-content">
      <fieldset v-for="group in timingGroups" :key="group.label" disabled><legend>{{ group.label }}</legend><label v-for="option in group.options" :key="option" class="unavailable"><input type="checkbox" disabled>{{ option }}</label></fieldset>
      <small>九分類來自官方彙總，沒有逐球標籤，暫不能篩選落點或影片。</small>
    </div>
  </details>
</template>

<script setup lang="ts">
defineProps<{directionAvailable:boolean}>()
const pitcherHand=defineModel<string>('pitcherHand',{required:true})
const battedBall=defineModel<string>('battedBall',{required:true})
const selected=computed(()=>battedBall.value==='All'?[]:battedBall.value.split(','))
const battedGroups=[{label:'Type · AIR = FB + LD + PU',options:['GB','AIR','FB','LD','PU'],direction:false},
  {label:'Direction',options:['Pull','Straight','Oppo'],direction:true},
  {label:'Direction × Type',options:['Pull GB','Straight GB','Oppo GB','Pull AIR','Straight AIR','Oppo AIR'],direction:true}]
const timingGroups=[{label:'Horizontal',options:['Tied Up','Centered','Flail']},{label:'Timing',options:['Late','On Time','Early']},{label:'Vertical',options:['Over','Lined Up','Under']}]
function toggle(value:string){const values=new Set(selected.value);values.has(value)?values.delete(value):values.add(value);battedBall.value=values.size?[...values].join(','):'All'}
</script>

<style scoped>
.contact-filter{min-width:0;display:grid;gap:6px;color:var(--color-text);font-size:12px}.contact-filter>span{text-transform:uppercase;font-weight:750;color:var(--color-muted-text)}summary{padding:10px;border:1px solid var(--color-border-strong);background:var(--color-plot-bg);font-size:14px;font-weight:750;cursor:pointer}.filter-content{border:1px solid var(--color-border);padding:10px;display:grid;gap:10px}.filter-content fieldset{margin:0;display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px;border:1px solid var(--color-border)}legend{font-weight:750;font-size:12px}.filter-content label{display:flex;gap:7px;align-items:center;font-size:12px}.filter-content input{width:14px;height:14px;margin:0}.unavailable,small{color:var(--color-muted-text)}small{font-size:11px;line-height:1.5}
</style>
