// Shared wire contract for role-specific data adapters and the Regression workbench.
export type ResearchRole = 'batter' | 'pitcher'
export type ResearchGrain = 'player_season' | 'player_window' | 'player_pitch_type'

export interface ResearchScope {
  role: ResearchRole
  grain: ResearchGrain
  season: number
  start_date: string | null
  end_date: string | null
  filters: Record<string, string>
}

export interface ResearchSource {
  kind: 'raw' | 'local_derived' | 'official_summary' | 'research_model' | 'contract_fixture'
  locator: string
  version: string
  input_fingerprint: string
  source_through: string | null
  fetched_at: string | null
  scope: ResearchScope
}

export interface ResearchMetric {
  key: string
  aliases: string[]
  label: string
  description: string
  category: string
  role: ResearchRole
  unit: string
  scale: 'native' | 'percent_100' | 'fraction_1'
  kind: 'count' | 'rate' | 'delta' | 'angle' | 'model' | 'metadata'
  numerator: string | null
  denominator: string | null
  formula: string
  formula_version: string
  grains: ResearchGrain[]
  aggregation: string
  supported_filters: string[]
  support_unit: string
  minimum_support: number
  source_id: string
  favorable_direction: 'higher' | 'lower' | null
  lineage: string[]
  research_only: boolean
}

export interface ResearchValue {
  value: number | null
  status: 'available' | 'limited' | 'stale' | 'missing' | 'not_collected' | 'incompatible_scope'
  supported_n: number | null
  reason: string | null
}

export interface ResearchObservation {
  observation_id: string
  player_id: number
  name: string
  teams: string[]
  pitch_type: string | null
  values: Record<string, ResearchValue>
}

export interface ResearchDataset {
  contract_version: 'research_workbench_v1'
  purpose: 'production' | 'contract_fixture'
  dataset_version: string
  scope_id: string
  scope: ResearchScope
  sources: Record<string, ResearchSource>
  metrics: ResearchMetric[]
  rows: ResearchObservation[]
  warnings: string[]
}

// B1 complete-case fitting; F/G extend methods in later slices.
export interface ResearchFitRequest {
  dataset_version: string
  scope_id: string
  x_key: string
  y_key: string
  observation_ids: string[] // All selected rows, never only rendered/visible dots.
  method: 'ols'
  weighting: 'equal_observation'
}

export interface RegressionWorkbenchProps {
  dataset: ResearchDataset | null
  loading: boolean
  error: string | null
  chartNamespace: string
  selectedObservationId: string | null
  initialXKey?: string
  initialYKey?: string
  referenceValues?: Record<string, number | null>
}

export interface RegressionWorkbenchEmits {
  run: [request: ResearchFitRequest]
  select: [observationId: string]
  invalidate: []
  axes: [xKey: string, yKey: string]
}
