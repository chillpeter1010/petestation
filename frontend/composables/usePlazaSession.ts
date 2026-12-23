import { WORLD_3D, rooms3d, savedRoomPose } from '~/components/ballpark/runtime/world3d'
import { courtyard, isInterior, interiorNames, stationsFor, type Station, type Interior, type Facility, type LockerName } from '~/components/ballpark/runtime/plaza/interiorPlan'
import { entrances, type Entrance, type HudState, type WalkSession } from '~/components/ballpark/runtime/plaza/plazaSession'
import { normalizeMlbTeamCode } from '~/config/mlbTeams'
import { crewFor, readDirectory, type Guide, type Directory } from '~/components/ballpark/runtime/plaza/crewPlan'

export function usePlazaSession() {
  const route = useRoute(), router = useRouter()
  const { user, isBackstageAdmin } = useAuth()
  const admin = computed(() => user.value?.role === 'admin' && isBackstageAdmin.value)
  const inside = ref<Interior>()
  const jogging = ref(false)
  const hud = shallowRef<HudState>()
  const nearby = shallowRef<Station>()
  const guideNearby = shallowRef<Guide>()
  const crewNotice = ref('')
  const directory = shallowRef<Directory>()
  const retryRoster = ref(0)
  const roster = computed<LockerName[]>(()=>directory.value?.members ?? [])
  const rosterStatus = ref('')
  const rosterLoading = ref(false)
  const config = useRuntimeConfig()
  const { remember } = useBallparkReturn()
  const pending = shallowRef<Entrance>()
  const entering = ref(false)
  const storageNotice = ref('')
  const memory = useState<Record<string, unknown>>('ballpark-3d-unsaved', () => ({}))
  const facility = computed<Facility | undefined>(() => {
    if (route.query.view !== 'walk' || !route.query.object) return
    const room = inside.value
    const location = room ?? 'campus'
    const guide = crewFor(room).find(g => location+'/'+g.key === route.query.object)
    if (guide && !guide.desk) return {room:location,object:location+'/'+guide.key,name:room?interiorNames[room]:'園區廣場',panel:guide.name,guide}
    if (!room) {
      const stadium=entrances.find(d=>d.id==='game')
      if(stadium && route.query.object==='game-center/replay-screen') {
        return {...stadium,object:'game-center/replay-screen',panel:'主球場 · In game'}
      }
      return entrances.find(door => door.object === route.query.object)
    }
    const station = stationsFor(room, admin.value).find(s => room + '/' + s.key === route.query.object)
    if (!station || room === courtyard || ['return','mirror','smoking-door'].includes(station.key)) return
    return { room, object: room + '/' + station.key, name: interiorNames[room], panel: station.name }
  })
  const team = computed(() => normalizeMlbTeamCode(route.query.team ?? user.value?.favorite_team_code))
  const year = computed(() => [2021,2022,2023,2024,2025,2026].includes(Number(route.query.year)) ? Number(route.query.year) : 2026)
  const roomName = computed(() => inside.value ? interiorNames[inside.value] : '')
  const stationName = computed(() => {
    const s = nearby.value
    if (s?.locker !== undefined) return roster.value[s.locker]?.name || s.name
    return s?.name ?? guideNearby.value?.name
  })
  const needsRoster = computed(()=>route.query.view==='walk' && (inside.value==='clubhouse' || !!facility.value?.guide))
  watch([needsRoster, team, year, () => user.value?.id, retryRoster], async (_, __, cleanup) => {
    directory.value = undefined
    rosterStatus.value = ''
    rosterLoading.value = false
    if (!needsRoster.value || !user.value?.id) return
    if (!team.value) { rosterStatus.value = '選擇主場球隊即可查看官方現役名單'; return }
    const controller = new AbortController()
    cleanup(() => controller.abort())
    rosterLoading.value = true
    rosterStatus.value = '正在載入現役名單…'
    try {
      const data = await $fetch<Parameters<typeof readDirectory>[0]>(
        `${config.public.apiBase}/teams/${team.value}/active-roster`,
        { query: { year: year.value }, credentials: 'include', signal: controller.signal, retry: 0 })
      if (controller.signal.aborted) return
      directory.value = readDirectory(data,team.value,year.value)
      rosterStatus.value = data.freshness==='unavailable' ? '官方現役名單暫時無法取得' :
        !roster.value.length ? '本季無現役名單' : data.freshness === 'stale' ? '目前採用快取名單' : ''
    } catch {
      if (!controller.signal.aborted) rosterStatus.value = '官方名單載入失敗，請重試'
    } finally {
      if (!controller.signal.aborted) rosterLoading.value = false
    }
  }, {immediate:true})

  function goOutside(spawn: string, object?: string) {
    return router.replace({ query: { view:'walk', team:route.query.team, year:route.query.year, room:'campus', spawn, object } })
  }
  function exitRoom(fallback = false) {
    const room = inside.value
    if (!room) return
    if (room === courtyard) return throughDoor('return')
    const gate = rooms3d[room].doors.return.target.spawn
    return goOutside('exit-' + gate, fallback ? entrances.find(d => d.id === gate)?.object : undefined)
  }
  function throughDoor(key: 'return'|'smoking-door') {
    const {room,spawn} = rooms3d[inside.value!].doors[key].target
    return router.replace({query:{view:'walk',room,spawn,team:route.query.team,year:route.query.year}})
  }
  async function useStation(station: Station) {
    const room = inside.value
    if (!room || entering.value || facility.value || pending.value || route.query.view !== 'walk') return
    if (station.key === 'admin-frame' && !admin.value) return
    if (station.key === 'return') { await exitRoom(); return }
    if (room === 'clubhouse' && station.key === 'smoking-door') { await throughDoor('smoking-door'); return }
    if (room === courtyard) return
    if (station.key === 'mirror') {
      await router.replace({ query: { ...route.query, view:'person', room } })
      return
    }
    const player = station.locker !== undefined ? roster.value[station.locker]?.id : undefined
    entering.value = true
    try {
      await router.push({ query: { ...route.query, object: room + '/' + station.key, player, game:undefined, spawn:undefined },
        state: { ballparkOverlay: walkUrl() } })
    } finally { entering.value = false }
  }

  function session(): WalkSession {
    const account = user.value?.id
    if (!account) throw new Error('Missing Ballpark account')
    const key = WORLD_3D.storagePrefix + account
    let saved = memory.value[key]
    storageNotice.value = ''
    if (!saved) {
      try { saved = JSON.parse(localStorage.getItem(key) ?? 'null') }
      catch { storageNotice.value = '無法讀取位置，已回到起點。' }
    }
    const spawn = typeof route.query.spawn === 'string' ? route.query.spawn : undefined
    const remembered = (saved as { room?: unknown } | null)?.room
    const requested = route.query.room
    const bullpen = requested === 'pitcher-mound' && (spawn === 'in-game-west' || spawn === 'in-game-east')
    const room = isInterior(requested) && (bullpen || !spawn || spawn === 'return' || (requested === 'clubhouse' && spawn === 'smoking-door')) ? requested
      : requested === undefined && !spawn && isInterior(remembered) && savedRoomPose(remembered, saved, account) ? remembered : undefined
    inside.value = room
    hud.value = undefined
    nearby.value = undefined
    guideNearby.value = undefined
    crewNotice.value = ''
    return {
      account, saved, spawn, room, admin:admin.value, use: useStation,
      throwingHand: user.value?.avatar?.throws === 'L' ? 'l' : 'r',
      paceChanged(value) { jogging.value = value },
      hud(value) { hud.value = value },
      guide(guide) { if (guideNearby.value?.key !== guide?.key) guideNearby.value=guide },
      crewFailed() { crewNotice.value='隊員暫時無法載入，仍可使用設施' },
      async meet(guide) {
        if (entering.value || facility.value || pending.value || route.query.view!=='walk' ||
          user.value?.id!==account || room!==inside.value) return
        if (room==='team-office') {
          const desk=stationsFor(room,admin.value).find(s=>s.key===guide.desk)
          if (desk) await useStation(desk)
          return
        }
        entering.value=true
        try {
          await router.push({query:{...route.query,object:(room??'campus')+'/'+guide.key,
            player:undefined,game:undefined,spawn:undefined},state:{ballparkOverlay:walkUrl()}})
        } finally { entering.value=false }
      },
      near(station) {
        if (station?.key !== nearby.value?.key || station?.locker !== nearby.value?.locker) nearby.value = station
      },
      save(value) {
        if (user.value?.id !== account) return
        try {
          localStorage.setItem(key, JSON.stringify(value))
          delete memory.value[key]
          storageNotice.value = ''
        } catch {
          memory.value[key] = value
          storageNotice.value = '此裝置無法儲存位置，重新整理後將回到起點。'
        }
      },
      ask(door) {
        if (user.value?.id === account && !facility.value && !pending.value && route.query.view === 'walk') {
          pending.value = door
        }
      }
    }
  }

  function walkUrl() {
    const room = inside.value ?? 'campus'
    return router.resolve({ path: '/ballpark/play-3d', query: { view:'walk', room, team:team.value || undefined, year:year.value } }).fullPath
  }
  provide('ballpark-walk-url',computed(()=>route.query.view==='walk'?walkUrl():''))
  function rememberWalk() {
    if (route.query.view === 'walk') remember(walkUrl(), roomName.value || '三維廣場')
  }

  async function enter() {
    const door = pending.value
    if (!door || entering.value) return
    entering.value = true
    try {
      if (door.id !== 'practice' && isInterior(door.room)) {
        await router.replace({ query: { view:'walk', room:door.room, team:route.query.team, year:route.query.year, spawn:'return' } })
        return
      }
      await router.push({
        query: { ...route.query, object: door.object, spawn: undefined, player: undefined, game: undefined,
          mode:door.id==='game'?'replay':undefined, date:undefined },
        state: { ballparkOverlay: walkUrl() }
      })
    } finally {
      entering.value = false
      pending.value = undefined
    }
  }

  function quickReplay(lane: 'game' | 'west' | 'east') {
    const stadium = lane === 'game'
    return router.push({ path:'/ballpark/play-3d', query:{
      view:'walk', room:stadium ? 'campus' : 'pitcher-mound',
      team:team.value || undefined, year:year.value,
      spawn:stadium ? 'game' : 'in-game-' + lane,
      object:stadium ? 'game-center/replay-screen' : 'pitcher-mound/in-game-' + lane,
      mode:stadium ? 'replay' : undefined
    } })
  }

  function leave() {
    const origin = window.history.state.ballparkOverlay
    if (origin && origin === walkUrl()) router.back()
    else void router.replace({ path: '/ballpark/play-3d',
      query: { ...route.query, object: undefined, player: undefined, game: undefined, spawn: undefined, mode: undefined, date: undefined },
      state: { ballparkOverlay: null } })
  }

  return { pending, entering, jogging, hud, storageNotice, facility, team, session, enter, leave, quickReplay, rememberWalk,
    directory, retryRoster, rosterLoading, crewNotice,
    inside, roomName, stationName, roster, rosterStatus, exitRoom, goOutside, admin, year }
}
