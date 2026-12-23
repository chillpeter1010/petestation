<template>
  <div class="tools">
    <p v-if="office && !team && !adminFrame">選擇球隊後即可前往該隊的工作區。</p>
    <p v-if="office && !adminFrame">球隊主頁使用 2026 賽季。{{ id === 'gm-contracts' ? '目前合約資料請從薪資區查看。' : '' }}</p>
    <p v-if="id === 'catcher-calling'">依捕手在場時的球次回測。投手及比賽情境也會影響結果，無法由此判斷實際叫球者。</p>
    <p v-if="id === 'lab-directory'">選擇研究領域。資料年度與適用範圍以各工具頁為準。</p>
    <p v-if="id === 'comparison-calculator'">假想球路只供試算。模型實驗沿用母站權限。</p>
    <p v-if="id === 'cross-domain-directory'">守備研究目前以捕手為主。決策研究頁包含規劃中項目。</p>
    <nav aria-label="主站工具">
      <BallparkToolLink v-for="item in links" :key="item.path" :to="item.path" no-prefetch @click="emit('classic')">
        {{ item.label }} <span aria-hidden="true">↗</span>
      </BallparkToolLink>
    </nav>
    <p v-if="id === 'battery-sequence'">主站配球頁需重新選人。下方可直接查看指定投捕搭配。</p>
  </div>
</template>

<script setup lang="ts">
import type { Facility } from './runtime/plaza/interiorPlan'
const props = defineProps<{ door: Facility; team: string; year: number; admin: boolean }>()
const emit = defineEmits<{ classic: [] }>()
const id = computed(() => props.door.object.split('/')[1])
const office = computed(() => props.door.room === 'team-office')
const adminFrame = computed(() => id.value === 'admin-frame')
type Choice = [label:string, path:string]
const tools: Record<string, Choice[]> = {
  'lab-directory': [
    ['投手研究','/lab?area=pitcher'],['打者研究','/lab?area=batter'],
    ['守備研究','/lab?area=fielder'],['投捕研究','/lab?area=pair']
  ],
  'stuff-location': [
    ['球質 Stuff+','/lab/stuff'],['落點 Location+','/lab/location'],
    ['綜合球質 Pitching+','/lab/pitching'],['投手標籤','/lab/tags']
  ],
  'stamina-performance': [
    ['體能研究','/lab/stamina'],['狀態監測','/lab/performance-state'],
    ['先發疲勞','/rotation/fatigue-lab'],['後援疲勞','/rotation/reliever-fatigue-lab']
  ],
  'comparison-calculator': [
    ['球路計算機','/lab/stuff-calculator'],['投手比較','/comparison/personal'],
    ['打者比較','/batters/comparison'],['投手回歸','/lab/pitcher-metrics'],['投手模型實驗','/lab/pitcher-ml']
  ],
  'cross-domain-directory': [
    ['比賽情境與槓桿','/lab/leverage'],['決策研究規劃','/lab/decision-support'],['打擊研究','/batters/lab'],
    ['捕手研究','/fielders/catchers/lab'],['投捕配球','/fielders/catchers/sequence'],
    ['捕手榜','/fielders/catchers/leaderboard?view=catchers'],['投捕搭配','/fielders/catchers/leaderboard?view=pairs'],
    ['配球回測','/fielders/catchers/leaderboard?view=calling']
  ],
  'coach-rotation': [['先發輪值','/rotation/starter'],['先發疲勞','/rotation/fatigue-lab']],
  'coach-lineup': [['打線情境','/batters/comparison/lineup']],
  'coach-bullpen': [['牛棚調度','/rotation/reliever'],['後援疲勞','/rotation/reliever-fatigue-lab']],
  'coach-workspace': [['投手調度','/rotation'],['打線比較','/batters/comparison/team']],
  'pitcher-directory': [['投手目錄','/pitchers'],['投手排行','/leaderboards']],
  'pitch-analysis': [['球路旋轉','/pitch-spin-breakdown'],['先發球質','/starter-stuff'],['選球紀律','/starter-discipline'],['落點','/lab/location']],
  'pitcher-comparison': [['投手比較','/comparison/personal'],['區間比較','/comparison/period'],['相似投手','/pitcher-similarity'],['假想球路','/pitcher-similarity-manual']],
  'pitcher-tools': [['先發工具','/rotation/starter'],['後援工具','/rotation/reliever'],['先發疲勞','/rotation/fatigue-lab'],['後援疲勞','/rotation/reliever-fatigue-lab'],['球質研究','/lab/stuff'],['球路計算機','/lab/stuff-calculator']],
  'batter-directory': [['打者目錄','/batters'],['打者排行','/batters/leaderboard']],
  'batter-analysis': [['擊球追蹤','/batters/lab/batted-ball'],['揮棒軌跡','/batters/lab/swing-path'],['揮棒時機','/batters/lab/swing-timing']],
  'batter-comparison': [['比較總覽','/batters/comparison'],['區間','/batters/comparison/period'],['球隊','/batters/comparison/team'],['打線','/batters/comparison/lineup'],['相似打者','/batters/lab/similarity']],
  'batter-lab': [['打擊研究','/batters/lab'],['擊球追蹤','/batters/lab/batted-ball'],['球質攻擊','/batters/lab/stuff-attack'],['揮棒軌跡','/batters/lab/swing-path'],['揮棒時機','/batters/lab/swing-timing'],['視覺','/batters/lab/vision'],['情蒐','/batters/lab/scouting'],['標籤','/batters/lab/tags'],['分群','/batters/lab/gmm'],['回歸','/batters/lab/regression'],['模型研究','/batters/lab/ml']],
  'catcher-locker': [['捕手目錄','/fielders/catchers'],['守備總覽','/fielders']],
  'battery-sequence': [['完整配球分析','/fielders/catchers/sequence']]
}
const sections: Record<string, Choice[]> = {
  'coach-rotation': [['球隊輪值','rotation'],['先發紀錄','outings']],
  'coach-lineup': [['球隊打線','lineups'],['打擊分析','hitting']],
  'coach-bullpen': [['球隊牛棚','bullpen']],
  'coach-workspace': [['球隊主頁',''],['球路組合','impact'],['球員名單','roster']],
  'gm-workspace': [['球隊主頁',''],['球員名單','roster'],['隊內排行','leaders']],
  'gm-trades': [['交易紀錄','transactions']], 'gm-payroll': [['薪資總覽','payroll']],
  'gm-contracts': [['查看薪資區','payroll']]
}
const links = computed(() => {
  const rows: Choice[] = []
  if (office.value && props.team) for (const [name,hash] of sections[id.value] || []) {
    rows.push([name, '/teams/' + props.team + (hash ? '#' + hash : '')])
  }
  if (adminFrame.value && props.admin) rows.push(['專案與更新','/admin/updates'])
  const views: Record<string,Choice> = {
    'catcher-board':['捕手榜','catchers'], 'battery-board':['投捕搭配榜','pairs'], 'catcher-calling':['配球回測','calling']
  }
  const view = views[id.value]
  if (view) rows.push([view[0], '/fielders/catchers/leaderboard?view=' + view[1] + '&year=' + props.year])
  return rows.concat(tools[id.value] || []).map(([label,path]) => {
    const [route,search]=path.split('?')
    const query=new URLSearchParams(search)
    if (['/lab/stuff','/lab/pitcher-metrics','/fielders/catchers/lab','/fielders/catchers/leaderboard',
      '/leaderboards','/batters/lab/swing-timing','/batters/lab/regression'].includes(route)) query.set('year',String(props.year))
    if (props.team && ['/leaderboards','/batters/lab/regression'].includes(route)) query.set('team',props.team)
    return {label,path:query.size ? route+'?'+query : route}
  })
})
</script>

<style scoped>
nav { display:flex; flex-wrap:wrap; gap:10px; }
a { display:flex; align-items:center; gap:20px; padding:12px 16px; background:#0a1013; border:1px solid #587071; border-radius:8px; text-decoration:none; color:white; font-weight:700; }
a:hover, a:focus-visible { border-color:#edbd72; }
span { color:#edbd72; }
.tools { margin-block:16px; }
</style>
