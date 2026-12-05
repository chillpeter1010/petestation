<script setup lang="ts">
import type snapshot from '~/data/pitcherDecisionPlan.json'
type Study = NonNullable<typeof snapshot.baselineImprovement>
type Gate = keyof Study['folds'][number]['entry_gates']
const props = defineProps<{ study: Study }>()
const year = ref(2024)
const metric = ref('wpa')
const fold = computed(() => props.study.folds.find(row => row.year === year.value))
const flow = computed(() => props.study.flows.find(row => row.year === year.value))
const baseline = computed(() => fold.value?.baselines.find(row => row.metric === metric.value))
const num = (value: number | null | undefined, digits = 4) => value == null ? '—' : value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })
const count = (value: number | null | undefined) => num(value, 0)
const value = (number: number | null | undefined) => number == null ? '—' : metric.value === 'wpa' ? `${num(100 * number)}pp` : `${num(number)}分`
const policy = (name: string) => ({ D0: 'D0 完全不介入', A: 'A 原風險', B: 'B 收益', C: 'C 風險＋收益', D: 'D 保留基準、有限介入', B_core: 'B原始特徵', Q_only: '原Q門檻', pitch: '球數', li: 'LI' }[name] ?? name)
const gates: { key: Gate, label: string, threshold: string }[] = [
  { key: 'source_identity', label: '來源與零介入身份', threshold: 'D0增量精確0，無新增時間洩漏' },
  { key: 'intervention_balance', label: '實際介入的可比支持', threshold: 'SMD≤0.1、各有效臂ESS≥500、最大normalized權重≤20' },
  { key: 'baseline_bridge_equivalence', label: '實際／模型基準核對', threshold: 'bridge90%範圍完全落在±0.05pp' },
  { key: 'meaningful_gain', label: '實務增益幅度', threshold: '平均DR對歷史至少+0.05pp／研究截點' },
  { key: 'positive_interval', label: '增益的統計支持', threshold: '配對DR95%下界>0' },
  { key: 'estimator_direction_agreement', label: '估計方向一致', threshold: 'Direct與SNIPS均非負' },
  { key: 'caps_stable', label: '權重上限敏感度', threshold: 'caps10／20／50不轉負' },
  { key: 'adverse005_nonnegative', label: '估值不利情境', threshold: '介入目標價值低估0.5pp後仍非負' },
]
</script>

<template>
  <section id="baseline-improvement" class="baseline-review" aria-labelledby="baseline-heading">
    <span class="eyebrow">Slice16.10.1–16.10.4 · 歷史實際基準與有限介入</span>
    <h2 id="baseline-heading">相對歷史調度，D是否有可信的增量？</h2>
    <p>四項研究已交付；D在沒有充分支持時保留基準策略機率，介入時只把25%機率改為目標。<strong>17研究測試資格：{{ study.slice17_research_entry_allowed ? '本輪篩選通過，仍須鎖定一次測試協定' : '未通過，2025保持封存' }}</strong>。正式推薦維持關閉。</p>
    <div class="controls"><label>年度<select v-model.number="year"><option :value="2023">2023 開發</option><option :value="2024">2024 重用診斷</option></select></label><label>目標<select v-model="metric"><option value="wpa">WPA（pp）</option><option value="re24">RE24（分）</option></select></label></div>
    <p>{{ count(flow?.n) }}個相同研究截點；D偏向換人{{ count(flow?.intervention_pool) }}點、偏向續投{{ count(flow?.intervention_continue) }}點，其餘{{ count(flow?.fallback) }}點保留基準。這是機率介入，不代表提示一次就實際換投一次。</p>
    <h3>先核對大盤：實際事件與模型歷史值分列</h3>
    <div v-if="baseline" class="scroll" role="region" aria-label="歷史實際與模型回報核對" tabindex="0"><table><thead><tr><th scope="col">基準</th><th scope="col">平均值</th><th scope="col">解讀</th></tr></thead><tbody>
      <tr><th scope="row">已知結果、h加權</th><td>{{ value(baseline.observed_only.mean) }}</td><td>{{ count(baseline.known) }}已知／{{ count(baseline.unknown) }}未知，未修正觀測選擇</td></tr>
      <tr><th scope="row">觀測修正實際回報（normalized）</th><td>{{ value(baseline.observation_normalized.mean) }}</td><td>實際事件與共同研究WE／RE，未知不填零結果</td></tr>
      <tr><th scope="row">觀測HT實際回報</th><td>{{ value(baseline.observation_HT.mean) }}</td><td>保留全體h分母的觀測修正</td></tr>
      <tr><th scope="row">模型直接歷史值</th><td>{{ value(baseline.reference_model_direct.mean) }}</td><td>前推歷史行為機率與Q，不冒稱實際回報</td></tr>
      <tr><th scope="row">模型增強歷史值</th><td>{{ value(baseline.reference_model_augmented.mean) }}</td><td>加入實際行動殘差修正</td></tr>
      <tr><th scope="row">Bridge：模型增強−實際HT</th><td>{{ value(baseline.bridge.mean) }}</td><td>90% {{ baseline.bridge.interval90.map(x => value(x)).join(' ～ ') }}；另查偏移，不當作策略收益</td></tr>
    </tbody></table></div>
    <p class="note">這是支持母體在截點到半局末的守方變化，絕對負值不能直接解讀為整季勝負。WPA由實際事件與共同凍結研究WE重建，並非外站官方WPA。D0完全不介入的paired增量必須精確0；未錨定模型偏移另外列為bridge。</p>
    <h3>相同母體：策略相對歷史參考的增量</h3>
    <div class="scroll" role="region" aria-label="A B C D對歷史增量與區間" tabindex="0"><table><thead><tr><th scope="col">策略</th><th scope="col">Direct</th><th scope="col">SNIPS</th><th scope="col">Paired DR</th><th scope="col">DR95%範圍</th><th scope="col">實際錨定後值</th></tr></thead><tbody><tr v-for="row in fold?.values.filter(x => x.metric === metric)" :key="row.policy"><th scope="row">{{ policy(row.policy) }}</th><td>{{ value(row.estimates.direct) }}</td><td>{{ value(row.estimates.SNIPS) }}</td><td>{{ value(row.estimates.DR) }}</td><td>{{ row.intervals95.DR?.map(x => value(x)).join(' ～ ') }}</td><td>{{ value(row.anchored_policy_value) }}</td></tr></tbody></table></div>
    <p class="note">實際錨定後值＝觀測修正實際回報＋paired DR增量，仍依賴行為機率／可交換性／MAR等假設；不是已發生的反事實。每個index行動後回歷史自然調度，不能加總為整季勝場。區間固定原nuisance及B，未含完整重訓。</p>
    <details><summary>介入兩個方向的增益與不利情境</summary><p v-for="row in fold?.contributions.filter(x => x.metric === metric)" :key="row.direction">{{ row.direction === 'pool' ? '偏向換人' : '偏向續投' }} {{ row.points }}點：全母體加權貢獻{{ value(row.contribution.mean) }}，95% {{ row.contribution.interval95.map(x => value(x)).join(' ～ ') }}。</p><p v-for="row in fold?.sensitivity" :key="row.adverse_target_value">介入目標價值較估計低{{ num(100 * row.adverse_target_value, 1) }}pp：D WPA增量{{ num(100 * row.D_DR) }}pp；這是估值偏移情境，不是隱藏混雜的正式界限。</p></details>
    <h3>真正介入處有多少可比資料？</h3>
    <div class="scroll" role="region" aria-label="D介入分布有效支持" tabindex="0"><table><thead><tr><th scope="col">分布</th><th scope="col">介入截點</th><th scope="col">有效觀測列</th><th scope="col">ESS</th><th scope="col">最大SMD</th><th scope="col">最大normalized權重</th><th scope="col">門檻</th></tr></thead><tbody><tr v-for="row in fold?.active_balance" :key="row.kind"><th scope="row">{{ row.kind }}</th><td>{{ row.target_points }}</td><td>{{ row.observed.n }}</td><td>{{ count(row.observed.ess) }}</td><td>{{ num(row.max_smd) }}</td><td>{{ num(row.observed.normalized_max, 2) }}</td><td>{{ row.passed ? '通過此項' : '未通過' }}</td></tr></tbody></table></div>
    <p class="note">reference是介入區域的歷史觀測，target_pool是實際行動剛好落入目標候補的觀測，target_continue是實際續投觀測。大量不介入截點不會被拿來湊介入ESS；q_D按c限縮可穩定權重，不能憑空補出缺少的對照。</p>
    <h3>什麼程度才建議開始Slice17？</h3>
    <div class="scroll" role="region" aria-label="17研究進入資格逐條檢查" tabindex="0"><table><thead><tr><th scope="col">條件</th><th scope="col">事先固定要求</th><th v-for="f in study.folds" :key="f.year" scope="col">{{ f.year }}</th></tr></thead><tbody><tr v-for="gate in gates" :key="gate.key"><th scope="row">{{ gate.label }}</th><td>{{ gate.threshold }}</td><td v-for="f in study.folds" :key="f.year">{{ f.entry_gates[gate.key] ? '通過此項' : '未通過' }}</td></tr></tbody></table></div>
    <p>以上兩年篩選條件通過、整條流程鎖定且不再依2025調參，才建議進一次受限名義池研究測試。這些是預先約定的研究門檻，不是統計自然常數；不能看完結果後下修。17測試資格與實戰推薦分開，實際熱身／醫療仍是產品額外條件。</p>
    <details><summary>固定案例：基準概率與D介入</summary><div class="scroll" role="region" aria-label="2024固定D方向案例" tabindex="0"><table><thead><tr><th scope="col">比賽／投手／角色</th><th scope="col">D方向</th><th scope="col">混合強度</th><th scope="col">基準換投概率→D</th><th scope="col">B原池篩選分數</th><th scope="col">D候補數／c質量</th></tr></thead><tbody><tr v-for="row in study.examples" :key="row.decision_id"><th scope="row">{{ row.game_pk }}／{{ row.outgoing_pitcher_id }}／{{ row.role }}</th><td>{{ row.D_direction > 0 ? '偏向換人' : row.D_direction < 0 ? '偏向續投' : '保留基準' }}</td><td>{{ num(100 * row.D_fraction, 0) }}%</td><td>{{ num(100 * row.e_new, 1) }}% → {{ num(100 * row.D_change_probability, 1) }}%</td><td>{{ num(100 * row.B_wpa) }}pp</td><td>{{ row.D_pool_n }}／{{ num(row.D_pool_mass, 2) }}</td></tr></tbody></table></div><p class="note">依D方向各取MD5前四，未按結果挑選；B只篩選，不是新q_D的個別收益估計。沒有可操作推薦或個別因果區間。</p></details>
    <details><summary>完整方法與限制</summary><ul><li v-for="note in study.methodNotes" :key="note">{{ note }}</li></ul></details>
  </section>
</template>

<style scoped>
.baseline-review{padding:1.5rem;margin:1.5rem 0;border:1px solid var(--color-border,#334155);border-radius:12px;scroll-margin-top:5rem;min-width:0}.eyebrow{color:#ffab40;font-weight:700}h2{font-size:1.65rem;margin:.5rem 0}h3{font-size:1.2rem;margin:1.5rem 0 .75rem}p,li{line-height:1.65}.note{font-size:.9rem;color:var(--color-muted-text)}.controls{display:flex;flex-wrap:wrap;gap:1rem;margin:1rem 0}label{display:grid;gap:.35rem}select{color:inherit;background:var(--color-surface,#101820);border:1px solid #64748b;padding:.5rem;border-radius:6px}.scroll{max-width:100%;overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;line-height:1.4}th,td{text-align:left;padding:.75rem;border-bottom:1px solid var(--color-border,#334155);white-space:nowrap}thead th{font-size:12px;color:#ffab40}summary{cursor:pointer;padding:.75rem 0;font-weight:600}details{margin:.75rem 0}
</style>
