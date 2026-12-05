<template>
  <section class="fingerprint" :class="{compact}">
    <header>
      <h2>Bat-to-ball alignment</h2>
      <NuxtLink :to="labLink">Open Timing Lab <ArrowUpRight :size="14" aria-hidden="true" /></NuxtLink>
    </header>
    <div v-if="loading" class="fingerprint-loading"><i v-for="item in 3" :key="item" /></div>
    <p v-else-if="!timing?.player || !timing.league" class="empty">No Swing Timing summary is available for this season.</p>
    <div v-else class="metrics">
      <article v-for="metric in metrics" :key="metric.label">
        <span>{{ metric.label }}</span><strong>{{ metric.value }}</strong>
        <small :class="metric.tone">{{ metric.delta }} <i>vs MLB {{ metric.league }}</i></small>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ArrowUpRight } from '@lucide/vue'
import type { SwingTimingPlayerDetailResponse } from '~/types/api'

const props = defineProps<{ timing: SwingTimingPlayerDetailResponse | null; loading?: boolean;compact?:boolean }>()
const player = computed(() => props.timing?.player)
const league = computed(() => props.timing?.league)
const metrics = computed(() => [
  timingMetric('On Time', player.value?.on_time_pct, league.value?.on_time_pct, true, '%'),
  timingMetric('Centered', player.value?.centered_pct, league.value?.centered_pct, true, '%'),
  timingMetric('Perfect', player.value?.perfect_pct, league.value?.perfect_pct, true, '%')
])
const labLink = computed(() => ({
  path: '/batters/lab/swing-timing',
  query: { year: props.timing?.year, batter_id: props.timing?.batter_id, find: props.timing?.name }
}))

function timingMetric(label: string, value: number | null | undefined, baseline: number | null | undefined, higherBetter: boolean, suffix: string) {
  if (value == null || baseline == null) return { label, value: '-', league: '-', delta: 'No data', tone: '' }
  const gap = value - baseline
  const favorable = higherBetter ? gap : -gap
  return {
    label,
    value: `${value.toFixed(1)}${suffix}`,
    league: `${baseline.toFixed(1)}${suffix}`,
    delta: `${gap >= 0 ? '+' : ''}${gap.toFixed(1)}${suffix}`,
    tone: favorable > 0.05 ? 'positive' : favorable < -0.05 ? 'negative' : ''
  }
}
</script>

<style scoped>
.fingerprint { overflow: hidden; border: 1px solid var(--color-border); border-radius: 0; background: var(--color-surface); box-shadow: var(--shadow-sm); }
.fingerprint > header { display: flex; align-items: center; justify-content: space-between; gap: 18px; border-bottom: 1px solid var(--color-border); padding: 13px 15px; }
.fingerprint h2 { margin: 0; color: var(--color-foreground); font-size: 20px; }
.fingerprint header a { display: inline-flex; align-items: center; gap: 6px; flex: 0 0 auto; border-radius: 0; padding: 8px 12px; color: #111; background: var(--color-primary); font-size: 12px; font-weight: 850; text-decoration: none; }
.metrics, .fingerprint-loading { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.metrics article { display: grid; gap: 4px; min-width: 0; border-right: 1px solid var(--color-border); padding: 12px 14px; }
.metrics article:last-child { border-right: 0; }
.metrics span { color: var(--color-muted-text); font-size: 11px; font-weight: 900; text-transform: uppercase; }
.metrics strong { color: var(--color-foreground); font: 750 21px "Fira Code", monospace; }
.metrics small { color: var(--color-muted-text); font-size: 11px; }
.metrics small.positive { color: #55b778; }
.metrics small.negative { color: #e06b70; }
.metrics small i { color: var(--color-muted-text); font-style: normal; }
.fingerprint-loading { gap: 10px; padding: 14px; }
.fingerprint-loading i { height: 70px; border-radius: 0; background: var(--color-muted); }
.empty { margin: 0; padding: 22px; color: var(--color-muted-text); }
.fingerprint.compact > header{padding:9px 10px;gap:8px;flex-wrap:wrap}
.fingerprint.compact h2{font-size:15px}
.fingerprint.compact header a{font-size:12px;padding:5px 7px}
.fingerprint.compact .metrics,.fingerprint.compact .fingerprint-loading{grid-template-columns:repeat(3,minmax(0,1fr))}
.fingerprint.compact .metrics article{padding:8px 9px;border-bottom:0}
.fingerprint.compact .metrics span,.fingerprint.compact .metrics small{font-size:12px}
.fingerprint.compact .metrics strong{font-size:19px}
.fingerprint.compact .metrics small i{display:block}
@media (max-width: 900px) { .metrics, .fingerprint-loading { grid-template-columns: repeat(2, 1fr); } .metrics article { border-bottom: 1px solid var(--color-border); } }
@media (max-width: 560px) { .metrics, .fingerprint-loading { grid-template-columns: 1fr; } .fingerprint > header { align-items: flex-start; flex-direction: column; } }
</style>
