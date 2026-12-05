<script setup lang="ts">
import type snapshot from '~/data/pitcherDecisionPlan.json'
type Study = NonNullable<typeof snapshot.batteryIntegration>
type Clarification = NonNullable<typeof snapshot.batteryClarification>
const props = defineProps<{ study: Study; clarification?: Clarification | null }>()
const year = ref(2024)
const role = ref('SP')
const variants = ['R0', 'R1', 'Rcap', 'R2'] as const
const names = { R0: '原15.5完整模型', R1: '補齊原始負荷', Rcap: '再加容量證據', R2: '再加恢復／慢性狀態' }
const fold = computed(() => props.study.folds.find(f => f.year === year.value && f.role === role.value))
const coverage = computed(() => props.study.coverage.find(f => f.year === year.value && f.role === role.value))
const alerts = computed(() => props.study.warnings.filter(w => w.year === year.value && w.role === role.value))
const qualityCheck = computed(() => props.clarification?.quality.filter(q => q.year === year.value && q.role === role.value) ?? [])
const runCheck = computed(() => props.clarification?.run.find(q => q.year === year.value && q.role === role.value))
const num = (v: number | null | undefined, digits = 5) => v == null ? '—' : v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
</script>

<template>
  <section id="battery-integration" class="integration-panel" aria-labelledby="integration-title">
    <span class="eyebrow">Slice19.1–19.6 · 體力狀態接回舊預警模型</span>
    <h2 id="integration-title">負荷、容量與恢復的額外預測價值</h2>
    <p>同任務、同案例與訓練條件比較；目標是實際續投且可觀測的下一打席是否失分。2021–23開發，2024為已暴露診斷，2025封存。這不是生理疲勞真值或換投收益。</p>
    <p v-for="d in study.decisions" :key="d.role"><strong>{{ d.role }}：保留 {{ d.adopted }}。</strong> 體力增益{{ d.battery_increment_passed ? '通過受限開發門檻' : '未通過門檻' }}；研究交付完成與預測通過分開。</p>
    <div class="controls"><label>年份<select v-model.number="year"><option v-for="y in [2022, 2023, 2024]" :key="y" :value="y">{{ y }}{{ y === 2024 ? ' 已暴露診斷' : ' 開發折' }}</option></select></label><label>角色<select v-model="role"><option value="SP">先發SP</option><option value="RP">後援RP</option></select></label></div>
    <p v-if="coverage">主要母體 {{ coverage.primary_n }} 個PA；其中 {{ coverage.primary_observed }} 個有結果，{{ coverage.primary_observed_known }} 個同時有數值體力。未知體力仍保留在共同預測母體，以缺值處理。{{ role === 'RP' ? 'RP沿用原局中short_profile，其他後援僅另作描述。' : 'SP沿用原主要母體。' }}</p>
    <template v-if="fold">
      <div class="scroll"><table><caption>同一批 {{ fold.observed_n }} 個可觀測PA；Brier越低越好，ECE為機率校準差，並非勝率收益。</caption><thead><tr><th scope="col">版本</th><th scope="col">Brier</th><th scope="col">ECE</th></tr></thead><tbody><tr v-for="v in variants" :key="v"><th scope="row">{{ v }} {{ names[v] }}</th><td>{{ num(fold.metrics[v].brier, 8) }}</td><td>{{ num(fold.metrics[v].ece, 5) }}</td></tr></tbody></table></div>
      <div class="scroll"><table><caption>相對Brier差：負值較好。固定模型、比賽×投手Poisson群聚重抽500次；主要角色比較97.5%區間，分解比較95%。不含重新擬合不確定性。</caption><thead><tr><th scope="col">比較</th><th scope="col">相對誤差差</th><th scope="col">區間</th></tr></thead><tbody><tr v-for="c in fold.contrasts" :key="`${c.new}-${c.base}`"><th scope="row">{{ c.new }} 對 {{ c.base }}</th><td>{{ num(100 * c.relative_brier_delta, 5) }}%</td><td>{{ num(c.confidence * 100, 1) }}%：[{{ c.interval.map(v => num(100 * v, 5)).join(', ') }}]%</td></tr></tbody></table></div>
      <p>預先門檻：R2對R1兩開發折均至少降低1% Brier、區間上界&lt;0、ECE≤.03及足夠支持；2024只檢查方向，不重新選參。主要指標失敗不能用次要結果或事後子群替代。</p>
    </template>
    <div class="scroll"><table><caption>同為過去校準風險前10%截點預算，再經兩PA持續、去重／冷卻；實際警示數可以不同。先完整角色回放再計主要母體，早局警示不直接視為雜訊。</caption><thead><tr><th scope="col">版本</th><th scope="col">警示數</th><th scope="col">早局≤3</th><th scope="col">結果未知</th><th scope="col">可觀測PPV</th></tr></thead><tbody><tr v-for="w in alerts" :key="w.variant"><th scope="row">{{ w.variant }}</th><td>{{ w.alerts }}</td><td>{{ w.early_alerts }}</td><td>{{ w.unknown_alerts }}</td><td>{{ w.precision_observed == null ? '—' : `${num(100 * w.precision_observed, 2)}%` }}</td></tr></tbody></table></div>
    <p>PPV只對警示後該PA可觀測結果計算，未知不是負例；不能據此判斷實際換投正確與否。體力條仍可作負荷說明，本研究未開啟換投建議；後續狀態與重新編號以最新Slice清單為準。</p>
    <details v-if="clarification" id="battery-clarification"><summary>19.7–19.9：為什麼加入開場體力仍沒有增益？</summary>
      <p>已核對全部546,880個截點，開場承接＋本場新增負荷符合原19；顯式加入分解後，也未取得兩開發折穩定增益。原19採用裁決留版，這是新的診斷任務。</p>
      <p v-if="runCheck">{{ year }} {{ role }}：開場／本場分解對原19完整體力版，相對Brier差 {{ num(100 * runCheck.contrast.relative_brier_delta, 5) }}%，97.5%區間 [{{ runCheck.contrast.interval.map(v => num(100 * v, 5)).join(', ') }}]%；負值較好。</p>
      <div class="scroll"><table><caption>新任務：下一個十球窗口相對前十球下降≥5研究Plus點。各窗至少8球有效、同球種／量測版本過去參考≥20球；不足保持未知。O既有觀測，OB再加體力；98.75%固定模型群聚區間，不含重新擬合。</caption><thead><tr><th scope="col">目標</th><th scope="col">可觀測／監測</th><th scope="col">O Brier</th><th scope="col">OB Brier</th><th scope="col">相對差與區間</th></tr></thead><tbody><tr v-for="q in qualityCheck" :key="q.target"><th scope="row">{{ q.target === 'stuff' ? '球質' : '控球代理量' }}</th><td>{{ q.observed }}／{{ q.monitors }}</td><td>{{ num(q.metrics.O.brier, 7) }}</td><td>{{ num(q.metrics.OB.brier, 7) }}</td><td>{{ q.contrast ? `${num(100 * q.contrast.relative_brier_delta, 5)}% [${q.contrast.interval.map(v => num(100 * v, 5)).join(', ')}]%` : '支持不足' }}</td></tr></tbody></table></div>
      <p>2024後援只有約25%監測單位具完整前後窗口，不能把其餘短登板／被換下者視為沒有下滑。這個品質任務涵蓋全部原角色監測，不限舊失分任務的短後援主要母體。</p>
      <p>量測問題：後窗減前窗會混入回歸均值，不能一律當作疲勞。2024相鄰十球Location+相關約0.02；即使預測到下降，也不代表測得真實體力。訊號到未來窗口完成的秒數只是量測延遲，不能當成提前預警成功。</p>
      <p>容量／恢復方面：後援開場餘裕與首十球球質有小幅同方向描述關聯，但不足以識別真實容量或恢復率；先發開場分布較集中。本研究止於19.9，原模型及描述體力保留；後續Stamina橋接／整合／效益流程以最新規劃為準。</p>
    </details>
  </section>
</template>

<style scoped>
.integration-panel{border:1px solid var(--color-border);border-radius:12px;padding:24px;scroll-margin-top:90px;min-width:0}.eyebrow{font-size:13px;color:var(--color-primary);font-weight:700}h2{font-size:25px;margin:10px 0}p,table{font-size:14px;line-height:1.6}.controls{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0}label{display:grid;gap:6px}select{padding:9px;color:var(--color-text);background:var(--color-bg);border:1px solid var(--color-border);border-radius:6px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap}caption{text-align:left;white-space:normal;color:var(--color-muted-text);font-size:12px;padding:12px 0}th,td{text-align:left;border-bottom:1px solid var(--color-border);padding:10px}thead th{font-size:12px;color:var(--color-primary)}details{margin-top:20px;border-top:1px solid var(--color-border);padding-top:16px;scroll-margin-top:90px}summary{cursor:pointer;font-weight:700}:focus-visible{outline:2px solid var(--color-primary);outline-offset:3px}@media(max-width:700px){.integration-panel{padding:16px}h2{font-size:21px}}
</style>
