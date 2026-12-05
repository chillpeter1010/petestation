"""Resumable, one-year source inventory. Does not fit models or open a browser."""
from pathlib import Path
import argparse,json,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.pitcher_regression_service import get_pitcher_regression
from app.services.research_model_worker import atomic
from app.services.research_season_features import get_local_features

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,required=True,choices=range(2021,2027));args=parser.parse_args()
    start=time.perf_counter();dataset=get_pitcher_regression(args.year)
    metrics=[dict(**m.model_dump(),available=sum(r.values[m.key].status=='available' for r in dataset.rows),missing=sum(r.values[m.key].value is None for r in dataset.rows)) for m in dataset.metrics]
    local=get_local_features(args.year,'pitcher')
    context={'game_date','game_year','game_type','game_pk','inning','inning_topbot','outs_when_up','on_1b','on_2b','on_3b','balls','strikes','n_thruorder_pitcher','n_priorpa_thisgame_player_at_bat','if_fielding_alignment','of_fielding_alignment','stand','p_throws','pitch_type','pitch_name','home_team','away_team','offense_team','pitcher_team','batter_team','pitcher_days_since_prev_game','batter_days_since_prev_game'}
    identity={'pitcher','batter','pitcher_id','batter_id','at_bat_number','pitch_number','play_id','pitch_uid','video_url','player_name','des','sv_id','season_year'}
    unsafe={'pitcher_days_until_next_game','batter_days_until_next_game','post_home_score','post_away_score','post_bat_score','post_fld_score'}
    raw_columns=[dict(column=k,disposition='identity' if k in identity else 'context' if k in context else 'future_or_post_event_excluded_from_prediction' if k in unsafe else 'source_candidate',note='Every source column is inventoried; only the explicit 101 validated definitions are selectable. A physical/source field is not automatically an independent scalar axis. Future E3+ may admit more after unit/aggregation/support review.') for k in local['columns']]
    out=dict(version='pitcher_inventory_e1_v1',year=args.year,players=len(dataset.rows),metrics=metrics,raw_columns=raw_columns,sources={k:v.model_dump(mode='json') for k,v in dataset.sources.items()},dataset_version=dataset.dataset_version,warnings=dataset.warnings,elapsed_seconds=time.perf_counter()-start)
    out['count_note']='Catalog entries include sample counts, separate legacy/local source variants, and unavailable candidates; not 101 independent advanced measurements.'
    path=Path(__file__).resolve().parents[2]/f'data/research/research_workbench_eg_v1/pitcher_inventory_{args.year}.json';path.parent.mkdir(parents=True,exist_ok=True);atomic(path,out)
    print(json.dumps(dict(year=args.year,players=len(dataset.rows),concepts=len(metrics),available_concepts=sum(m['available']>0 for m in metrics),seconds=out['elapsed_seconds'])))

if __name__=='__main__':main()
