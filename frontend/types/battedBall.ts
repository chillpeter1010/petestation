export type BattedBallRow = {
  player_id: number; name: string; team: string; year: number; plate_appearances: number; bbe: number
  source: string; values: Record<string,number|null>
  local: { bbe: number; classified_bbe: number; xy_stand_bbe: number }
}
export type BattedBallDataset = {
  year: number; version: string; metrics: string[]; rows: BattedBallRow[]; warnings: string[]
  source: {snapshot_id:string;source_url:string;fetched_at:string;source_through:string|null;state:string}|null
}
