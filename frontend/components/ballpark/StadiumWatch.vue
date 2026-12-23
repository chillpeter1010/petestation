<template>
  <section ref="bridge" class="game-bridge stadium-watch"
    :class="{ 'with-tablet': park.pinned || park.drawer==='tablet' || mode!=='replay', 'with-analysis': mode!=='replay' }"
    @keydown.esc="dismiss" @pointerdown="outside">
    <nav v-if="headerError" class="park-top" aria-label="主球場基本操作">
      <small role="status" :title="headerError">工具列載入失敗，使用簡易選單</small>
      <select aria-label="場次" :value="gameId" @change="chooseGame(selection($event))">
        <option v-for="g in games" :key="g.game_pk" :value="g.game_pk">{{ g.away_team }} @ {{ g.home_team }} · {{ g.game_pk }}</option>
      </select>
      <select aria-label="投手" :value="pitcherId || ''" @change="selectPlayer(selection($event))">
        <option disabled value="">選擇投手</option>
        <option v-for="p in pitchers" :key="p.pitcher_id" :value="p.pitcher_id">{{ p.name }} · {{ p.team }}</option>
      </select>
    </nav>
    <StadiumHeader v-else :games="browse?.games ?? games" :selected="gameId" :pitcher="pitcherId" :year="browse?.year ?? year" :team="browse?.team ?? team"
      :date="browse?.date ?? date" :detail="detail" :loading="browse?.loading ?? loading" :board-error="browse?.error" :mode="mode" :link="gameLink"
      @scope="scope" @game="chooseGame" @player="selectPlayer" @mode="setMode" @classic="emit('classic')" />
    <LazyPitchVideoDialog v-if="analysisVideo" v-model:open="videoOpen" :url="analysisVideo" title="In game" preserve-scroll />
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="loading" role="status">Loading game data…</p><p v-if="error" role="alert">{{ error }} <button type="button" @click="loadGames">Retry</button></p>
    <p v-if="!loading && !error && !games.length">No games in this snapshot for the selected date/team.</p>
    <template v-if="detail && !loading && !error">
      <PitchReplayPanel v-if="selectedPitcher && gameId" :key="replayKey"
        title="In game" :year="year" :game-pk="gameId" :pitcher-id="selectedPitcher.pitcher_id" :pitcher-name="selectedPitcher.name" />
      <p v-else class="state-message">開啟名冊選擇投手，或按記分板切換場次。</p>
      <AnalysisDrawer v-if="mode!=='replay'" park :mode="mode" :detail="detail" :year="year" :game-id="gameId" :pitcher-id="pitcherId"
        :pitchers="pitchers" :selected-pitcher="selectedPitcher" @mode="setMode" @pitcher="setPitcher" @pitch="openAnalysisPitch" />
    </template>
  </section>
</template>
<script setup lang="ts">
import { createStadium } from '../charts/replay3d/stadium'
import { useBallparkGame } from './useBallparkGame'
import './stadium.css'
import { loadPart } from './runtime/plaza/stadiumLoader'

const props=defineProps<{year:number;team:string;initialMode?:string}>()
const emit=defineEmits<{classic:[]}>()
const park=createStadium()
const { bridge, browse, games, gameId, pitcherId, date, detail, loading, error, notice, mode,
  gameLink, selectedPitcher, pitchers, scope, chooseGame, selectPlayer, setMode, setPitcher,
  loadGames, dismiss, outside } = useBallparkGame(props, park)

const headerError = ref('')
const selection = (event: Event) => Number((event.target as HTMLSelectElement).value)
const StadiumHeader = defineAsyncComponent(async () => {
  try {
    return (await import('./StadiumHeader.vue')).default
  } catch (error) {
    console.error('[Ballpark] StadiumHeader.vue', error)
    headerError.value = error instanceof Error ? error.message : String(error)
    return () => null
  }
})
const AnalysisDrawer = defineAsyncComponent(() => loadPart('BallparkAnalysis.vue', () => import('./BallparkAnalysis.vue')))
const PitchReplayPanel = defineAsyncComponent(() => loadPart('PitchReplayPanel.vue', () => import('~/components/charts/PitchReplayPanel.vue')))
// Preserve the mounted replay when a plate appearance advances to another pitcher.
const replayKey = computed(() => [props.year, gameId.value, 'park'].join('-'))
const analysisVideo=ref(''),videoOpen=ref(false)
async function openAnalysisPitch(row:Record<string,unknown>){
  const { inGamePitchVideoUrl } = await import('~/utils/pitcherInGame')
  analysisVideo.value=inGamePitchVideoUrl(row)
  videoOpen.value=!!analysisVideo.value
}
</script>
<style scoped>
.game-bridge{display:grid;gap:16px}
button{min-height:42px;padding:8px;border:1px solid #5b6a72;border-radius:6px;color:var(--color-foreground);background:var(--color-surface);font:inherit;cursor:pointer}
</style>
