export type BatterStanceRow = Record<string,unknown> & {row_id:string;player_id:number;name:string;team:string;side:string}
export type BatterStanceDataset = {year:number;pitcher_hand:'R'|'L';status:string;rows:BatterStanceRow[];source:{fetched_at:string;source_through:string|null;source_url:string;rows:number;players:number}|null}
