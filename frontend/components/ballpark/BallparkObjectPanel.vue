<template>
  <div class="object-panel">
    <p v-if="object.message">{{ object.message }}</p>
    <div v-if="!['dialogue','unavailable'].includes(object.kind)" class="toolbar">
      <label>Season<select :value="year" @change="setYear(Number(($event.target as HTMLSelectElement).value))"><option v-for="value in years" :key="value" :value="value">{{ value }}</option></select></label>
      <span v-if="indoorVideo">MLB · {{ library ? '搜尋本季影片' : '本季推薦' }}</span>
      <span v-else>{{ team || 'MLB' }} · {{ object.id }}</span>
    </div>

    <template v-if="object.kind==='dialogue'">
      <p><strong>{{ object.label }}</strong> · fictional guide</p>
      <p>{{ dialogue }}</p>
      <div class="actions"><button type="button" @click="answer='features'">What can I do here?</button><button type="button" @click="answer='players'">About the players</button><button type="button" @click="answer='travel'">Travel directions</button></div>
      <p v-if="answer==='features'">Use the room’s object menu or walk to an interaction marker and press E / Enter. R works near room exits; C opens the Clubhouse courtyard door.</p>
      <p v-if="answer==='players'">I am a generic guide, not an official player. Real team NPCs, personal stories and activity animations are planned for F4 and later motion work.</p>
      <p v-if="answer==='travel'">Choose a destination below; the viewing team stays selected.</p>
      <nav class="actions" aria-label="Dialogue fast travel"><button v-for="(label,id) in ROOM_LABELS" :key="id" type="button" @click="emit('travel', id)">{{ label }}</button></nav>
    </template>

    <LazyBallparkGamePanel v-else-if="object.kind==='games'" :year="year" :team="team" :initial-mode="object.id.endsWith('replay-screen')?'replay':undefined" @pitch="openPitch" @classic="emit('classic')" />

    <template v-else-if="['roster','pitcher','batter','in-game'].includes(object.kind)">
      <label>Search players<input v-model="search" type="search" placeholder="Player name"></label>
      <p v-if="missingPlayer && !selectedId" role="status">該年度或球隊的名單已變更，請重新選擇球員。</p>
      <p v-if="loading" role="status">Loading player directory…</p>
      <p v-if="error" role="alert">{{ error }} <button type="button" @click="loadPlayers">Retry</button></p>
      <p v-if="roster">Official active roster: <strong>{{ roster.freshness }}</strong> · retrieved {{ roster.retrieved_at || 'unavailable' }}<span v-if="roster.source_as_of"> · source {{ roster.source_as_of }}</span></p>
      <p v-if="!loading && !error && !players.length">No players available for this selection. No season-participant roster is substituted.</p>
      <label v-if="players.length">Player<select :value="selectedId || ''" @change="selectPlayer(Number(($event.target as HTMLSelectElement).value))"><option value="">Select player</option><option v-for="p in filteredPlayers" :key="p.id" :value="p.id">{{ p.name }} · {{ p.role }}</option></select></label>
      <div v-if="object.kind==='roster'" class="players"><button v-for="p in filteredPlayers" :key="p.id" type="button" @click="selectPlayer(p.id)">{{ p.name }} · {{ p.role }}</button></div>
      <template v-if="selectedPlayer && !loading && !error">
        <p>{{ selectedPlayer.name }} · {{ selectedPlayer.role }}</p>
        <LazyPitcherInGameTab v-if="object.kind==='in-game'" :key="`${year}:${team}:${selectedId}`" :year="year" :pitcher-id="selectedPlayer.id" :pitcher-name="selectedPlayer.name" :initial-game-pk="initialGame" @select-game="selectOuting" />
        <BallparkToolLink v-else :to="personalLink" @click="emit('classic')">Open {{ selectedPlayer.name }} in Classic UI</BallparkToolLink>
        <template v-if="indoor && object.kind !== 'in-game'">
          <nav class="actions" v-if="selectedPlayer.pitcher">
            <BallparkToolLink v-for="item in pitcherTabs" :key="item.tab" no-prefetch
              :to="{ path:'/pitcher-personal', query:{year, team:team || undefined, pitcher_id:selectedPlayer.id, tab:item.tab} }"
              @click="emit('classic')">{{ item.label }}</BallparkToolLink>
          </nav>
          <nav v-else class="actions">
            <BallparkToolLink :to="{ path:'/batter-personal',query:{year, team:team || undefined, batter_id:selectedPlayer.id, tab:'period-report'} }" @click="emit('classic')">區間報告</BallparkToolLink>
            <BallparkToolLink v-if="year===2026" :to="{ path:'/batters/lab/scouting', query:{batter_id:selectedPlayer.id} }" @click="emit('classic')">打者情蒐</BallparkToolLink>
          </nav>
          <details v-if="selectedPlayer.catcher" :key="selectedPlayer.id">
            <summary>捕手研究與投捕搭配</summary>
            <IndoorBattery :year="year" :player="selectedPlayer.id" />
          </details>
        </template>
      </template>
    </template>

    <template v-else-if="object.kind==='videos'">
      <form v-if="library" class="actions" @submit.prevent="loadVideos(search.trim())">
        <label>搜尋影片<input type="search" v-model="search" minlength="2" maxlength="120" placeholder="球員、球隊或球種"></label>
        <button type="submit" :disabled="search.trim().length < 2">搜尋</button>
        <button type="button" @click="search=''; loadVideos()">回到推薦</button>
      </form>
      <p v-if="loading" role="status">正在載入影片…</p>
      <p v-else-if="error" role="alert">{{ error }} <button type="button" @click="loadVideos(videoQuery)">重試</button></p>
      <p v-else-if="!videos.length" role="status">{{ videoQuery ? '找不到符合條件的影片。' : '這個年度暫無推薦影片。' }}</p>
      <p v-else-if="videoQuery" role="status">「{{ videoQuery }}」的搜尋結果</p>
      <div v-if="videos.length" class="players">
        <button v-for="video in videos" :key="video.play_id" type="button" @click="playVideo(video, $event)">
          {{ video.game_date }} · {{ video.away_team }} @ {{ video.home_team }} · {{ video.batter_name }} / {{ video.pitcher_name }}
        </button>
      </div>
      <p v-if="invalidVideo" role="alert">影片來源無法使用，請選擇其他片段。</p>
    </template>

    <p v-if="object.kind==='links'">Choose an existing Classic tool below. Full in-room business panels are delivered in Section F.</p>
    <nav v-if="!indoorVideo && object.kind!=='games'" class="actions" aria-label="Classic equivalents"><BallparkToolLink v-for="item in object.links" :key="item.path" :to="classicLink(item.path)" @click="emit('classic')">{{ item.label }} ↗</BallparkToolLink></nav>
    <section v-if="videoUrl" class="pitch-video" aria-label="Selected pitch video">
      <header><strong>{{ videoLabel }}</strong><button ref="closeVideoButton" type="button" @click="closeVideo">{{ indoorVideo ? '關閉影片' : 'Close video' }}</button></header>
      <PitchVideoPlayer v-if="indoorVideo" :key="videoUrl" :url="videoUrl" autoplay />
      <iframe v-else :src="videoUrl" title="Selected game / pitch video" allowfullscreen />
    </section>
    <nav v-if="indoorVideo" class="actions" aria-label="主站影片">
      <BallparkToolLink to="/" no-prefetch @click="emit('classic')">首頁推薦影片 ↗</BallparkToolLink>
    </nav>
  </div>
</template>

<script setup lang="ts">
import type { HomeVideoRecommendation } from '~/types/api'
import IndoorBattery from './IndoorBattery.vue'
import { inGamePitchVideoUrl } from '~/utils/pitcherInGame'
import { ROOM_LABELS, positiveId, type Interaction, type Room } from './runtime/interactionCatalog'
type Player={id:number;name:string;role:string;pitcher:boolean;catcher?:boolean}
type Roster={freshness:'fresh'|'stale'|'unavailable';retrieved_at:string|null;source_as_of:string|null;players:{player_id:number;name:string;position_type:string|null;position_name:string|null;position_code?:string|null}[]}
const props=defineProps<{object:Interaction;team:string;indoor?:boolean}>()
const PitchVideoPlayer = defineAsyncComponent(() => import('~/components/charts/PitchVideoPlayer.vue'))
const indoorVideo = computed(() => props.indoor && props.object.kind === 'videos')
const library = computed(() => indoorVideo.value && props.object.id === 'video-game-room/video-library')
const pitcherTabs = [{tab:'overview',label:'主頁'},{tab:'movement',label:'球質'},{tab:'outing',label:'登板報告'},
  {tab:'scouting',label:'情蒐'},{tab:'sequence',label:'配球'},{tab:'stamina',label:'體能'},
  {tab:'discipline',label:'選球'},{tab:'in-game',label:'In game'}]
const emit=defineEmits<{classic:[];travel:[room:Room]}>()
const api=useApi(),route=useRoute(),router=useRouter(),config=useRuntimeConfig()
const years=[2026,2025,2024,2023,2022,2021]
const year=computed(()=>years.includes(Number(route.query.year))?Number(route.query.year):2026)
const selectedId=computed(()=>positiveId(route.query.player)),initialGame=computed(()=>positiveId(route.query.game))
const players=ref<Player[]>([]),roster=ref<Roster|null>(null),search=ref(''),loading=ref(false),error=ref('')
const videos=ref<HomeVideoRecommendation[]>([]),videoUrl=ref(''),videoLabel=ref(''),answer=ref('')
const selectedPlayer=computed(()=>players.value.find(p=>p.id===selectedId.value))
const missingPlayer=ref(false)
const filteredPlayers=computed(()=>players.value.filter(p=>p.id===selectedId.value || p.name.toLocaleLowerCase().includes(search.value.toLocaleLowerCase())))
const personalLink=computed(()=>({path:selectedPlayer.value?.pitcher?'/pitcher-personal':'/batter-personal',query:{year:year.value,team:props.team||undefined,...(selectedPlayer.value?.pitcher?{pitcher_id:selectedId.value,role:['SP','RP'].includes(selectedPlayer.value.role)?selectedPlayer.value.role:undefined,tab:props.indoor && props.object.kind==='roster'?'overview':'movement'}:{batter_id:selectedId.value})}}))
const dialogue=computed(()=>props.object.room==='clubhouse-smoking-area'?'Welcome to the courtyard. This is a quiet chat area; real player appearances and smoking animations are reserved for later.':`Welcome to ${ROOM_LABELS[props.object.room]}. I can explain this room or help you travel.`)
let request=0
let rosterRequest:AbortController|undefined
function query(values:Record<string,string|number|undefined>){return router.replace({query:{...route.query,...values},state:{ballparkOverlay:window.history.state.ballparkOverlay}})}
function setYear(value:number){void query({year:value,player:undefined,game:undefined,date:undefined})}
function selectPlayer(id:number){videoUrl.value='';void query({player:id||undefined,game:undefined})}
function selectOuting(id:number){void query({game:id})}
function classicLink(path:string){
  if (props.object.kind === 'in-game' && path === '/pitcher-personal') {
    return { path, query: { year: year.value, team: props.team || undefined, tab: 'in-game',
      bullpen: props.object.id.endsWith('in-game-west') ? 'west' : 'east',
      pitcher_id: selectedPlayer.value?.id, game_pk: selectedPlayer.value ? initialGame.value : undefined } }
  }
  if(path==='/pitcher-personal' && selectedPlayer.value?.pitcher)return {...personalLink.value,query:{...personalLink.value.query,tab:props.object.kind==='in-game'?'in-game':'movement',game_pk:initialGame.value}}
  return {path:path==='/teams'?(props.team?`/teams/${props.team}`:'/teams'):path,query:path==='/'||path==='/admin/updates'?{}:{year:year.value,team:props.team||undefined}}
}
function safeVideo(value:string){try{const url=new URL(value);return url.protocol==='https:' && (url.hostname==='baseballsavant.mlb.com'||url.hostname.endsWith('.mlb.com'))?url.href:''}catch{return ''}}
function openPitch(row:Record<string,unknown>){videoUrl.value=safeVideo(inGamePitchVideoUrl(row));videoLabel.value=`${row.pitch_name || 'Pitch'} · Game ${row.game_pk || initialGame.value || '—'} · PA ${row.at_bat_number ?? '—'} · Pitch ${row.pitch_number ?? '—'}`}
async function loadPlayers(){
  rosterRequest?.abort();rosterRequest=new AbortController()
  missingPlayer.value=false
  const current=++request;players.value=[];roster.value=null;loading.value=true;error.value='';videoUrl.value=''
  try{
    if(props.object.kind==='roster' || props.object.kind==='in-game'){
      if(!props.team){error.value='Choose a viewing team to load its official active roster.';return}
      const result=await $fetch<Roster>(`${config.public.apiBase}/teams/${props.team}/active-roster`,{signal:rosterRequest.signal,query:{year:year.value},credentials:'include'})
      if(current!==request)return
      roster.value=result
      players.value=roster.value?.freshness==='unavailable'?[]:result.players.filter(p=>props.object.kind!=='in-game'||p.position_type==='Pitcher').map(p=>({id:p.player_id,name:p.name,role:p.position_name||'Player',pitcher:p.position_type==='Pitcher',
        catcher:p.position_code==='2'||p.position_name==='Catcher'}))
    }else if(props.object.kind==='pitcher'){
      const groups=await Promise.all([api.pitchers({year:year.value,role:'SP'}),api.pitchers({year:year.value,role:'RP'})])
      if(current!==request)return
      players.value=Array.from(new Map(groups.flat().filter(p=>!props.team || p.team===props.team).map(p=>[p.value,{id:p.value,name:p.name,role:p.role,pitcher:true}])).values())
    }else{
      const result=await api.batters({year:year.value,team:props.team||'All'})
      if(current!==request)return
      players.value=result.map(p=>({id:p.value,name:p.name,role:'Batter',pitcher:false}))
    }
    // Keep manual selection. Never manufacture a pitcher/outing if no official roster is available.
    if(selectedId.value && !players.value.some(p=>p.id===selectedId.value)) {
      missingPlayer.value=!!props.indoor
      await query({player:undefined,game:undefined})
    }
  }catch(e){if(current===request)error.value=e instanceof Error?e.message:'Player directory unavailable. Sign in again if your session expired.'}
  finally{if(current===request)loading.value=false}
}
const videoQuery = ref(''), invalidVideo = ref(false)
const closeVideoButton = ref<HTMLButtonElement>()
let sourceButton: HTMLElement | null = null
let videoRequest: AbortController | undefined
async function loadVideos(term = '') {
  const current = ++request
  videoRequest?.abort()
  videoRequest = new AbortController()
  const { signal } = videoRequest
  videoQuery.value = term
  sourceButton = null
  invalidVideo.value = false
  loading.value = true
  error.value = ''
  videos.value = []
  videoUrl.value = ''
  try {
    const result = term
      ? await api.homeVideoSearch({year: year.value, query: term}, signal)
      : await api.homeRecommendations(year.value, signal)
    if (current === request) videos.value = result.videos
  } catch {
    if (current === request) error.value = '目前無法載入影片。'
  } finally {
    if (current === request) loading.value = false
  }
}
async function playVideo(video: HomeVideoRecommendation, event: MouseEvent) {
  sourceButton = event.currentTarget as HTMLElement
  videoUrl.value = safeVideo(video.video_url)
  invalidVideo.value = !videoUrl.value
  videoLabel.value = `${video.game_date} · ${video.batter_name} vs ${video.pitcher_name}`
  if (indoorVideo.value && videoUrl.value) {
    await nextTick()
    closeVideoButton.value?.focus()
  }
}
function closeVideo() {
  videoUrl.value = ''
  if (indoorVideo.value) sourceButton?.focus()
}
watch(()=>[props.object.id,props.team,year.value],()=>{
  videoUrl.value='';answer.value='';search.value=''
  if(['roster','pitcher','batter','in-game'].includes(props.object.kind))void loadPlayers()
  else if(props.object.kind==='videos')void loadVideos()
},{immediate:true})
onBeforeUnmount(()=>{++request;rosterRequest?.abort();videoRequest?.abort()})
</script>

<style scoped>
.object-panel{display:grid;gap:16px;min-width:0}.toolbar,.actions{display:flex;flex-wrap:wrap;gap:12px;align-items:center}.players{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px;max-height:320px;overflow:auto}label{display:grid;gap:7px}select,input,button,.actions a{min-height:44px;border:1px solid #606e75;border-radius:6px;padding:9px 12px;color:var(--color-foreground,#f6f0dd);background:var(--color-surface,#182228);font:inherit;max-width:100%}button,.actions a{cursor:pointer}a{color:#e8ac49}.pitch-video header{display:flex;justify-content:space-between;gap:12px;align-items:center}.pitch-video iframe{width:100%;height:min(65vh,650px);border:0;margin-top:12px;background:#000}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #ffb441;outline-offset:2px}
</style>
