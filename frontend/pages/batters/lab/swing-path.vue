<template><main class="swing-path-page"><h1>Swing Path &amp; Attack Angle</h1><section class="controls">
<label>Season<select v-model.number="year"><option v-for="y in [2026,2025,2024,2023,2022,2021]" :key="y">{{ y }}</option></select></label>
<label>Pitch Hand<select v-model="hand"><option value="R">RHP</option><option value="L">LHP</option></select></label>
<label>Pitch Type<select v-model="pitch"><option value="All">All pitch types</option><option v-for="p in pitches" :key="p">{{ p }}</option></select></label>
<label>Search<input v-model.trim="search" type="search"></label></section>
<p v-if="pending">載入資料…</p><p v-else-if="error" role="alert">資料載入失敗。</p><template v-else><p v-if="data?.status==='unavailable'">官方此年度／左右投查詢沒有資料。</p>
<p>同一球員依投手手別、打擊側與球種分列；角度／站位不套能力 PR。Ideal Attack Angle 為%，其餘角度為度、位置為英吋、棒速為 mph。</p>
<DataTable density="research" :table="table" :max-rows="10000" row-key="row_id" link-column="name" headshot-column="name" :headshot-size="44" :link-to="personal" /></template></main></template>
<script setup lang="ts">
import type {TablePayload} from '~/types/api'
const api=useApi(),year=ref(2026),hand=ref<'R'|'L'>('R'),pitch=ref('All'),search=ref('')
const {data,pending,error}=await useAsyncData(()=>`swing-path-${year.value}-${hand.value}`,()=>api.batterSwingPath(year.value,hand.value),{watch:[year,hand]})
const pitches=computed(()=>[...new Set((data.value?.rows||[]).map(r=>String(r.pitch_type)))].sort())
const labels:Record<string,string>={name:'Player',side:'Bat Side',pitch_type:'Pitch Type',competitive_swings:'Swings',avg_bat_speed:'Bat Speed · mph',swing_tilt:'Swing Tilt · deg',attack_angle:'Attack Angle · deg',attack_direction:'Attack Direction · deg',ideal_attack_angle_rate:'Ideal Attack Angle · %',avg_batter_y_position:'Depth · in',avg_batter_x_position:'Off Plate · in',avg_intercept_y_vs_plate:'Intercept vs Plate · in',avg_intercept_y_vs_batter:'Intercept vs Batter · in'}
const table=computed<TablePayload>(()=>({columns:Object.entries(labels).map(([key,label])=>({key,label})),rows:(data.value?.rows||[]).filter(r=>(pitch.value==='All'||r.pitch_type===pitch.value)&&(!search.value||String(r.name).toLowerCase().includes(search.value.toLowerCase())))}))
function personal(row:Record<string,unknown>){return {path:'/batter-personal',query:{year:year.value,batter_id:Number(row.player_id)}}}
</script>
<style scoped>.swing-path-page{padding:24px;max-width:1550px;margin:auto;display:grid;gap:16px}.controls{display:flex;flex-wrap:wrap;gap:12px}label{display:grid;gap:6px}select,input{min-height:40px;padding:8px;border:1px solid var(--color-border);background:var(--color-surface);color:var(--color-text)}p{font-size:13px;color:var(--color-muted-text)}.swing-path-page :deep(table){min-width:1600px}</style>
