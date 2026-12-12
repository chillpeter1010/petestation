export interface BatterReportQuery {
  year: number
  batter_id: number
  period?: 'week' | 'month'
  anchor?: string
  baseline?: 'season_through' | 'season_before' | 'previous_period'
  hand?: 'All' | 'L' | 'R'
  family?: 'all' | 'fastball' | 'breaking' | 'offspeed' | 'other'
  count?: 'all' | 'first' | 'pre2' | 'two'
  source_version?: string
}

export interface BatterReportOptions {
  year: number
  version: string
  data_through: string
  season_start: string
  source_version: string
  date_basis: string
  metrics: {
    key: string; label: string; unit: string; group: string; minimum: number; change: number
    status: 'available' | 'conditional' | 'unsupported'
    source: string | null; note: string
  }[]
  tracking_rows: Record<string, number>
}

interface Window {
  start: string
  end_exclusive: string
  observed_end_exclusive: string
  complete: boolean
}

interface Measure {
  value: number | null
  n: number
  denominator: number
  numerator: number | null
  opportunities: number
  coverage: number | null
  missing_reason: string | null
  components?: string[]
}

interface Totals {
  pitches: number
  games: number
  pa: number
  swings: number
  bbe: number
  unlocated: number
}

interface FamilyMix {
  pitches: number
  families: Record<string, { n: number; pct: number | null }>
}

export interface BatterReportSummary {
  title: string
  text: string
}

export interface BatterReport {
  version: string
  year: number
  batter_id: number
  source_version: string
  date_basis: string
  data_through: string
  analysis_through: string
  window: Window
  reference_window: Window
  period: NonNullable<BatterReportQuery['period']>
  baseline: NonNullable<BatterReportQuery['baseline']>
  context: Required<Pick<BatterReportQuery, 'hand' | 'family' | 'count'>>
  teams: string[]
  totals: Totals
  reference_totals: Totals
  overlap_pitches: number
  metrics: Record<string, { label: string; group: string; unit: string; source: string | null;
    current: Measure; reference: Measure; delta: number | null;
    delta_unit: string; relative_change_pct: number | null }>
  pitch_mix: { all: FamilyMix; L: FamilyMix; R: FamilyMix }
  season_pitch_mix?: BatterReport['pitch_mix']
  mix_changes: { dimension: string; group: string; current_pct: number; reference_pct: number; delta_pp: number }[]
  insights: { metric: string; text: string; pitch_keys: string[]; independent_reference_n: number;
    mix_caveat: string | null }[]
  insight_empty_reason: string | null
  pitches: (Record<string, unknown> & { selected_key: string; game_pk: number; at_bat_number: number; pitch_number: number;
    h_break?: number | null; v_break?: number | null })[]
  status: 'ready' | 'no_pitches'
}
