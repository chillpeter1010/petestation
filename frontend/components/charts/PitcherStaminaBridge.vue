<script setup lang="ts">
interface Metric { rmse: number; calibration_slope: number | null }
interface Contrast { new: string; base: string; relative_rmse_delta: number; relative_mse_delta: number; interval: number[]; confidence: number }
interface Fold { year: number; role: string; forecast_eligible: boolean; monitors?: number; observed?: number; unknown?: number; metrics?: Record<string, Metric>; contrasts?: Contrast[] }
interface Coverage { year: number; role: string; population: string; monitors: number; observed: number; unknown: number; quality_known: number; physical_known: number; command_known: number; trait_known: number; two_season_trait: number }
interface Study { model_fits: number; folds: Fold[]; measurement: { coverage: Coverage[]; repeatability: { role: string; pairs: number; pearson: number; forecast_eligible: boolean }[] }; development: { decisions: { role: string; development_gates: Record<string, boolean> }[] } }
interface Warning { variant: string; alerts: number; observed_alerts: number; unknown_alerts: number; ppv: number | null; clean_low_events: number; early_captured: number; releases: number; unknown_resets: number }
interface Early { n: number; positive: number; ap_S0: number | null; ap_S2: number | null; relative_ap_gain: number | null; ap_gain_interval: number[] | null; early_capture_difference: number | null; capture_difference_interval: number[] | null }
interface Review { folds: { year: number; role: string; primary: Warning[]; early_comparison: Early }[]; adoption: { roles: { role: string; research_predictor: string; early_warning_supported: boolean }[]; channels: { role: string; channel: string; use: string }[] } }
const props = defineProps<{ study: Study; review?: Review | null }>()
const year = ref(2024)
const role = ref('SP')
const fold = computed(() => props.study.folds.find(r => r.year === year.value && r.role === role.value))
const coverage = computed(() => props.study.measurement.coverage.find(r => r.year === year.value && r.role === role.value && r.population === 'primary'))
const reviewFold = computed(() => props.review?.folds.find(r => r.year === year.value && r.role === role.value))
const useName = (v: string) => ({ limited_research_predictive_bundle: '有限研究預測組合', observed_monitoring_only: '僅觀測監測', experimental_gray_by_default: '實驗灰燈，預設關閉' }[v] ?? v)
const variants = ['S0', 'S1', 'S2', 'S2P', 'S2C', 'S2PC']
const names: Record<string, string> = { S0: '完整負荷＋觀測', S1: '再加過去trait／預期曲線', S2: '再加Quality偏離', S2P: 'Quality＋Physical', S2C: 'Quality＋Command', S2PC: '三通道（僅診斷）' }
const num = (v: number | null | undefined, digits = 3) => v == null ? '—' : v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
</script>

<template>
  <section id="stamina-bridge" class="bridge-panel" aria-labelledby="stamina-bridge-title">
    <span class="eyebrow">Slice20.1–{{ review ? '20.7' : '20.5' }} · Stamina方法橋接</span>
    <h2 id="stamina-bridge-title">狀態量測能否改善接下來的投球品質預測？</h2>
    <p>目標是未來先發20球／短後援5球的球質水準，扣開季前同投手、同球種平均；沒有扣當下窗口。只評估實際續投且未來窗口完整的案例，被換下或缺量測保持未知。這是研究改編，並非正式Stamina成品、真實體力或換投收益。</p>
    <p>2021–23開發；2024已暴露診斷，2025封存。開局基準與即時狀態只用截點前資料；過去曲線、收縮及尺度只fit當時已關閉歷史。2021–22欠缺兩季履歷，個人斜率屬暫定，不補成100。</p>
    <div class="scroll"><table><caption>開發資料相鄰、不重疊球質窗口的相關；≥500對、50場、30投手且相關≥0.20才進行預測比較，並不代表生理量測驗證。</caption><thead><tr><th scope="col">角色</th><th scope="col">窗口對數</th><th scope="col">相關</th><th scope="col">量測支持</th></tr></thead><tbody><tr v-for="r in study.measurement.repeatability" :key="r.role"><th scope="row">{{ r.role }}</th><td>{{ num(r.pairs, 0) }}</td><td>{{ num(r.pearson) }}</td><td>{{ r.forecast_eligible ? '可進預測比較' : '僅保留描述' }}</td></tr></tbody></table></div>
    <div class="controls"><label>年份<select v-model.number="year"><option v-for="y in [2022, 2023, 2024]" :key="y" :value="y">{{ y }}{{ y === 2024 ? ' 已暴露診斷' : ' 開發折' }}</option></select></label><label>角色<select v-model="role"><option value="SP">先發SP</option><option value="RP">短後援RP</option></select></label></div>
    <p v-if="coverage">主要母體：{{ num(coverage.monitors, 0) }}個合格監測截點，{{ num(coverage.observed, 0) }}個有未來窗口，{{ num(coverage.unknown, 0) }}個未知。當下可量測Quality／Physical／Command：{{ num(coverage.quality_known, 0) }}／{{ num(coverage.physical_known, 0) }}／{{ num(coverage.command_known, 0) }}；個人trait已知{{ num(coverage.trait_known, 0) }}，完整兩過去季支持{{ num(coverage.two_season_trait, 0) }}。通道缺值仍保留於共同預測案例。</p>
    <template v-if="fold?.forecast_eligible && fold.metrics">
      <div class="scroll"><table><caption>相同{{ num(fold.observed, 0) }}個案例；RMSE單位為研究Plus點，越低越好。相同容量HGB，前處理與晚校準只用過去。</caption><thead><tr><th scope="col">版本</th><th scope="col">內容</th><th scope="col">RMSE</th><th scope="col">校準斜率</th></tr></thead><tbody><tr v-for="v in variants" :key="v"><th scope="row">{{ v }}</th><td>{{ names[v] }}</td><td>{{ num(fold.metrics[v]?.rmse, 4) }}</td><td>{{ num(fold.metrics[v]?.calibration_slope) }}</td></tr></tbody></table></div>
      <div class="scroll"><table><caption>負值較好。比賽×投手Poisson固定模型重抽500次；主要比較99.167%區間，診斷比較95%。區間是相對MSE差，沒有重新擬合或因果不確定性；極端尾端精度有限。</caption><thead><tr><th scope="col">比較</th><th scope="col">相對RMSE差</th><th scope="col">相對MSE差與區間</th></tr></thead><tbody><tr v-for="c in fold.contrasts" :key="`${c.new}-${c.base}`"><th scope="row">{{ c.new }}對{{ c.base }}</th><td>{{ num(100 * c.relative_rmse_delta) }}%</td><td>{{ num(100 * c.relative_mse_delta) }}% [{{ c.interval.map(v => num(100 * v)).join(', ') }}]%（{{ num(100 * c.confidence) }}%）</td></tr></tbody></table></div>
    </template>
    <p v-else>此角色量測支持不足，沒有強行訓練預測模型。</p>
    <p v-for="d in study.development.decisions" :key="d.role"><strong>{{ d.role }}兩開發折：</strong><span v-for="(passed, key) in d.development_gates" :key="key"> {{ key }} {{ passed ? '通過開發門檻' : '未過門檻' }}；</span></p>
    <p>門檻：兩開發折RMSE均改善至少1%、區間上界&lt;0、校準斜率0.8–1.2及足夠支持。新訓練{{ study.model_fits }}個預測模型。近似SE與可靠度尚未涵蓋開局基準／曲線估計誤差，不是校準正確率。原19失分模型仍保留R0。</p>
    <p v-if="!review"><strong>下一步20.6：</strong>檢查持續狀態、真正提前量與提醒負擔；20.7才分通道採用裁決。目前尚未建立新換投建議或證明勝過歷史實際WPA／RE24。</p>
    <div v-if="review" id="stamina-review">
      <h3>20.6–20.7：提前警示與分通道用途</h3>
      <p>同一未來窗口球質≤−5為事件；兩次相鄰同半局高訊號啟動、兩次觀測解除，每登板最多一次且隊伍冷卻&gt;2PA。未知重置不等於恢復，早局保留。完整角色stream先回放，再計主要母體；固定過去校準最低10%預測預算，實際提醒數可不同。</p>
      <template v-if="reviewFold">
        <p>當下尚未低球質且有完整未來窗：{{ num(reviewFold.early_comparison.n, 0) }}個監測，其中{{ num(reviewFold.early_comparison.positive, 0) }}個後續低球質事件。AP為低球質事件的排序指標，不是命中率或校準機率。</p>
        <div class="scroll"><table><caption>提前子集的同端點S2對S0；98.75%固定模型比賽×投手Poisson500次區間，區間跨0不表示穩定增益。2024已暴露診斷；本輪設計在20.5結果已知後預定，屬回溯探索。</caption><thead><tr><th scope="col">S0 AP</th><th scope="col">S2 AP</th><th scope="col">相對AP差與區間</th><th scope="col">提前捕捉率差與區間</th></tr></thead><tbody><tr><td>{{ num(reviewFold.early_comparison.ap_S0) }}</td><td>{{ num(reviewFold.early_comparison.ap_S2) }}</td><td>{{ reviewFold.early_comparison.relative_ap_gain == null ? '—' : `${num(100 * reviewFold.early_comparison.relative_ap_gain)}%` }} [{{ reviewFold.early_comparison.ap_gain_interval?.map(v => num(100 * v)).join(', ') ?? '—' }}]%</td><td>{{ reviewFold.early_comparison.early_capture_difference == null ? '—' : num(100 * reviewFold.early_comparison.early_capture_difference) }} [{{ reviewFold.early_comparison.capture_difference_interval?.map(v => num(100 * v)).join(', ') ?? '—' }}]百分點</td></tr></tbody></table></div>
        <div class="scroll"><table><caption>提醒PPV僅計自身未來窗口可觀測者，未知不當負例。提前捕捉要求啟動當時與事件anchor均尚未低球質，分母為上述後續事件。O／Q／P／C只對已知觀測設定10%閾值，與模型全部PA預算不同，僅作診斷。</caption><thead><tr><th scope="col">版本</th><th scope="col">提醒數</th><th scope="col">結果未知</th><th scope="col">可觀測PPV</th><th scope="col">提前捕捉／事件</th><th scope="col">解除／未知重置</th></tr></thead><tbody><tr v-for="w in reviewFold.primary" :key="w.variant"><th scope="row">{{ w.variant }}</th><td>{{ num(w.alerts, 0) }}</td><td>{{ num(w.unknown_alerts, 0) }}</td><td>{{ w.ppv == null ? '—' : `${num(100 * w.ppv, 1)}%` }}</td><td>{{ w.early_captured }}／{{ w.clean_low_events }}</td><td>{{ w.releases }}／{{ w.unknown_resets }}</td></tr></tbody></table></div>
      </template>
      <p v-for="r in review.adoption.roles" :key="r.role"><strong>{{ r.role }}：</strong>球質研究預測保留{{ r.research_predictor }}；{{ r.early_warning_supported ? '僅有探索性提前支持，仍需保留測試' : '尚未證明穩定提前警示價值' }}。產品警示仍關閉。</p>
      <div class="scroll"><table><caption>20.7研究用途裁決；任何通道量測不足均灰燈。trait與預期曲線為組合證據，個別trait貢獻未單獨證明。</caption><thead><tr><th scope="col">角色</th><th scope="col">通道</th><th scope="col">用途</th></tr></thead><tbody><tr v-for="c in review.adoption.channels" :key="`${c.role}-${c.channel}`"><th scope="row">{{ c.role }}</th><td>{{ c.channel }}</td><td>{{ useName(c.use) }}</td></tr></tbody></table></div>
      <p>球質預測改善不代表能定位生理疲勞或增加換投收益。啟動到未來窗口第一顆球的時間只描述研究窗口提前量；到窗口完成的等待時間亦不是有效預警證明。原19 R0與正式Stamina不變，2025封存。</p>
      <p>20.1–20.7研究交付完成並留版；後續進度依上方最新研究與路線，畫面整合及收益另排。目前沒有自動換投建議。</p>
    </div>
  </section>
</template>

<style scoped>
.bridge-panel{border:1px solid var(--color-border);border-radius:12px;padding:24px;scroll-margin-top:90px;min-width:0}.eyebrow{font-size:13px;font-weight:700;color:var(--color-primary)}h2{font-size:25px;margin:10px 0}p,table{font-size:14px;line-height:1.6}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap}caption{text-align:left;white-space:normal;color:var(--color-muted-text);font-size:12px;padding:12px 0}th,td{text-align:left;padding:10px;border-bottom:1px solid var(--color-border)}thead th{font-size:12px;color:var(--color-primary)}.controls{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0}label{display:grid;gap:6px}select{padding:9px;border:1px solid var(--color-border);border-radius:6px;background:var(--color-bg);color:var(--color-text)}:focus-visible{outline:2px solid var(--color-primary);outline-offset:3px}@media(max-width:700px){.bridge-panel{padding:16px}h2{font-size:21px}}
</style>
