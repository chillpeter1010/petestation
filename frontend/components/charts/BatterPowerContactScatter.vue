<template>
  <section class="power-contact">
    <h2>觸球 × 力量</h2>
    <p>橫軸為觸球率；縱軸預設平均揮棒速度。保留原始單位，觀察跨面向分布，尚未建立這兩軸的 GMM。</p>
    <div class="controls">
      <label>縱軸：力量指標
        <select v-model="powerKey">
          <option value="avg_bat_speed">平均揮棒速度 · mph</option>
          <option value="max_ev">最高擊球初速 Max EV · mph</option>
        </select>
      </label>
      <label>球員資訊（亦可點圖選取）
        <select v-model="selectedId">
          <option :value="null">選擇球員</option>
          <option v-for="p in points" :key="p.player_id" :value="p.player_id">{{ p.name }} · {{ p.teams.join('/') }}</option>
        </select>
      </label>
    </div>
    <EChart :option="chart" height="480px" @chart-click="pointClick" />
    <p>{{ study.year }} 打者 · 資料截至 {{ study.data_through || '—' }} · {{ points.length }} 人可繪圖／{{ study.players }} 人；{{ study.players - points.length }} 人缺少其中一軸有效觀測，未補零。圓點：兩項分母皆至少 20；菱形：至少一項僅 1–19。20 筆不是可靠性認證。</p>
    <p>觸球率＝觸球／全揮棒；棒速使用官方競爭揮棒摘要，Max EV 使用本地追蹤非觸擊 BBE。兩軸分母不同；向右表示較常觸球，向上表示棒速／最高初速較高，並非整體打擊能力評分。Max EV 也受擊球機會數影響。此圖不沿用下方單面向群別。</p>
    <div v-if="selected" class="selection" aria-live="polite">
      <NuxtLink class="site-action-link" :to="{ path: '/batter-personal', query: { year: String(study.year), batter_id: String(selected.player_id) } }">{{ selected.name }} · {{ selected.teams.join('/') }} <span aria-hidden="true">↗</span></NuxtLink>
      <p>觸球率 {{ selected.x.toFixed(2) }}%（{{ selected.contact.n }} 筆：{{ selected.contact.denominator }}）；{{ powerLabel }} {{ selected.y.toFixed(2) }} mph（{{ selected.power.n }} 筆：{{ selected.power.denominator }}）。{{ selected.pa }} PA · {{ selected.bbe }} BBE。</p>
    </div>
    <p v-if="!points.length" role="status">目前沒有兩軸皆有有效數值的打者。</p>
  </section>
</template>

<script setup lang="ts">
import type { EChartsOption, ScatterSeriesOption } from 'echarts'
import type { CoreGmmStudy } from '~/types/batterCoreGmm'
import EChart from '~/components/charts/EChart.vue'

const props = defineProps<{ study: CoreGmmStudy }>()
const powerKey = ref('avg_bat_speed')
const selectedId = ref<number | null>(null)
const powerLabel = computed(() => powerKey.value === 'max_ev' ? '最高擊球初速 Max EV' : '平均揮棒速度')
const points = computed(() => {
  const powerRows = new Map(props.study.facets.find(f => f.key === 'power')?.rows.map(r => [r.player_id, r]))
  return (props.study.facets.find(f => f.key === 'execution')?.rows || []).flatMap(r => {
    const contact = r.values.contact_pct, power = powerRows.get(r.player_id)?.values[powerKey.value]
    const x = contact?.value, y = power?.value
    if (x == null || y == null || !Number.isFinite(x) || !Number.isFinite(y) || !contact || !power || contact.n <= 0 || power.n <= 0) return []
    return [{ ...r, contact, power, x, y, small: contact.n < 20 || power.n < 20 }]
  })
})
const selected = computed(() => points.value.find(p => p.player_id === selectedId.value))
const chart = computed<EChartsOption>(() => {
  const series: ScatterSeriesOption[] = [false, true].map(small => ({
    name: small ? '至少一項 1–19 筆' : '兩項皆至少 20 筆', type: 'scatter',
    symbol: small ? 'diamond' : 'circle', symbolSize: 9,
    itemStyle: { color: small ? '#e8a13c' : '#72b5da', opacity: 0.8 },
    data: points.value.filter(p => p.small === small).map(p => ({
      value: [p.x, p.y], player_id: p.player_id, name: p.name,
      teams: p.teams.join('/'), contact_n: p.contact.n, power_n: p.power.n,
      symbolSize: selectedId.value === p.player_id ? 15 : 9,
      itemStyle: selectedId.value === p.player_id ? { borderColor: '#ffffff', borderWidth: 2 } : undefined
    }))
  }))
  return {
    backgroundColor: 'transparent', grid: { left: 85, right: 25, top: 45, bottom: 65 },
    legend: { textStyle: { color: '#c1d1e3' } },
    tooltip: { renderMode: 'richText', formatter: (event: unknown) => {
      const d = (event as { data?: { name: string; teams: string; value: number[]; contact_n: number; power_n: number } }).data
      return d ? `${d.name} · ${d.teams}\n觸球率 ${d.value[0]!.toFixed(2)}% · 分母 ${d.contact_n}\n${powerLabel.value} ${d.value[1]!.toFixed(2)} mph · 分母 ${d.power_n}\n${Math.min(d.contact_n, d.power_n) < 20 ? '含 1–19 筆小樣本觀測' : '兩項分母皆至少 20'}` : ''
    } },
    xAxis: { type: 'value', name: '觸球率 Contact%（右：較高）', nameLocation: 'middle', nameGap: 35, scale: true, axisLabel: { color: '#afc4df' }, splitLine: { lineStyle: { color: '#29384b' } } },
    yAxis: { type: 'value', name: `${powerLabel.value} · mph（上：較高）`, nameLocation: 'middle', nameGap: 55, scale: true, axisLabel: { color: '#afc4df' }, splitLine: { lineStyle: { color: '#29384b' } } },
    series
  }
})
function pointClick(event: Record<string, unknown>) {
  const id = (event.data as { player_id?: number } | undefined)?.player_id
  if (id != null) selectedId.value = id
}
</script>

<style scoped>
.power-contact{border:1px solid #314057;padding:18px;margin:18px 0;min-width:0}.power-contact h2{font-size:21px;margin:0}.power-contact p{color:#aebfd4}.controls{display:flex;flex-wrap:wrap;gap:14px;margin:16px 0}.controls label{display:grid;gap:6px;flex:1 1 240px;min-width:0}select{width:100%;min-width:0;box-sizing:border-box;padding:9px;background:#070b10;border:1px solid #52627a;color:#e4edf8;font:inherit}.selection{border-top:1px solid #314057;padding-top:12px}select:focus-visible,a:focus-visible{outline:2px solid #e8a13c;outline-offset:3px}@media(max-width:700px){.power-contact{padding:12px}}
</style>
