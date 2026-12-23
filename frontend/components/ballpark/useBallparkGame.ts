import {type createStadium,gameOrder,stadiumKey,type StadiumDetail as Detail,type StadiumGame as Game} from '../charts/replay3d/stadium'
import { contextId,gameDate,gameFitsScope } from '~/utils/gameCenterContext'

export type Mode='box'|'location'|'sequence'|'movement'|'replay'
export function useBallparkGame(props: {year:number;team:string;initialMode?:string}, park: ReturnType<typeof createStadium> | null) {
  const bridge=ref<HTMLElement>()
  if(park)provide(stadiumKey,park)
  const api=useApi(), route=useRoute(),router=useRouter()
  const modes:Mode[]=['box','location','sequence','movement','replay']
  const date=ref(gameDate(route.query.date,props.year)),notice=ref('')
  const games=ref<Game[]>([]), detail=ref<Detail|null>(null),loading=ref(false),error=ref('')
  const gameId=computed(()=>contextId(route.query.game)),pitcherId=computed(()=>contextId(route.query.player))
  const mode=computed<Mode>(()=>modes.includes(route.query.mode as Mode)?route.query.mode as Mode:props.initialMode==='replay'?'replay':'box')
  const pitchers=computed(()=>detail.value?.teams.flatMap(t=>t.pitchers.map(p=>({...p,team:t.team})))||[])
  const selectedPitcher=computed(()=>pitchers.value.find(p=>p.pitcher_id===pitcherId.value))
  const gameLink=computed(()=>{
    const game=games.value.find(g=>g.game_pk===gameId.value)
    return {path:'/games/today',query:{year:props.year,team:props.team||undefined,
      date:game?.game_date||gameDate(date.value,props.year)||undefined,tab:mode.value,
      game_pk:game?.game_pk,pitcher_id:selectedPitcher.value?.pitcher_id}}
  })
  let version=0, listVersion=0
  let listRequest:AbortController|undefined, detailRequest:AbortController|undefined
  function query(values:Record<string,string|number|undefined>){return router.replace({query:{...route.query,...values},state:{ballparkOverlay:window.history.state.ballparkOverlay}})}
  function setMode(value:Mode){park?.close();void query({mode:value})}
  function dismiss(event:KeyboardEvent){
    if(!park || (!park.drawer && mode.value==='replay'))return
    event.stopPropagation()
    event.preventDefault()
    if(park.drawer)park.close()
    else setMode('replay')
  }
  function outside(event:PointerEvent){
    if(!park?.drawer || !(event.target instanceof Element))return
    if(!event.target.closest('.park-sheet,.park-top,.replay-controls,.park-rail,.park-stats,.park-dock,.scoreline'))park.close()
  }
  // Browsing the schedule must not unmount the current replay or change its URL.
  const browse=ref<{year:number;team:string;date:string;games:Game[];loading:boolean;error:string}>()
  let preview:AbortController|undefined
  async function scope(year:number,team:string,nextDate:string){
    preview?.abort()
    const {signal}=preview=new AbortController()
    const state=browse.value=reactive({year,team,date:gameDate(nextDate,year),games:[] as Game[],loading:true,error:''})
    try{
      const result=await fetchSchedule(year,team,state.date,signal)
      if(!signal.aborted)Object.assign(state,result)
    }catch{if(!signal.aborted)state.error='無法讀取賽程，請重試。'}
    finally{state.loading=false}
  }
  async function fetchSchedule(year:number,team:string,date:string,signal:AbortSignal){
    const load=()=>api.gamesList({year,date:date||undefined,team:team||undefined,limit:120},signal)
    let result=await load()
    if(!date && result.latest_game_date && !signal.aborted){
      date=String(result.latest_game_date)
      result=await load()
    }
    const games=((result.games||[]) as Game[]).filter(game=>gameFitsScope(game,{year,date,team}))
    return {games,date}
  }
  function selectPlayer(id:number,pa?:number,pitch?:number){
    if(!park || !gameId.value)return
    notice.value=''
    park.target=pa?{game:gameId.value,pitcher:id,pa,pitch}:null
    park.close()
    void query({player:id,mode:'replay'})
  }
  if(park)park.advance=(id,pa,resume)=>{
    if(!gameId.value || !park.order.some(p=>p.pitcher_id===id && p.at_bat_number===pa))return
    selectPlayer(id,pa)
    park.target={game:gameId.value,pitcher:id,pa,resume}
  }
  function setPitcher(value:number){void query({player:value||undefined})}
  function chooseGame(value:number){
    const list=browse.value
    if(park){park.close();park.target=null;notice.value=''}
    if(park && value===gameId.value){if(!selectedPitcher.value)void loadDetail();return}
    if(list){
      if(!list.games.some(g=>g.game_pk===value))return
      if(list.team!==props.team || list.year!==props.year){
        void query({year:list.year,team:list.team,game:value,player:undefined,date:list.date,mode:'replay'})
        return
      }
      games.value=list.games
      date.value=list.date
    }
    void query({mode:park?'replay':mode.value,game:value||undefined,player:undefined,date:games.value.find(g=>g.game_pk===value)?.game_date.slice(0,10)||undefined})
  }
  async function loadGames(){
    listRequest?.abort()
    detailRequest?.abort()
    const {signal}=listRequest=new AbortController()
    notice.value=''
    date.value=gameDate(date.value,props.year)
    const current=++listVersion, detailAtStart=++version; loading.value=true;error.value='';games.value=[];detail.value=null
    try{
      if(!date.value && gameId.value) {
        const record=await api.gamePitching({year:props.year,gamePk:gameId.value},signal).catch(()=>null)
        if(current!==listVersion)return
        const game=record?.game as Game|undefined
        if(game && game.game_pk===gameId.value && gameFitsScope(game,{year:props.year,date:'',team:props.team})) date.value=game.game_date.slice(0,10)
      }
      const result=await fetchSchedule(props.year,props.team,date.value,signal)
      if(current!==listVersion)return
      games.value=result.games
      date.value=result.date
      const next=games.value.some(g=>g.game_pk===gameId.value)?gameId.value:games.value[0]?.game_pk
      if(gameId.value && next!==gameId.value) notice.value='指定場次不在目前的日期與球隊範圍，請重新選擇。'
      if(next!==gameId.value)await query({game:next,player:undefined,date:date.value||undefined})
      else if(next){if(park && route.query.date!==date.value)await query({date:date.value});if(current===listVersion)await loadDetail()}
    }catch(e){if(current===listVersion)error.value=e instanceof Error?e.message:'Game list unavailable.'}
    finally{if(current===listVersion && detailAtStart===version)loading.value=false}
  }
  async function loadDetail(){
    detailRequest?.abort()
    const {signal}=detailRequest=new AbortController()
    if(park){park.order=[];park.target=null}
    const id=gameId.value,current=++version;detail.value=null;error.value=''
    const selected=games.value.find(g=>g.game_pk===id)
    if(!id || !selected){loading.value=false;return}
    loading.value=true
    try{
      const result=await api.gamePitching({year:props.year,gamePk:id},signal)
      if(current!==version)return
      const game=result.game as Game
      if(game?.game_pk!==id || !gameFitsScope(game,{year:props.year,date:selected.game_date.slice(0,10),team:props.team})) throw new Error('場次與所選球隊或日期不符')
      detail.value=result as unknown as Detail
      if(park)park.order=gameOrder(detail.value)
      if(pitcherId.value && !selectedPitcher.value) {
        notice.value='該投手未在此場出賽，請重新選擇。'
        await query({player:undefined})
      } else if(!pitcherId.value && pitchers.value.length) await query({player:pitchers.value[0].pitcher_id})
    }catch(e){if(current===version)error.value=e instanceof Error?e.message:'Game detail unavailable.'}
    finally{if(current===version)loading.value=false}
  }
  if(park){
    let opener:HTMLElement|null=null
    // A team-scoped replay may only have one game loaded. Browse the whole
    // day without changing the active game's team or interrupting playback.
    watch([()=>park.drawer,date],([drawer,day])=>{
      if(drawer==='board' && props.team && day && !browse.value)void scope(props.year,'',day)
    })
    watch(()=>park.drawer,async drawer=>{
      if(drawer && document.activeElement instanceof HTMLElement)opener=document.activeElement
      if(drawer!=='board'){preview?.abort();browse.value=undefined}
      if(!drawer){
        await nextTick()
        if(document.activeElement===document.body){
          const target=opener?.isConnected && opener!==document.body ? opener : bridge.value?.querySelector<HTMLElement>('.park-switch')
          target?.focus({preventScroll:true})
        }
      }
    })
    watch(mode,value=>{if(value!=='replay')park.close()})
  }
  watch(gameId,()=>{void loadDetail()})
  watch(()=>[props.year,props.team],()=>{date.value=gameDate(route.query.date,props.year);void loadGames()},{immediate:true})
  onBeforeUnmount(()=>{preview?.abort();++version;++listVersion;listRequest?.abort();detailRequest?.abort()})
  return {bridge, browse, games, gameId, pitcherId, date, detail, loading, error, notice,
    mode, gameLink, selectedPitcher, pitchers, scope, chooseGame, selectPlayer, setMode,
    setPitcher, loadGames, dismiss, outside}
}
