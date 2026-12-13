export type ScoutRole = 'SP' | 'RP'
export type ScoutPeriod = 'recent' | 'week' | 'month'

interface ScoutMeasure { value: number | null; n: number }

export interface ScoutEvidence {
  day: string
  game_pk: number
  at_bat_number: number
  pitch_number: number
  pitch_label: string
  stand: string | null
  balls: number | null
  strikes: number | null
  release_speed: number | null
}

export interface PitcherScoutTag {
  group: string
  label: string
  value: number
  unit: string
  n: number
  pr: number | null
  reference_n: number | null
  reference: number | null
  baseline_n: number | null
  evidence?: ScoutEvidence[]
}

export interface PitcherScoutReport {
  name: string
  year: number
  pitcher_id: number
  role: ScoutRole
  hand: string
  through: string
  pitches: number
  games: number
  available_roles: { role: ScoutRole; pitches: number }[]
  tags: PitcherScoutTag[]
  profiles: PitcherScoutTag[]
  repertoire: { pitch_type: string; label: string; usage: number; n: number;
    velo: ScoutMeasure; hb: ScoutMeasure; ivb: ScoutMeasure; whiff: ScoutMeasure }[]
  contexts: PitcherScoutTag[]
  recent: { pitches: number; baseline_pitches: number; games: number; start: string | null; through: string; changes: PitcherScoutTag[] }
  evidence: ScoutEvidence[]
}
