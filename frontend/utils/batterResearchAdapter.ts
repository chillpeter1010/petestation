import type { StuffAttackResponse, SwingTimingResponse } from '../types/api'
import type { ResearchDataset, ResearchMetric, ResearchObservation } from '../types/researchWorkbench'

function fingerprint(value: unknown): string {
  const text = JSON.stringify(value)
  let hash = 2166136261
  for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 16777619)
  return (hash >>> 0).toString(16)
}

type LegacyOption = { key: string; label: string; unit: string; population?: string; description?: string }
type LegacyRow = { batter_id: number; name: string; team: string; teams?: string[]; axis_metrics?: Record<string, number | null>; axis_samples?: Record<string, number> }

function legacyDataset(year: number, scopeFilters: Record<string, string>, options: LegacyOption[], input: LegacyRow[], mode: 'stuff' | 'timing', cutoff: string | null, warnings: string[], eventMode = false): ResearchDataset {
  const scope = { role: 'batter' as const, grain: 'player_season' as const, season: year, start_date: null, end_date: null, filters: scopeFilters }
  const summaryKeys = new Set(['n_swings', 'flawed_pct', 'perfect_pct', 'competitive_pct', 'tied_up_pct', 'centered_pct', 'flail_pct', 'late_pct', 'on_time_pct', 'early_pct', 'over_pct', 'lined_up_pct', 'under_pct', 'avg_tied_up_distance', 'avg_flail_distance', 'avg_late_ms', 'avg_early_ms', 'avg_over_distance', 'avg_under_distance', 'whiff_pct', 'avg_miss_distance'])
  const metrics: ResearchMetric[] = options.map(option => ({
    key: option.key, aliases: [], label: option.label, description: option.description || option.label,
    category: mode === 'stuff' ? 'Stuff-conditioned axes' : 'Timing/context axes', role: 'batter', unit: option.unit,
    scale: option.unit === '%' && !option.key.startsWith('adjusted_') && option.key !== 'k_bb_pct' ? 'percent_100' : 'native',
    kind: ['age', 'plate_appearances', 'n_swings', 'context_pa'].includes(option.key) ? 'count' : option.key.startsWith('adjusted_') || option.key === 'k_bb_pct' ? 'delta' : 'rate',
    numerator: option.description || null, denominator: option.population || 'source-supported observations',
    formula: option.description || 'Existing API value; no recalculation in adapter', formula_version: 'legacy_axes_b4_v1',
    grains: ['player_season'], aggregation: 'existing service aggregation', supported_filters: Object.keys(scopeFilters),
    support_unit: option.population || 'source observations', minimum_support: 1, source_id: mode === 'timing' && !eventMode && summaryKeys.has(option.key) ? 'timing_summary' : mode,
    favorable_direction: null, lineage: [option.key], research_only: true
  }))
  const rows: ResearchObservation[] = input.map(row => ({
    observation_id: `batter:${year}:${row.batter_id}`, player_id: row.batter_id, name: row.name,
    teams: row.teams?.length ? row.teams : [row.team], pitch_type: null,
    values: Object.fromEntries(metrics.map(metric => {
      const raw = row.axis_metrics?.[metric.key]
      const value = typeof raw === 'number' && Number.isFinite(raw) ? raw : null
      const n = row.axis_samples?.[metric.key]
      const supported = typeof n === 'number' && Number.isFinite(n) && n >= 1
      return [metric.key, { value, status: value === null ? 'missing' : supported ? 'available' : 'limited',
        supported_n: supported ? n : null, reason: value === null ? 'No value from existing source for this context' : supported ? null : 'Source support not provided' }]
    }))
  }))
  const identity = fingerprint([scope, metrics, rows])
  return {
    contract_version: 'research_workbench_v1', purpose: 'production', dataset_version: `${mode}:${identity}`, scope_id: `${mode}:${fingerprint(scope)}`,
    scope, metrics, rows, warnings,
    sources: { [mode]: { kind: 'local_derived', locator: `/api/batters/lab/${mode === 'stuff' ? 'stuff-attack' : 'swing-timing'}`,
      version: 'legacy_axes_b4_v1', input_fingerprint: `payload-fnv32:${identity}`, source_through: cutoff,
      fetched_at: null, scope }, ...(mode === 'timing' ? { timing_summary: { kind: 'official_summary' as const, locator: '/api/batters/lab/swing-timing · official summary fields',
        version: 'legacy_axes_b4_v1', input_fingerprint: `payload-fnv32:${identity}`, source_through: null, fetched_at: null, scope } } : {}) }
  }
}

export function stuffResearchDataset(response: StuffAttackResponse): ResearchDataset {
  return legacyDataset(response.year, { pitch_types: response.selected_pitch_types.join(','), pitcher_hand: response.pitcher_hand,
    stuff_bin: response.stuff_bin, minimum_pitches: String(response.minimum_pitches) },
    response.filters.axis_options, response.leaderboard, 'stuff', response.data_updated_at,
    ['保留本頁球種／左右手／Stuff+ band與Minimum seen；回歸使用全部有效打者，不再截取top200。'])
}

export function timingResearchDataset(response: SwingTimingResponse): ResearchDataset {
  return legacyDataset(response.year, { pitch_group: response.pitch_group, pitch_type: response.pitch_type,
    pitcher_hand: response.pitcher_hand, batter_side: response.batter_side, batter_team: response.batter_team,
    pitcher_team: response.pitcher_team, minimum_swings: String(response.minimum_swings), minimum_pa: String(response.minimum_plate_appearances) },
    (response.filters.axis_options || []).map(o => ({ key: o.key || '', label: o.label || o.key || '', unit: o.unit || 'native', population: o.population, description: o.description })), response.leaderboard, 'timing', null,
    ['本頁既有Timing／本地tracking與context數值；未套Stuff+門檻。各軸支持量不同，官方summary與event mode缺值保留。Payload指紋只識別API回應，不冒充原始檔案hash。', ...response.warnings], response.data_mode === 'matchup_event')
}
