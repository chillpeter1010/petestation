<script setup lang="ts">
import type snapshot from '~/data/pitcherDecisionPlan.json'
type Revision = NonNullable<typeof snapshot.decisionRevision>
const props = defineProps<{ revision: Revision }>()
const year = ref(2024)
const scope = ref('all_known')
const fold = computed(() => props.revision.folds.find(row => row.year === year.value))
const coverage = computed(() => props.revision.coverage.find(row => row.year === year.value))
const shadow = computed(() => props.revision.shadow.find(row => row.year === year.value))
const num = (value: number | null | undefined, digits = 4) => value == null ? '—' : value.toLocaleString('en-US', { maximumFractionDigits: digits, minimumFractionDigits: digits })
const count = (value: number | null | undefined) => num(value, 0)
const pp = (value: number | null | undefined) => value == null ? '—' : `${num(100 * value)}pp`
const phase = (value: string) => value === 'within_inning' ? '局中' : '局間'
const variant = (value: string) => ({ base: '原基準', quality: '加入自身近期狀態', matchup: '再加手別／相性' }[value] ?? value)
const scheme = (value: string) => ({ ipw: '原IPW', overlap: '原overlap', calibrated_overlap: '回溯熵校準' }[value] ?? value)
const fields = [['own_recent_stuff', '近期Stuff'], ['own_recent_location', '近期Location'], ['own_recent_velocity', '近期球速'], ['match_nonout', '預定下一棒相性（含收縮）']] as const
</script>

<template>
  <section id="decision-revision" class="revision-review" aria-labelledby="revision-heading">
    <span class="eyebrow">Slice16.8.1–16.8.4 · 同母體修訂</span>
    <h2 id="revision-heading">風險、替代價值與資料支持分開看</h2>
    <p>四段修訂已交付，正式收益／推薦及17資格仍未通過。原16.7的評估點固定不變；已測特徵的平衡改善，仍需和模型增益、候補可用性分別判讀。</p>
    <div class="controls">
      <label>診斷年份 <select v-model.number="year"><option :value="2022">2022</option><option :value="2023">2023</option><option :value="2024">2024（重用診斷）</option></select></label>
      <label>價值模型比較母體 <select v-model="scope"><option value="all_known">全部已知半局結果</option><option value="observed_nominal_change">實際換上名義池投手</option><option value="fixed_panel_known">固定支持點內已知結果</option></select></label>
    </div>
    <p>2022／23開發年選用：<strong>{{ variant(revision.selection.selected_q) }}</strong>；權重ridge={{ revision.selection.selected_ridge }}。2024不參與選擇，2025封存。</p>
    <h3>相同{{ count(fold?.n) }}點：完整清單的平衡與有效樣本</h3>
    <div class="scroll" role="region" aria-label="相同評估點的完整SMD與ESS比較" tabindex="0"><table>
      <thead><tr><th scope="col">角色／情境</th><th scope="col">權重</th><th scope="col">最大SMD ≤0.1</th><th scope="col">換投／續投ESS ≥500</th><th scope="col">各臂平均1後最大權重 ≤20</th><th scope="col">已測平衡門檻</th></tr></thead>
      <tbody><tr v-for="row in fold?.balance" :key="row.role + row.phase + row.scheme"><th scope="row">{{ row.role }}／{{ phase(row.phase) }}</th><td>{{ scheme(row.scheme) }}</td><td>{{ num(row.max_smd) }}</td><td>{{ count(row.change.ess) }}／{{ count(row.continue.ess) }}</td><td>{{ num(row.change.normalized_max, 2) }}／{{ num(row.continue.normalized_max, 2) }}</td><td>{{ row.measured_balance_passed ? '通過此項' : '未通過' }}</td></tr></tbody>
    </table></div>
    <p class="note">清單包含原傾向模型全部欄位、缺失及預定交互作用。熵校準用當年歷史行動與X對齊共同overlap矩目標，不讀結果Y；屬回溯平衡診斷，不能當前推傾向機率，也未代入原DR。</p>
    <details><summary>看校準後仍最不平衡的欄位</summary><div v-for="row in fold?.balance.filter(x => x.scheme === 'calibrated_overlap')" :key="row.role + row.phase"><h4>{{ row.role }}／{{ phase(row.phase) }}</h4><ul><li v-for="field in row.top_fields.slice(0, 4)" :key="field.field">{{ field.field }}：{{ num(field.before) }} → {{ num(field.after) }}</li></ul></div></details>
    <h3>候補自己的資訊，有沒有改善半局預測？</h3>
    <div class="scroll" role="region" aria-label="相同案例的候補特徵價值模型消融" tabindex="0"><table>
      <thead><tr><th scope="col">新增資訊／目標</th><th scope="col">相同已知N</th><th scope="col">原基準MSE</th><th scope="col">新增後MSE</th><th scope="col">配對ΔMSE／95%範圍</th></tr></thead>
      <tbody><tr v-for="row in fold?.q_comparison.filter(x => x.scope === scope)" :key="row.variant + row.metric"><th scope="row">{{ variant(row.variant) }}／{{ row.metric === 'wpa' ? 'WPA' : 'RE24' }}</th><td>{{ count(row.paired_delta.n) }}</td><td>{{ num(row.base_mse, 7) }}</td><td>{{ num(row.mse, 7) }}</td><td>{{ num(row.paired_delta.delta, 7) }}／{{ row.paired_delta.interval?.map(x => num(x, 7)).join(' ～ ') }}</td></tr></tbody>
    </table></div>
    <p class="note">負ΔMSE才是改善；200次比賽×投手配對區間固定已訓練模型，不含完整重訓／多重比較。目標為單次行動後沿歷史自然調度到半局末，並非整場照建議改寫，也不是因果收益驗證。</p>
    <h3>候補歷史覆蓋與影子紀錄</h3>
    <div v-if="coverage" class="scroll" role="region" aria-label="候補自身歷史覆蓋率" tabindex="0"><table><thead><tr><th scope="col">資料</th><th scope="col">有效列／名義候補列（同人可重複）</th><th scope="col">覆蓋率</th></tr></thead><tbody>
      <tr v-for="[key, label] in fields" :key="key"><th scope="row">{{ label }}</th><td>{{ count(coverage.fields[key]) }}／{{ count(coverage.nominal_rows) }}</td><td>{{ num(100 * coverage.fields[key] / coverage.nominal_rows, 1) }}%</td></tr>
      <tr><th scope="row">有自身BvP歷史</th><td>{{ count(coverage.own_pair_history) }}／{{ count(coverage.nominal_rows) }}</td><td>{{ num(100 * coverage.own_pair_history / coverage.nominal_rows, 1) }}%</td></tr>
    </tbody></table></div>
    <p>{{ year }}歷史影子帳本：{{ count(shadow?.n) }}點、{{ count(shadow?.risk_alerts) }}次原風險提醒；Q差為正{{ count(shadow?.positive_q_contrasts) }}點。<strong>實際熱身／健康全部未知，可操作換投建議0則。</strong>這些是相依截點，不能相加為整季效益；前瞻追加監測仍待21。</p>
    <details><summary>2024固定12個截點：對照風險與條件價值差</summary>
      <p class="note">風險欄為原投手續投的下一PA失分預測；Q差則比較同半局終點的條件價值，兩者不是同一項指標。</p>
      <p class="note">依提醒／未提醒各取MD5前六，不按收益或實際換投挑選。Δ是名義支持池均值減續投；沒有個別因果區間，正值也不觸發推薦。</p>
      <div class="scroll" role="region" aria-label="固定歷史截點風險與研究價值差" tabindex="0"><table><thead><tr><th scope="col">比賽／投手ID／角色</th><th scope="col">截點UTC</th><th scope="col">風險提醒</th><th scope="col">下一PA失分風險</th><th scope="col">支持候補</th><th scope="col">選用Q的ΔWPA／ΔRE24</th><th scope="col">基準／近期／相性 ΔWPA</th><th scope="col">決策狀態</th></tr></thead><tbody><tr v-for="row in revision.examples" :key="row.decision_id"><th scope="row">{{ row.game_pk }}／{{ row.outgoing_pitcher_id }}／{{ row.role }} {{ phase(row.phase) }}</th><td>{{ new Date(row.anchor_at * 1000).toISOString() }}</td><td>{{ row.alert_risk ? '有提醒' : '無提醒' }}</td><td>{{ num(100 * row.hgb_full_run, 1) }}%</td><td>{{ row.supported_pool_n }}</td><td>{{ pp(row.conditional_delta_wpa) }}／{{ num(row.conditional_delta_re24) }}分</td><td>{{ pp(row.base_delta_wpa) }}／{{ pp(row.quality_delta_wpa) }}／{{ pp(row.matchup_delta_wpa) }}</td><td>灰燈：可用性未確認</td></tr></tbody></table></div>
    </details>
    <details><summary>方法、權重目標與限制</summary><ul><li v-for="note in revision.methodNotes" :key="note">{{ note }}</li></ul></details>
    <p class="note">本區為研究儀表板，來源檢查與人工畫面驗收分開記錄。</p>
  </section>
</template>

<style scoped>
.revision-review { padding: 1.5rem; margin: 1.5rem 0; border: 1px solid var(--color-border, #334155); border-radius: 12px; }
.eyebrow { color: #ffab40; font-weight: 700; } h2 { font-size: 1.65rem; margin: .5rem 0; } h3 { font-size: 1.2rem; margin: 1.5rem 0 .75rem; }
p, li { line-height: 1.65; } .note { font-size: .9rem; opacity: .85; }
.controls { display: flex; flex-wrap: wrap; gap: 1rem; margin: 1rem 0; } label { display: grid; gap: .35rem; }
select { color: inherit; background: var(--color-bg, #101820); border: 1px solid #64748b; padding: .5rem; border-radius: 6px; }
.scroll { max-width: 100%; overflow: auto; } table { width: 100%; border-collapse: collapse; font-size: 14px; line-height: 1.4; }
th, td { text-align: left; padding: .75rem; border-bottom: 1px solid #334155; white-space: nowrap; } thead th { color: #ffab40; font-size: 12px; }
summary { cursor: pointer; padding: .75rem 0; font-weight: 600; } details { margin: .5rem 0; } #decision-revision { scroll-margin-top: 5rem; }
</style>
