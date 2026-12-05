<script setup lang="ts">
interface Metric { rmse: number; calibration_slope: number | null }
interface Contrast { new: string; base: string; relative_rmse: number; interval: number[]; confidence: number }
interface Representation { year: number; role: string; n: number; metrics: Record<string, Metric>; contrasts: Contrast[] }
interface Warning { name: string; alerts: number; unknown_alerts: number; ppv: number | null; early_captured: number; clean_low_events: number }
interface Risk { brier: number; ece: number }
interface Analysis { year: number; role: string; primary: Warning[]; risk_metrics: Record<string, Risk>; classifier_ap: { difference: number | null; interval: number[] | null } }
interface Study { representations: Representation[]; analysis: Analysis[]; adoption: { roles: { role: string; research_representation: string; numeric: number; classifier_use: string }[] }; learning: { year: number; role: string; rows: { fraction: number; fit_n: number; train_rmse: number; cal_rmse: number }[] }[]; fit_counts: { representation: number; classifier: number; learning_diagnostic: number } }
const props = defineProps<{ study: Study }>()
const year = ref(2024)
const role = ref('SP')
const repr = computed(() => props.study.representations.find(r => r.year === year.value && r.role === role.value))
const analysis = computed(() => props.study.analysis.find(r => r.year === year.value && r.role === role.value))
const curve = computed(() => props.study.learning.find(r => r.year === year.value && r.role === role.value))
const names: Record<string, string> = { A: '共同基準＋摘要', B: '共同基準＋原始量測', C: '共同基準＋兩者', ARCH: '原完整凍結模型' }
const policy: Record<string, string> = { REG_P0: '原規則', REG_P1: '有效解除後可再提醒', REG_P2: '三次取二', CLF_P0: '分類風險＋原規則' }
const count = (v: string) => ({ A: 21, B: 43, C: 51, ARCH: role.value === 'SP' ? 87 : 75 }[v])
const num = (v: number | null | undefined, digits = 4) => v == null ? '—' : v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
</script>

<template>
  <section id="feature-study" class="feature-panel" aria-labelledby="feature-study-title">
    <span class="eyebrow">Slice21.1–21.6 · 有限表示／提醒／風險研究</span>
    <h2 id="feature-study-title">簡化特徵是否保留預測能力？</h2>
    <p>摘要A、限定十項原始量測B、混合C使用相同共同基準、訓練案例、模型容量與未來球質目標；原完整模型留版。A排除觀測／預期／Quality偏離三欄重複同時入模。相關與樹分裂次數不能直接決定刪欄，多個同源燈也不當多份獨立支持。</p>
    <p>2022／23為已使用開發，選擇與hash先凍結再看2024新診斷；2024原結果早已暴露，2025封存。目標是實際續投可觀測的研究球質代理量，沒有證明生理體力或換投收益。</p>
    <p v-for="r in study.adoption.roles" :key="r.role"><strong>{{ r.role }}：</strong>{{ r.research_representation === 'ARCH' ? '維持原完整研究模型' : `有限研究採用${r.research_representation}` }}，數值欄位{{ r.numeric }}；新增風險分類{{ r.classifier_use === 'not_adopted' ? '未採用' : '僅研究用途' }}，產品警示與換投建議關閉。</p>
    <div class="controls"><label>年份<select v-model.number="year"><option v-for="y in [2022, 2023, 2024]" :key="y" :value="y">{{ y }}{{ y === 2024 ? ' 已暴露診斷' : ' 開發折' }}</option></select></label><label>角色<select v-model="role"><option value="SP">先發SP</option><option value="RP">短後援RP主要母體</option></select></label></div>
    <template v-if="repr">
      <div class="scroll"><table><caption>同一批{{ num(repr.n, 0) }}個可觀測窗口；RMSE為研究Plus點，低為佳。欄位數只計數值欄，A/B/C另有5個類別，原版另有9個。</caption><thead><tr><th scope="col">表示</th><th scope="col">數值欄</th><th scope="col">RMSE</th><th scope="col">校準斜率</th></tr></thead><tbody><tr v-for="v in ['ARCH', 'A', 'B', 'C']" :key="v"><th scope="row">{{ v }} {{ names[v] }}</th><td>{{ count(v) }}</td><td>{{ num(repr.metrics[v]?.rmse) }}</td><td>{{ num(repr.metrics[v]?.calibration_slope, 3) }}</td></tr></tbody></table></div>
      <div class="scroll"><table><caption>相對RMSE負值較好；區間為相對MSE差，98.75%固定模型比賽×投手Poisson1000次，不含上游與全部模型重擬合。精簡採用須兩開發折點估不劣於0.5%且MSE區間上界≤1.0025%、校準與支持合格；C須對A另有≥1%改善。</caption><thead><tr><th scope="col">比較</th><th scope="col">相對RMSE差</th><th scope="col">相對MSE區間</th></tr></thead><tbody><tr v-for="c in repr.contrasts" :key="`${c.new}-${c.base}`"><th scope="row">{{ c.new }}對{{ c.base }}</th><td>{{ num(100 * c.relative_rmse, 3) }}%</td><td>[{{ c.interval.map(x => num(100 * x, 3)).join(', ') }}]%</td></tr></tbody></table></div>
    </template>
    <p v-else>此年份／角色沒有表示比較結果。</p>
    <template v-if="analysis">
      <div class="scroll"><table><caption>選定表示先凍結，規則與目標分開比較；過去校準以原規則提醒率作預算，從有限分位選閾值，實際未來提醒數可不同。PPV只計有完整未來窗者；未知不當負例。提前捕捉要求啟動時與事件anchor均尚未低球質。</caption><thead><tr><th scope="col">政策</th><th scope="col">提醒</th><th scope="col">結果未知</th><th scope="col">可觀測PPV</th><th scope="col">提前捕捉／事件</th></tr></thead><tbody><tr v-for="w in analysis.primary" :key="w.name"><th scope="row">{{ policy[w.name] }}</th><td>{{ w.alerts }}</td><td>{{ w.unknown_alerts }}</td><td>{{ w.ppv == null ? '—' : `${num(100 * w.ppv, 1)}%` }}</td><td>{{ w.early_captured }}／{{ w.clean_low_events }}</td></tr></tbody></table></div>
      <div class="scroll"><table><caption>低球質事件機率，不是下一PA失分。REG為原回歸分數經過去校準的機率，CLF為同表示的正則化分類。Brier／ECE低為佳；不是WPA。</caption><thead><tr><th scope="col">分支</th><th scope="col">Brier</th><th scope="col">ECE</th></tr></thead><tbody><tr v-for="v in ['REG', 'CLF']" :key="v"><th scope="row">{{ v }}</th><td>{{ num(analysis.risk_metrics[v]?.brier, 6) }}</td><td>{{ num(analysis.risk_metrics[v]?.ece, 5) }}</td></tr></tbody></table></div>
      <p>提前子集分類器對回歸排序的相對AP差：{{ analysis.classifier_ap.difference == null ? '—' : `${num(100 * analysis.classifier_ap.difference, 2)}%` }}，99.375%區間[{{ analysis.classifier_ap.interval?.map(v => num(100 * v, 2)).join(', ') ?? '—' }}]%。主要八比較採固定模型群聚區間；單一較好結果不能救兩開發折失敗。</p>
    </template>
    <details v-if="curve"><summary>固定容量學習曲線診斷</summary><div class="scroll"><table><caption>選擇後的描述診斷，不用來挑表示或調參；同一較晚校準集，數字為未做截距校準的誤差。樣本為窗口，並非全部獨立場次。</caption><thead><tr><th scope="col">訓練比例</th><th scope="col">窗口數</th><th scope="col">訓練RMSE</th><th scope="col">晚校準RMSE</th></tr></thead><tbody><tr v-for="c in curve.rows" :key="c.fraction"><th scope="row">{{ 100 * c.fraction }}%</th><td>{{ c.fit_n }}</td><td>{{ num(c.train_rmse) }}</td><td>{{ num(c.cal_rmse) }}</td></tr></tbody></table></div></details>
    <p>本輪{{ study.fit_counts.representation }}個表示回歸、{{ study.fit_counts.classifier }}個風險分類及{{ study.fit_counts.learning_diagnostic }}個學習診斷擬合；機率校準另計。21研究交付完成，沒有因此宣稱精簡版、預警或正式Plus晉升。下一步22才封裝統一推論入口，22+尚未執行。</p>
  </section>
</template>

<style scoped>
.feature-panel{border:1px solid var(--color-border);border-radius:12px;padding:24px;scroll-margin-top:90px;min-width:0}.eyebrow{font-size:13px;font-weight:700;color:var(--color-primary)}h2{font-size:25px;margin:10px 0}p,table{font-size:14px;line-height:1.6}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap}caption{text-align:left;white-space:normal;color:var(--color-muted-text);font-size:12px;padding:12px 0}th,td{text-align:left;padding:10px;border-bottom:1px solid var(--color-border)}thead th{font-size:12px;color:var(--color-primary)}.controls{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0}label{display:grid;gap:6px}select{padding:9px;border:1px solid var(--color-border);border-radius:6px;background:var(--color-bg);color:var(--color-text)}details{margin-top:16px}summary{cursor:pointer;font-weight:700}:focus-visible{outline:2px solid var(--color-primary);outline-offset:3px}@media(max-width:700px){.feature-panel{padding:16px}h2{font-size:21px}}
</style>
