"""Read-only feasibility counts, not ability scores, model fitting or publication gates."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import duckdb
import pandas as pd
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path,resolve_pitch_table
from app.services.batter_metric_contract import SWING_DESCRIPTIONS,IN_PLAY_DESCRIPTIONS,bunt_sql,sql_values
from app.services.batter_swing_timing_service import timing_cache_path,PITCH_CODES_BY_GROUP
from app.services.pitch_stuff_cache_service import cache_path

def stamp(path):
    return [str(path),path.stat().st_size,path.stat().st_mtime_ns] if path.exists() else [str(path),0,0]

def cached_correlations(year,ids):
    path=settings.data_dir/f'Batter/regression_cache/{year}.json'
    if not path.exists():return dict(status='unavailable')
    dataset=json.loads(path.read_text(encoding='utf-8'))['dataset']
    frame=pd.DataFrame([{k:v.get('value') for k,v in row['values'].items()} for row in dataset['rows'] if row['player_id'] in ids])
    pairs=[]
    for a,b in [('max_ev','avg_bat_speed'),('sweet_spot_rate','centered_pct'),('sweet_spot_rate','on_time_pct'),('k_bb_pct','chase_pct'),('avg_bat_speed','fast_swing_pct'),('hard_hit_rate','barrel_rate')]:
        if a not in frame or b not in frame:continue
        values=frame[[a,b]].apply(pd.to_numeric,errors='coerce').dropna()
        if len(values)>2 and all(values.nunique()>1):
            pairs.append(dict(a=a,b=b,n=len(values),pearson=float(values.corr().iloc[0,1]),spearman=float(values.corr(method='spearman').iloc[0,1])))
    return dict(source=stamp(path),dataset_version=dataset['dataset_version'],pairs=pairs,
        meaning='Existing cached snapshot, unadjusted pairwise complete cases. Correlation is not independence, ability, causality or a new current-source certification.')

def audit(year):
    root=settings.data_dir;db=get_season_duckdb_path(year,root);snapshot=root/f'research/player_similarity_v1/batters/{year}.json'
    inv=json.loads(snapshot.read_text(encoding='utf-8'));players=[r for r in inv['rows'] if r['pa']>=100];ids=[r['player_id'] for r in players]
    inputs=[db,db.with_suffix(db.suffix+'.wal'),snapshot];before=[stamp(p) for p in inputs]
    score_path=cache_path(root)
    with sqlite3.connect('file:'+score_path.as_posix()+'?mode=ro',uri=True,timeout=5) as s:
        version=s.execute('SELECT model_version FROM pitch_stuff_pitcher_state WHERE year=? GROUP BY model_version ORDER BY max(calculated_at) DESC LIMIT 1',[year]).fetchone()
        scores=pd.read_sql_query('SELECT game_pk,at_bat_number,pitch_number,pitcher,pitch_stuff_plus FROM pitch_stuff_scores WHERE year=? AND model_version=?',s,params=[year,version[0]]) if version else pd.DataFrame(columns=['game_pk','at_bat_number','pitch_number','pitcher','pitch_stuff_plus'])
    keys=['game_pk','at_bat_number','pitch_number','pitcher'];assert not scores.duplicated(keys).any()
    with duckdb.connect(str(db),read_only=True) as c:
        c.execute('SET threads=1');c.execute("SET memory_limit='1GB'")
        table=resolve_pitch_table({r[0] for r in c.execute('SHOW TABLES').fetchall()});cols={r[0] for r in c.execute(f'DESCRIBE {table}').fetchall()}
        c.register('selected',pd.DataFrame({'batter':ids}));c.register('stuff',scores)
        families='CASE '+ ' '.join("WHEN pitch_type IN ("+sql_values(set(codes))+") THEN '"+family+"'" for family,codes in PITCH_CODES_BY_GROUP.items() if family in {'fastball','breaking','offspeed'})+" ELSE 'other' END"
        measures=['launch_speed','launch_angle','bat_speed','attack_angle','swing_length','intercept_ball_minus_batter_pos_x_inches','intercept_ball_minus_batter_pos_y_inches','miss_distance','delta_run_exp','estimated_woba_using_speedangle']
        num=lambda k:f'try_cast("{k}" AS DOUBLE)' if k in cols else 'NULL::DOUBLE'
        tracked=','.join(f'isfinite({num(k)}) AS has_{k}' for k in measures)
        raw_duplicates=c.execute(f"SELECT count(*)-count(DISTINCT (game_pk,at_bat_number,pitch_number)) FROM {table} WHERE game_type='R' AND year(try_cast(game_date AS DATE))=?",[year]).fetchone()[0]
        assert raw_duplicates==0,'Ambiguous raw event identities; stop before aggregating'
        c.execute(f'''CREATE TEMP TABLE profile_audit AS WITH source AS (
            SELECT *,row_number() OVER(PARTITION BY game_pk,at_bat_number ORDER BY pitch_number DESC)=1 AND events IS NOT NULL AND events<>'truncated_pa' AS terminal
            FROM {table} WHERE game_type='R' AND year(try_cast(game_date AS DATE))={year}
        ) SELECT source.batter,stand,p_throws,{families} AS family,
            CASE WHEN stand IN ('L','R') AND p_throws IN ('L','R') THEN CASE WHEN stand=p_throws THEN 'same' ELSE 'opposite' END ELSE 'unknown' END AS matchup,
            terminal,description IN ({sql_values(SWING_DESCRIPTIONS)}) AND NOT {bunt_sql(cols)} AS swing,
            description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) AND NOT {bunt_sql(cols)} AS bbe,
            {tracked},isfinite(stuff.pitch_stuff_plus) AS stuff_joined
            FROM source JOIN selected USING(batter) LEFT JOIN stuff USING(game_pk,at_bat_number,pitch_number,pitcher)''')
        totals=c.execute('SELECT count(*),count(*) FILTER(WHERE terminal),count(*) FILTER(WHERE swing),count(*) FILTER(WHERE bbe),count(*) FILTER(WHERE stuff_joined),count(*) FILTER(WHERE matchup=\'unknown\' OR family=\'other\') FROM profile_audit').fetchone()
        global_tracking={m:c.execute(f'SELECT count(*) FILTER(WHERE has_{m}) FROM profile_audit').fetchone()[0] for m in measures}
        frame=c.execute('''SELECT batter,matchup,family,count(*) AS pitches,count(*) FILTER(WHERE terminal) AS terminal_pa,
            count(*) FILTER(WHERE swing) AS swings,count(*) FILTER(WHERE bbe) AS bbe,
            count(*) FILTER(WHERE swing AND has_bat_speed) AS tracked_swings,
            count(*) FILTER(WHERE bbe AND has_launch_speed) AS tracked_ev,
            count(*) FILTER(WHERE bbe AND has_launch_angle) AS tracked_la,
            count(*) FILTER(WHERE bbe AND has_estimated_woba_using_speedangle) AS tracked_xwobacon,
            count(*) FILTER(WHERE stuff_joined) AS stuff_pitches,
            count(*) FILTER(WHERE swing AND stuff_joined) AS stuff_swings,
            count(*) FILTER(WHERE bbe AND stuff_joined) AS stuff_bbe
            FROM profile_audit GROUP BY batter,matchup,family''').fetchdf()
    timing={};timing_files=[]
    for hand in ['L','R']:
        p=timing_cache_path(year,hand);timing_files.append(stamp(p))
        if not p.exists():continue
        data=pd.read_csv(p)
        for r in data.to_dict('records'):
            if r['id'] not in ids or r['bat_side_formatted'] not in ['L','R']:continue
            family=next((g for g,codes in PITCH_CODES_BY_GROUP.items() if r['api_pitch_type'] in codes),'other')
            matchup='same' if hand==r['bat_side_formatted'] else 'opposite';n=r['n_swings']
            rates=[r[k] for k in ['tied_up_percent','centered_percent','flailed_percent','early_percent','on_time_percent','late_percent','over_percent','lined_up_percent','under_percent']]
            if pd.notna(n) and n>0 and all(pd.notna(v) and 0<=v<=1 for v in rates) and all(abs(sum(rates[i:i+3])-1)<1e-6 for i in [0,3,6]):
                key=(int(r['id']),matchup,family);timing[key]=timing.get(key,0)+float(n)
    cases=[];complete={pid:0 for pid in ids};complete_timing={pid:0 for pid in ids}
    for side in ['same','opposite']:
        for family in ['fastball','breaking','offspeed']:
            group=frame[(frame.matchup==side)&(frame.family==family)]
            tn=[timing.get((pid,side,family),0) for pid in ids]
            support=group[(group.swings>=50)&(group.bbe>=20)]
            for pid in support.batter:complete[int(pid)]+=1
            for pid,n in zip(ids,tn):complete_timing[pid]+=int(n>=50)
            cases.append(dict(matchup=side,family=family,pitches=int(group.pitches.sum()),median_swings=float(group.set_index('batter').swings.reindex(ids,fill_value=0).median()),
                players_any=int(len(group)),players_50_swings=int((group.swings>=50).sum()),players_20_bbe=int((group.bbe>=20).sum()),players_both=int(len(support)),
                players_stuff_50swings_20bbe=int(((group.stuff_swings>=50)&(group.stuff_bbe>=20)).sum()),players_timing_50swings=sum(n>=50 for n in tn)))
    switches={r['player_id'] for r in players if r['bat_side']=='S'}
    assert before==[stamp(p) for p in inputs],'Inputs changed while auditing'
    assert int(frame.pitches.sum())==totals[0] and totals[1]==sum(r['pa'] for r in players),'Scope/PA reconciliation failed'
    assert sum(case['pitches'] for case in cases)+totals[5]==totals[0],'Family/matchup partition failed'
    return dict(version='batter_profile_feasibility_v1',generated_at=datetime.now(timezone.utc).isoformat(),code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        year=year,cohort='existing local full regular-season PA>=100; one batter, transfers combined',players=len(ids),observed_switch_hitters=len(switches),
        source_stamps=before,stuff_model=version[0] if version else None,stuff_snapshot=stamp(score_path),timing_sources=timing_files,
        totals=dict(zip(['pitches','terminal_pa','nonbunt_swings','nonbunt_bbe','stuff_joined','unknown_matchup_or_other_family'],map(int,totals))),tracking_finite_counts=global_tracking,
        cells=cases,players_all_six_50swings_20bbe=sum(n==6 for n in complete.values()),switch_hitters_all_six=sum(complete[p]==6 for p in switches),
        players_all_six_timing_50swings=sum(n==6 for n in complete_timing.values()),
        exploratory_cached_correlations=cached_correlations(year,set(ids)),
        caveats=['Counts are availability screens, not validated reliability/publication thresholds or ability estimates.','Timing is an official hand/side/pitch-type aggregate; it cannot be joined to event Stuff or arbitrary finer conditions.','Terminal outcomes describe PA-ending pitch contexts, not all pitches faced in the PA.','Full-season retrospective snapshots and exposed years are not blind prospective tests.'])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,choices=range(2021,2027),required=True);args=parser.parse_args()
    result=audit(args.year);target=settings.data_dir/f'sample/petehub_batter_profile_feasibility_{args.year}_v1.json'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['source_stamps','stuff_snapshot','timing_sources','caveats']},ensure_ascii=False,allow_nan=False),flush=True)
