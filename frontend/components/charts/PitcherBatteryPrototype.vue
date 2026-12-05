<script setup lang="ts">
import type { BatteryPlayer, BatteryRow, BatteryStudy, BatteryRevision } from '~/types/pitcherBattery'

const props = defineProps<{ study: BatteryStudy; revision?: BatteryRevision | null }>()
const model = ref<'v0' | 'v1'>(props.revision ? 'v1' : 'v0')
const revised = computed(() => model.value === 'v1' && !!props.revision)
const study = computed(() => revised.value && props.revision ? props.revision : props.study)
const role = ref<'SP' | 'RP' | 'all'>('SP')
const search = ref('')
const selectedId = ref(study.value.examples[0]?.pitcher_id ?? study.value.players[0]?.id ?? 0)
const player = shallowRef<BatteryPlayer | null>(study.value.examples.find(p => p.pitcher_id === selectedId.value) ?? null)
const loading = ref(false)
const error = ref('')
const appearance = ref('')
const descending = ref(false)
const includeAllstar = ref(true)
let request = 0
const num = (value: number | null | undefined, digits = 1) => value == null ? '—' : value.toLocaleString('en-US', { maximumFractionDigits: digits, minimumFractionDigits: digits })
const pct = (value: number | null | undefined) => value == null ? '未知' : `${num(value)}%`
const status = (value: string) => ({ prototype: '原型刻度', warmup_unknown: '暖機不足', source_uncertain: '來源不確定', unknown_exit: '退場未知' }[value] ?? value)
const options = computed(() => study.value.players.filter(p => (role.value === 'all' || p[role.value] > 0) && `${p.name} ${p.id}`.toLowerCase().includes(search.value.toLowerCase())))
const rows = computed(() => (player.value?.rows ?? []).filter(r => (role.value === 'all' || r.role === role.value) && (includeAllstar.value || r.game_type === 'R')).sort((a, b) => a.entry_at - b.entry_at))
const tableRows = computed(() => descending.value ? [...rows.value].reverse() : rows.value)
const selected = computed(() => rows.value.find(r => r.appearance_id === appearance.value) ?? rows.value.find(r => r.opening != null) ?? rows.value[0])
const opening = computed(() => selected.value?.opening)
const exit = computed(() => selected.value?.exit)
const x = (r: BatteryRow) => {
  const first = rows.value[0]?.entry_at ?? 0
  const last = rows.value.at(-1)?.entry_at ?? first + 1
  return 58 + (r.entry_at - first) / Math.max(1, last - first) * 740
}
const y = (value: number) => 235 - value * 1.9
function line(field: 'opening' | 'exit' | 'opening_ceiling') {
  let linked = false
  return rows.value.map(r => {
    const value = r[field]
    if (value == null) { linked = false; return '' }
    const part = `${linked ? 'L' : 'M'}${x(r).toFixed(2)},${y(value).toFixed(2)}`
    linked = true
    return part
  }).join(' ')
}
async function loadPlayer() {
  const ticket = ++request
  error.value = ''
  const source = study.value
  const embedded = source.examples.find(p => p.pitcher_id === selectedId.value)
  if (embedded) { player.value = embedded; loading.value = false; return }
  const option = source.players.find(p => p.id === selectedId.value)
  if (!option) { player.value = null; loading.value = false; return }
  loading.value = true
  player.value = null
  try {
    const value = await $fetch<BatteryPlayer>(option.url)
    if (ticket !== request) return
    if (value.version !== source.version || value.year !== source.year || value.pitcher_id !== selectedId.value) throw new Error('資料版本或投手身分不符')
    player.value = value
  } catch {
    if (ticket === request) error.value = '這位投手的原型資料未能載入。可重試，或選取下方隨版本附帶的固定示例。'
  } finally {
    if (ticket === request) loading.value = false
  }
}
watch(selectedId, loadPlayer)
watch(model, loadPlayer)
watch(role, () => {
  if (!options.value.some(p => p.id === selectedId.value)) selectedId.value = options.value[0]?.id ?? selectedId.value
})
onMounted(() => { void loadPlayer() })
</script>

<template>
  <section id="battery-prototype" class="battery-panel" aria-labelledby="battery-title">
    <span class="eyebrow">Slice 18.6–18.8 · {{ study.year }} 同案例 v0／v1 歷史負荷回放</span>
    <h2 id="battery-title">投手開場與退場體力條 prototype</h2>
    <p class="notice"><strong>負荷模型刻度，生理體力尚未校準。</strong> 百分比表示記錄負荷下的假設餘裕；開場讀過去資料，退場才計入本場用球。前十球球質代理量的有限比較已完成，正式增益與換投收益仍未通過。</p>
    <template v-if="revision">
      <p>2021–23內部時間前推，共 {{ revision.calibration.model_fits }} 次固定 Ridge 擬合；恢復倍率保留 {{ revision.calibration.selected_scale }}。兩個候選均未通過預定改善門檻，2024只作已暴露診斷，2025封存。</p>
      <p v-for="d in revision.calibration.incremental_diagnostics.filter(d => d.year === 2024)" :key="d.role">2024 {{ d.role }} 加入狀態的相對MSE差 {{ num(d.relative_mse_delta * 100, 4) }}%，95%描述區間 [{{ d.ci95.map(v => num(v * 100, 4)).join(', ') }}]%；固定擬合、比賽×投手群聚bootstrap，並非19正式增益裁決。</p>
      <div class="table-scroll"><table><caption>2024例行賽共同個案；未知不補0。觸底率改善屬刻度修正，並非預測／策略收益。</caption><thead><tr><th scope="col">角色</th><th scope="col">登板／可用退場</th><th scope="col">開場中位 v0 → v1</th><th scope="col">退場中位 v0 → v1</th><th scope="col">觸底次數 v0 → v1</th></tr></thead><tbody><tr v-for="c in revision.comparison" :key="c.role"><th scope="row">{{ c.role }}</th><td>{{ c.v1.n }}／{{ c.v1.numeric_exit }}</td><td>{{ pct(c.v0.opening_median) }} → {{ pct(c.v1.opening_median) }}</td><td>{{ pct(c.v0.exit_median) }} → {{ pct(c.v1.exit_median) }}</td><td>{{ c.v0.exit_floor_count }} → {{ c.v1.exit_floor_count }}</td></tr></tbody></table></div>
      <details><summary>球質預測診斷與恢復速度敏感度</summary><p>目標為前十球研究 Stuff+ 相對登板前同球種／模型版本參考的偏離，至少8球有效、20球過去參考；不足十球留未知。只適用可觀測存續個案，非生理／因果疲勞真值。</p><div class="table-scroll"><table><caption>同一目標及樣本；MSE越低越好，單位為研究Plus點平方。2024不參與選參。</caption><thead><tr><th scope="col">年份／角色</th><th scope="col">模型</th><th scope="col">樣本</th><th scope="col">MSE</th></tr></thead><tbody><tr v-for="m in revision.calibration.metrics.filter(m => m.variant === 'raw' || m.variant === '1.0')" :key="`${m.year}-${m.role}-${m.variant}`"><th scope="row">{{ m.year }}／{{ m.role }}</th><td>{{ m.variant === 'raw' ? '原始開場負荷' : '原始負荷＋體力狀態' }}</td><td>{{ m.n }}</td><td>{{ num(m.mse, 5) }}</td></tr></tbody></table></div><p v-for="c in revision.calibration.candidates" :key="c.scale">倍率 {{ c.scale }}：開發集相對MSE差 {{ num(c.relative_mse_delta * 100, 4) }}%；配對比賽×投手 Poisson bootstrap、固定預測模型、Bonferroni 97.5%區間 [{{ c.simultaneous_ci.map(v => num(v * 100, 4)).join(', ') }}]%；{{ c.qualifies ? '通過選擇門檻' : '未通過選擇門檻' }}。</p></details>
    </template>
    <p class="note">目前版本下限：<span v-for="row in study.summary.filter(s => s.game_type === 'R')" :key="row.role">{{ row.role }} 有 {{ row.numeric_exit }} 筆退場刻度，其中 {{ row.exit_floor_count }} 筆碰到0；</span>這是模型下限，不能解讀為投手實際耗盡。</p>
    <div class="controls">
      <label v-if="revision">版本<select v-model="model"><option value="v0">v0 固定點數原型</option><option value="v1">v1 容量／指數恢復</option></select></label>
      <label>登板角色<select v-model="role"><option value="SP">先發 SP</option><option value="RP">後援 RP</option><option value="all">全部角色</option></select></label>
      <label>搜尋投手<input v-model="search" type="search" placeholder="姓名或 MLBAM ID"></label>
      <label class="player-select">投手<select v-model.number="selectedId"><option v-for="p in options" :key="p.id" :value="p.id">{{ p.name }} · SP {{ p.SP }}／RP {{ p.RP }}</option></select></label>
      <label class="check"><input v-model="includeAllstar" type="checkbox">顯示明星賽登板</label>
    </div>
    <p class="note">名單 {{ options.length }}／{{ study.players.length }} 人；搜尋只篩名單，不重算體力。百分比使用個人／角色模型尺度，不做排名或PR。</p>
    <p v-if="!options.length" role="status">沒有符合搜尋條件的投手。</p>
    <p v-if="loading" role="status">正在載入逐場體力紀錄…</p>
    <div v-else-if="error" role="alert"><p>{{ error }}</p><button type="button" @click="loadPlayer">重試</button><button v-for="example in study.examples" :key="example.pitcher_id" type="button" @click="selectedId = example.pitcher_id; role = 'all'">{{ example.name }}</button></div>
    <template v-else-if="player && rows.length">
      <h3><NuxtLink :to="{ path: '/pitcher-personal', query: { year: study.year, pitcher_id: player.pitcher_id, role: selected?.role ?? 'SP' } }">{{ player.name }}</NuxtLink> · {{ rows.length }} 次登板</h3>
      <div class="chart-scroll" tabindex="0" role="region" aria-label="整季開場、退場與恢復上限曲線">
        <svg viewBox="0 0 840 290" class="season-chart" role="img" aria-labelledby="battery-chart-title battery-chart-desc">
          <title id="battery-chart-title">{{ player.name }}：開場、退場及恢復上限</title>
          <desc id="battery-chart-desc">縱軸為0至100的假設模型百分比，越高表示負荷餘裕較多；橫軸為實際登板日期。圓點開場、方點退場、虛線恢復上限，未知中斷曲線。可用Tab選取開場點，或由下方表格選擇登板。</desc>
          <g v-for="tick in [0, 25, 50, 75, 100]" :key="tick"><line x1="58" x2="798" :y1="y(tick)" :y2="y(tick)" stroke="currentColor" opacity=".15"/><text x="48" :y="y(tick) + 4" text-anchor="end">{{ tick }}</text></g>
          <text x="58" y="23">模型餘裕（%）</text><text x="58" y="260">{{ rows[0]?.date }}</text><text x="798" y="260" text-anchor="end">{{ rows.at(-1)?.date }}</text><text x="420" y="283" text-anchor="middle">登板日期（按實際時間間隔）</text>
          <path :d="line('opening_ceiling')" fill="none" stroke="#e9b75e" stroke-width="2" stroke-dasharray="6 4"/>
          <path :d="line('opening')" fill="none" stroke="#69c9ef" stroke-width="2"/>
          <path :d="line('exit')" fill="none" stroke="#b9a7d9" stroke-width="1.5"/>
          <line v-if="selected" :x1="x(selected)" :x2="x(selected)" y1="42" y2="238" stroke="currentColor" stroke-dasharray="2 4"/>
          <g v-for="row in rows" :key="row.appearance_id">
            <circle v-if="row.opening != null" :cx="x(row)" :cy="y(row.opening)" r="3.5" fill="#69c9ef" tabindex="0" role="button" :aria-label="`${row.date} ${row.game_type === 'A' ? '明星賽' : row.role} 開場${pct(row.opening)}`" @click="appearance = row.appearance_id" @keydown.enter.prevent="appearance = row.appearance_id" @keydown.space.prevent="appearance = row.appearance_id"><title>{{ row.date }} 開場 {{ pct(row.opening) }}</title></circle>
            <rect v-if="row.exit != null" :x="x(row) - 2.5" :y="y(row.exit) - 2.5" width="5" height="5" fill="#b9a7d9"><title>{{ row.date }} 退場 {{ pct(row.exit) }}</title></rect>
          </g>
        </svg>
      </div>
      <p class="legend"><span class="opening-key">● 開場</span><span class="exit-key">■ 退場</span><span class="cap-key">┄ 恢復上限</span></p>
      <p class="note">這是完整歷史展示；每個開場分數只按當時以前資料算。連線不代表休息日實測值，未知處留空。曲線包含在假設刻度內的少量場中時鐘恢復。</p>
      <div v-if="selected" class="selected-game">
        <h3>{{ selected.date }} · {{ selected.game_type === 'A' ? '明星賽' : '例行賽' }} · {{ selected.role }} · Game {{ selected.game_pk }}</h3>
        <div class="battery-bars">
          <article><h4>開場 {{ pct(opening) }}</h4><div class="track" aria-hidden="true"><span :style="{ width: `${opening ?? 0}%` }"/></div><p>{{ status(selected.opening_status) }} · 上限 {{ pct(selected.opening_ceiling) }}</p></article>
          <article class="exit-bar"><h4>退場 {{ pct(exit) }}</h4><div class="track" aria-hidden="true"><span :style="{ width: `${exit ?? 0}%` }"/></div><p>{{ status(selected.exit_status) }} · 本場 {{ num(selected.pitches, 0) }} 球</p></article>
        </div>
        <dl class="context">
          <div><dt>當時年齡／恢復係數</dt><dd>{{ num(selected.age) }} 歲／{{ num(selected.age_factor, 3) }} 倍<span v-if="selected.age_status !== 'historical_DOB'">（中性年齡情境）</span></dd></div>
          <div><dt>季內先前登板／用球</dt><dd>{{ selected.season_appearances_before }} 次／{{ selected.season_pitches_before }} 球</dd></div>
          <div><dt>前次例行賽／近三場用球</dt><dd>{{ num(selected.previous_pitches, 0) }}／{{ selected.recent3_pitches }} 球</dd></div>
          <div><dt>過去72／120小時用球</dt><dd>{{ selected.pitches_3d }}／{{ selected.pitches_5d }} 球（含已記錄明星賽）</dd></div>
          <div><dt>距前次投球／先前連投</dt><dd>{{ num(selected.rest_hours) }} 小時／{{ selected.prior_consecutive_days }} 天</dd></div>
          <div><dt>{{ revised ? '本次容量緩衝（非最大耐力）' : '本次模型正常用量' }}</dt><dd>{{ num(selected.budget, 1) }} {{ revised ? '負荷單位' : '球' }} · {{ revised ? selected.capacity_source : selected.budget_source === 'role_prior' ? '角色預設' : '過去同角色中位數' }}</dd></div>
          <div><dt>開場短期／慢性負荷記憶</dt><dd>{{ num(selected.opening_fast_debt) }}／{{ num(selected.opening_slow_debt) }} {{ revised ? '負荷單位' : '點' }}</dd></div>
          <div v-if="revised"><dt>過去用法／長先發支持</dt><dd>{{ selected.usage_proxy }}／{{ selected.long_SP_n_observed }} 次；容量支持 {{ num((selected.capacity_support ?? 0) * 100) }}%（非體能信心機率）</dd></div>
          <div v-else><dt>前次退場後債務淨減少（下限0）</dt><dd>短期 {{ num(selected.gap_recovered_fast) }}／慢性 {{ num(selected.gap_recovered_slow) }} 點</dd></div>
        </dl>
      </div>
      <div class="table-scroll" tabindex="0" role="region" aria-label="逐場體力與負荷明細"><table><caption>開場與退場為模型百分比；休息為實際小時，連投為本次之前連續登板日期數。點選日期切換單場。</caption><thead><tr><th scope="col" :aria-sort="descending ? 'descending' : 'ascending'"><button type="button" @click="descending = !descending">日期 {{ descending ? '↓' : '↑' }}</button></th><th scope="col">角色</th><th scope="col">開場</th><th scope="col">退場</th><th scope="col">本場球數</th><th scope="col">休息小時</th><th scope="col">近72小時</th><th scope="col">先前連投</th><th scope="col">開場狀態</th></tr></thead><tbody>
        <tr v-for="row in tableRows" :key="row.appearance_id" :class="{ chosen: row.appearance_id === selected?.appearance_id }"><th scope="row"><button type="button" :aria-pressed="row.appearance_id === selected?.appearance_id" @click="appearance = row.appearance_id">{{ row.date }}{{ row.game_type === 'A' ? ' ★' : '' }}</button></th><td>{{ row.role }}</td><td>{{ pct(row.opening) }}</td><td>{{ pct(row.exit) }}</td><td>{{ num(row.pitches, 0) }}</td><td>{{ num(row.rest_hours) }}</td><td>{{ row.pitches_3d }}</td><td>{{ row.prior_consecutive_days }}</td><td>{{ status(row.opening_status) }}</td></tr>
      </tbody></table></div>
    </template>
    <p v-else-if="!loading && !error" role="status">此投手在目前角色條件下沒有登板紀錄。</p>
    <details><summary>固定規則、資料來源與未驗證事項</summary>
      <p v-if="revised && revision">每球固定1單位；容量先驗 SP {{ revision.rules.capacity_prior.SP }}／RP {{ revision.rules.capacity_prior.RP }}，長先發與多局RP證據可收縮提高。快速恢復基準半衰期 SP {{ revision.rules.fast_half_life_hours.SP }}／RP {{ revision.rules.fast_half_life_hours.RP }} 小時，依已知單次負荷與年齡調整；慢性記憶半衰期 {{ revision.rules.slow_half_life_days }} 天。</p>
      <template v-else><div class="table-scroll"><table><thead><tr><th scope="col">角色</th><th scope="col">預設正常用量</th><th scope="col">正常登板短期消耗</th><th scope="col">28歲基準每日恢復</th><th scope="col">每球慢性負荷</th></tr></thead><tbody><tr v-for="r in (['SP', 'RP'] as const)" :key="r"><th scope="row">{{ r }}</th><td>{{ props.study.protocol.parameters[r].default_budget }} 球</td><td>{{ props.study.protocol.parameters[r].normal_outing_cost }} 點</td><td>{{ props.study.protocol.parameters[r].recovery_per_day }} 點</td><td>{{ props.study.protocol.parameters[r].slow_per_pitch }} 點</td></tr></tbody></table></div>
      <p>慢性負荷半衰期 {{ props.study.protocol.parameters.slow_half_life_days }} 天；有實際投球的每次登板另加 {{ props.study.protocol.parameters.appearance_slow_cost }} 點。恢復係數＝1−0.012×（當時年齡−28），限制0.8–1.1倍。</p></template>
      <p>官方DOB {{ study.date }} 取得，按歷史日期換算年齡；來源負荷2021–2024，明星賽為官方逐球紀錄：{{ study.allstar.map(a => `${a.year} ${a.status === 'official_pitch_events' ? `${a.pitches}球` : '負荷未知'}`).join('；') }}。</p>
      <ul><li v-for="note in study.methodNotes" :key="note">{{ note }}</li></ul>
    </details>
  </section>
</template>

<style scoped>
.battery-panel{padding:24px;border:1px solid var(--color-border);border-radius:12px;min-width:0;scroll-margin-top:90px}.eyebrow{color:var(--color-primary);font-size:13px;font-weight:700}h2{font-size:26px;margin:10px 0}h3{font-size:18px;margin:20px 0 12px}h4{margin:0 0 10px;font-size:19px}p,li{font-size:14px;line-height:1.65}.notice{padding:12px 16px;border-left:3px solid #e9b75e;background:rgb(233 183 94 / 7%)}.controls{display:flex;gap:14px;flex-wrap:wrap;align-items:end;margin-top:20px}label{display:grid;gap:6px;font-size:13px}.player-select{flex:1;min-width:230px}.check{display:flex;align-items:center;padding:10px 0}input,select,button{font:inherit;color:var(--color-foreground);background:var(--color-surface);border:1px solid var(--color-border);border-radius:6px;padding:9px}select{max-width:100%}button{cursor:pointer}a{color:var(--color-primary)}.note{font-size:12px;color:var(--color-muted-text)}.chart-scroll,.table-scroll{max-width:100%;overflow-x:auto}.season-chart{display:block;min-width:700px;width:100%;height:auto;color:var(--color-muted-text)}svg text{fill:currentColor;font-size:12px}svg circle[role=button]{cursor:pointer}.legend{display:flex;gap:24px;flex-wrap:wrap;font-size:13px}.opening-key{color:#69c9ef}.exit-key{color:#b9a7d9}.cap-key{color:#e9b75e}.battery-bars{display:grid;grid-template-columns:1fr 1fr;gap:20px}.battery-bars article{padding:18px;border:1px solid var(--color-border);border-radius:10px}.track{height:20px;border:1px solid var(--color-border);border-radius:6px;overflow:hidden}.track span{display:block;height:100%;background:#69c9ef}.exit-bar .track span{background:#b9a7d9}.battery-bars p{font-size:12px;margin-bottom:0}.context{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:20px 0}.context>div{border-bottom:1px solid var(--color-border);padding-bottom:10px}dt{font-size:12px;color:var(--color-muted-text)}dd{font-size:14px;margin:5px 0 0;line-height:1.6}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.4;white-space:nowrap}caption{text-align:left;white-space:normal;font-size:12px;padding:12px 0;color:var(--color-muted-text)}th,td{text-align:left;padding:10px;border-bottom:1px solid var(--color-border)}thead th{font-size:12px;color:var(--color-primary)}th button{border:0;background:transparent;padding:3px;color:inherit}.chosen{background:rgb(105 201 239 / 8%)}summary{cursor:pointer;font-weight:700;padding:16px 0}details{margin-top:15px}ul{padding-left:22px;display:grid;gap:8px}:focus-visible{outline:2px solid var(--color-primary);outline-offset:4px}@media(max-width:700px){.battery-panel{padding:16px}.battery-bars,.context{grid-template-columns:1fr}.player-select{width:100%}.controls{align-items:stretch}h2{font-size:22px}}
</style>
