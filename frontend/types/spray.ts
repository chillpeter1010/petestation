export type SprayEvent = Record<string,unknown> & {
  selected_key:string;game_pk:number;at_bat_number:number;pitch_number:number;batter:number;pitcher:number
  game_date:string;stand:string|null;p_throws:string|null;pitch_name:string|null;pitch_type:string|null
  events:string;bb_type:string|null;batted_direction:string|null;play_id:string|null;video_url:string|null
  x_ft:number|null;y_ft:number|null;hc_x:number|null;hc_y:number|null;coordinate_state:string
  venue_id:number|null;venue_name:string|null
}
export type SprayGeometry = {venue_id:number;name:string;year:number;enabled:boolean;state:string;outline_path:string|null;dimensions:Record<string,number>|null;geometry_year:number;source:{url:string;fetched_at:string};anchor_residuals_ft:Record<string,number|null>;reference_outline_path?:string|null;reference_max_anchor_error_ft?:number|null;reference_scope?:string}
export type SprayDataset = {
  schema:'batter_spray_v1';version:string;year:number;batter_id:number;data_through:string|null;rows:SprayEvent[]
  coverage:{bbe:number;raw_xy:number;official_feet:number;actual_venue:number;video_identity:number;official_player_snapshot:boolean;coordinate_missing_reasons:Record<string,number>}
  pilot:{venue_id:31;name:string;enabled:boolean;outline_path:string|null;units:'feet';geometry_year:number;geometry_state:string;source_url:string;dimensions:Record<string,number>|null}
  venues:{venue_id:number;name:string}[];geometries:SprayGeometry[];default_venue_id:number|null
  source_state:{venues:'available'|'stale';points:'available'|'stale'|'unavailable';fetched_at:string|null;source_through:null}
  sources:{manifest:string;dimensions_url:string|null;schedule_url:string|null;official_spray:{url:string;fetched_at:string}|null}
  warnings:string[]
}
