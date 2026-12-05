<template>
  <header class="player-hero">
    <div class="player-hero__identity">
      <MlbPlayerHeadshot
        v-if="playerId"
        :player-id="playerId"
        :name="name"
        :size="88"
        :source-width="320"
        priority
        shape="circle"
      />
      <div class="player-hero__details">
        <span class="eyebrow"><Activity :size="16" aria-hidden="true" /> Batter analysis</span>
        <h1>{{ name || 'Select a hitter' }}</h1>
        <p>Season production, contact quality, and swing decisions.</p>
        <dl>
          <div><dt>Season</dt><dd>{{ year }}</dd></div>
          <div><dt>Team</dt><dd>{{ team || '-' }}</dd></div>
          <div><dt>Data through</dt><dd>{{ dataThrough }}</dd></div>
          <div v-for="metric in featuredMetrics" :key="metric.label"><dt>{{ metric.label }}</dt><dd>{{ loading ? '—' : metric.value }}</dd><small>{{ loading ? '' : metric.note }}</small></div>
        </dl>
      </div>
    </div>
    <div class="player-hero__actions">
      <span class="status" :class="{ ready: !loading }">{{ loading ? 'Loading data' : 'Live season view' }}</span>
      <NuxtLink to="/batters"><ArrowLeft :size="15" aria-hidden="true" /> Batter Station</NuxtLink>
    </div>
  </header>
</template>

<script setup lang="ts">
import { Activity, ArrowLeft } from '@lucide/vue'
import type { AnalysisResponse } from '~/types/api'

const props = defineProps<{
  playerId: number | null
  name: string
  team: string
  year: number
  dataThrough: string
  loading: boolean
  overview: AnalysisResponse | null
}>()
const dashboardRow = computed(() => props.overview?.tables?.dashboard?.rows[0] || {})
const featuredMetrics = computed(() => [
  { label: 'OPS', value: rate(dashboardRow.value.OPS), note: `${rate(dashboardRow.value.OBP)} OBP · ${rate(dashboardRow.value.SLG)} SLG` },
  { label: 'wOBA', value: rate(dashboardRow.value.wOBA), note: `${signedGap(dashboardRow.value.wOBA, dashboardRow.value.xwOBA)} vs expected` },
  { label: 'xwOBA', value: rate(dashboardRow.value.xwOBA), note: `${rate(dashboardRow.value.xBA)} xBA · ${rate(dashboardRow.value.xSLG)} xSLG` },
  { label: 'Barrel%', value: percentValue(dashboardRow.value['Barrel%']), note: `${percentValue(dashboardRow.value['HH%'])} hard hit` },
  { label: 'K − BB', value: percentageGap(dashboardRow.value['K%'], dashboardRow.value['BB%']), note: `${percentValue(dashboardRow.value['K%'])} K · ${percentValue(dashboardRow.value['BB%'])} BB` }
])
function rate(value: unknown) { if (value == null || value === '') return '—'; const number = Number(value); return Number.isFinite(number) ? number.toFixed(3) : '—' }
function percentValue(value: unknown) { const number = parsePercent(value); return number === null ? '—' : `${number.toFixed(1)}%` }
function signedGap(actual: unknown, expected: unknown) { if (actual == null || expected == null) return '—'; const gap = Number(actual) - Number(expected); return Number.isFinite(gap) ? `${gap >= 0 ? '+' : ''}${gap.toFixed(3)}` : '—' }
function percentageGap(strikeout: unknown, walk: unknown) { const k = parsePercent(strikeout), bb = parsePercent(walk); return k === null || bb === null ? '—' : `${(k-bb).toFixed(1)}%` }
function parsePercent(value: unknown) { if (value == null || value === '' || value === '-') return null; const number = Number(String(value).replace('%', '').trim()); return Number.isFinite(number) ? number : null }
</script>

<style scoped>
.player-hero {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  min-height: 132px;
  border: 1px solid color-mix(in srgb, var(--color-primary) 30%, var(--color-border));
  border-radius: 22px;
  padding: 16px 20px;
  color: #f8fafc;
  background:
    #000;
  box-shadow: 0 24px 60px rgba(0, 0, 0, .25);
}
.player-hero::after { position: absolute; right: -120px; bottom: -250px; width: 500px; height: 500px; border: 78px solid rgba(255, 153, 0, .04); border-radius: 50%; content: ''; }
.player-hero__identity, .player-hero__actions { position: relative; z-index: 1; }
.player-hero__identity { display: flex; align-items: center; gap: 18px; min-width: 0;flex:1; }
.player-hero__details { min-width:0;flex:1; }
.eyebrow { display: inline-flex; align-items: center; gap: 7px; color: #ffad33; font-size: 11px; font-weight: 900; letter-spacing: .1em; text-transform: uppercase; }
h1 { margin: 5px 0; font-size: clamp(28px, 2.6vw, 40px); font-weight: 750; line-height: 1.08; letter-spacing: -.012em; }
.player-hero__identity p { margin: 0; color: #a7b6cb; }
dl { display: grid; grid-template-columns:repeat(8,minmax(0,1fr));gap: 8px; margin: 10px 0 0; }
dl div { min-width:0;min-height:66px;box-sizing:border-box;border: 1px solid rgba(255,255,255,.1); border-radius: 9px; padding: 6px 9px; background: #000; }
dt { color: #8495ad; font-size: 9px; font-weight: 900; letter-spacing: .08em; text-transform: uppercase; }
dd { margin: 4px 0 0; color: #f4f7fb; font: 700 12px "Fira Code", monospace; }
dl small { display:block;margin-top:3px;color:#a7b6cb;font-size:10px;line-height:1.3;overflow-wrap:anywhere; }
.player-hero__actions { align-self: stretch; display: flex; flex-direction: column; align-items: flex-end; justify-content: space-between; }
.status, .player-hero__actions a { display: inline-flex; align-items: center; min-height: 38px; border: 1px solid rgba(255,255,255,.13); border-radius: 999px; padding: 8px 13px; color: #b8c5d8; background: #000; font-size: 11px; font-weight: 800; }
.status.ready::before { width: 7px; height: 7px; margin-right: 7px; border-radius: 50%; background: #4ade80; content: ''; }
.player-hero__actions a { gap: 7px; color: #f3f5f8; text-decoration: none; }
.player-hero__actions a:hover { border-color: #ff9900; }
@media (max-width: 1250px) { dl { grid-template-columns:repeat(4,minmax(0,1fr)); } }
@media (max-width: 760px) { .player-hero { align-items: flex-start; border-radius: 16px; } .player-hero__identity { align-items: flex-start; } .player-hero__identity :deep(.mlb-headshot) { width: 90px !important; height: 90px !important; } .player-hero__actions { align-self: auto; } .status { display: none; }dl{grid-template-columns:repeat(2,minmax(0,1fr))} }
@media (max-width: 560px) { .player-hero { display: grid; } .player-hero__identity { display: grid; } .player-hero__actions { align-items: flex-start; } }
</style>
