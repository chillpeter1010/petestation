import type { BatterReport, BatterReportQuery, BatterReportSummary } from '~/types/batterReport'

export const reportFamilies = [
  ['all', '全部球種'], ['fastball', '速球系'], ['breaking', '變化球系'], ['offspeed', '變速系'], ['other', '其他／未分類']
] as const
export const reportHands = [['All', '全部投手'], ['L', '面對左投'], ['R', '面對右投']] as const
export const reportCounts = [['all', '全部球數'], ['first', '首球'], ['pre2', '兩好球前'], ['two', '兩好球後']] as const
export const reportBaselines = [
  ['season_through', '本季截至本期期末（含本期）'],
  ['season_before', '本期開始前的本季'],
  ['previous_period', '前一完整期']
] as const

export type ReportFilters = Required<Pick<BatterReportQuery, 'period' | 'baseline' | 'hand' | 'family' | 'count'>> & { anchor: string }

function option<T extends string>(value: unknown, choices: readonly (readonly [T, string])[], fallback: T) {
  return choices.find(([key]) => key === value)?.[0] ?? fallback
}

export function parseReportFilters(query: Record<string, unknown>): ReportFilters {
  return {
    period: query.report_period === 'month' ? 'month' : 'week',
    anchor: typeof query.report_anchor === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(query.report_anchor) ? query.report_anchor : '',
    baseline: option(query.report_baseline, reportBaselines, 'season_through'),
    hand: option(query.report_hand, reportHands, 'All'),
    family: option(query.report_family, reportFamilies, 'all'),
    count: option(query.report_count, reportCounts, 'all'),
  }
}

export function reportQueryParams(filters: ReportFilters, anchor = filters.anchor) {
  return {
    report_period: filters.period, report_anchor: anchor || undefined, report_baseline: filters.baseline,
    report_hand: filters.hand, report_family: filters.family, report_count: filters.count
  }
}

export function endInclusive(exclusive: string) {
  const date = new Date(exclusive + 'T00:00:00Z')
  date.setUTCDate(date.getUTCDate() - 1)
  return date.toISOString().slice(0, 10)
}

export function reportPeriodStart(anchor: string, period: ReportFilters['period']) {
  const date = new Date(`${anchor}T00:00:00Z`)
  if (!Number.isFinite(date.getTime())) return ''
  if (period === 'month') date.setUTCDate(1)
  else date.setUTCDate(date.getUTCDate() - (date.getUTCDay() + 6) % 7)
  return date.toISOString().slice(0, 10)
}

export function reportPeriodChoices(firstDate: string, through: string, period: ReportFilters['period']) {
  const firstStart = reportPeriodStart(firstDate, period)
  if (!firstStart || !reportPeriodStart(through, period) || firstDate > through) return []
  const cursor = new Date(`${firstStart}T00:00:00Z`)
  const choices: { start: string; label: string }[] = []
  let start = firstStart
  while (start <= through) {
    if (period === 'month') cursor.setUTCMonth(cursor.getUTCMonth() + 1)
    else cursor.setUTCDate(cursor.getUTCDate() + 7)
    const next = cursor.toISOString().slice(0, 10)
    const end = endInclusive(next)
    const label = period === 'month' ? start.slice(0, 7).replace('-', ' 年 ') + ' 月' : `${start} ～ ${end}`
    choices.push({ start, label: end > through ? `${label}（資料未滿期）` : label })
    start = next
  }
  return choices.reverse()
}

export function reportWindowLabel(window: BatterReport['window']) {
  return window.start >= window.observed_end_exclusive ? '無基準期間' :
    `${window.start} 至 ${endInclusive(window.observed_end_exclusive)}${window.complete ? '' : '（資料未覆蓋全期）'}`
}

export function reportValue(value: number | null, unit: string, signed = false) {
  if (value === null || !Number.isFinite(value)) return '—'
  const suffix: Record<string, string> = { '%': '%', pp: ' 個百分點', mph: ' mph', ft: ' ft', deg: '°' }
  return (signed && value > 0 ? '+' : '') + value.toFixed(unit === 'rate' ? 3 : 1) + (suffix[unit] ?? '')
}

const higherIsBetter = new Set([
  'avg', 'obp', 'slg', 'ops', 'iso', 'woba', 'bb_pct', 'hr_pct', 'xbh_pct', 'babip',
  'contact_pct', 'in_zone_contact_pct', 'out_zone_contact_pct', 'avg_ev', 'ev90',
  'max_ev', 'hard_hit_pct', 'barrel_pct', 'sweet_spot_pct', 'xwoba_contact', 'avg_bat_speed'
])
const lowerIsBetter = new Set([
  'k_pct', 'chase_pct', 'whiff_pct', 'csw_pct', 'swstr_pct', 'weak_contact_pct'
])

export function reportComparisonTone(key: string, delta: number | null, unit: string) {
  if (delta === null || Math.abs(delta) < (unit === 'rate' ? .0005 : .05)) return 'neutral'
  const direction = higherIsBetter.has(key) ? 1 : lowerIsBetter.has(key) ? -1 : 0
  if (direction === 0) return 'neutral'
  return delta * direction > 0 ? 'better' : 'worse'
}

export function reportComparisonBars(current: number | null, reference: number | null) {
  const floor = Math.min(current ?? 0, reference ?? 0, 0)
  const span = (Math.max(current ?? 0, reference ?? 0, 0) - floor) || 1
  function bar(value: number | null) {
    if (value === null) return { left: '0%', width: '0%' }
    return {
      left: `${100 * (Math.min(0, value) - floor) / span}%`,
      width: `${100 * Math.abs(value) / span}%`,
    }
  }
  return { current: bar(current), reference: bar(reference) }
}

export function reportComparisonDots(current: number | null, reference: number | null) {
  const min = Math.min(current ?? 0, reference ?? 0, 0)
  const span = Math.max(current ?? 0, reference ?? 0, 0) - min || 1
  const position = (value: number) => 100 * (value - min) / span
  return {
    current: current === null ? null : `${position(current)}%`,
    reference: reference === null ? null : `${position(reference)}%`,
    link: current === null || reference === null ? null : {
      left: `${position(Math.min(current, reference))}%`, width: `${100 * Math.abs(current - reference) / span}%`,
    },
  }
}

export function reportScope(report: BatterReport) {
  return [reportHands.find(([key]) => key === report.context.hand)?.[1],
    reportFamilies.find(([key]) => key === report.context.family)?.[1],
    reportCounts.find(([key]) => key === report.context.count)?.[1]].join(' · ')
}

export function reportNarrative(report: BatterReport): BatterReportSummary[] {
  function fact(key: string) {
    const metric = report.metrics[key]
    if (!metric || metric.current.value === null) return null
    return `${metric.label} ${reportValue(metric.current.value, metric.unit)}（支持量 ${metric.current.n}）`
  }
  function facts(keys: string[]) {
    return keys.map(fact).filter((value): value is string => value !== null).join('、')
  }
  const profile = facts(['ops', 'avg_ev', 'pull_pct'])
  const habits = report.insights.filter(item => report.metrics[item.metric]?.group === 'discipline' ||
    report.metrics[item.metric]?.group === 'tracking').slice(0, 2).map(item => item.text)
  const review = report.insights.filter(item => !habits.includes(item.text)).slice(0, 2).map(item => item.text)
  if (report.mix_changes.length) review.push('兩期間的來球組成不同，可用同手別與球種篩選後再比。')
  return [
    { title: '本期輪廓', text: `${report.totals.games} 場、${report.totals.pa} 打席、${report.totals.bbe} 顆擊球。${profile ? profile + '。' : ''}` },
    { title: '出棒習慣與變化', text: habits.join('') ||
      (facts(['swing_pct', 'chase_pct', 'contact_pct']) || '此情境沒有有效的出棒資料') + '。' },
    { title: '對戰差異與複查方向', text: review.join('') || report.insight_empty_reason || '可展開指標與證據球次。' },
  ]
}

export function reportPitchKey(row: Record<string, unknown>) {
  return String(row.selected_key ?? '')
}

export function reportPitchText(row: Record<string, unknown>) {
  const hand = row.p_throws === 'L' ? '左投' : row.p_throws === 'R' ? '右投' : '手別不明'
  const count = row.balls != null && row.strikes != null ? `${row.balls}-${row.strikes}` : '—'
  const result = row.events || row.description
  return `${row.game_date ?? '—'} · ${row.inning ?? '—'} 局 · PA ${row.at_bat_number} 第 ${row.pitch_number} 球 · ${row.pitcher_display || '投手不明'}（${hand}）· ${row.pitch_name || row.pitch_type || '球種不明'} · ${count} · ${result || '結果未提供'}`
}

export function reportPitchVideo(row: Record<string, unknown>) {
  const playId = typeof row.play_id === 'string' ? row.play_id.trim() : ''
  const fallback = playId ? `https://baseballsavant.mlb.com/sporty-videos?playId=${encodeURIComponent(playId)}` : ''
  try {
    const url = new URL(String(row.video_url ?? ''))
    if (url.protocol !== 'https:') return fallback
    if (url.hostname === 'baseballsavant.mlb.com' && playId && url.searchParams.get('playId') !== playId) return fallback
    return url.href
  } catch {
    return fallback
  }
}

export function reportCoordinate(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}
