<template>
  <main class="similarity-workbench">
    <header class="page-heading"><div><p class="eyebrow">Pitcher Lab · 球路型態研究</p><h1>Pitcher Similarity</h1><p>比較整季球路組合、使用比例及追蹤支持量。</p></div><NuxtLink class="button" :to="{path:'/lab',query:{area:'pitcher'}}">返回 Pitcher Lab</NuxtLink></header>
    <section class="panel controls" aria-label="相似投手搜尋條件">
      <label>年度<select v-model.number="w.params.year" @change="w.scopeChanged"><option v-for="year in years" :key="year">{{ year }}</option></select></label>
      <label class="player-control">查詢投手 A<select v-model.number="w.params.pitcherId" :disabled="!w.directory" @change="w.scopeChanged"><option :value="null" disabled>選擇投手</option><option v-for="p in w.directory?.players" :key="p.player_id" :value="p.player_id">{{ p.name }} · {{ p.teams.join('/') || '—' }} · {{ p.hand }} · {{ p.feature_sets?.includes(w.params.featureSet)?'可比較':'支持不足' }}</option></select></label>
      <label>特徵模式<select v-model="w.params.featureSet" @change="w.scopeChanged"><option v-for="f in w.directory?.feature_sets || fallbackFeatures" :key="f.key" :value="f.key" :disabled="!f.available">{{ f.label }}</option></select></label>
      <label>球路配對<select v-model="w.params.matchMode" @change="w.scopeChanged"><option value="shape">最佳球形配對</option><option value="named">同球種配對</option></select></label>
      <label>左右投處理<select v-model="w.params.handMode" @change="w.scopeChanged"><option value="same">只比相同投球手</option><option value="arm_side">臂側標準化 · 含跨手</option></select></label>
    </section>
    <nav class="tab-buttons" aria-label="相似研究分頁"><button :class="{active:w.params.tab==='search'}" @click="w.params.tab='search'">相似投手搜尋</button><button :class="{active:w.params.tab==='subtypes'}" @click="w.params.tab='subtypes'">球路細分類 Explorer</button><NuxtLink class="button" :to="{path:'/pitcher-similarity-manual',query:{year:w.params.year}}">手動假想球路</NuxtLink></nav>
    <details class="panel method"><summary>資料來源、門檻與計分方式</summary>
      <p>來源：本機 regular-season Statcast 預建整季摘要；轉隊合併。最低球員 120 顆核心追蹤球、球種 20 顆且追蹤率 80%；達門檻球路須涵蓋至少 80% 原始投球量。這些是暫定描述性門檻。</p>
      <p>使用同年度固定參考尺度；球形／球速／旋轉／姿態家族權重為 1／0.15／0.35／0.35。單一球種缺必要特徵，該候選整組排除。形狀與使用比例、未配對球路分別計入；未達支持量的剩餘球路仍有成本，不重新縮放到 100%。</p>
      <p>一對一配對成本：共同使用比例 × 球形距離 ＋ 0.5 × 使用比例差 × 2.75；未配對使用比例以每側 0.5 × 2.75 計入。分數為 100 × exp(−0.6 × 總距離)，是未校準的描述性轉換，沒有能力 PR 或績效熱圖。</p>
      <p>同球種模式只允許相同球種名稱配對；最佳球形模式可跨球種名稱。兩者都允許不合理的配對保留為未配對。ML Active Spin 缺可重現的既有模型，因此停用；不以官方 Active Spin 彙總替代。</p>
      <p v-for="notice in w.directory?.warnings" :key="notice">{{ notice }}</p>
      <p>資料截止 {{ w.directory?.source_through || '—' }} · 摘要 {{ w.directory?.dataset_version.slice(0,12) || '—' }} · {{ w.directory?.algorithm_version || '—' }}</p>
    </details>
    <template v-if="w.params.tab==='search'">
      <p v-if="w.pending" role="status">正在讀取年度摘要與相似投手…</p>
      <div v-else-if="w.error" class="panel error" role="alert">{{ w.error }} <button @click="w.loadScope">重試</button></div>
      <div v-else-if="w.result?.state==='unavailable'" class="panel" role="status">此模式無法比較：{{ similarityReason(w.result.reason) }}</div>
      <template v-else-if="w.result">
        <section class="panel">
          <div class="section-heading"><div><h2>{{ w.result.query_player.name }} 的相似投手</h2><p>{{ w.result.total_candidates }} 位合格候選 · 排除本人 · 點列比較，點姓名進入個人頁。</p></div><button @click="w.exportResult">匯出結果 JSON</button></div>
          <div class="controls display-controls"><label>展示隊伍<select v-model="w.params.team"><option value="All">所有隊伍</option><option v-for="team in w.teams" :key="team">{{ team }}</option></select></label><label>展示角色<select v-model="w.params.role"><option value="All">所有角色</option><option>SP</option><option>RP</option><option value="Mixed">曾先發及後援</option></select></label><label>搜尋候選<input v-model="w.params.search" maxlength="100" placeholder="姓名或隊伍" /></label><label>顯示前 N 名<select v-model.number="w.params.topN"><option v-for="n in [5,10,15,20,25,30]" :key="n">{{ n }}</option></select></label></div>
          <p>展示條件只在已載入候選中篩選，保留原排名、分數與參考尺度。符合 {{ w.visibleCandidates.length }} 位。</p>
          <SimilarityResultTable :key="w.result.result_version || ''" :table="rankTable" :max-rows="w.params.topN" :player-link="personalLink" empty-text="沒有符合展示條件的候選。" @select="w.selectCandidate($event)">
            <template #expanded="{row}"><div class="expanded"><span>未配對：A {{ (row.unmatched_query_types as string[]).join('、') || '無' }} ／ B {{ (row.unmatched_candidate_types as string[]).join('、') || '無' }}</span><button @click="w.selectCandidate(Number(row.player_id))">比較此投手</button></div></template>
          </SimilarityResultTable>
          <details><summary>排除原因與參考母體</summary><p v-for="(n,reason) in w.result.exclusions" :key="reason">{{ similarityReason(String(reason)) }}：{{ n }} 位</p><p>參考球種數 {{ w.result.reference?.reference_n ?? '—' }}；參考 ID {{ w.result.reference?.reference_id }}</p></details>
        </section>
        <p v-if="w.detailPending" role="status">載入選定投手的配對明細…</p><div v-else-if="w.detailError" class="panel error" role="alert">{{ w.detailError }} <button @click="w.loadDetail">重試</button></div>
        <section v-else-if="w.detail" class="panel comparison" aria-label="投手球路比較">
          <div class="identity-grid"><NuxtLink v-for="(p,i) in [w.detail.query_player,w.detail.candidate]" :key="p.player_id" class="identity" :to="similarityPlayerLink(p,w.params.year)"><MlbPlayerHeadshot :player-id="p.player_id" :name="p.name" :size="56" :source-width="160" decorative shape="circle" /><div><strong>{{ i===0?'A':'B' }} · {{ p.name }}</strong><span>{{ p.teams.join('/') }} · {{ p.hand }} · {{ p.pitches.toLocaleString() }} 球 · {{ p.core_n.toLocaleString() }} 核心追蹤球</span></div></NuxtLink></div>
          <div class="score-grid"><div><span>自訂相似分數</span><strong>{{ fmt(w.detail.matching.score) }}</strong></div><div><span>A 配對覆蓋</span><strong>{{ pct(w.detail.matching.query_coverage) }}</strong></div><div><span>B 配對覆蓋</span><strong>{{ pct(w.detail.matching.candidate_coverage) }}</strong></div><div><span>共同使用比例</span><strong>{{ pct(w.detail.matching.shared_mass) }}</strong></div></div>
          <p>距離成本：球形 {{ fmt(w.detail.matching.decomposition.shape,3) }} ＋ 使用比例差 {{ fmt(w.detail.matching.decomposition.usage,3) }} ＋ 未配對 {{ fmt(w.detail.matching.decomposition.unmatched,3) }} ＝ {{ fmt(w.detail.matching.distance,3) }}。未達支持門檻的來源球路：A {{ pct(w.detail.matching.unknown_query_mass) }} ／ B {{ pct(w.detail.matching.unknown_candidate_mass) }}。</p>
          <div class="detail-grid"><SimilarityPairPlot :detail="w.detail" :selected-pair="selectedPair" @select="selectedPair=$event" /><div class="pair-details"><h3>一對一配對明細</h3><p v-if="!w.detail.matching.pairs.length">此條件沒有可保留的配對；所有球路均計入未配對成本。</p><div class="pair-buttons"><button v-for="(pair,i) in w.detail.matching.pairs" :key="i" :class="{active:selectedPair===i}" @click="selectedPair=i">{{ pair.query_pitch }} → {{ pair.candidate_pitch }} · {{ fmt(pair.distance,3) }}</button></div>
            <template v-if="activePair"><h3>{{ activePair.query_pitch }} → {{ activePair.candidate_pitch }}</h3><p>A 使用 {{ pct(activePair.query_mass) }} ／ B 使用 {{ pct(activePair.candidate_mass) }}；共同 {{ pct(activePair.shared_mass) }}。差值為 B − A；環形角度採最短方向差。</p><DataTable density="research" :table="featureTable" :max-rows="12" row-key="key" /></template>
            <h3>未配對球路</h3><p>A：{{ unmatched('query') }} ／ B：{{ unmatched('candidate') }}</p><p>球種欄位的支持量可能不同；進階模式需同一組特徵完整。RPM／角度與出手姿態皆為觀測摘要，不是 ML Active Spin。</p>
          </div></div>
          <details><summary>兩位投手完整合格球路摘要</summary><DataTable density="research" :table="profileTable" :max-rows="40" row-key="identity" /></details>
        </section>
      </template>
    </template>
    <section v-else class="panel">
      <h2>球路細分類 Explorer</h2><p>以物理量描述 Slider／Curve 等球路；Gyro／Traditional 旋轉細分尚未開放。</p>
      <div class="controls"><label>細分類<select v-model="w.params.subtype"><option value="All">全部分類</option><option v-for="s in w.directory?.subtypes" :key="s.key" :value="s.key">{{ s.label }}</option></select></label><label>投球手<select v-model="w.params.subtypeHand"><option value="All">左右投</option><option value="R">右投 RHP</option><option value="L">左投 LHP</option></select></label><label>隊伍<select v-model="w.params.subtypeTeam"><option value="All">所有隊伍</option><option v-for="team in w.teams" :key="team">{{ team }}</option></select></label><label>姓名／隊伍<input v-model="w.params.subtypeSearch" maxlength="100" /></label></div>
      <p v-if="w.subtypePending" role="status">正在載入分類摘要…</p><div v-else-if="w.subtypeError" class="error" role="alert">{{ w.subtypeError }} <button @click="w.loadSubtypes">重試</button></div><template v-else-if="w.subtypes"><p>{{ w.subtypes.notice }} · 符合 {{ w.subtypes.total }} 個球員 × 球種；目前 {{ w.subtypes.total? w.params.offset+1:0 }}–{{ Math.min(w.params.offset+100,w.subtypes.total) }}。</p><DataTable density="research" :table="subtypeTable" :max-rows="100" link-column="name" headshot-column="name" :headshot-size="44" :link-to="personalLink" row-key="identity" expandable empty-text="沒有符合條件的球路。"><template #expanded="{row}"><button @click="usePlayer(Number(row.player_id))">以此投手查詢相似球員</button></template></DataTable>
        <div class="pagination"><button :disabled="w.params.offset===0" @click="w.params.offset=Math.max(0,w.params.offset-100)">上一頁</button><button :disabled="w.params.offset+100>=w.subtypes.total" @click="w.params.offset+=100">下一頁</button></div><details><summary>分類定義</summary><p v-for="(description,key) in w.subtypes.descriptions" :key="key"><strong>{{ key }}</strong>：{{ description }}</p></details></template>
    </section>
  </main>
</template>
<script setup lang="ts">
import type {useSimilarityWorkspace} from '~/composables/useSimilarityWorkspace'
import type {SimilarityPlayer} from '~/types/similarity'
import type {TablePayload} from '~/types/api'
import {similarityNumber as fmt,similarityPlayerLink,similarityReason} from '~/utils/similarity'
import SimilarityPairPlot from './SimilarityPairPlot.vue'
import SimilarityResultTable from './SimilarityResultTable.vue'
const props=defineProps<{workspace:ReturnType<typeof useSimilarityWorkspace>}>(),w=computed(()=>props.workspace)
const years=[2021,2022,2023,2024,2025,2026],fallbackFeatures=[{key:'core',label:'球形＋球速',available:true}]
const selectedPair=ref(0),pct=(n:number)=>`${fmt(n*100)}%`
watch(()=>w.value.detail,()=>selectedPair.value=0)
const activePair=computed(()=>w.value.detail?.matching.pairs[selectedPair.value])
const table=(columns:[string,string][],rows:Record<string,unknown>[]):TablePayload=>({columns:columns.map(([key,label])=>({key,label})),rows})
const personalLink=(row:Record<string,unknown>)=>similarityPlayerLink(row as unknown as SimilarityPlayer,w.value.params.year)
function usePlayer(id:number){w.value.params.candidateId=null;w.value.params.pitcherId=id;w.value.params.tab='search'}
const rankTable=computed(()=>table([['rank','原排名'],['name','投手 B'],['team','隊伍'],['hand','投球手'],['score','自訂分數'],['q_coverage','A 覆蓋 %'],['c_coverage','B 覆蓋 %'],['shared','共同使用 %'],['pitches','球數']],w.value.visibleCandidates.slice(0,w.value.params.topN).map(p=>({...p,team:p.teams.join('/'),score:Number(fmt(p.score)),q_coverage:Number(fmt(p.query_coverage*100)),c_coverage:Number(fmt(p.candidate_coverage*100)),shared:Number(fmt(p.shared_mass*100))}))))
const featureTable=computed(()=>table([['key','特徵'],['unit','單位'],['query','A'],['candidate','B'],['delta','B − A'],['scale','參考尺度'],['query_n','A 支持球'],['candidate_n','B 支持球']],(activePair.value?.features||[]).map(f=>({...f,query:fmt(f.query,2),candidate:fmt(f.candidate,2),delta:fmt(f.delta,2),scale:fmt(f.scale,2)}))))
const profileRows=computed(()=>{const d=w.value.detail;if(!d)return[];return [...d.query_profiles.map(p=>({...p,side:'A'})),...d.candidate_profiles.map(p=>({...p,side:'B'}))].map(p=>({...p,identity:p.side+p.pitch_type,usage:fmt(p.usage_pct),hb:fmt(p.hb_in,2),ivb:fmt(p.ivb_in,2),velo:fmt(p.velocity),rpm:fmt(p.rpm,0),arm:fmt(p.arm_angle),ext:fmt(p.extension,2)}))})
const profileTable=computed(()=>table([['side','投手'],['pitch_type','球種'],['subtype','物理細分類'],['pitch_count','球數'],['core_n','核心追蹤球'],['usage','使用 %'],['hb','原始 HB in'],['ivb','IVB in'],['velo','mph'],['rpm','RPM'],['arm','Arm Angle °'],['ext','Extension ft']],profileRows.value))
function unmatched(side:'query'|'candidate'){const d=w.value.detail;if(!d)return '—';return d.matching[side==='query'?'unmatched_query':'unmatched_candidate'].map(i=>d[side==='query'?'query_profiles':'candidate_profiles'][i]?.pitch_type).join('、')||'無'}
const subtypeTable=computed(()=>table([['name','投手'],['team','隊伍'],['hand','投球手'],['pitch_type','球種'],['subtype','物理細分類'],['pitch_count','球數'],['core_n','核心追蹤球'],['usage','使用 %'],['hb','HB in'],['ivb','IVB in'],['velo','mph'],['rpm','RPM']],(w.value.subtypes?.rows||[]).map(p=>({...p,identity:`${p.player_id}:${p.pitch_type}`,team:p.teams.join('/'),usage:fmt(p.usage_pct),hb:fmt(p.hb_in,2),ivb:fmt(p.ivb_in,2),velo:fmt(p.velocity),rpm:fmt(p.rpm,0)}))))
</script>
<style scoped>
.similarity-workbench{width:100%;max-width:1720px;margin:0 auto;padding:24px;box-sizing:border-box;color:#e3ecf8;min-width:0;font-size:14px;line-height:1.5}.page-heading,.section-heading{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}.page-heading{margin-bottom:18px}h1{font-size:32px;margin:3px 0}h2{font-size:21px;margin:0}h3{font-size:16px}p{color:#aabbce;margin:8px 0 14px}.eyebrow{color:#efa633;margin:0}.panel{border:1px solid #303e54;padding:18px;margin-bottom:18px;min-width:0}.controls{display:flex;gap:12px;flex-wrap:wrap;align-items:end}.controls label{display:grid;gap:5px;flex:1 1 180px;min-width:0}.controls .player-control{flex:2 1 310px}.controls select,.controls input{width:100%;box-sizing:border-box;min-width:0;background:#05080c;color:#deebfa;border:1px solid #43526a;padding:9px;font:inherit}.button,button{background:transparent;color:#dce9fa;border:1px solid #52617b;border-radius:8px;padding:9px 14px;font:inherit;text-decoration:none;cursor:pointer;display:inline-block}.button:hover,button:hover{border-color:#efa633}button:disabled{opacity:.45;cursor:default}.tab-buttons{display:flex;gap:10px;margin:18px 0}.active{background:#efa633;color:#07090b;border-color:#efa633}.method summary,details summary{cursor:pointer;color:#dce9fa}.method p{max-width:1100px}.display-controls{margin:16px 0}.expanded{display:flex;gap:16px;justify-content:space-between;align-items:center}.identity-grid,.detail-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px}.identity{display:flex;align-items:center;gap:12px;text-decoration:none;color:inherit}.identity strong,.identity span{display:block}.identity span{color:#adbed3;font-size:12px}.score-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:20px 0}.score-grid>div{border:1px solid #303e54;padding:12px}.score-grid span{font-size:12px;color:#adbed3}.score-grid strong{display:block;font-size:23px}.pair-details{min-width:0}.pair-buttons{display:flex;gap:7px;flex-wrap:wrap}.pair-buttons button{font-size:12px;padding:7px}.pagination{display:flex;justify-content:flex-end;gap:12px;margin-top:16px}.error{color:#ffb6a5}.similarity-workbench :deep(.table-scroll){max-width:100%}button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid #efa633;outline-offset:3px}@media(max-width:1000px){.detail-grid{grid-template-columns:minmax(0,1fr)}.identity-grid{gap:10px}.similarity-workbench{padding:16px}}@media(max-width:600px){.identity-grid{grid-template-columns:minmax(0,1fr)}.score-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.panel{padding:12px}}
</style>
