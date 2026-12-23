<template>
  <section class="park-sheet park-book" aria-label="教練名冊">
    <header><strong>教練名冊　／　{{ date }}</strong><button type="button" @click="emit('close')">收起 ↑</button></header>
    <div class="book-options">
      <button v-for="club in detail?.teams" :key="club.team" type="button" :aria-pressed="club.team===code" @click="code=club.team">{{ club.team }}</button>
      <button type="button" :aria-pressed="!batting" @click="batting=false">投手</button>
      <button type="button" :aria-pressed="batting" @click="batting=true">打線</button>
    </div>
    <template v-if="!batting">
      <div v-for="p in staff" :key="p.pitcher_id" class="book-row">
        <button type="button" :aria-pressed="pitcher===p.pitcher_id" @click="emit('player',p.pitcher_id)">
          <RosterPortrait :player-id="p.pitcher_id" :name="p.name" :size="32" decorative />
          <b>{{ p.name }}</b><small>{{ p.role || '' }}　{{ p.ip ?? '—' }} IP　{{ p.pitches ?? '—' }} 球</small>
        </button>
        <BallparkToolLink :to="{path:'/pitcher-personal',query:{pitcher_id:p.pitcher_id,year,game_pk:selected,tab:'in-game'}}" @click="emit('classic')">資料 ↗</BallparkToolLink>
      </div>
    </template>
    <template v-else>
      <details v-for="h in hitters" :key="h.player_id">
        <summary>{{ h.lineup_slot || '替' }}　{{ h.name }}　{{ h.position }} · {{ h.pa }} PA</summary>
        <button v-for="play in appearances(h.player_id)" :key="play.at_bat_number" type="button"
          @click="emit('player',play.pitcher_id,play.at_bat_number)">{{ play.inning }} 局 · PA {{ play.at_bat_number }} · {{ play.pitcher_name }}</button>
        <BallparkToolLink :to="{path:'/batter-personal',query:{batter_id:h.player_id,year}}" @click="emit('classic')">資料 ↗</BallparkToolLink>
      </details>
    </template>
    <p v-if="batting ? !hitters.length : !staff.length">目前沒有出賽名冊。</p>
  </section>
</template>
<script setup lang="ts">
import type { StadiumDetail } from '../charts/replay3d/stadium'
const props=defineProps<{detail:StadiumDetail|null;selected?:number;pitcher?:number;year:number;date:string}>()
const emit=defineEmits<{player:[id:number,pa?:number];classic:[];close:[]}>()
const batting=defineModel<boolean>('batting',{required:true})
const code=ref('')
// The optional photo manifest must never block entering the stadium or choosing a pitcher.
const RosterPortrait = defineAsyncComponent(async () => {
  try {
    return (await import('../MlbPlayerHeadshot.vue')).default
  } catch (error) {
    console.warn('[Ballpark] 名冊頭像載入失敗', error)
    return defineComponent({ inheritAttrs: false, setup: () => () => h('span', { 'aria-hidden': 'true', style: { width: '32px' } }) })
  }
})
const staff=computed(()=>props.detail?.teams.find(t=>t.team===code.value)?.pitchers??[])
const hitters=computed(()=>props.detail?.batting?.find(t=>t.team===code.value)?.hitters??[])
const appearances=(id:number)=>props.detail?.plays?.filter(p=>p.batter_id===id && p.pitcher_id).sort((a,b)=>a.at_bat_number-b.at_bat_number)??[]
watch(() => [props.detail, props.pitcher], () => {
  const teams = props.detail?.teams
  code.value = teams?.find(t => t.pitchers.some(p => p.pitcher_id === props.pitcher))?.team ?? teams?.[0]?.team ?? ''
}, { immediate: true })
</script>
