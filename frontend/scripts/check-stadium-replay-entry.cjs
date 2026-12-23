// Exercise the real gate, panel selection and replay requests with Vue's in-memory
// renderer. No WebGL, browser, credentials or live API required.
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path')
const vue=require('vue'), sfc=require('vue/compiler-sfc'), ts=require('typescript')
const root=path.resolve(__dirname,'..'), route=vue.reactive({query:{view:'walk',room:'campus',year:2026}})
const navigate=async ({query})=>{route.query=query}
const router={resolve:()=>({fullPath:'/ballpark/play-3d?view=walk&room=campus'}),replace:navigate,push:navigate}
// Synthetic pitch with a runner on second, independent of any saved account or season data.
const game={game_pk:101,game_date:'2026-09-27',away_team:'MIN',home_team:'LAA'}
const player={pitcher_id:202,name:'Test pitcher'}
const args={year:2026,gamePk:game.game_pk,pitcherId:player.pitcher_id}
const requests=[],errors=[]
const api={
  gamesList:async()=>({games:[game],latest_game_date:game.game_date}),
  gamePitching:async()=>({game,teams:[{team:'LAA',pitchers:[player]}]}),
  personalOutings:async()=>({tables:{outings:{rows:[{'Game PK':game.game_pk,Date:game.game_date}]}}}),
  gamePitcherReplay:async spec=>{
    requests.push(spec)
    return {charts:{pitch_replay:[{
      game_pk:game.game_pk,at_bat_number:83,pitch_number:1,pitcher:player.pitcher_id,
      stand:'L',p_throws:'R',description:'called_strike',bases_before:[null,42,null],
      trajectory_points:[
        {progress:0,time_seconds:0,x_ft:1,y_ft:54,z_ft:6},
        {progress:1,time_seconds:.4,x_ft:0,y_ft:1.42,z_ft:2}
      ]
    }]}}
  }
}
const scenes=[]
const bindings={...vue,useAuth:()=>({user:vue.ref(null)}),useRuntimeConfig:()=>({public:{}}),
  useBallparkReturn:()=>({}),useState:()=>vue.ref({}),useRouter:()=>router,useRoute:()=>route,
  useApi:()=>api,window:{history:{state:{}},matchMedia:()=>({matches:false}),addEventListener:()=>{},removeEventListener:()=>{}},document:{addEventListener:()=>{},removeEventListener:()=>{}},cancelAnimationFrame:()=>{}}
const cache=new Map(), ignore={default:()=>null}
let rejectHeader=false
const headerFailure=new SyntaxError("Unexpected token ':'")
const headerReports=[]
bindings.console={...console,error:(tag,error)=>{
  if(error===headerFailure)headerReports.push(tag)
  else console.error(tag,error)
}}
function load(id,base=root){
  if(rejectHeader && id.endsWith('/StadiumHeader.vue'))throw headerFailure
  if(id==='vue')return vue
  if(id.includes('usePitchScout'))return {usePitchScout:()=>({data:vue.ref(),loading:vue.ref(false)})}
  if(id.includes('StrikeZoneScatter')||id.includes('ReplayObservation'))return ignore
  if(id.endsWith('.css')||id.endsWith('/InGameSequence.vue'))return ignore
  let file=path.resolve(base,id.replace(/^~\//,root.replaceAll('\\','/')+'/'))
  if(!path.extname(file))file+='.ts'
  if(cache.has(file))return cache.get(file)
  let src=fs.readFileSync(file,'utf8')
  if(file.endsWith('.vue')){
    const parsed=sfc.parse(src,{filename:file})
    assert.equal(parsed.errors.length,0)
    // Capture the shared scene inputs before the Three.js host, with no UI or GPU.
    const chart=file.endsWith('PitchReplayChart.vue')
    src=sfc.compileScript(parsed.descriptor,{id:'test',inlineTemplate:!chart}).content

  }
  const js=ts.transpileModule(src,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText
  const exports={}
  cache.set(file,exports)
  new Function('require','exports',...Object.keys(bindings),js)(dep=>load(dep,path.dirname(file)),exports,...Object.values(bindings))
  if(file.endsWith('PitchReplayChart.vue'))exports.default.render=function(_ctx,_cache,_props,state){
    const {defense,action}=state.spatialInput
    scenes.push({defense: defense?.players.length,call: action?.plan.call, speed:state.playbackRate,
      mode:state.playMode, runners:action?.plan.runs.length,view:state.spatialView})
    return null
  }
  return exports
}
const gate=load('composables/usePlazaSession')
const {entrances}=load('components/ballpark/runtime/plaza/plazaSession')
const plaza=fs.readFileSync(path.join(root,'components/ballpark/PlazaExperience.client.vue'),'utf8')
const entry=plaza.match(/const StadiumPanel = [\s\S]*?import\('(.+?)'\)/)?.[1]
assert.equal(entry,'./StadiumWatch.vue')
for(const file of ['PlazaExperience.client.vue','StadiumWatch.vue','BallparkGamePanel.vue','BallparkAnalysis.vue','StadiumHeader.vue','StadiumSchedule.vue','StadiumRoster.vue','useBallparkGame.ts']){
  const dir=path.join(root,'components/ballpark')
  const source=fs.readFileSync(path.join(dir,file),'utf8')
  for(const [,dep] of source.matchAll(/(?:from\s+|import\s*\(?\s*)['"](\.{1,2}\/[^'"]+)['"]/g)){
    const base=path.resolve(dir,dep)
    assert.ok(['','.ts','.vue'].some(s=>fs.existsSync(base+s)),file+' missing '+dep)
  }
}
const panel=load(entry,path.join(root,'components/ballpark')).default
const classic=load('components/ballpark/BallparkGamePanel.vue').default
const personal=load('components/pitcher-personal/PitcherInGameTab.vue').default
const noop=()=>{}, node=()=>({style:{},options:[],addEventListener:noop,removeEventListener:noop})
const renderer=vue.createRenderer({createElement:node,createText:node,createComment:node,insert:noop,
  remove:noop,setText:noop,setElementText:noop,parentNode:()=>null,nextSibling:()=>null,patchProp:noop})
async function run(){
  for(const lane of ['Gate','Gate without header','Classic','Personal']){
    const stadium=lane.startsWith('Gate')
    rejectHeader=lane==='Gate without header'
    if(stadium)route.query={view:'walk',room:'campus',year:2026}
    let session
    const app=renderer.createApp({setup(){
      if(lane==='Classic')return ()=>vue.h(classic,{initialMode:'replay',year:2026,team:''})
      if(!stadium)return ()=>vue.h(personal,{year:2026,pitcherId:args.pitcherId,pitcherName:player.name,initialGamePk:args.gamePk})
      session=gate.usePlazaSession()
      return ()=>session.facility.value?.room==='game-center'?vue.h(panel,{initialMode:'replay',year:session.year.value,team:''}):null
    }})
    app.config.errorHandler=e=>errors.push(e)
    for(const name of ['LazyBallparkToolLink','LazyPitchVideoDialog','BallparkToolLink','LazyDataTable','CheckboxDropdown','InGameMatchupCards'])app.component(name,()=>null)
    app.component('PitchReplayChart',load('components/charts/PitchReplayChart.vue').default)
    app.component('LazyGamePitcherAnalysisPanel',()=>{throw Error('Unexpected analysis module in replay')})
    app.mount(node())
    if(stadium){
      session.pending.value=entrances.find(d=>d.id==='game')
      await session.enter()
      assert.equal(route.query.mode,'replay')
      assert.equal(session.facility.value.room,'game-center')
    }
    await new Promise(setImmediate)
    if(errors.length)throw errors[0]
    assert.deepEqual(headerReports.splice(0),rejectHeader?['[Ballpark] StadiumHeader.vue']:[])
    for(const file of ['StadiumSchedule.vue','StadiumRoster.vue']){
      assert.ok(!cache.has(path.join(root,'components/ballpark',file)),file+' loaded before opening drawer')
    }
    assert.deepEqual(requests.splice(0),[args])
    assert.deepEqual(scenes.splice(0).at(-1),{defense:8,call:'好球',speed:1,mode:'pa',runners:1,view:'catcher'})
    app.unmount()
    console.log(lane+' -> replay OK')
  }
}
run().catch(e=>{console.error(e);process.exitCode=1})
