<template>
  <BallparkOverlay :title="door.panel" :origin="door.name" :team="globalTools ? '' : team" @close="emit('close')">
    <label v-if="!catcher && !globalTools" class="team">瀏覽球隊
      <select :value="team" @change="changeTeam">
        <option value="" :disabled="!!door.guide || door.room === 'clubhouse'">{{ door.guide || door.room === 'clubhouse' ? '選擇球隊' : '全部球隊' }}</option>
        <option v-for="item in MLB_TEAMS" :key="item.id" :value="item.code">{{ item.code }} · {{ item.name }}</option>
      </select>
    </label>
    <label v-if="catcher || door.guide" class="team">{{ door.guide ? '名單年度' : '捕手資料年度' }}
      <select :value="year" @change="changeYear">
        <option v-for="season in seasons" :key="season" :value="season">{{ season }}</option>
      </select>
    </label>
    <InteriorTools v-if="(indoor || door.object==='pitcher-mound/pitcher-tools') && door.room !== 'video-game-room' && (catcher || entry)" :door="door" :year="year" :team="team" :admin="admin" @classic="emit('classic')" />
    <CrewDirectory v-if="door.guide" :guide="door.guide" :directory="directory" :team="team" :year="year"
      :status="rosterStatus" :loading="rosterLoading" @retry="emit('retry')" @classic="emit('classic')" />
    <template v-else-if="catcher">
      <IndoorBattery v-if="station === 'catcher-lab' || station === 'battery-sequence' || station === 'catcher-locker'"
        :year="year" :sequence="station === 'battery-sequence'" />
    </template>
    <p v-else-if="!entry" role="alert">這項設施目前無法使用。</p>
    <p v-else-if="indoor && entry.kind === 'unavailable'" role="status">小遊戲尚未開放。</p>
    <p v-else-if="door.room === 'clubhouse' && !team">選擇球隊後即可查看球員名單。</p>
    <LazyBallparkObjectPanel v-else-if="(!indoor && door.object!=='pitcher-mound/pitcher-tools') || entry.kind !== 'links'" :key="entry.id"
      :object="entry" :team="globalTools ? '' : team" :indoor="indoor" @classic="emit('classic')" />
    <small>Esc 關閉<span v-if="entry?.kind !== 'unavailable'"> · 前往主站後按 R 返回原位</span></small>
  </BallparkOverlay>
</template>

<script setup lang="ts">
import { catcherStations, type Facility } from './runtime/plaza/interiorPlan'
import InteriorTools from './InteriorTools.vue'
import IndoorBattery from './IndoorBattery.vue'
import CrewDirectory from './CrewDirectory.vue'
import type { Directory } from './runtime/plaza/crewPlan'
import { roomInteractions } from './runtime/interactionCatalog'
import { MLB_TEAMS } from '~/config/mlbTeams'

const props = defineProps<{ door: Facility; team: string; indoor:boolean; admin:boolean; directory?:Directory; rosterStatus:string; rosterLoading:boolean }>()
const emit = defineEmits<{ close: []; classic: []; retry: [] }>()
const route = useRoute(), router = useRouter()
const entry = computed(() => roomInteractions(props.door.room, props.admin).find(item => item.id === props.door.object))
const station = computed(() => props.door.object.split('/')[1])
const globalTools = computed(() => !props.door.guide && (props.door.room === 'video-game-room' || props.door.room === 'training-lab'))
const catcher = computed(() => props.indoor && props.door.room === 'pitcher-mound' &&
  catcherStations.some(s => s.key === station.value))
const seasons = [2026,2025,2024,2023,2022,2021]
const year = computed(() => seasons.includes(Number(route.query.year)) ? Number(route.query.year) : 2026)
function changeYear(event: Event) {
  const year = (event.target as HTMLSelectElement).value
  void router.replace({ query: { ...route.query, year, player: undefined, game: undefined },
    state: { ballparkOverlay: window.history.state.ballparkOverlay } })
}
function changeTeam(event: Event) {
  const team = (event.target as HTMLSelectElement).value
  void router.replace({ query: { ...route.query, team, player: undefined, game: undefined, date:undefined },
    state: { ballparkOverlay: window.history.state.ballparkOverlay } })
}
</script>

<style scoped>
.team { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-bottom: 16px; }
select { padding: 10px; border: 1px solid #606e75; border-radius: 6px; color: white; background: #171b1d; }
small { display: block; margin-top: 16px; color: #d7ac63; }
</style>
