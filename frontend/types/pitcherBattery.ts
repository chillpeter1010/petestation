export interface BatteryRow {
  appearance_id: string
  pitcher_id: number
  game_pk: number
  year: number
  role: 'SP' | 'RP'
  game_type: 'R' | 'A'
  date: string
  entry_at: number
  exit_at: number | null
  age: number | null
  age_factor: number
  age_status: string
  opening: number | null
  exit: number | null
  opening_ceiling: number | null
  exit_ceiling: number | null
  opening_fast_debt: number | null
  opening_slow_debt: number | null
  exit_fast_debt: number | null
  exit_slow_debt: number | null
  opening_status: string
  exit_status: string
  budget: number
  budget_source: string
  previous_pitches: number | null
  previous_exit: number | null
  rest_hours: number | null
  recent3_pitches: number
  pitches_3d: number
  pitches_5d: number
  prior_consecutive_days: number
  season_pitches_before: number
  season_appearances_before: number
  season_games_before: number
  gap_recovered_fast: number | null
  gap_recovered_slow: number | null
  allstar_load_status: string
  pitches: number | null
  capacity_units?: number
  capacity_source?: string
  capacity_support?: number
  usage_proxy?: string
  long_SP_n_observed?: number
  career_evidence_status?: string
}

export interface BatteryRevision extends Omit<BatteryStudy, 'protocol'> {
  protocol: { version: string; physiological_calibration: boolean }
  rules: { capacity_prior: { SP: number; RP: number }; fast_half_life_hours: { SP: number; RP: number }; slow_half_life_days: number }
  calibration: {
    selected_scale: number
    rate_changed: boolean
    model_fits: number
    metrics: { year: number; role: string; variant: string; status: string; n: number; mse?: number; rmse?: number }[]
    candidates: { scale: number; relative_mse_delta: number; simultaneous_ci: number[]; qualifies: boolean }[]
    incremental_diagnostics: { year: number; role: string; n: number; relative_mse_delta: number; ci95: number[]; scope: string }[]
  }
  comparison: { role: string; v0: Omit<BatteryStudy['summary'][number], 'game_type' | 'role'>; v1: Omit<BatteryStudy['summary'][number], 'game_type' | 'role'> }[]
}

export interface BatteryPlayer {
  version: string
  year: number
  pitcher_id: number
  name: string
  rows: BatteryRow[]
}

export interface BatteryStudy {
  version: string
  date: string
  year: number
  summary: { game_type: string; role: string; n: number; numeric_opening: number; numeric_exit: number; age_known: number; opening_median: number | null; exit_median: number | null; opening_floor_count: number; exit_floor_count: number }[]
  players: { id: number; name: string; SP: number; RP: number; numeric: number; url: string }[]
  examples: BatteryPlayer[]
  allstar: { year: number; status: string; pitches?: number; pitchers?: number }[]
  methodNotes: string[]
  protocol: { parameters: {
    SP: { default_budget: number; normal_outing_cost: number; recovery_per_day: number; slow_per_pitch: number }
    RP: { default_budget: number; normal_outing_cost: number; recovery_per_day: number; slow_per_pitch: number }
    slow_half_life_days: number
    appearance_slow_cost: number
    age_recovery_per_year: number
    age_recovery_min: number
    age_recovery_max: number
  } }
}
