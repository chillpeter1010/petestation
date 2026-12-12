export interface ScoutCell {
  id: string
  context: string
  metric: string
  label: string
  value: number | null
  pr: number | null
  n: number
  denominator_n: number
  reference_n: number
  reference_member: boolean
  coverage: number | null
  unit: string
  kind: 'performance' | 'tendency'
  direction: string
  pr_note: string
  source: string
  source_label: string
  source_through: string | null
  provisional: boolean
  status: string
}
export interface ScoutTag {
  id: string
  facet: string
  label: string
  metric: string
  level: string
  context: string
  pr: number
  provisional: boolean
  evidence_ids: string[]
}
export interface ScoutParagraph {
  title: string
  sentences: { text: string; evidence_ids: string[]; kind: 'observation' }[]
  empty_reason: string | null
}
export interface ScoutPlayer {
  player_id: number
  name: string
  teams: string[]
  pa: number | null
  bbe: number | null
}
export interface ScoutIndex {
  version: string
  run_id: string
  year: number
  source_run: string
  data_through: string
  roster: ScoutPlayer[]
  facets: Record<string, string>
  vocabulary: { id: string; facet: string; metric: string; level: string; label: string }[]
  contexts: { context: string; label: string; hand: string; family: string; count: string }[]
  warnings: string[]
}
export interface ScoutReport extends ScoutPlayer {
  version: string
  run_id: string
  year: number
  source_run: string
  cells: ScoutCell[]
  reports: Record<string, { tags: ScoutTag[]; paragraphs: ScoutParagraph[] }>
}
