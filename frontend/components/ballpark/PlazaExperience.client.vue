<template>
  <main class="plaza">
    <header>
      <h1>三維廣場 <span>{{ personMode ? '角色設定' : walkMode ? roomName || '自由走動' : '預覽' }}</span></h1>
      <div class="environment" role="group" aria-label="園區環境">
        <label>主場
          <select :value="team" :disabled="!canView" @change="selectHome">
            <option value="">DaPeter</option>
            <option v-for="club in MLB_TEAMS" :key="club.code" :value="club.code">{{ club.name }}</option>
          </select>
        </label>
        <button type="button" :aria-pressed="night" :disabled="!canView" @click="night = !night">夜景</button>
        <button type="button" :aria-pressed="audible" :disabled="!canView" @click="toggleSound">
          環境音 · {{ audible ? '開' : '關' }}
        </button>
        <small v-if="audioError" role="status">環境音無法播放</small>
      </div>
      <nav aria-label="離開三維廣場">
        <NuxtLink :to="{ path: '/ballpark/play', query: walkQuery }" no-prefetch>像素園區</NuxtLink>
        <NuxtLink :to="{ path: '/ballpark', query: mapQuery }" no-prefetch>2D 地圖</NuxtLink>
        <NuxtLink to="/" no-prefetch>Classic</NuxtLink>
      </nav>
    </header>

    <div :class="{ fitting: personMode }">
      <section class="stage" aria-label="三維園區" :aria-busy="state === 'loading'" @keydown="stageKey">
        <div ref="host" class="viewport" />
        <PlazaHud v-if="walkMode && canView && !pending && !facility && !mapPose" :hud="hud"
          :room="inside" :station="stationName" :paused="paused" :hidden="hideHud"
          @resume="paused = false" @toggle="hideHud = !hideHud" @map="openMap" @reset="resumeAtStart" />
        <p v-if="state === 'loading'" role="status">正在準備廣場…</p>
        <div v-else-if="state === 'ready' && needsActor && personState !== 'ready'" class="notice">
          <span v-if="personState === 'failed'" role="alert">{{ walkMode ? '自由走動載入失敗' : '人物載入失敗' }}，仍可返回廣場。</span>
          <span v-else role="status">{{ walkMode ? '正在準備角色與場地…' : '正在載入人物…' }}</span>
          <button v-if="personState === 'failed'" type="button" @click="requestPerson">重試</button>
        </div>
        <div v-else-if="state === 'failed'" class="error">
          <p role="alert">無法顯示三維廣場。可降低畫質重試，或從上方返回園區。</p>
          <button type="button" @click="load('low')">以低畫質重試</button>
        </div>
      </section>
      <PersonWardrobe v-if="personMode" v-model="look" :saved="!!saved" :dirty="dirty" :message="message"
        :saving="saving" :can-save="canView && !!user" :recovery="recovery"
        @reset="look = previewDefaults()" @undo="look = { ...baseline }" @save="saveLook" />
    </div>

    <div v-if="personMode" class="pose-tools">
      <div class="views" role="group" aria-label="人物預覽">
        <button type="button" :aria-pressed="!staticMode" @click="selectMode(false)">動作</button>
        <button type="button" :aria-pressed="staticMode" @click="selectMode(true)">姿勢</button>
      </div>
      <div v-if="!staticMode" class="views" role="group" aria-label="原地動作預覽">
        <button v-for="item in motions" :key="item.id" type="button" :disabled="!canView"
          :aria-pressed="gait === item.id" @click="playMotion(item.id)">{{ item.name }}</button>
        <button type="button" :disabled="!canView || turning" @click="turn(1)">左轉</button>
        <button type="button" :disabled="!canView || turning" @click="turn(-1)">右轉</button>
        <button type="button" :disabled="!canView || !gait" @click="playing = !playing">{{ playing ? '暫停' : '繼續' }}</button>
        <small>{{ turning ? '轉身中' : '原地預覽' }}</small>
      </div>
      <div v-else class="views" role="group" aria-label="人物姿勢">
        <button v-for="item in poses" :key="item.id" type="button"
          :aria-pressed="pose === item.id" :disabled="!canView" @click="choosePose(item.id)">
          {{ item.name }}
        </button>
      </div>
      <label v-if="staticMode" class="amount">幅度
        <input v-model.number="amount" type="range" min="0" max="100" step="1"
          :disabled="!canView || pose === 'stand'" :aria-valuetext="amount + '%'">
        <output>{{ amount }}%</output>
      </label>
      <label><input v-model="showBones" type="checkbox" :disabled="!canView">顯示骨架</label>
    </div>
    <footer>
      <NuxtLink v-if="!walkMode" class="switch enter" :to="{ query: { ...route.query, view: 'walk' } }"
        replace no-prefetch>自由走動</NuxtLink>
      <NuxtLink v-if="needsActor" class="switch" :to="{ query: { ...route.query, view: undefined } }"
        replace no-prefetch>返回廣場</NuxtLink>
      <NuxtLink v-if="!personMode" class="switch" :to="{ query: { ...route.query, view: 'person' } }"
        replace no-prefetch>角色設定</NuxtLink>
      <div v-if="walkMode" class="views" role="group" aria-label="自由走動">
        <button v-if="inside" type="button" :disabled="!canView" @click="exitRoom()">{{ inside === courtyard ? '返回休息室' : '返回園區' }}</button>
        <button v-if="inside || stationName || hud?.primary" class="station" type="button" :disabled="!(hud?.primary || stationName) || !canView"
          @mousedown.prevent @click="plaza?.interact()">E · {{ hud?.primary || stationName || '靠近設施' }}</button>
        <button type="button" :disabled="!canView" @click="paused = true">暫停 · Esc</button>
        <button type="button" :disabled="!canView" @click="openMap">園區地圖 · M</button>
        <button type="button" :disabled="!canView" @click="resetWalkCamera">回到背後</button>
        <button type="button" :disabled="!canView" @click="returnToPath">回到起點</button>
      </div>
      <div v-else class="views" role="group" aria-label="選擇視角">
        <button v-for="item in personMode ? portraits : views" :key="item.id" type="button"
          :aria-pressed="view === item.id" :disabled="!canView" @click="show(item.id)">
          {{ item.name }}
        </button>
      </div>
      <button v-if="!walkMode" type="button" :disabled="!canView" @click="show(view)">重設視角</button>
      <label v-if="walkMode && inside && inside !== 'team-office' && inside !== courtyard">年度
        <select :value="year" :disabled="!canView" @change="selectSeason">
          <option v-for="season in [2026,2025,2024,2023,2022,2021]" :key="season" :value="season">{{ season }}</option>
        </select>
      </label>
      <label>畫質
        <select v-model="quality" :disabled="state !== 'ready'" @change="applyQuality">
          <option value="low">低 · 無陰影</option>
          <option value="medium">中</option>
          <option value="high">高</option>
        </select>
      </label>
      <small v-if="walkMode && (crewNotice || (inside && rosterStatus))" class="walk-hint" role="status">{{ crewNotice || rosterStatus }}</small>
      <small v-else-if="walkMode" class="walk-hint">
        WASD {{ jogging ? '慢跑' : '走路' }} · Q 切換走跑 · 按住 Shift 衝刺 · H 顯示介面 ·
        {{ inside ? 'E 互動 · Esc 關閉 · 0 回起點 · M 前往室外' : '方向鍵環繞 · ＋／－ 縮放 · Home 回正 · 0 回起點 · E 互動 · M 地圖' }}
      </small>
      <small v-else>拖曳旋轉 · 滾輪或雙指縮放 · 聚焦後可用方向鍵與 ＋／－</small>
      <small v-if="walkMode && storageNotice" role="status">{{ storageNotice }}</small>
    </footer>
    <dialog ref="entryDialog" class="entry-dialog" aria-labelledby="entry-title" @cancel.prevent="cancelEntry"
      @keydown="guardRepeat">
      <template v-if="pending">
        <span class="entry-kicker">DaPeter · {{ pending.panel }}</span>
        <h2 id="entry-title">要進入{{ pending.name }}嗎？</h2>
        <div class="entry-options">
          <button type="button" class="confirm" autofocus :disabled="entering" @click="enter">進入 · Enter</button>
          <button type="button" :disabled="entering" @click="cancelEntry">留在原地 · Esc</button>
        </div>
      </template>
    </dialog>
    <PlazaMap v-if="mapPose && walkMode && canView && !facility && !pending" :pose="mapPose" :failed="travelFailed"
      @close="mapPose = undefined" @travel="travel" @replay="quickReplay" />
    <PlazaRadio v-if="walkMode && canView && inside==='clubhouse' && user" :key="user.id"
      :account="user.id" :hud="hud" :open="radioOpen" :interrupted="paused || !!mapPose || (!!facility && !radioOpen)"
      @close="leave" />
    <template v-if="facility && !radioOpen && canView && !pending">
      <LazyBallparkOverlay v-if="facility.room === 'game-center'" stadium :title="facility.panel" :origin="facility.name" :team="team" @close="leave">
        <StadiumPanel initial-mode="replay" :year="year" :team="team" @classic="rememberWalk" />
      </LazyBallparkOverlay>
      <PlazaFacility v-else :key="facility.object" :door="facility" :team="team" :indoor="!!inside" :admin="admin"
        :directory="directory" :roster-status="rosterStatus" :roster-loading="rosterLoading" @retry="retryRoster++"
        @close="leave" @classic="rememberWalk" />
    </template>
  </main>
</template>

<script setup lang="ts">
import { createRuntimeLoadGate } from '~/components/ballpark/runtime/runtimeGuards'
import type { Plaza, PlazaQuality, PlazaView } from '~/components/ballpark/runtime/plaza/createPlaza'
import type { PersonPose } from '~/components/ballpark/runtime/plaza/personRig'
import type { Gait } from '~/components/ballpark/runtime/plaza/locomotion'
import { initialLook, readLook, type StyledLook } from '~/components/ballpark/runtime/plaza/look'
import { ballparkTeamPalette } from '~/config/ballparkUniform'
import { MLB_TEAMS } from '~/config/mlbTeams'
import PlazaHud from '~/components/ballpark/PlazaHud.vue'
import type { Pose } from '~/components/ballpark/runtime/world3d'
import { usePlazaSession } from '~/composables/usePlazaSession'
import { loadPart } from './runtime/plaza/stadiumLoader'
import { destinations } from '~/components/ballpark/runtime/plaza/campusPlan'
import { courtyard } from '~/components/ballpark/runtime/plaza/interiorPlan'
import { rooms3d } from '~/components/ballpark/runtime/world3d'

// Only request optional panels when their v-if opens. The radio's runtime
// helper shares its basename, so resolve the Vue component explicitly.
const PlazaRadio = defineAsyncComponent(() => import('./ClubRadio.vue'))
const PersonWardrobe = defineAsyncComponent(() => import('./PersonWardrobe.vue'))
const PlazaFacility = defineAsyncComponent(() => import('./PlazaFacility.vue'))
// The stadium opens directly from both the walk gate and the map shortcut.
const StadiumPanel = defineAsyncComponent(async () => {
  try {
    return await loadPart('StadiumWatch.vue', () => import('./StadiumWatch.vue'))
  } catch (error) {
    // A rejected static dependency also rejects its parent. Report the first
    // failing branch without reloading the page or changing any module URLs.
    if (import.meta.dev && error instanceof Error && error.cause instanceof SyntaxError) {
      await loadPart('stadium.ts', () => import('../charts/replay3d/stadium'))
      await loadPart('gameCenterContext.ts', () => import('~/utils/gameCenterContext'))
      await loadPart('replayRequests.ts', () => import('~/utils/replayRequests'))
      await loadPart('useApi.ts', () => import('~/composables/useApi'))
      await loadPart('useBallparkGame.ts', () => import('./useBallparkGame'))
      await loadPart('stadium.css', () => import('./stadium.css'))
    }
    throw error
  }
})
const PlazaMap = defineAsyncComponent(() => import('./PlazaMap.vue'))

const route = useRoute()
const router = useRouter()
const personMode = computed(() => route.query.view === 'person')
const walkMode = computed(() => route.query.view === 'walk')
const needsActor = computed(() => personMode.value || walkMode.value)
const { user, updateLook } = useAuth()
const { pending, entering, jogging, hud, storageNotice, facility, team, session, enter, leave, rememberWalk,
  directory, retryRoster, rosterLoading, crewNotice,
  inside, roomName, stationName, roster, rosterStatus, exitRoom, goOutside, quickReplay, admin, year } = usePlazaSession()
const radioOpen=computed(()=>facility.value?.object==='clubhouse/stereo')
function selectSeason(event: Event) {
  void router.replace({ query: { ...route.query, year:(event.target as HTMLSelectElement).value, player:undefined, game:undefined } })
}
const night = ref(false)
const audible = ref(false)
const audioError = ref(false)
const home = computed(() => {
  const club = MLB_TEAMS.find(entry => entry.code === team.value)
  const palette = ballparkTeamPalette(team.value)
  if (!club || !palette) return undefined
  return { code: club.code, name: club.name, primary: palette[0], accent: palette[1] }
})
function selectHome(event: Event) {
  const code = (event.target as HTMLSelectElement).value
  void router.replace({ query: { ...route.query, team: code, player: undefined, game: undefined } })
}
let audioRequest = 0
async function toggleSound() {
  if (!plaza) return
  const id = ++audioRequest
  audioError.value = false
  audible.value = !audible.value
  if (!audible.value) return plaza.sound.stop()
  const enabled = await plaza.sound.enable()
  if (audioRequest !== id) return
  audible.value = enabled
  audioError.value = !enabled
}
const entryDialog = ref<HTMLDialogElement>()
function cancelEntry() {
  if (!entering.value) pending.value = undefined
}
function guardRepeat(event: KeyboardEvent) {
  if (event.repeat && (event.key === 'Enter' || event.key === ' ')) event.preventDefault()
}
function previewDefaults() {
  const value = initialLook()
  const avatar = user.value?.avatar
  const team = user.value?.favorite_team_code
  if (team && ballparkTeamPalette(team)) value.team = team
  if (avatar) {
    value.away = avatar.uniform_id === 'neutral_away'
    value.tone = ({ tone_1: 0, tone_2: 2, tone_3: 3, tone_4: 5 })[avatar.body_id] ?? 2
  }
  return value
}
const saved = computed(() => readLook(user.value?.avatar_3d, team => !!ballparkTeamPalette(team)))
const baseline = computed(() => saved.value ?? previewDefaults())
const look = ref({ ...baseline.value })
const recovery = computed(() => !!user.value?.avatar_3d_recovery_needed || (!!user.value?.avatar_3d && !saved.value))
const dirty = computed(() => (Object.keys(baseline.value) as (keyof typeof look.value)[])
  .some(key => look.value[key] !== baseline.value[key]))
const saveGate = createRuntimeLoadGate()
const saving = ref(false)
const saveError = ref(false)
const message = computed(() => {
  if (saveError.value) return '未確認儲存，請檢查登入狀態後重試。'
  if (saving.value) return '正在儲存三維外觀…'
  if (recovery.value) return '無法讀取三維外觀，先顯示預設。覆寫會取代原存檔。'
  if (dirty.value) return '有尚未儲存的變更'
  return saved.value ? '已儲存至帳號' : '建立後會儲存至帳號，像素角色不變。'
})
watch(() => user.value?.id, () => {
  saveGate.cancel()
  saving.value = saveError.value = false
  look.value = { ...baseline.value }
  resetPerson()
})
async function saveLook() {
  if (saving.value || !canView.value || !user.value) return
  const signal = saveGate.start()
  saving.value = true
  saveError.value = false
  try {
    await updateLook({ ...look.value, version: 1 }, signal)
  } catch {
    if (saveGate.isCurrent(signal)) saveError.value = true
  } finally {
    if (saveGate.isCurrent(signal)) saving.value = false
  }
}
const styled = computed<StyledLook>(() => {
  const current = walkMode.value ? baseline.value : look.value
  const [primary, accent] = ballparkTeamPalette(current.team) ?? ['#155658', '#efa63a']
  return { ...current, primary, accent }
})
const walkQuery = computed(() => {
  const { room, team, year } = route.query
  return { room, team, year }
})
const mapQuery = computed(() => {
  const { room, team, year } = walkQuery.value
  return { view: 'map', room: room === courtyard ? 'clubhouse' : room === 'clubhouse' || room === 'team-office' ? room : undefined, team, year }
})
const host = ref<HTMLElement>()
const gate = createRuntimeLoadGate()
const personGate = createRuntimeLoadGate()
const personState = ref<'idle' | 'loading' | 'ready' | 'failed'>('idle')
const poses = [
  { id: 'stand', name: '站立' }, { id: 'raise', name: '抬臂' },
  { id: 'curl', name: '屈肘' }, { id: 'bend', name: '彎腰' }, { id: 'squat', name: '屈膝' }
] as const
const pose = ref<PersonPose>('stand')
const amount = ref(0)
const showBones = ref(false)
const motions = [
  { id: 'idle', name: '停步呼吸' }, { id: 'walk', name: '走路' }, { id: 'run', name: '跑步' }
] as const
const staticMode = ref(false)
const gait = ref<Gait>()
const playing = ref(false)
const turning = ref(false)
function playMotion(value: Gait) {
  gait.value = value
  playing.value = true
}
function turn(direction: 1 | -1) {
  if (!plaza || turning.value) return
  playMotion(gait.value ?? 'idle')
  turning.value = true
  plaza.setMotion(gait.value!, true, showBones.value, direction, () => { turning.value = false })
}
function selectMode(value: boolean) {
  if (staticMode.value === value) return
  staticMode.value = value
  playing.value = turning.value = false
  gait.value = undefined
  choosePose('stand')
}
function choosePose(value: PersonPose) {
  pose.value = value
  amount.value = value === 'stand' ? 0 : 100
}
function resetPerson() {
  staticMode.value = playing.value = turning.value = false
  gait.value = undefined
  choosePose('stand')
  showBones.value = false
}
const portraits = [
  { id: 'front', name: '正面' },
  { id: 'side', name: '側面' },
  { id: 'back', name: '背面' },
  { id: 'face', name: '臉部近景' },
  { id: 'jersey', name: '球衣' },
  { id: 'shoes', name: '球鞋' }
] as const
const views = [
  { id: 'campus', name: '全區鳥瞰' },
  { id: 'stadium', name: '主球場' },
  { id: 'plaza', name: '廣場全景' },
  { id: 'entry', name: '入口近景' },
  { id: 'bullpen', name: '練習區' }
] as const
const state = ref<'loading' | 'ready' | 'failed'>('loading')
const canView = computed(() => state.value === 'ready' && (!needsActor.value || personState.value === 'ready'))
const quality = ref<PlazaQuality>('medium')
const view = ref<PlazaView>('plaza')
let plaza: Plaza | undefined
watch(home, value => plaza?.setHome(value))
watch(night, value => plaza?.setNight(value))
watch(roster, players => plaza?.setRoster(players))
let timeout: number | undefined
const mapPose = shallowRef<Pose>()
const paused = ref(false)
const hideHud = ref(false)
function resumeAtStart() {
  paused.value = false
  nextTick(() => plaza?.resetWalk())
}
const travelFailed = ref(false)
function openMap() {
  if (!walkMode.value || !canView.value || pending.value || facility.value) return
  paused.value = false
  travelFailed.value = false
  const gate = inside.value === courtyard ? 'clubhouse' : inside.value && rooms3d[inside.value].doors.return.target.spawn
  mapPose.value = gate ? destinations.find(d => d.id === gate)?.pose : plaza?.currentPose()
}
function stageKey(event: KeyboardEvent) {
  if (!walkMode.value || !canView.value || event.repeat || event.ctrlKey || event.metaKey ||
    event.altKey || event.isComposing || pending.value || facility.value || mapPose.value) return
  if (event.code === 'KeyM') openMap()
  else if (event.code === 'KeyH') hideHud.value = !hideHud.value
  else if (event.key === 'Escape') paused.value = true
  else return
  event.preventDefault()
}
function travel(id: string) {
  if (inside.value) {
    mapPose.value = undefined
    void goOutside(id)
    return
  }
  travelFailed.value = !plaza?.travelTo(id)
  if (!travelFailed.value) mapPose.value = undefined
}

// Close the native dialog before the facility overlay takes focus.
watch(pending, door => { if (!door) entryDialog.value?.close() }, { flush: 'sync' })
watch([pending, facility, canView, walkMode, mapPose, paused], () => {
  const ready = walkMode.value && canView.value
  if (!ready || pending.value || facility.value) mapPose.value = undefined
  if (!ready || pending.value || facility.value || mapPose.value) paused.value = false
  const dialog = entryDialog.value
  if (!pending.value || !ready) dialog?.close()
  plaza?.setPanel(ready && !!(pending.value || facility.value || paused.value || mapPose.value))
  if (ready && pending.value && dialog && !dialog.open) dialog.showModal()
}, { flush: 'post' })

onBeforeRouteLeave(to => {
  if (!walkMode.value) return
  plaza?.checkpoint()
  if (!to.path.startsWith('/ballpark') && !['/login', '/register'].includes(to.path)) rememberWalk()
})

watch(styled, value => {
  if (personState.value === 'ready') plaza?.setLook(value)
})

watch([pose, amount, showBones, gait, playing], () => {
  if (!personMode.value || personState.value !== 'ready') return
  if (gait.value) plaza?.setMotion(gait.value, playing.value, showBones.value)
  else plaza?.setPose(pose.value, amount.value / 100, showBones.value)
})

function stop() {
  audioRequest++
  audible.value = audioError.value = false
  mapPose.value = undefined
  paused.value = false
  pending.value = undefined
  gate.cancel()
  personGate.cancel()
  resetPerson()
  personState.value = 'idle'
  view.value = 'plaza'
  window.clearTimeout(timeout)
  plaza?.dispose()
  plaza = undefined
}

async function load(level: PlazaQuality) {
  stop()
  const signal = gate.start()
  quality.value = level
  state.value = 'loading'
  function fail() {
    if (!gate.isCurrent(signal)) return
    stop()
    state.value = 'failed'
  }
  function ready() {
    if (gate.isCurrent(signal)) state.value = 'ready'
  }
  try {
    timeout = window.setTimeout(fail, 20000)
    const { createPlaza } = await import('~/components/ballpark/runtime/plaza/createPlaza')
    if (!gate.isCurrent(signal) || !host.value) return
    window.clearTimeout(timeout)
    function start() {
      if (document.hidden || !gate.isCurrent(signal) || !host.value) return
      document.removeEventListener('visibilitychange', start)
      try {
        plaza = createPlaza(host.value, level, ready, fail)
        if (home.value) plaza.setHome(home.value)
        if (night.value) plaza.setNight(true)
      } catch (error) {
        console.error('[Ballpark] 廣場初始化失敗', error)
        fail()
      }
    }
    if (document.hidden) document.addEventListener('visibilitychange', start, { signal })
    else start()
  } catch (error) {
    console.error('[Ballpark] 廣場場景模組載入失敗', error)
    fail()
  }
}

function show(value: PlazaView) {
  view.value = value
  plaza?.setView(value)
}

function resetWalkCamera() { plaza?.resetCamera() }
function returnToPath() { plaza?.resetWalk() }

async function requestPerson() {
  if (!plaza || !needsActor.value || state.value !== 'ready') return
  const signal = personGate.start()
  personState.value = 'loading'
  const timer = window.setTimeout(() => {
    if (!personGate.isCurrent(signal)) return
    personGate.cancel()
    personState.value = 'failed'
  }, 20000)
  signal.addEventListener('abort', () => window.clearTimeout(timer), { once: true })
  try {
    await plaza.addPerson(signal)
    if (!personGate.isCurrent(signal)) return
    const context = walkMode.value ? session() : undefined
    if (context) await plaza.startWalk(signal, context)
    if (!personGate.isCurrent(signal)) return
    if (context?.room === 'clubhouse') plaza.setRoster(roster.value)
    plaza.setLook(styled.value)
    personState.value = 'ready'
    if (!walkMode.value) show('front')
    else if (context?.spawn !== undefined) {
      void router.replace({ query: { ...route.query, spawn: undefined } })
    }
  } catch (error) {
    if (personGate.isCurrent(signal)) {
      console.error('[Ballpark] 人物或場地載入失敗', error)
      plaza?.stopWalk()
      if (walkMode.value && inside.value) { void exitRoom(true); return }
      personState.value = 'failed'
    }
  } finally {
    window.clearTimeout(timer)
  }
}

watch([personMode, walkMode, state, () => user.value?.id, () => route.query.spawn, () => route.query.room, admin], (now, before) => {
  if (state.value !== 'ready') return
  if (now[4] === undefined && now.every((v, i) => i === 4 || v === before[i])) return
  paused.value = false
  mapPose.value = undefined
  pending.value = undefined
  personGate.cancel()
  plaza?.stopWalk()
  if (personState.value === 'ready') plaza?.setPose('stand', 0, false)
  resetPerson()
  personState.value = 'idle'
  if (needsActor.value) void requestPerson()
  else show('plaza')
})

function applyQuality() {
  plaza?.setQuality(quality.value)
}

onMounted(() => load(quality.value))
onBeforeUnmount(() => {
  saveGate.cancel()
  stop()
})
</script>

<style scoped>
.plaza {
  --gold: #f3a22c;
  width: min(100%, 1920px);
  margin: auto;
  padding-inline: clamp(12px, 2.5vw, 42px);
  color: #fff;
  background: #000;
}
header, footer, nav, .views, h1, label {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
header, footer { min-height: 68px; padding: 12px 0; gap: 12px 18px; }
h1 { font-size: 18px; margin: 0; }
h1 span { color: var(--gold); font-size: 13px; }
nav { margin-left: auto; gap: 20px; }
.environment { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.environment button, .environment select { padding: 6px 10px; font-size: 13px; }
.environment select { max-width: 9rem; }
a { text-decoration: none; color: #fff; font-size: 14px; font-weight: 700; }
a:hover { text-decoration: underline; }
.stage {
  display: grid;
  place-items: center;
  position: relative;
  height: max(360px, calc(100dvh - 220px));
  background: #121819;
  border-radius: 8px;
  overflow: hidden;
}
.viewport { position: absolute; inset: 0; }
.fitting {
  display: grid;
  grid-template-columns: minmax(0, 1fr) clamp(296px, 24vw, 344px);
  grid-template-rows: max(396px, calc(100dvh - 292px));
  gap: 14px;
}
.fitting .stage { height: 100%; }
.pose-tools {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 18px;
  padding: 12px 0;
  border-bottom: 1px solid #2b3434;
}
.pose-tools input { accent-color: var(--gold); cursor: pointer; margin: 0; }
.pose-tools .views { gap: 6px; }
.pose-tools button { padding: 8px 10px; }
.pose-tools input[type="checkbox"] { width: 17px; height: 17px; }
.amount input { width: clamp(105px, 16vw, 240px); }
.amount output { width: 4ch; font-variant-numeric: tabular-nums; text-align: right; }
.viewport :deep(canvas) { display: block; width: 100%; height: 100%; cursor: grab; }
.viewport :deep(canvas:active) { cursor: grabbing; }
.stage p, .error { position: relative; text-align: center; padding: 0 16px; }
.switch, .notice { padding: 9px 14px; border-radius: 7px; background: #101719; }
.switch { border: 1px solid var(--gold); }
.enter { background: var(--gold); color: #121923; }
.walk-hint { line-height: 1.6; }
.station:enabled { color: #ffd88c; border-color: var(--gold); }
.entry-dialog {
  width: min(360px, calc(100vw - 32px));
  padding: 24px;
  border: 1px solid #a98041;
  border-radius: 14px;
  background: #0d1011;
  color: white;
  box-shadow: 0 18px 72px #0009;
  margin: auto;
}
.entry-dialog::backdrop { background: #02060588; }
.entry-kicker { color: #ffd391; font-size: 13px; letter-spacing: .04em; }
.entry-dialog h2 { font-size: 21px; margin: 10px 0 22px; }
.entry-options { display: flex; flex-wrap: wrap; gap: 10px; }
.entry-options button { flex: 1; white-space: nowrap; }
.entry-options .confirm { color: #17130b; background: var(--gold); border-color: var(--gold); }
.notice { position: relative; margin: 12px; }
.notice button { margin-left: 8px; }
button, select {
  border: 1px solid #465044;
  border-radius: 7px;
  padding: 9px 14px;
  background: #000;
  color: #fff;
  font: inherit;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
}
button[aria-pressed="true"], .error button { background: var(--gold); border-color: var(--gold); color: #121923; }
button:disabled, select:disabled { opacity: .55; cursor: default; }
button:enabled:hover, select:enabled:hover { border-color: var(--gold); }
:focus-visible, .viewport :deep(canvas:focus-visible) { outline: 3px solid #ffe08a; outline-offset: -3px; }
label, small { font-size: 13px; }
small { margin-left: auto; color: #c2c9c7; }
@media (max-width: 840px) {
  .fitting { grid-template-columns: minmax(0, 1fr); grid-template-rows: max(300px, 49dvh) auto; }
  .fitting .stage { position: sticky; top: 76px; z-index: 1; }
  nav, small { margin-left: 0; }
  .stage { height: max(300px, 55dvh); }
  footer, .views, .pose-tools { gap: 8px; }
  .pose-tools button { padding-inline: 8px; }
  button, select { padding: 9px 10px; }
}
</style>
