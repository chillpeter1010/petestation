<script setup lang="ts">
import type snapshot from '~/data/pitcherDecisionPlan.json'
import type { DecisionTimelineGame } from '~/types/decisionResearch'
import DecisionResearchTimeline from '~/components/charts/DecisionResearchTimeline.vue'

type Study = NonNullable<typeof snapshot.advantageStudy>
const props = defineProps<{ study: Study }>()
const year = ref(2024)
const metric = ref('wpa')
const exampleIndex = ref(0)
const fold = computed(() => props.study.folds.find(row => row.year === year.value))
const shadow = computed(() => props.study.shadow.find(row => row.year === year.value))
const example = computed(() => props.study.examples[exampleIndex.value])
const games = computed(() => props.study.timeline as unknown as DecisionTimelineGame[])
const num = (value: number | null | undefined, digits = 4) => value == null ? '—' : value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
const count = (value: number | null | undefined) => num(value, 0)
const value = (number: number | null | undefined) => number == null ? '—' : metric.value === 'wpa' ? `${num(100 * number)}pp` : `${num(number)}分`
const policy = (name: string) => ({ A: 'A 原風險（共同支持）', B: 'B 相對收益', C: 'C 風險＋收益', B_core: 'B僅原始特徵', Q_only: '原Q差門檻', pitch: '球數', li: 'LI', historical_behavior: '歷史調度機制' }[name] ?? name)
const kind = (name: string) => ({ action_overlap: '換投／續投overlap', observed_continue_vs_target_h: '觀測續投→目標h', observed_candidate_vs_target_hq: '實際人選→目標h×q' }[name] ?? name)
const phase = (name: string) => name === 'within_inning' ? '局中' : '局間'
</script>

<template>
  <section id="decision-advantage" class="advantage-review" aria-labelledby="advantage-heading">
    <span class="eyebrow">Slice16.9.1–16.9.8 · 前推換投增益分支</span>
    <h2 id="advantage-heading">保留A，檢查B與整合版C能否帶來換投收益</h2>
    <p>八項研究工作已交付；A基準保持原樣，B／C維持研究分支。B使用連續DR偽結果學習換投相對續投收益；C為「A風險達門檻，且B估計ΔWPA&gt;0.5pp」的固定規則。<strong>正式收益、推薦及17資格仍未通過。</strong></p>
    <div class="controls"><label>前推年度<select v-model.number="year"><option :value="2023">2023（開發）</option><option :value="2024">2024（重用診斷）</option></select></label><label>收益目標<select v-model="metric"><option value="wpa">WPA（百分點）</option><option value="re24">RE24（分）</option></select></label></div>
    <p>共同支持{{ count(fold?.n) }}點／{{ count(fold?.games) }}場；同一個前推h=e(1−e)目標及名義池q。原全邊界A提醒{{ count(shadow?.original_A_all_alerts) }}次；共同支持、同持續性與冷卻後A／B／C為{{ count(shadow?.A_alerts) }}／{{ count(shadow?.B_alerts) }}／{{ count(shadow?.C_alerts) }}次，口徑不同請分開閱讀。</p>
    <h3>同一目標與終點：策略對續投的估計差</h3>
    <div class="scroll" role="region" aria-label="A B C與比較基準同母體策略收益" tabindex="0"><table><thead><tr><th scope="col">策略</th><th scope="col">換投點</th><th scope="col">Direct</th><th scope="col">SNIPS</th><th scope="col">DR</th><th scope="col">DR配對95%範圍</th><th scope="col">政策權重ESS</th></tr></thead><tbody><tr v-for="row in fold?.values.filter(x => x.metric === metric)" :key="row.policy"><th scope="row">{{ policy(row.policy) }}</th><td>{{ count(row.change_points) }}</td><td>{{ value(row.estimates.direct) }}</td><td>{{ value(row.estimates.SNIPS) }}</td><td>{{ value(row.estimates.DR) }}</td><td>{{ row.intervals95.DR?.map(x => value(x)).join(' ～ ') }}</td><td>{{ count(row.policy_weights.ess) }}</td></tr></tbody></table></div>
    <p class="note">單一index行動後沿歷史自然調度至同半局末；不是整場照提示改寫。200次比賽×投手區間固定nuisance與B，未含完整重訓／多重比較；模型差與未測選擇偏差仍存在，不能加總重疊截點為整季收益。</p>
    <details><summary>B／C是否優於A或歷史調度？</summary><div class="scroll" role="region" aria-label="對A與歷史調度的配對收益差" tabindex="0"><table><thead><tr><th scope="col">配對比較</th><th scope="col">DR差</th><th scope="col">95%範圍</th></tr></thead><tbody><tr v-for="row in fold?.contrasts.filter(x => x.metric === metric)" :key="row.comparison"><th scope="row">{{ row.comparison }}</th><td>{{ value(row.estimates.DR) }}</td><td>{{ row.intervals95.DR?.map(x => value(x)).join(' ～ ') }}</td></tr></tbody></table></div></details>
    <h3>權重能否支持這些比較？</h3>
    <p>完整joint／觀測平衡：<strong>{{ fold?.full_joint_balance_passed ? '通過此項' : '未通過，收益保留診斷性質' }}</strong>；行動ECE {{ num(fold?.action_ece) }}。這裡使用前推機率的相容權重；16.8回溯熵校準的低SMD沒有被當作新行動機率。</p>
    <div class="scroll" role="region" aria-label="行動觀測人選三類完整平衡" tabindex="0"><table><thead><tr><th scope="col">角色／情境</th><th scope="col">檢查</th><th scope="col">最大SMD ≤0.1</th><th scope="col">觀測臂ESS ≥500</th><th scope="col">平均1後最大權重 ≤20</th><th scope="col">門檻</th></tr></thead><tbody><tr v-for="row in fold?.balance" :key="row.role + row.phase + row.kind"><th scope="row">{{ row.role }}／{{ phase(row.phase) }}</th><td>{{ kind(row.kind) }}</td><td>{{ num(row.max_smd) }}</td><td>{{ count(row.observed.ess) }}</td><td>{{ num(row.observed.normalized_max, 1) }}</td><td>{{ row.passed ? '通過此項' : '未通過' }}</td></tr></tbody></table></div>
    <details><summary>最不平衡欄位與權重敏感度</summary><div v-for="row in fold?.balance" :key="row.role + row.phase + row.kind"><h4>{{ row.role }}／{{ phase(row.phase) }}／{{ kind(row.kind) }}</h4><p>{{ row.top_fields.slice(0, 3).map(x => `${x.field}：${num(x.after)}`).join('；') }}</p></div><div v-for="row in fold?.values.filter(x => ['A', 'B', 'C'].includes(x.policy) && x.metric === metric)" :key="row.policy"><h4>{{ policy(row.policy) }}：ratio上限情境</h4><p>{{ row.caps.map(x => `cap${x.cap} DR ${value(x.DR)}`).join('；') }}</p></div><p class="note">上限會改變估計偏差／變異，未代替主估計。休息／負荷池敏感度與替代價值偏移保存在研究摘要。</p></details>
    <details><summary>B預測增益、條件分層與年度穩定性</summary><p v-for="row in fold?.prediction_comparison" :key="row.metric">{{ row.metric.toUpperCase() }}：B偽結果MSE {{ num(row.B_pseudo_mse, 6) }}／原Q {{ num(row.Q_pseudo_mse, 6) }}；配對差 {{ num(row.paired_delta.mean, 6) }}，95% {{ row.paired_delta.interval95.map(x => num(x, 6)).join(' ～ ') }}。</p><p class="note">DR偽結果可因低機率人選權重而遠超實體收益範圍。此MSE不是真實個別效果誤差，也沒有換投正確率。</p><div class="scroll" role="region" aria-label="預定分層的條件收益與支持" tabindex="0"><table><thead><tr><th scope="col">分層</th><th scope="col">N</th><th scope="col">B平均ΔWPA</th><th scope="col">DR偽結果條件均值／95% pp</th></tr></thead><tbody><tr v-for="row in fold?.groups" :key="row.stratum + row.level"><th scope="row">{{ row.stratum }}／{{ row.level }}</th><td>{{ count(row.n) }}</td><td>{{ num(100 * row.predicted_wpa) }}pp</td><td>{{ row.DR_score_wpa ? `${num(100 * row.DR_score_wpa.mean)}／${row.DR_score_wpa.interval95.map(x => num(100 * x)).join(' ～ ')}` : '支持不足，不報區間' }}</td></tr></tbody></table></div></details>
    <h3>研究燈號：狀態、相對收益與支持分開看</h3>
    <p class="note">本輪通過發布的換投條件規則{{ study.rule_review.validated_rules.length }}條。分層結果及B係數保留作診斷；C是預先固定的風險＋增益規則，沒有依2024結果挑最佳條件。</p>
    <label>2024固定案例<select v-model.number="exampleIndex"><option v-for="(row, index) in study.examples" :key="row.decision_id" :value="index">{{ row.game_pk }}／{{ row.outgoing_pitcher_id }}／{{ row.role }}</option></select></label>
    <div v-if="example" class="lights">
      <div><strong>{{ example.hgb_full_run >= example.risk_threshold ? '● 風險達門檻' : '○ 風險未達門檻' }}</strong><p>A續投失分風險 {{ num(100 * example.hgb_full_run, 1) }}%，門檻 {{ num(100 * example.risk_threshold, 1) }}%。</p></div>
      <div><strong>{{ example.B_wpa > .005 ? '● 模型增益達門檻' : '○ 模型增益未達門檻' }}</strong><p>B ΔxWPA {{ num(100 * example.B_wpa) }}pp／ΔxRE24 {{ num(example.B_re24) }}分；沒有個別因果區間。</p></div>
      <div class="unknown"><strong>● 決策灰燈</strong><p>{{ example.supported_pool_n }}名原支持候補；熱身／醫療未知、收益資格未通過，推薦關閉。</p></div>
    </div>
    <p v-if="example" class="note">A／B／C回放提示 {{ example.A ? '有' : '無' }}／{{ example.B ? '有' : '無' }}／{{ example.C ? '有' : '無' }}。B訓練截止 {{ new Date(example.B_training_cutoff * 1000).toISOString() }}，早於截點 {{ new Date(example.anchor_at * 1000).toISOString() }}。案例依A提示分層MD5各前六，不依新收益挑選。</p>
    <details><summary>同DR目標的純特徵消融</summary><p v-for="row in fold?.prediction_comparison" :key="row.metric">{{ row.metric.toUpperCase() }}：原始特徵B MSE {{ num(row.B_core_pseudo_mse, 6) }}，加入候補摘要 {{ num(row.B_pseudo_mse, 6) }}；配對差 {{ num(row.feature_only_delta.mean, 6) }}，95% {{ row.feature_only_delta.interval95.map(x => num(x, 6)).join(' ～ ') }}。</p><p class="note">兩者共用相同DR標籤、訓練／校準切分、Ridge及校準規則；只移除新增候補摘要，與原Q-only比較分開閱讀。</p></details>
    <details><summary>前推協定、暖機與方法限制</summary><p>2022為B暖機；{{ study.A_frozen_files }}份A／來源保持原樣，21個nuisance、4個主要B及4個原始特徵消融擬合。只比較同目標、同支持與相同規則的策略，不以加入模型本身作成果保證。</p><ul><li v-for="note in study.methodNotes" :key="note">{{ note }}</li></ul></details>
    <DecisionResearchTimeline v-if="games.length" :games="games" />
  </section>
</template>

<style scoped>
.advantage-review{padding:1.5rem;margin:1.5rem 0;border:1px solid var(--color-border,#334155);border-radius:12px;scroll-margin-top:5rem;min-width:0}.eyebrow{color:#ffab40;font-weight:700}h2{font-size:1.65rem;margin:.5rem 0}h3{font-size:1.2rem;margin:1.5rem 0 .75rem}p,li{line-height:1.65}.note{font-size:.9rem;color:var(--color-muted-text)}.controls{display:flex;flex-wrap:wrap;gap:1rem;margin:1rem 0}label{display:grid;gap:.35rem}select{color:inherit;background:var(--color-surface,#101820);border:1px solid #64748b;padding:.5rem;border-radius:6px;max-width:100%}.scroll{max-width:100%;overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.4}th,td{text-align:left;padding:.75rem;border-bottom:1px solid var(--color-border,#334155);white-space:nowrap}thead th{font-size:12px;color:#ffab40}summary{cursor:pointer;padding:.75rem 0;font-weight:600}details{margin:.75rem 0}.lights{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:1rem;margin:1rem 0}.lights>div{border:1px solid var(--color-border,#334155);border-radius:8px;padding:1rem}.unknown{color:var(--color-muted-text)}
</style>
