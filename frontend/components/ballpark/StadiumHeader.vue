<template>
  <nav class="park-top" aria-label="主球場">
    <button class="park-switch" type="button" :aria-expanded="park.drawer==='board'" @click="toggle('board')">
      <span class="park-date">{{ date || year }}</span>
      <template v-if="current">
        <TeamLogo :team="current.away_team" :size="22" decorative />{{ current.away_team }}
        <i>@</i><TeamLogo :team="current.home_team" :size="22" decorative />{{ current.home_team }}
      </template>
      <template v-else>記分板</template> ▾
    </button>
    <button type="button" :aria-expanded="park.drawer==='roster'" @click="toggle('roster')">名冊</button>
    <button type="button" :aria-expanded="park.drawer==='room'" @click="toggle('room')">分析室</button>
    <select v-model="park.view" aria-label="觀賽模式" @change="changeView">
      <option value="live">沉浸</option><option value="broadcast">轉播</option><option value="scout">情蒐</option>
    </select>
  </nav>
  <section v-if="drawerError" class="park-sheet park-board" role="alert">
    {{ drawerError }} <button type="button" @click="park.close()">收起</button>
  </section>
  <Schedule v-else-if="park.drawer==='board'" :games="games" :selected="selected" :year="year" :team="team"
    :date="date" :loading="loading" :board-error="boardError" @close="park.close()" @game="emit('game',$event)"
    @scope="changeScope">
    <template #logo="{ team: club }"><TeamLogo :team="club" :size="23" decorative /></template>
  </Schedule>
  <Roster v-else-if="park.drawer==='roster'" v-model:batting="batting" :detail="detail" :selected="selected"
    :pitcher="pitcher" :year="year" :date="date" @close="park.close()" @classic="emit('classic')"
    @player="choosePlayer" />
  <nav v-else-if="park.drawer==='room'" class="park-sheet park-room" aria-label="分析室">
    <button v-for="item in modes" :key="item[0]" type="button" :aria-pressed="mode===item[0]" @click="emit('mode',item[0])">{{ item[1] }}</button>
    <LazyBallparkToolLink :to="link" @click="emit('classic')">主站 ↗</LazyBallparkToolLink>
  </nav>
</template>
<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'
import { stadiumKey, type StadiumGame, type StadiumDetail, type StadiumDrawer } from '../charts/replay3d/stadium'
import { loadPart } from './runtime/plaza/stadiumLoader'
const modes=[['replay','觀賽'],['box','比賽紀錄'],['location','投球位置'],['sequence','配球'],['movement','球路位移']] as const
type Mode=typeof modes[number][0]
const props=defineProps<{games:StadiumGame[];selected?:number;pitcher?:number;year:number;team:string;date:string;detail:StadiumDetail|null;loading:boolean;boardError?:string;mode:Mode;link:RouteLocationRaw}>()
const emit=defineEmits<{scope:[year:number,team:string,date:string];game:[id:number];player:[id:number,pa?:number];mode:[mode:Mode];classic:[]}>()
const park=inject(stadiumKey)!
function changeScope(season:number, club:string, day:string) {
  emit('scope', season, club, day)
}
function choosePlayer(id:number, pa?:number) {
  emit('player', id, pa)
}
const batting=ref(false)
const current=computed(()=>props.games.find(g=>g.game_pk===props.selected))
const Schedule = defineAsyncComponent(() => loadPart('StadiumSchedule.vue', () => import('./StadiumSchedule.vue')))
const Roster = defineAsyncComponent(() => loadPart('StadiumRoster.vue', () => import('./StadiumRoster.vue')))
// The team codes are always visible, even when the image module is unavailable.
const TeamLogo = defineAsyncComponent(async () => {
  try {
    return (await import('../MlbTeamLogo.vue')).default
  } catch (error) {
    console.warn('[Ballpark] 隊徽載入失敗', error)
    return () => null
  }
})
const drawerError = ref('')
watch(() => park.drawer, () => { drawerError.value = '' })
onErrorCaptured((error, _instance, info) => {
  if (info !== 'async component loader' && !info.endsWith('#runtime-13')) return
  console.error('[Ballpark] 工具列面板載入失敗', error)
  drawerError.value = error instanceof Error ? error.message : '面板載入失敗'
  return false
})
function changeView(){
  park.pinned = park.view === 'scout'
  park.close()
}
function toggle(name:StadiumDrawer){
  if(props.mode!=='replay')emit('mode','replay')
  park.toggle(name)
}
</script>
