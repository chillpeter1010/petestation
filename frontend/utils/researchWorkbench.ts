import type { ResearchDataset, ResearchMetric, ResearchObservation } from '../types/researchWorkbench'
import { linearRegression, spearmanCorrelation } from './linearRegression'

export function researchValue(row: ResearchObservation, metric: ResearchMetric | undefined): number | null {
  if (!metric || metric.kind === 'metadata') return null
  const cell = row.values[metric.key]
  return cell?.status === 'available' && typeof cell.value === 'number' && Number.isFinite(cell.value)
    && cell.supported_n !== null && cell.supported_n >= metric.minimum_support ? cell.value : null
}

export function regressionCases(rows: ResearchObservation[], x: ResearchMetric | undefined, y: ResearchMetric | undefined) {
  const reasons: Record<string, number> = {}
  let xValid = 0, yValid = 0
  const points: Array<{ row: ResearchObservation; x: number; y: number }> = []
  for (const row of rows) {
    const xv = researchValue(row, x), yv = researchValue(row, y)
    if (xv !== null) xValid++
    if (yv !== null) yValid++
    if (xv !== null && yv !== null) points.push({ row, x: xv, y: yv })
    else {
      const statuses = new Set<string>()
      for (const [value, metric] of [[xv, x], [yv, y]] as const) {
        if (value !== null) continue
        const cell = row.values[metric?.key || '']
        statuses.add(!metric || metric.kind === 'metadata' ? 'unavailable_axis' : !cell ? 'missing'
          : cell.status !== 'available' ? cell.status : typeof cell.value !== 'number' || !Number.isFinite(cell.value)
            ? 'invalid_value' : 'insufficient_support')
      }
      for (const status of statuses) reasons[status] = (reasons[status] || 0) + 1
    }
  }
  return { points, total: rows.length, xValid, yValid, excluded: rows.length - points.length, reasons }
}

export function fitResearch(rows: ResearchObservation[], x: ResearchMetric | undefined, y: ResearchMetric | undefined) {
  const cases = regressionCases(rows, x, y)
  if (!x || !y || x.key === y.key || cases.points.length < 3) return null
  const fit = linearRegression(cases.points)
  return fit ? { ...fit, spearman: spearmanCorrelation(cases.points) } : null
}

export function researchDomain(values: number[]): [number, number] {
  const valid = values.filter(Number.isFinite)
  if (!valid.length) return [0, 1]
  const lo = Math.min(...valid), hi = Math.max(...valid)
  const pad = Math.max(hi - lo, Math.abs(lo) * .05, .1) * .1
  return [lo - pad, hi + pad]
}

export function researchSignature(dataset: ResearchDataset | null, rows: ResearchObservation[], x: string, y: string): string {
  return JSON.stringify([dataset?.dataset_version, dataset?.scope_id, x, y,
    rows.map(row => [row.observation_id, row.values[x], row.values[y]])])
}

export function researchFormat(value: number | null | undefined, metric: ResearchMetric | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—'
  if (metric?.scale === 'fraction_1') return `${(value * 100).toFixed(1)}%`
  if (metric?.scale === 'percent_100' || metric?.unit === '%') return `${value.toFixed(1)}%`
  if (metric?.kind === 'count') return value.toLocaleString(undefined, { maximumFractionDigits: 0 })
  return value.toFixed(metric?.unit === 'rate' || metric?.unit === 'wOBA' ? 3 : 2)
}
