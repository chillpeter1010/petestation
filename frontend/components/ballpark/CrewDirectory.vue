<template>
  <div class="directory">
    <p>園區隊員協助查詢球團資料。場內角色為虛構人物。</p>
    <p v-if="status" role="status">{{ status }}</p>
    <template v-if="team">
      <div class="meta">
        <span v-if="directory">
          MLB StatsAPI · {{ directory.freshness }} · 取得時間 {{ directory.retrieved || '未提供' }}
          <template v-if="directory.asOf"> · 來源日期 {{ directory.asOf }}</template>
        </span>
        <button v-if="directory?.freshness !== 'fresh' && !loading" type="button" @click="emit('retry')">重試</button>
      </div>
      <template v-if="directory?.members.length">
        <label v-if="guide.role!=='all'"><input type="checkbox" v-model="all"> 顯示全隊</label>
        <p v-if="!members.length" role="status">目前名單沒有符合位置的球員。</p>
        <label v-else>球員
          <select :value="chosen?.id || ''" @change="selectMember">
            <option disabled value="">選擇球員</option>
            <option v-for="p in members" :key="p.id" :value="p.id">{{ p.number ? '#'+p.number+' · ' : '' }}{{ p.name }}</option>
          </select>
        </label>
        <p v-if="route.query.player && !chosen" role="status">目前名單或位置沒有這位球員，請重新選擇。</p>
        <article v-if="chosen">
          <div class="number">{{ chosen.number || '—' }}</div>
          <div>
            <strong>{{ chosen.name }}</strong>
            <p>{{ team }} · {{ year }} · {{ chosen.position || '守位未提供' }} · MLBAM {{ chosen.id }}</p>
            <nav aria-label="球員資料">
              <template v-if="chosen.pitcher">
                <BallparkToolLink v-for="tab in ['overview','in-game']" :key="tab" no-prefetch
                  :to="{path:'/pitcher-personal',query:{pitcher_id:chosen.id,team,year,tab}}" @click="emit('classic')">
                  {{ tab==='overview'?'投手主頁':'In game' }} ↗
                </BallparkToolLink>
              </template>
              <BallparkToolLink v-if="eligible(chosen,'batter')" no-prefetch
                :to="{path:'/batter-personal',query:{batter_id:chosen.id,team,year}}" @click="emit('classic')">打者主頁 ↗</BallparkToolLink>
              <BallparkToolLink v-if="chosen.catcher" no-prefetch :to="{path:'/fielders/catchers/lab',query:{catcher_id:chosen.id,year}}"
                @click="emit('classic')">捕手研究 ↗</BallparkToolLink>
            </nav>
          </div>
        </article>
      </template>
      <BallparkToolLink v-if="year===2026" :to="'/teams/'+team+'#roster'" no-prefetch @click="emit('classic')">球隊名單 ↗</BallparkToolLink>
    </template>
  </div>
</template>

<script setup lang="ts">
import { eligible, type Directory, type Guide } from './runtime/plaza/crewPlan'
import { positiveId } from './runtime/interactionCatalog'
const props=defineProps<{guide:Guide;directory?:Directory;team:string;year:number;status:string;loading:boolean}>()
const emit=defineEmits<{classic:[];retry:[]}>()
const route=useRoute(),router=useRouter()
const all=ref(false)
const members=computed(()=>(props.directory?.members??[]).filter(m=>all.value||eligible(m,props.guide.role)))
const chosen=computed(()=>{
  if (route.query.player!==undefined) return members.value.find(p=>p.id===positiveId(route.query.player))
  return members.value[props.guide.slot] ?? members.value[0]
})
function selectMember(event:Event) {
  const player=(event.target as HTMLSelectElement).value
  void router.replace({query:{...route.query,player,game:undefined},state:{ballparkOverlay:window.history.state.ballparkOverlay}})
}
</script>

<style scoped>
.directory { display:grid; gap:14px; justify-items:start; overflow-wrap:anywhere }
p { margin:0; color:#d0d8d9; }
.meta, nav, label, article { display:flex; align-items:center; gap:12px; flex-wrap:wrap; max-width:100% }
.meta { color:#d7ac63; font-size:.88rem }
article { padding:18px; border-left:3px solid #eabb6f; background:#10191d; gap:22px }
strong { font-size:1.45rem }
.number { font-size:2.6rem; font-weight:800; color:#eabb6f }
nav { margin-top:12px }
a, select, button { background:#080c10; border:1px solid #53696c; border-radius:6px; color:white; padding:10px 14px; text-decoration:none; max-width:100% }
a:hover, :focus-visible { outline:2px solid #efbb71 }
</style>
