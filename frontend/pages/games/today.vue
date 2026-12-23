<template>
  <main class="games-page">
    <header class="games-header">
      <div>
        <span class="eyebrow">Petehub Game Center</span>
        <h1>Games</h1>
        <p>Scoreboard, plate-appearance feed, box score, and pitching lines from the current Statcast snapshot.</p>
      </div>
      <div class="header-links">
        <NuxtLink v-if="teamFilter" class="pill-link secondary" :to="`/teams/${teamFilter}`">{{ teamFilter }} dashboard</NuxtLink>
        <NuxtLink class="pill-link" to="/">Home</NuxtLink>
      </div>
    </header>

    <section class="games-controls">
      <label>Year<select v-model.number="year" @change="changeYear"><option v-for="option in yearOptions" :key="option" :value="option">{{ option }}</option></select></label>
      <label class="date-control">Date<div class="date-picker"><button type="button" class="date-step" aria-label="Previous day" @click="shiftDate(-1)">&lt;</button><input v-model="selectedDate" type="date" @change="loadGames()"><button type="button" class="date-step" aria-label="Next day" @click="shiftDate(1)">&gt;</button></div></label>
      <button type="button" @click="loadGames()">Load games</button>
      <div class="scope-summary">
        <strong>{{ teamFilter ? `${teamFilter} games` : 'All MLB games' }}</strong>
        <span>{{ games.length }} on {{ selectedDate || latestGameDate || '—' }}</span>
        <NuxtLink v-if="teamFilter" :to="{ path: '/games/today', query: { ...route.query, team: undefined } }">Clear team filter</NuxtLink>
      </div>
    </section>

    <p class="snapshot-note">Snapshot latest game in this scope: {{ latestGameDate || 'unavailable' }} · {{ year }} regular season · not a live feed</p>
    <p v-if="contextNotice" class="snapshot-note" role="status">{{ contextNotice }}</p>
    <p v-if="loadError" class="empty-detail" role="alert">{{ loadError }} <button type="button" @click="loadGames(true)">Retry</button></p>
    <section class="games-list" aria-label="Games" :aria-busy="loadingList">
      <button v-for="game in games" :key="gameKey(game)" type="button" :class="{ active: Number(game.game_pk) === selectedGamePk }" @click="selectGame(Number(game.game_pk))">
        <span class="game-card-status">{{ game.status || 'Snapshot' }}</span>
        <strong>{{ game.away_team }} <b>{{ scoreValue(game.away_score) ?? '—' }}</b></strong>
        <strong>{{ game.home_team }} <b>{{ scoreValue(game.home_score) ?? '—' }}</b></strong>
      </button>
    </section>

    <section v-if="selectedGame && scoreboard" class="game-detail">
      <header class="score-hero">
        <div class="score-team"><MlbTeamLogo :team="String(selectedGame.away_team || '')" :size="72" decorative /><div><span>Away</span><strong>{{ selectedGame.away_team }}</strong></div><b>{{ scoreboard.away.runs }}</b></div>
        <div class="game-state"><span>{{ selectedGame.status || 'Snapshot' }}</span><strong>{{ selectedGame.game_date }}</strong><small>Game {{ selectedGame.game_pk }}</small></div>
        <div class="score-team score-team--home"><b>{{ scoreboard.home.runs }}</b><div><span>Home</span><strong>{{ selectedGame.home_team }}</strong></div><MlbTeamLogo :team="String(selectedGame.home_team || '')" :size="72" decorative /></div>
      </header>

      <div class="line-score-wrap">
        <table class="line-score">
          <thead><tr><th>Team</th><th v-for="inning in scoreboard.innings" :key="inning.inning">{{ inning.inning }}</th><th>R</th><th>H</th><th>E</th></tr></thead>
          <tbody>
            <tr><th>{{ scoreboard.away.team }}</th><td v-for="inning in scoreboard.innings" :key="`a-${inning.inning}`">{{ inning.away ?? '—' }}</td><td><b>{{ scoreboard.away.runs }}</b></td><td>{{ scoreboard.away.hits }}</td><td>{{ scoreboard.away.errors }}</td></tr>
            <tr><th>{{ scoreboard.home.team }}</th><td v-for="inning in scoreboard.innings" :key="`h-${inning.inning}`">{{ inning.home ?? '—' }}</td><td><b>{{ scoreboard.home.runs }}</b></td><td>{{ scoreboard.home.hits }}</td><td>{{ scoreboard.home.errors }}</td></tr>
          </tbody>
        </table>
      </div>

      <nav class="game-tabs" aria-label="Gameday sections" role="tablist"><button v-for="tab in tabs" :key="tab.value" type="button" role="tab" :aria-selected="activeTab === tab.value" :class="{ active: activeTab === tab.value }" @click="activeTab = tab.value">{{ tab.label }}</button></nav>

      <section v-if="activeTab === 'feed'" class="feed-layout">
        <article v-if="selectedPlay" class="plate-appearance-card">
          <header><div><span>{{ halfLabel(selectedPlay.inning_half) }} {{ selectedPlay.inning }} · {{ selectedPlay.outs_before }} out{{ selectedPlay.outs_before === 1 ? '' : 's' }}</span><h2 class="matchup-title"><NuxtLink class="matchup-player" :to="playBatterLink(selectedPlay)"><MlbPlayerHeadshot :player-id="selectedPlay.batter_id" :name="selectedPlay.batter_name" :size="38" :source-width="160" shape="circle" decorative /><b>{{ selectedPlay.batter_name }}</b></NuxtLink><em>vs</em><PitcherTagHoverCard :year="year" :game-pk="Number(selectedGamePk)" :pitcher-id="selectedPlay.pitcher_id" :pitcher-name="selectedPlay.pitcher_name" :role="playPitcherRole(selectedPlay)" :to="playPitcherLink(selectedPlay)" trigger-class="matchup-player"><MlbPlayerHeadshot :player-id="selectedPlay.pitcher_id" :name="selectedPlay.pitcher_name" :size="38" :source-width="160" shape="circle" decorative /><b>{{ selectedPlay.pitcher_name }}</b></PitcherTagHoverCard></h2></div><strong>{{ selectedPlay.away_score }}–{{ selectedPlay.home_score }}</strong></header>
          <p>{{ selectedPlay.description }}</p>
          <div class="pitch-visual">
            <StrikeZoneScatter class="game-zone-chart" title="Pitch locations" :points="locatedPitches" :total-pitches="selectedPlay.pitches.length" :selected-key="selectedGamePitchKey" compact :point-scale="1.25" @select-point="selectGamePitch" />
            <ol class="pitch-list"><li v-for="pitch in selectedPlay.pitches" :key="pitch.pitch_number"><i :style="{ background: getPitchColor(pitch.pitch_name) }" /><span><b>{{ pitch.pitch_number }}. {{ pitch.pitch_name }}</b><small>{{ humanizePitchResult(pitch.description) }} · {{ pitch.release_speed ?? '—' }} mph</small></span></li></ol>
          </div>
        </article>
        <aside class="play-feed">
          <header><div><span class="eyebrow">Play feed</span><h2>{{ plays.length }} plate appearances</h2></div><small>Newest first</small></header>
          <button v-for="play in plays" :key="play.at_bat_number" type="button" :class="{ active: play.at_bat_number === selectedAtBat }" @click="selectedAtBat = play.at_bat_number"><span>{{ halfLabel(play.inning_half) }} {{ play.inning }}</span><strong>{{ play.event }}</strong><small>{{ play.description }}</small><b>{{ play.away_score }}–{{ play.home_score }}</b></button>
        </aside>
      </section>

      <section v-else-if="activeTab === 'box'" class="box-score-sections">
        <section class="box-score-group" aria-labelledby="batting-box-title">
          <header class="box-score-heading"><div><span class="eyebrow">Offense</span><h2 id="batting-box-title">Batting</h2></div></header>
          <div class="team-grid batting-grid">
            <article v-for="team in battingTeams" :key="team.team" class="team-card">
              <header><h2>{{ team.team }} batting</h2><span>{{ team.home_away }}</span></header>
              <div class="table-wrap"><table class="stats-table batting-table"><thead><tr><th>Player</th><th>Pos</th><th>PA</th><th>AB</th><th>H</th><th>HR</th><th>BB</th><th>SO</th><th>HH</th><th title="Season batting average through this game">AVG</th></tr></thead><tbody><tr v-for="hitter in team.hitters" :key="hitter.player_id" :class="{ 'substitute-row': hitter.is_substitute }"><td><NuxtLink class="player-cell" :to="batterLink(hitter)"><span class="lineup-marker" :aria-label="hitter.is_substitute ? `Substitute in lineup spot ${hitter.lineup_slot}` : `Lineup spot ${hitter.lineup_slot}`">{{ hitter.is_substitute ? '↳' : hitter.lineup_slot }}</span><MlbPlayerHeadshot :player-id="hitter.player_id" :name="hitter.name" :size="38" :source-width="160" shape="circle" decorative /><span>{{ hitter.name }}</span></NuxtLink></td><td>{{ hitter.position || '—' }}</td><td>{{ hitter.pa }}</td><td>{{ hitter.ab }}</td><td>{{ hitter.hits }}</td><td>{{ hitter.home_runs }}</td><td>{{ hitter.walks }}</td><td>{{ hitter.strikeouts }}</td><td>{{ hitter.hard_hits }}</td><td>{{ formatAverage(hitter.average) }}</td></tr></tbody></table></div>
            </article>
          </div>
        </section>

        <section class="box-score-group" aria-labelledby="pitching-box-title">
          <header class="box-score-heading"><div><span class="eyebrow">Run prevention</span><h2 id="pitching-box-title">Pitching</h2></div></header>
          <div class="team-grid">
            <article v-for="team in gameTeams" :key="String(team.team)" class="team-card">
              <header><h2>{{ team.team }} pitching</h2><span>{{ team.home_away }}</span></header>
              <div class="table-wrap"><table class="stats-table pitching-table"><thead><tr><th>Name</th><th>IP</th><th>H</th><th>R</th><th>ER</th><th>BB</th><th>SO</th><th>HR</th><th>NP</th><th title="Season ERA through this game">ERA</th><th>Mix</th><th>HH</th><th>Report</th></tr></thead><tbody><tr v-for="pitcher in team.pitchers" :key="`${team.team}-${pitcher.pitcher_id}`"><td><PitcherTagHoverCard :year="year" :game-pk="Number(selectedGamePk)" :pitcher-id="pitcher.pitcher_id" :pitcher-name="pitcher.name" :role="pitcher.role" :to="pitcherLink(pitcher)" trigger-class="player-cell"><MlbPlayerHeadshot :player-id="pitcher.pitcher_id" :name="pitcher.name" :size="38" :source-width="160" shape="circle" decorative /><span>{{ pitcher.name }}</span></PitcherTagHoverCard></td><td>{{ pitcher.ip }}</td><td>{{ pitcher.hits }}</td><td>{{ pitcher.runs }}</td><td>{{ pitcher.earned_runs }}</td><td>{{ pitcher.walks }}</td><td>{{ pitcher.strikeouts }}</td><td>{{ pitcher.home_runs }}</td><td>{{ pitcher.pitches }}</td><td>{{ pitcher.era }}</td><td><span class="mini-pie" :style="{ background: pitchMixGradient(pitcher.pitch_mix) }" /></td><td>{{ pitcher.hard_hits || '—' }}</td><td><NuxtLink class="report-link" :to="reportLink(pitcher)">Report</NuxtLink></td></tr></tbody></table></div>
            </article>
          </div>
        </section>
      </section>

      <section v-else-if="analysisMode && selectedPitcher" class="analysis-view" role="tabpanel">
        <header class="analysis-toolbar">
          <div><span class="eyebrow">Pitcher analysis</span><h2>{{ activeAnalysisLabel }}</h2></div>
          <label for="game-pitcher-select">Pitcher
            <select id="game-pitcher-select" v-model.number="selectedPitcherId">
              <optgroup v-for="team in gameTeams" :key="team.team" :label="`${team.team} pitchers`">
                <option v-for="pitcher in team.pitchers" :key="`${team.team}-${pitcher.pitcher_id}`" :value="pitcher.pitcher_id">{{ pitcher.name }} · {{ pitcher.role }}</option>
              </optgroup>
            </select>
          </label>
        </header>
        <GamePitcherAnalysisPanel :key="`${selectedGamePk}-${analysisMode}-${selectedPitcher.pitcher_id}`" :mode="analysisMode" :year="year" :game-pk="Number(selectedGamePk)" :pitcher-id="selectedPitcher.pitcher_id" :pitcher-name="selectedPitcher.name" @select-pitch="selectGamePitch" />
      </section>

      <p v-else class="empty-detail">No pitcher is available for this game.</p>

      <p class="snapshot-note"><b>Data note:</b> this is a Petehub Statcast snapshot, not a second-by-second live MLB feed. In-progress games advance when the local update pipeline ingests newer pitches.</p>
    </section>
    <section v-else-if="loading" class="empty-detail" role="status">Loading selected game…</section>
    <section v-else-if="!loadError" class="empty-detail">No games are available for this date and scope.</section>
    <Teleport to="body">
      <div v-if="gameVideoOpen" class="game-video-backdrop" @click.self="gameVideoOpen = false">
        <section class="game-video-modal" role="dialog" aria-modal="true" aria-label="Selected pitch video">
          <header><div><span class="eyebrow">Selected pitch</span><h2>{{ selectedGamePitchLabel }}</h2></div><button type="button" aria-label="Close video" @click="gameVideoOpen = false">×</button></header>
          <PitchVideoPlayer :url="selectedGamePitchVideoUrl" />
          <footer><a :href="selectedGamePitchVideoUrl" target="_blank" rel="noreferrer">Open in Baseball Savant</a></footer>
        </section>
      </div>
    </Teleport>
  </main>
</template>

<script setup lang="ts">
import PitchVideoPlayer from '~/components/charts/PitchVideoPlayer.vue'
import { getPitchColor } from '~/utils/pitchColors'
import { GAME_YEARS, gameContext, gameDate, gameFitsScope, preferredGame } from '~/utils/gameCenterContext'

type GameRow = { game_pk?: number | string; game_date?: string; away_team?: string; home_team?: string; total_pitches?: number | string; away_score?: number | string | null; home_score?: number | string | null; status?: string }
type PitchMixSlice = { pitch: string; pitches: number; color: string }
type PitcherLine = { pitcher_id: number; name: string; team: string; role: string; ip: string; hits: number; runs: number; earned_runs: number; walks: number; strikeouts: number; home_runs: number; pitches: number; era: string; hard_hits: number; pitch_mix: PitchMixSlice[] }
type TeamPitching = { team: string; home_away: string; pitchers: PitcherLine[] }
type InningScore = { inning: number; away: number | null; home: number | null }
type ScoreTeam = { team: string; runs: number; hits: number; errors: number }
type Scoreboard = { innings: InningScore[]; away: ScoreTeam; home: ScoreTeam }
type BatterLine = { player_id: number; name: string; team: string; position?: string; lineup_slot: number; lineup_sequence: number; is_substitute: boolean; pa: number; ab: number; hits: number; home_runs: number; walks: number; strikeouts: number; hard_hits: number; average: number | null }
type BattingTeam = { team: string; home_away: string; hitters: BatterLine[] }
type PlayPitch = Record<string, unknown> & { game_date?: string | null; game_pk: number; at_bat_number: number; pitch_number: number; pitch_name: string; description: string; release_speed: number | null; plate_x: number | null; plate_z: number | null; balls: number; strikes: number; play_id?: string | null; video_url?: string | null }
type PlayRow = { at_bat_number: number; inning: number; inning_half: string; outs_before: number; batter_id: number; batter_name: string; pitcher_id: number; pitcher_name: string; event: string; description: string; away_score: number; home_score: number; pitches: PlayPitch[] }
type GameDetail = { game: GameRow; teams: TeamPitching[]; scoreboard: Scoreboard; batting: BattingTeam[]; plays: PlayRow[] }
type TabValue = 'feed' | 'box' | 'location' | 'sequence' | 'movement' | 'replay'
type PitcherAnalysisMode = 'location' | 'sequence' | 'movement' | 'replay'

const api = useApi()
const route = useRoute()
const router = useRouter()
const { user } = useAuth()
const yearOptions = GAME_YEARS
const initialContext = gameContext(route.query)
const year = ref(initialContext.year)
const teamFilter = computed(() => gameContext(route.query).team)
const selectedDate = ref(initialContext.date)
const games = ref<GameRow[]>([])
const latestGameDate = ref('')
const selectedGamePk = ref<number | null>(null)
const gameDetail = ref<GameDetail | null>(null)
const activeTab = ref<TabValue>(initialContext.tab)
const selectedAtBat = ref<number | null>(null)
const selectedGamePitch = ref<Record<string, unknown> | null>(null)
const gameVideoOpen = ref(false)
const selectedPitcherId = ref<number | null>(null)
const loadingList = ref(false), loadingDetail = ref(false), loadError = ref(''), contextNotice = ref('')
const loading = computed(() => loadingList.value || loadingDetail.value)
let listVersion = 0, detailVersion = 0, routeWrites = 0
const tabs: Array<{ value: TabValue; label: string }> = [{ value: 'feed', label: 'Feed' }, { value: 'box', label: 'Box Score' }, { value: 'location', label: 'Location' }, { value: 'sequence', label: 'Sequence' }, { value: 'movement', label: 'Movement' }, { value: 'replay', label: 'In game' }]

const selectedGame = computed(() => gameDetail.value?.game || games.value.find(game => Number(game.game_pk) === selectedGamePk.value) || null)
const gameTeams = computed(() => gameDetail.value?.teams || [])
const scoreboard = computed(() => gameDetail.value?.scoreboard || null)
const battingTeams = computed(() => gameDetail.value?.batting || [])
const plays = computed(() => gameDetail.value?.plays || [])
const gamePitchers = computed(() => gameTeams.value.flatMap(team => team.pitchers))
const selectedPitcher = computed(() => gamePitchers.value.find(pitcher => pitcher.pitcher_id === selectedPitcherId.value) || null)
const analysisMode = computed<PitcherAnalysisMode | null>(() => ['location', 'sequence', 'movement', 'replay'].includes(activeTab.value) ? activeTab.value as PitcherAnalysisMode : null)
const activeAnalysisLabel = computed(() => ({ location: 'Pitch Location', sequence: 'Pitch Sequence', movement: 'Pitch Movement', replay: 'In game' } as Record<PitcherAnalysisMode, string>)[analysisMode.value || 'location'])
const selectedPlay = computed(() => plays.value.find(play => play.at_bat_number === selectedAtBat.value) || plays.value[0] || null)
const locatedPitches = computed(() => (selectedPlay.value?.pitches || []).filter(pitch => pitch.plate_x !== null && pitch.plate_z !== null))
const selectedGamePitchKey = computed(() => selectedGamePitch.value ? pitchPointKey(selectedGamePitch.value) : null)
const selectedGamePitchVideoUrl = computed(() => pitchVideoUrl(selectedGamePitch.value))
const selectedGamePitchLabel = computed(() => {
  const pitch = selectedGamePitch.value
  if (!pitch) return ''
  const speed = Number(pitch.release_speed)
  const speedLabel = Number.isFinite(speed) ? `${speed.toFixed(1)} mph` : 'Velo unavailable'
  return `${pitch.pitch_name || 'Pitch'} · ${speedLabel} · ${humanizePitchResult(String(pitch.description || ''))}`
})

let listController: AbortController | undefined, detailController: AbortController | undefined
onBeforeUnmount(() => {
  ++listVersion
  ++detailVersion
  listController?.abort()
  detailController?.abort()
})
await loadGames(true)

async function syncGameQuery() {
  const target = {query:{...route.query,year:year.value,date:selectedDate.value||undefined,team:teamFilter.value||undefined,game_pk:selectedGamePk.value||undefined,tab:activeTab.value,pitcher_id:selectedPitcherId.value||undefined}}
  if (router.resolve(target).fullPath === route.fullPath) return
  routeWrites++
  try { await router.replace(target) } finally { routeWrites-- }
}
async function loadGames(restore = false) {
  listController?.abort()
  detailController?.abort()
  listController = new AbortController()
  const {signal} = listController
  const token = ++listVersion; ++detailVersion
  const requested = restore ? gameContext(route.query) : {gamePk:selectedGamePk.value,pitcherId:undefined}
  const scope = {year:year.value,date:gameDate(selectedDate.value,year.value),team:teamFilter.value}
  selectedDate.value = scope.date
  loadingList.value = true; loadingDetail.value = false; loadError.value = ''; contextNotice.value = ''
  games.value = []; latestGameDate.value = ''; gameDetail.value = null; selectedGamePk.value = null; selectedPitcherId.value = null; selectedAtBat.value = null; selectedGamePitch.value = null; gameVideoOpen.value = false
  try {
    let cached: GameDetail | undefined
    if (restore && requested.gamePk && !scope.date) {
      try { cached = await api.gamePitching({year:scope.year,gamePk:requested.gamePk},signal) as unknown as GameDetail }
      catch { cached = undefined }
      if (token !== listVersion) return
      if (cached && Number(cached.game?.game_pk) === requested.gamePk && gameFitsScope(cached.game,scope)) scope.date = String(cached.game.game_date).slice(0,10)
    }
    let response = await api.gamesList({year:scope.year,date:scope.date||undefined,team:scope.team||undefined,limit:120},signal)
    if (token !== listVersion) return
    latestGameDate.value = String(response.latest_game_date || '')
    if (!scope.date && gameDate(latestGameDate.value,scope.year)) {
      scope.date = latestGameDate.value
      response = await api.gamesList({year:scope.year,date:scope.date,team:scope.team||undefined,limit:120},signal)
      if (token !== listVersion) return
    }
    selectedDate.value = scope.date
    games.value = ((response.games || []) as GameRow[]).filter(game => gameFitsScope(game,scope))
    if (Array.isArray(response.warnings) && response.warnings.length) contextNotice.value = 'Some local snapshot sources are unavailable.'
    const next = preferredGame(games.value,requested.gamePk,user.value?.favorite_team_code)
    if (restore && requested.gamePk && Number(next?.game_pk) !== requested.gamePk) contextNotice.value = 'Requested game is unavailable in this year/date/team scope. Showing an available game, if any.'
    if (next) await selectGame(Number(next.game_pk),false,Number(cached?.game?.game_pk)===Number(next.game_pk)?cached:undefined,requested.pitcherId)
    if (token === listVersion) await syncGameQuery()
  } catch { if (token === listVersion) loadError.value = 'Game snapshot could not load. Retry this date and scope.' }
  finally { if (token === listVersion) loadingList.value = false }
}
async function selectGame(gamePk: number, sync = true, cached?: GameDetail, requestedPitcher?: number) {
  if (!games.value.some(game => Number(game.game_pk) === gamePk)) return
  detailController?.abort()
  detailController = new AbortController()
  const token = ++detailVersion, selectedYear = year.value
  selectedGamePk.value = gamePk; selectedPitcherId.value = null; gameDetail.value = null; selectedAtBat.value = null; selectedGamePitch.value = null; gameVideoOpen.value = false
  loadingDetail.value = true; loadError.value = ''
  try {
    const result = cached || await api.gamePitching({year:selectedYear,gamePk},detailController.signal) as unknown as GameDetail
    if (token !== detailVersion) return
    if (Number(result.game?.game_pk) !== gamePk || !gameFitsScope(result.game,{year:selectedYear,date:selectedDate.value,team:teamFilter.value})) throw new Error('Mismatched game')
    gameDetail.value = result
    selectedPitcherId.value = gamePitchers.value.find(p => p.pitcher_id === requestedPitcher)?.pitcher_id || gamePitchers.value[0]?.pitcher_id || null
    if (requestedPitcher && selectedPitcherId.value !== requestedPitcher) contextNotice.value = 'Requested pitcher is not in this game; selected an available pitcher.'
    selectedAtBat.value = result.plays?.[0]?.at_bat_number || null
    if (sync) await syncGameQuery()
    prefetchSelectedPitcherAnalysis()
  } catch { if (token === detailVersion) loadError.value = 'Selected game detail is unavailable. Retry or select another game.' }
  finally { if (token === detailVersion) loadingDetail.value = false }
}
async function changeYear() { selectedDate.value = ''; await loadGames() }
async function shiftDate(days: number) { selectedDate.value = offsetIsoDate(selectedDate.value || latestGameDate.value || todayIsoDate(), days); await loadGames() }
function gameKey(game: GameRow) { return String(game.game_pk || `${game.game_date}-${game.away_team}-${game.home_team}`) }
function scoreValue(value: unknown) { const parsed = Number(value); return Number.isFinite(parsed) ? String(parsed) : null }
function halfLabel(value: string) { return value === 'Top' ? 'Top' : 'Bottom' }
function formatAverage(value: number | null) { return value === null ? '—' : value.toFixed(3).replace(/^0/, '') }
function offsetIsoDate(value: string, days: number) { const [y, m, d] = value.split('-').map(Number); const date = new Date(y, (m || 1) - 1, d || 1); date.setDate(date.getDate() + days); return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-') }
function todayIsoDate() { const date = new Date(); return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-') }
function pitcherLink(pitcher: PitcherLine) { return { path: '/pitcher-personal', query: { year: year.value, role: pitcher.role || 'SP', team: pitcher.team, pitcher_id: pitcher.pitcher_id } } }
function reportLink(pitcher: PitcherLine) { return { path: '/pitcher-personal', query: { year: year.value, role: pitcher.role || 'SP', team: pitcher.team, pitcher_id: pitcher.pitcher_id, tab: 'outing', game_pk: selectedGamePk.value } } }
function batterLink(hitter: BatterLine) { return { path: '/batter-personal', query: { year: year.value, batter_id: hitter.player_id, team: hitter.team } } }
function playBatterLink(play: PlayRow) { return { path: '/batter-personal', query: { year: year.value, batter_id: play.batter_id, team: play.inning_half === 'Top' ? selectedGame.value?.away_team : selectedGame.value?.home_team } } }
function playPitcherLink(play: PlayRow) { return { path: '/pitcher-personal', query: { year: year.value, pitcher_id: play.pitcher_id, team: play.inning_half === 'Top' ? selectedGame.value?.home_team : selectedGame.value?.away_team } } }
function playPitcherRole(play: PlayRow) { return gamePitchers.value.find(pitcher => pitcher.pitcher_id === play.pitcher_id)?.role || 'RP' }
function prefetchSelectedPitcherAnalysis() {
  if (activeTab.value === 'replay' || !import.meta.client || !selectedGamePk.value || !selectedPitcher.value) return
  const params = { year: year.value, gamePk: selectedGamePk.value, pitcherId: selectedPitcher.value.pitcher_id }
  void api.gamePitcherLocation(params).then(() => api.gamePitcherSequence({ ...params, conditionCount: '0-0', conditionPitch: 'All', detailCount: '0-0', followupPitch: 'All' })).catch(() => undefined)
}
function humanizePitchResult(value: string) { return value.replaceAll('_', ' ').replace(/\b\w/g, letter => letter.toUpperCase()) || '—' }
function pitchPointKey(point: Record<string, unknown>) { return [point.game_pk, point.at_bat_number, point.pitch_number, point.plate_x, point.plate_z, point.pitch_name].map(value => String(value ?? '')).join('|') }
function pitchVideoUrl(pitch: Record<string, unknown> | null) { if (!pitch) return ''; const direct = String(pitch.video_url || '').trim(); if (direct && !['none', 'nan', 'null'].includes(direct.toLowerCase())) return direct; const playId = String(pitch.play_id || '').trim(); return playId && !['none', 'nan', 'null'].includes(playId.toLowerCase()) ? `https://baseballsavant.mlb.com/sporty-videos?playId=${encodeURIComponent(playId)}` : '' }
function selectGamePitch(pitch: Record<string, unknown>) { selectedGamePitch.value = pitch; if (pitchVideoUrl(pitch)) gameVideoOpen.value = true }
function pitchMixGradient(mix: PitchMixSlice[] = []) { const total = mix.reduce((sum, row) => sum + Number(row.pitches || 0), 0); if (!total) return getPitchColor('Unknown'); let start = 0; const stops = mix.map(row => { const end = start + (Number(row.pitches || 0) / total) * 100; const stop = `${getPitchColor(row.pitch)} ${start.toFixed(2)}% ${end.toFixed(2)}%`; start = end; return stop }); return `conic-gradient(${stops.join(', ')})` }
watch(selectedAtBat, () => { selectedGamePitch.value = null; gameVideoOpen.value = false })
watch(() => user.value?.favorite_team_code, favorite => {
  if (!favorite || loading.value || route.query.game_pk) return
  const next = preferredGame(games.value,undefined,favorite)
  if (next && (next.home_team === favorite || next.away_team === favorite) && Number(next.game_pk) !== selectedGamePk.value) void selectGame(Number(next.game_pk))
})
watch([activeTab,selectedPitcherId], () => { if (!loading.value && !routeWrites) void syncGameQuery() })
watch(() => [route.query.year,route.query.date,route.query.team,route.query.game_pk,route.query.tab,route.query.pitcher_id], () => {
  if (routeWrites) return
  const next = gameContext(route.query)
  year.value = next.year; selectedDate.value = next.date; activeTab.value = next.tab
  void loadGames(true)
})
</script>

<style scoped>
.games-page{min-height:100vh;padding:24px clamp(16px,3vw,42px) 48px;color:var(--color-foreground);background:#000}
.games-header,.games-controls,.games-list,.game-detail,.empty-detail{max-width:1440px;margin-inline:auto}.games-header{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:24px;border:1px solid var(--color-border);border-radius:var(--radius-md);padding:20px;background:var(--color-surface)}
.eyebrow{color:var(--color-primary);font-size:11px;font-weight:900;letter-spacing:.08em;text-transform:uppercase}h1,h2,p{margin:0}h1{margin-top:4px;font-size:clamp(34px,4vw,58px)}.games-header p,.snapshot-note{color:var(--color-muted-text)}.header-links{display:flex;gap:8px}.pill-link,.games-controls>button,.report-link{border:1px solid var(--color-primary);border-radius:999px;padding:9px 14px;color:#111;background:var(--color-primary);font-weight:900;text-decoration:none}.pill-link.secondary{color:var(--color-primary);background:transparent}
.games-controls{display:grid;grid-template-columns:120px minmax(250px,330px) 130px minmax(0,1fr);align-items:end;gap:12px;margin-top:16px;border:1px solid var(--color-border);border-radius:var(--radius-md);padding:16px;background:var(--color-surface)}.games-controls label{display:grid;gap:6px;color:var(--color-muted-text);font-size:11px;font-weight:900;text-transform:uppercase}.games-controls select,.games-controls input{width:100%;min-height:42px;box-sizing:border-box;border:1px solid var(--color-border);border-radius:var(--radius-sm);padding:8px 10px;color:var(--color-foreground);background:var(--color-background);font-weight:800}.date-picker{display:grid;grid-template-columns:42px minmax(0,1fr) 42px;gap:8px}.date-step{min-height:42px;border:1px solid var(--color-border);border-radius:var(--radius-sm);color:var(--color-foreground);background:var(--color-background);font-size:20px;cursor:pointer}.scope-summary{display:grid;justify-items:end;gap:2px}.scope-summary span,.scope-summary a{color:var(--color-muted-text);font-size:12px}.scope-summary a{color:var(--color-primary)}
.games-list{display:flex;gap:10px;overflow-x:auto;margin-top:14px;padding-bottom:4px}.games-list button{min-width:174px;display:grid;grid-template-columns:1fr auto;gap:5px 14px;border:1px solid var(--color-border);border-radius:10px;padding:11px 13px;color:var(--color-foreground);background:var(--color-surface);cursor:pointer;text-align:left}.games-list button.active{border-color:var(--color-primary);box-shadow:inset 0 0 0 1px var(--color-primary)}.games-list strong{display:flex;grid-column:1/-1;justify-content:space-between}.game-card-status{grid-column:1/-1;color:var(--color-primary);font-size:10px;font-weight:900;text-transform:uppercase}
.game-detail{margin-top:18px}.score-hero{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:22px;border:1px solid var(--color-border);border-radius:16px 16px 0 0;padding:22px;background:var(--color-surface)}.score-team{display:flex;align-items:center;gap:14px}.score-team--home{justify-content:flex-end}.score-team div{display:grid;gap:2px}.score-team span,.game-state span,.game-state small{color:var(--color-muted-text);font-size:11px;font-weight:800;text-transform:uppercase}.score-team strong{font-size:22px}.score-team>b{margin-left:auto;font-size:50px}.score-team--home>b{margin:0}.game-state{display:grid;justify-items:center;gap:3px}.game-state span{color:var(--color-primary)}
.line-score-wrap{overflow-x:auto;border-inline:1px solid var(--color-border);background:var(--color-surface)}.line-score{width:100%;min-width:760px;border-collapse:collapse}.line-score th,.line-score td{padding:10px;border-bottom:1px solid var(--color-border);text-align:center}.line-score th:first-child{text-align:left}.line-score thead{color:var(--color-muted-text);font-size:11px;text-transform:uppercase}
.game-tabs{display:flex;gap:4px;overflow-x:auto;border:1px solid var(--color-border);border-top:0;border-radius:0 0 14px 14px;padding:7px;background:var(--color-surface)}.game-tabs button{min-height:38px;flex:0 0 auto;border:0;border-radius:8px;padding:7px 18px;color:var(--color-muted-text);background:transparent;font:inherit;font-weight:850;cursor:pointer}.game-tabs button:hover,.game-tabs button:focus-visible{color:var(--color-foreground);background:color-mix(in srgb,var(--color-primary) 10%,transparent)}.game-tabs button.active{color:var(--color-on-primary);background:var(--color-primary)}
.feed-layout{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(330px,.75fr);gap:16px;margin-top:16px}.plate-appearance-card,.play-feed,.team-card{border:1px solid var(--color-border);border-radius:14px;background:var(--color-surface)}.plate-appearance-card{padding:20px}.plate-appearance-card>header,.play-feed>header,.team-card>header{display:flex;align-items:center;justify-content:space-between;gap:12px}.plate-appearance-card>header>div>span{color:var(--color-primary);font-size:11px;font-weight:900;text-transform:uppercase}.plate-appearance-card h2{margin-top:4px}.plate-appearance-card>header>strong{font-size:28px}.plate-appearance-card>p{margin-top:10px;color:var(--color-muted-text)}.matchup-title{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px}.matchup-title em{color:var(--color-muted-text);font-size:14px;font-style:normal}.matchup-player{display:inline-flex;align-items:center;gap:8px;color:var(--color-foreground);text-decoration:none}.matchup-player:hover{color:var(--color-primary)}.pitch-visual{display:grid;grid-template-columns:minmax(300px,1fr) minmax(260px,.82fr);gap:28px;align-items:start;margin-top:22px}.game-zone-chart{width:100%;min-width:0}.pitch-list{max-height:470px;display:grid;gap:8px;overflow:auto;margin:0;padding:0;list-style:none}.pitch-list li{display:flex;align-items:center;gap:10px;border-bottom:1px solid var(--color-border);padding:8px 0}.pitch-list i{width:10px;height:10px;border-radius:50%}.pitch-list span{display:grid}.pitch-list small{color:var(--color-muted-text)}
.play-feed{max-height:620px;overflow:auto}.play-feed>header{position:sticky;z-index:2;top:0;padding:14px;background:var(--color-surface);border-bottom:1px solid var(--color-border)}.play-feed>header small{color:var(--color-muted-text)}.play-feed button{position:relative;width:100%;display:grid;gap:3px;border:0;border-bottom:1px solid var(--color-border);padding:13px 52px 13px 14px;color:var(--color-foreground);background:transparent;cursor:pointer;text-align:left}.play-feed button:hover,.play-feed button.active{background:color-mix(in srgb,var(--color-primary) 11%,transparent)}.play-feed button>span,.play-feed button>small{color:var(--color-muted-text);font-size:11px}.play-feed button>b{position:absolute;top:14px;right:14px}
.box-score-sections{display:grid;gap:22px;margin-top:16px}.box-score-group{display:grid;gap:10px}.box-score-heading{display:flex;align-items:end;justify-content:space-between;gap:12px;border-bottom:1px solid var(--color-border);padding:0 2px 9px}.box-score-heading h2{margin-top:3px;font-size:22px}.team-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.team-card{overflow:hidden}.team-card>header{padding:13px 15px;color:#fff;background:color-mix(in srgb,var(--color-primary) 72%,#502010)}.team-card>header span{font-size:11px;font-weight:900;text-transform:uppercase}.table-wrap{overflow:auto}.stats-table{width:100%;min-width:650px;border-collapse:collapse}.batting-table{min-width:740px}.pitching-table{min-width:860px}.stats-table th,.stats-table td{padding:10px;border-bottom:1px solid var(--color-border);text-align:center;white-space:nowrap}.stats-table th:first-child,.stats-table td:first-child{text-align:left}.stats-table th{color:var(--color-muted-text);font-size:11px;text-transform:uppercase}.stats-table a{color:var(--color-foreground);font-weight:850;text-decoration:none}.stats-table a:hover{color:var(--color-primary)}.player-cell{display:inline-flex;align-items:center;gap:9px}.lineup-marker{width:18px;flex:0 0 18px;color:var(--color-muted-text);font:800 12px "Fira Code",monospace;text-align:center}.substitute-row .player-cell{padding-left:12px}.substitute-row .lineup-marker{color:var(--color-primary)}.mini-pie{display:inline-block;width:30px;height:30px;border:1px solid #0005;border-radius:50%}.report-link{display:inline-block;padding:5px 9px!important;font-size:11px}.analysis-view{display:grid;gap:12px;margin-top:16px;border:1px solid var(--color-border);border-radius:14px;overflow:hidden;background:var(--color-surface)}.analysis-toolbar{display:flex;align-items:end;justify-content:space-between;gap:18px;border-bottom:1px solid var(--color-border);padding:16px 18px}.analysis-toolbar h2{margin-top:3px}.analysis-toolbar label{width:min(360px,100%);display:grid;gap:6px;color:var(--color-muted-text);font-size:11px;font-weight:900;text-transform:uppercase}.analysis-toolbar select{width:100%;min-height:44px;border:1px solid var(--color-border);border-radius:8px;padding:8px 11px;color:var(--color-foreground);background:var(--color-background);font:inherit;font-weight:800}.snapshot-note{margin-top:16px;border-left:3px solid var(--color-primary);padding:10px 13px;font-size:12px}.empty-detail{margin-top:18px;border:1px dashed var(--color-border);border-radius:var(--radius-md);padding:24px;color:var(--color-muted-text);background:var(--color-surface)}
.game-video-backdrop{position:fixed;z-index:1000;inset:0;display:grid;place-items:center;padding:24px;background:rgb(0 0 0 / 0.82);backdrop-filter:blur(6px)}.game-video-modal{width:min(920px,96vw);overflow:hidden;border:1px solid var(--color-primary);border-radius:16px;background:var(--color-surface);box-shadow:0 28px 90px #000b}.game-video-modal header,.game-video-modal footer{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px 18px}.game-video-modal header{border-bottom:1px solid var(--color-border)}.game-video-modal header button{width:38px;height:38px;border:1px solid var(--color-border);border-radius:50%;color:var(--color-foreground);background:transparent;font-size:24px;cursor:pointer}.game-video-modal iframe{display:block;width:100%;height:min(68vh,620px);border:0;background:#000}.game-video-modal footer{border-top:1px solid var(--color-border)}.game-video-modal footer a{color:var(--color-primary);font-weight:850}
@media(max-width:980px){.games-header,.games-controls,.team-grid,.feed-layout{grid-template-columns:1fr}.scope-summary{justify-items:start}.pitch-visual{grid-template-columns:1fr 1fr}}
@media(max-width:700px){.games-page{padding-inline:12px}.games-header{align-items:start;grid-template-columns:1fr}.header-links{flex-wrap:wrap}.score-hero{grid-template-columns:1fr}.score-team--home{flex-direction:row-reverse;justify-content:flex-start}.score-team--home>b{margin-left:auto;order:-1}.game-state{grid-row:1}.pitch-visual{grid-template-columns:1fr}.strike-zone{margin:auto}.game-tabs button{min-height:44px}.box-score-heading,.analysis-toolbar{align-items:start;flex-direction:column}.analysis-toolbar label{width:100%}}
</style>
