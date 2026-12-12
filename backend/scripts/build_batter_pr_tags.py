"""Offline Chinese percentile-tag prototype. Reads existing data; no downloads or website writes."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import duckdb
import numpy as np
import pandas as pd
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path,resolve_pitch_table
from app.services.batter_direction_service import direction_path,_read_labels
from app.services.batter_metric_contract import SWING_DESCRIPTIONS,WHIFF_DESCRIPTIONS,IN_PLAY_DESCRIPTIONS,bunt_sql,sql_values
from app.services.research_season_features import NON_AB,HITS
from app.services.batter_swing_timing_service import PITCH_CODES_BY_GROUP,timing_cache_path
from app.services.batter_pr_tag_service import METRICS,TIMING,VERSION,attach_percentiles,label_cells

ROOT=Path(__file__).resolve().parents[2]
EXAMPLES=[680779,571448]
FAMILY={'all':'全部球種','fastball':'速球系','breaking':'變化球系','offspeed':'變速系'}
HAND={'All':'全部投手','R':'右投','L':'左投'}
CONTEXTS=[dict(context=f'{h}_{f}',hand=h,family=f,count='all',label=f'{HAND[h]}・{FAMILY[f]}') for h in HAND for f in FAMILY]
CONTEXTS += [dict(context='All_all_'+s,hand='All',family='all',count=s,label=label) for s,label in [('pre2','兩好球前'),('two','兩好球後')]]
PROTOCOL=dict(version=VERSION,year=2026,reference='Same season, same pitcher-hand/pitch-family/count context, each metric observed support>=20. Batters counted equally, transfers combined; no PA cutoff.',
    pr='Shared leaderboard average-tie ranks:100*(average zero-based rank)/(N-1), singleton50. Low-support observations interpolate fixed reference endpoints and do not enter reference.',
    threshold='Unrounded PR>=80 or <=20 yields descriptive candidate label; middle retains raw/PR but no forced neutral tag. These are starting conventions, not validated talent boundaries.',
    direction='Performance PR reverses Whiff/K so high is favorable. Tendency PR always means more of the raw behavior, no favorable color or overall ability score. Counts, coverage, IDs are not ranked.',
    timing='Official handed/pitch-type/team/bat-side summary weighted by n_swings. Horizontal/vertical called hitting-point proportions; not ball location, landing point or per-pitch classifications. No arbitrary count split for summary.',
    outcomes='Terminal PA flags computed before context filters. Pitch-family and count outcomes condition on PA-ending pitch, not every pitch faced. Hand performance compares against batters facing same hand.',
    speed='Official competitive average BatSpeed from frozen source for overall only. No silent substitute using local tracked speed in unsupported splits.',
    style='All-BBE denominator including unknowns; tracked/classified support and coverage separate. Missing direction/type never filled into a category.',
    scope='Chinese prototype and two example reports only; no defense, running, spatial matchup narratives, pitcher strategy, causal recommendations, GMM or website changes.',
    contexts=CONTEXTS,metrics=METRICS,pitch_groups={k:sorted(v) for k,v in PITCH_CODES_BY_GROUP.items()})


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stamp(p):return [str(p.resolve()),p.stat().st_size,p.stat().st_mtime_ns] if p.exists() else [str(p.resolve()),0,0]
def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,(np.integer,np.bool_)):return value.item()
    if isinstance(value,(float,np.floating)):return float(value) if np.isfinite(value) else None
    return value


def aggregate(root):
    db=get_season_duckdb_path(2026,root);dp=direction_path(2026,root)
    with duckdb.connect(str(db),read_only=True) as c:
        c.execute('SET threads=1');c.execute("SET memory_limit='768MB'")
        table=resolve_pitch_table({r[0] for r in c.execute('SHOW TABLES').fetchall()})
        cols={r[0] for r in c.execute(f'DESCRIBE {table}').fetchall()}
        def num(k):return f"CASE WHEN isfinite(try_cast({k} AS DOUBLE)) THEN try_cast({k} AS DOUBLE) END" if k in cols else 'NULL::DOUBLE'
        labels=_read_labels(str(dp),dp.stat().st_mtime_ns,dp.stat().st_size).reset_index()
        c.register('direction_labels',labels);c.register('contexts',pd.DataFrame(CONTEXTS))
        count,duplicates,through=c.execute(f"SELECT count(*),count(*)-count(DISTINCT(game_pk,at_bat_number,pitch_number)),max(game_date) FROM {table} WHERE game_type='R' AND year(try_cast(game_date AS DATE))=2026").fetchone()
        assert duplicates==0,'Ambiguous pitch identity'
        family='CASE '+ ' '.join(f"WHEN pitch_type IN ({sql_values(v)}) THEN '{k}'" for k,v in PITCH_CODES_BY_GROUP.items() if k in FAMILY and k!='all')+" ELSE 'other' END"
        numeric=['launch_speed','launch_angle','launch_speed_angle','woba_value','plate_x','plate_z','sz_top','sz_bot']
        c.execute(f'''CREATE TEMP TABLE observations AS WITH base AS (
            SELECT game_pk,at_bat_number,pitch_number,batter,p_throws,stand,strikes,pitch_type,{family} AS family,
                lower(coalesce(description,'')) AS description,events,bb_type,{bunt_sql(cols)} AS bunt,
                {','.join(num(k)+' AS '+k for k in numeric)},
                CASE WHEN events IN ('intent_walk','sac_bunt','sac_bunt_double_play') THEN 0 ELSE {num('woba_denom')} END AS woba_denom,
                row_number() OVER(PARTITION BY game_pk,at_bat_number ORDER BY pitch_number DESC)=1 AND events IS NOT NULL AND events<>'truncated_pa' AS terminal
            FROM {table} WHERE game_type='R' AND year(try_cast(game_date AS DATE))=2026
        ) SELECT b.*,d.direction,
            terminal AND events NOT IN ({sql_values(NON_AB)}) AS ab_flag,
            description IN ({sql_values(SWING_DESCRIPTIONS)}) AS swing_flag,
            description IN ({sql_values(WHIFF_DESCRIPTIONS)}) AS whiff_flag,
            description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) AS bbe_flag,
            plate_x IS NOT NULL AND plate_z IS NOT NULL AND sz_top>sz_bot AS located,
            abs(plate_x)<=.83 AND plate_z BETWEEN sz_bot AND sz_top AS inside
            FROM base b LEFT JOIN direction_labels d USING(game_pk,at_bat_number,pitch_number,batter)''')
        c.execute('''CREATE TEMP TABLE scoped AS SELECT o.*,s.context FROM observations o JOIN contexts s
            ON (s.hand='All' OR s.hand=o.p_throws) AND (s.family='all' OR s.family=o.family)
            AND (s.count='all' OR (s.count='pre2' AND strikes<2) OR (s.count='two' AND strikes=2))''')
        q=f'''SELECT context,batter AS player_id,count(*) AS pitches,
            count(*) FILTER(WHERE terminal) AS pa,count(*) FILTER(WHERE ab_flag) AS ab,
            count(*) FILTER(WHERE terminal AND events IN ({sql_values(HITS)})) AS hits,
            count(*) FILTER(WHERE terminal AND events IN ('walk','intent_walk')) AS bb,
            count(*) FILTER(WHERE terminal AND events='hit_by_pitch') AS hbp,
            count(*) FILTER(WHERE terminal AND events IN ('sac_fly','sac_fly_double_play')) AS sf,
            count(*) FILTER(WHERE terminal AND events IN ('strikeout','strikeout_double_play')) AS so,
            sum(CASE WHEN terminal THEN CASE events WHEN 'single' THEN 1 WHEN 'double' THEN 2 WHEN 'triple' THEN 3 WHEN 'home_run' THEN 4 ELSE 0 END ELSE 0 END) AS tb,
            count(*) FILTER(WHERE swing_flag) AS swings,count(*) FILTER(WHERE whiff_flag) AS whiffs,
            count(*) FILTER(WHERE bbe_flag) AS bbe,count(*) FILTER(WHERE located AND inside) AS zone_n,
            count(*) FILTER(WHERE located AND inside AND swing_flag) AS zone_swings,
            count(*) FILTER(WHERE located AND NOT inside) AS outside_n,
            count(*) FILTER(WHERE located AND NOT inside AND swing_flag) AS outside_swings,
            count(*) FILTER(WHERE pitch_number=1) AS first_n,count(*) FILTER(WHERE pitch_number=1 AND swing_flag) AS first_swings,
            count(*) FILTER(WHERE description='foul' AND NOT terminal AND NOT bunt) AS foul_continue,
            avg(launch_speed) FILTER(WHERE bbe_flag AND NOT bunt AND launch_speed>0) AS avg_ev,
            max(launch_speed) FILTER(WHERE bbe_flag AND NOT bunt AND launch_speed>0) AS max_ev,
            quantile_cont(launch_speed,.9) FILTER(WHERE bbe_flag AND NOT bunt AND launch_speed>0) AS ev90,
            count(*) FILTER(WHERE bbe_flag AND NOT bunt AND launch_speed>0) AS ev_n,
            count(launch_speed) FILTER(WHERE bbe_flag) AS all_ev_n,
            avg(launch_angle) FILTER(WHERE bbe_flag) AS avg_la,count(launch_angle) FILTER(WHERE bbe_flag) AS la_n,
            count(*) FILTER(WHERE bbe_flag AND launch_angle BETWEEN 8 AND 32) AS sweet_n,
            count(*) FILTER(WHERE bbe_flag AND launch_speed>=95) AS hard_hits,
            count(*) FILTER(WHERE bbe_flag AND launch_speed_angle=6) AS barrels,
            count(*) FILTER(WHERE bbe_flag AND launch_speed_angle BETWEEN 1 AND 6) AS quality_n,
            {','.join(f"count(*) FILTER(WHERE bbe_flag AND bb_type='{bb}') AS {k}" for k,bb in [('gb','ground_ball'),('fb','fly_ball'),('ld','line_drive'),('pu','popup')])},
            count(direction) FILTER(WHERE bbe_flag) AS direction_n,
            count(*) FILTER(WHERE bbe_flag AND direction IS NOT NULL AND bb_type IN ('ground_ball','fly_ball','line_drive','popup')) AS cross_n,
            {','.join(f"count(*) FILTER(WHERE bbe_flag AND direction='{d}') AS {k}" for k,d in [('pull','Pull'),('straight','Straight'),('oppo','Oppo')])},
            {','.join(f"count(*) FILTER(WHERE bbe_flag AND direction='{d}' AND bb_type {'=' if t=='gb' else 'IN'} {repr('ground_ball') if t=='gb' else str(('fly_ball','line_drive','popup'))}) AS {k}_{t}" for k,d in [('pull','Pull'),('straight','Straight'),('oppo','Oppo')] for t in ['gb','air'])},
            sum(woba_value) FILTER(WHERE terminal AND woba_denom>0) AS woba_sum,sum(woba_denom) FILTER(WHERE terminal) AS woba_n,
            count(*) FILTER(WHERE terminal AND woba_denom>0) AS woba_rows,
            count(woba_value) FILTER(WHERE terminal AND woba_denom>0) AS woba_known,count(woba_denom) FILTER(WHERE terminal) AS woba_denom_known
            FROM scoped GROUP BY context,batter'''
        aggregated=c.execute(q).fetchdf()
        unknown=c.execute("SELECT count(*) FROM observations WHERE family='other'").fetchone()[0]
    assert int(aggregated.loc[aggregated.context=='All_all','pitches'].sum())==count
    for hand in HAND:
        a=aggregated[aggregated.context==hand+'_all'].set_index('player_id').pitches
        parts=aggregated[aggregated.context.isin([hand+'_'+f for f in FAMILY if f!='all'])].groupby('player_id').pitches.sum()
        assert (a.sub(parts.reindex(a.index,fill_value=0))>=0).all()
    return aggregated,dict(pitches=int(count),through=str(through)[:10],unknown_or_other_family=int(unknown),duplicate_events=int(duplicates))


def timing(root,ids):
    frames=[]
    for hand in ['L','R']:
        f=pd.read_csv(timing_cache_path(2026,hand,root));assert not f.duplicated(['id','year','api_pitch_type','team_name','bat_side_formatted']).any()
        f=f.loc[f.id.isin(ids)&f.year.eq(2026)].copy();f['hand']=hand
        f['family']=f.api_pitch_type.map({p:k for k,v in PITCH_CODES_BY_GROUP.items() for p in v}).fillna('other')
        cols=[v[0] for v in TIMING.values()]
        valid=f.n_swings.gt(0)&f[cols].notna().all(axis=1)&f[cols].ge(0).all(axis=1)&f[cols].le(1).all(axis=1)
        for group in [['tied_up_percent','centered_percent','flailed_percent'],['over_percent','lined_up_percent','under_percent'],['early_percent','on_time_percent','late_percent']]:valid &= (f[group].sum(axis=1)-1).abs().lt(1e-5)
        f=f.loc[valid];frames.append(f)
    data=pd.concat(frames,ignore_index=True);result={}
    for ctx in CONTEXTS:
        if ctx['count']!='all':continue
        f=data
        if ctx['hand']!='All':f=f[f.hand==ctx['hand']]
        if ctx['family']!='all':f=f[f.family==ctx['family']]
        for pid,g in f.groupby('id'):
            n=int(g.n_swings.sum())
            for key,(col,*_) in TIMING.items():result[(ctx['context'],int(pid),key)]=(float(np.average(g[col],weights=g.n_swings)*100),n)
    return result


def build():
    root=Path(settings.data_dir);pointer=root/'research/batter_core_gmm_v1/2026/current.json'
    p=json.loads(pointer.read_text(encoding='utf-8'));base=pointer.parent/'runs'/p['run_id']
    original=json.loads((base/'inputs.json').read_text(encoding='utf-8'));identity={r['player_id']:r for r in original}
    small=[pointer,base/'inputs.json',direction_path(2026,root),*[timing_cache_path(2026,h,root) for h in ['L','R']],
        Path(__file__),ROOT/'backend/app/services/batter_pr_tag_service.py',ROOT/'backend/app/services/batter_metric_contract.py']
    hashes={str(x.resolve()):sha(x) for x in small}
    db=get_season_duckdb_path(2026,root);stamps=[stamp(db),stamp(db.with_suffix(db.suffix+'.wal'))]
    protocol=dict(**PROTOCOL,source_sha256=hashes,database_stamps=stamps,source_run=p['run_id'],
        database_fingerprint_note='DB content not hashed; file size/mtime/WAL stamps plus event identity/count/date guards. Small source files are SHA256 hashed.')
    run=hashlib.sha256(json.dumps(protocol,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
    out=root/'research/batter_pr_tags_v1/2026/runs'/run;out.mkdir(parents=True,exist_ok=True)
    (out/'protocol.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Collecting fixed14 contexts from local pitches and official timing summaries',flush=True)
    agg,audit=aggregate(root);assert set(agg.loc[agg.context=='All_all','player_id'])==set(identity)
    tm=timing(root,set(identity));records=[]
    contexts={c['context']:c for c in CONTEXTS}
    for r in agg.to_dict('records'):
        ctx=r['context'];pid=int(r['player_id']);values={}
        def cell(key,value,n,den=None,source='local_pitch',coverage=1.):
            n=int(n) if n is not None and np.isfinite(n) and n>0 else 0
            den=den if den is not None else n
            den=int(den) if den is not None and np.isfinite(den) and den>0 else 0
            values[key]=dict(context=ctx,player_id=pid,name=identity[pid]['name'],metric=key,
                value=float(value) if value is not None and np.isfinite(value) and n>0 else None,n=n,denominator_n=den,source=source,coverage=coverage)
        def rate(key,num,den,n=None,scale=100):cell(key,scale*num/den if den and num is not None else None,n if n is not None else den,den)
        for k,num,den in [('contact_pct',r['swings']-r['whiffs'],r['swings']),('whiff_pct',r['whiffs'],r['swings']),('k_pct',r['so'],r['pa']),('bb_pct',r['bb'],r['pa']),
            ('swing_pct',r['swings'],r['pitches']),('zone_swing_pct',r['zone_swings'],r['zone_n']),('chase_pct',r['outside_swings'],r['outside_n']),('first_pitch_swing_pct',r['first_swings'],r['first_n']),('foul_continue_pct',r['foul_continue'],r['swings'])]:rate(k,num,den)
        for k in ['avg_ev','ev90','max_ev']:cell(k,r[k],r['ev_n'],coverage=r['ev_n']/r['bbe'] if r['bbe'] else 0)
        cell('avg_la',r['avg_la'],r['la_n'])
        rate('sweet_spot_pct',r['sweet_n'],r['la_n']);rate('hard_hit_pct',r['hard_hits'],r['bbe'],n=r['all_ev_n']);rate('barrel_pct',r['barrels'],r['bbe'],n=r['quality_n'])
        type_n=sum(r[t] for t in ['gb','fb','ld','pu'])
        for k in ['gb','fb','ld','pu']:rate(k+'_pct',r[k],r['bbe'],n=type_n)
        rate('air_pct',r['fb']+r['ld']+r['pu'],r['bbe'],n=type_n)
        for d in ['pull','straight','oppo']:
            rate(d+'_pct',r[d],r['bbe'],n=r['direction_n'])
            for t in ['gb','air']:rate(d+'_'+t+'_pct',r[d+'_'+t],r['bbe'],n=r['cross_n'])
        rate('avg',r['hits'],r['ab'],scale=1);rate('slg',r['tb'],r['ab'],scale=1);rate('iso',r['tb']-r['hits'],r['ab'],scale=1)
        obpn=r['ab']+r['bb']+r['hbp']+r['sf'];obp=(r['hits']+r['bb']+r['hbp'])/obpn if obpn else None
        cell('obp',obp,obpn);cell('ops',obp+r['tb']/r['ab'] if obp is not None and r['ab'] else None,min(obpn,r['ab']))
        complete=r['woba_known']==r['woba_rows'] and r['woba_denom_known']==r['pa']
        cell('woba',r['woba_sum']/r['woba_n'] if complete and r['woba_n'] else None,r['woba_n'])
        speed=identity[pid]['values']['avg_bat_speed'] if ctx=='All_all' else {}
        cell('avg_bat_speed',speed.get('value'),speed.get('n',0),source='official_competitive_summary')
        for k in TIMING:
            value,n=tm.get((ctx,pid,k),(None,0));cell(k,value,n,source='official_timing_summary')
        assert set(values)==set(METRICS)
        records.extend(values.values())
    cells=attach_percentiles(pd.DataFrame(records));tags=label_cells(cells)
    # Source-only reproducibility and scope reconciliation against the prior same-season input.
    for pid in EXAMPLES:
        old=identity[pid];overall=agg[(agg.context=='All_all')&(agg.player_id==pid)].iloc[0]
        assert int(overall.pa)==old['pa'] and int(overall.bbe)==old['bbe']
        for key in ['contact_pct','centered_pct','on_time_pct','lined_up_pct','zone_swing_pct','chase_pct']:
            v=cells[(cells.context=='All_all')&(cells.player_id==pid)&(cells.metric==key)].iloc[0]['value']
            assert np.isclose(v,old['values'][key]['value'],atol=1e-6)
    for file,h in hashes.items():assert sha(Path(file))==h,'Source changed during build'
    assert stamps==[stamp(db),stamp(db.with_suffix(db.suffix+'.wal'))]
    agg.to_csv(out/'context_counts.csv',index=False,encoding='utf-8-sig')
    cells.to_csv(out/'league_pr.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(tags).to_csv(out/'candidate_tags.csv',index=False,encoding='utf-8-sig')
    examples={str(pid):dict(player_id=pid,name=identity[pid]['name'],cells=clean(cells[cells.player_id==pid].to_dict('records')),
        tags=[t for t in tags if t['player_id']==pid]) for pid in EXAMPLES}
    result=dict(version=VERSION,run_id=run,protocol=protocol,audit={**audit,'players':len(identity),'metric_cells':len(cells),'candidate_tags':len(tags)},examples=examples)
    (out/'examples.json').write_text(json.dumps(clean(result),ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for src,name in [(Path(__file__),'builder_source.py'),(ROOT/'backend/app/services/batter_pr_tag_service.py','rule_source.py')]:
        (out/name).write_bytes(src.read_bytes())
    print(json.dumps(dict(directory=str(out.relative_to(ROOT)),run_id=run,audit=result['audit'])),flush=True)


if __name__=='__main__':build()
