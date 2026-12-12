"""Offline, append-only four-facet batter GMM study. Never called by HTTP."""
import argparse
import csv
from datetime import datetime,timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import duckdb
import numpy as np
from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path,resolve_pitch_table
from app.services.batter_metric_contract import SWING_DESCRIPTIONS,IN_PLAY_DESCRIPTIONS,sql_values,bunt_sql
from app.services.research_season_features import get_local_features
from app.services.batter_similarity_data import signature
from app.services.batter_similarity_service import refresh_existing_snapshot,read_inventory,inventory_key
from app.services.similarity_data import atomic_json
from app.services import batter_core_gmm_service as gmm

def cell(value,n,denominator,coverage=1.):
    return dict(value=float(value) if value is not None and np.isfinite(value) and n>0 else None,n=int(n or 0),denominator=denominator,coverage=coverage)

def assemble(year,root):
    refresh_existing_snapshot(year,root)
    snapshot=read_inventory(inventory_key(year,root));local=get_local_features(year,'batter',root)
    path=get_season_duckdb_path(year,root)
    with duckdb.connect(str(path),read_only=True) as c:
        c.execute('SET threads=1');table=resolve_pitch_table({r[0] for r in c.execute('SHOW TABLES').fetchall()});cols={r[0] for r in c.execute(f'DESCRIBE {table}').fetchall()}
        data=c.execute(f'''SELECT batter,
            count(*) FILTER(WHERE isfinite(plate_x) AND isfinite(plate_z) AND sz_top>sz_bot AND abs(plate_x)<=.83 AND plate_z BETWEEN sz_bot AND sz_top) AS zone_n,
            count(*) FILTER(WHERE isfinite(plate_x) AND isfinite(plate_z) AND sz_top>sz_bot AND abs(plate_x)<=.83 AND plate_z BETWEEN sz_bot AND sz_top AND description IN ({sql_values(SWING_DESCRIPTIONS)})) AS zone_swings,
            count(*) FILTER(WHERE pitch_number=1) AS first_n,count(*) FILTER(WHERE pitch_number=1 AND description IN ({sql_values(SWING_DESCRIPTIONS)})) AS first_swings,
            quantile_cont(launch_speed,.9) FILTER(WHERE description IN ({sql_values(IN_PLAY_DESCRIPTIONS)}) AND NOT {bunt_sql(cols)} AND isfinite(launch_speed) AND launch_speed>0) AS ev90
            FROM {table} WHERE game_type='R' AND batter IS NOT NULL AND year(try_cast(game_date AS DATE))=? GROUP BY batter''',[year]).fetchdf()
    extras={int(r['batter']):r for r in data.to_dict('records')};summaries={r['player_id']:r for r in snapshot['rows']};rows=[]
    for raw in local['rows']:
        pid=raw['player_id'];s=summaries[pid];x=extras[pid];v={}
        v['max_ev']=cell(raw['max_ev'],raw['ev_n'],'tracked non-bunt BBE')
        for k in ['avg_bat_speed','centered_pct','on_time_pct','lined_up_pct']:
            a=s['values'].get(k,{})
            v[k]=cell(a.get('value'),a.get('supported_n',0),'official competitive swings' if k=='avg_bat_speed' else 'official Timing summary swings',a.get('coverage',0))
        v['contact_pct']=cell(raw['contact_pct'],raw['swings'],'all swings; Contact=1-Whiff shared taxonomy')
        for key,numerator,denominator in [('zone_swing_pct','zone_swings','zone_n'),('first_pitch_swing_pct','first_swings','first_n')]:
            n=x[denominator];v[key]=cell(100*x[numerator]/n if n else None,n,denominator)
        v['chase_pct']=cell(raw['chase_pct'],raw['out_zone_n'],'located outside-zone pitches')
        counts={k:int(raw.get(k) or 0) for k,_,_ in gmm.FEATURES['style']};known=sum(counts.values());bbe=int(raw['bbe'])
        if known>bbe:raise ValueError('Classified BBE exceeds all BBE')
        for key,n in counts.items():v[key]=cell(100*n/known if known else None,known,'direction AND type classified BBE',known/bbe if bbe else 0)
        rows.append(dict(player_id=pid,name=s['name'],teams=s['teams'],pa=int(raw['pa']),pitches=int(raw['pitches']),bbe=bbe,values=v,style_counts=counts,
            style_missing_bbe=bbe-known,style_all_bbe_shares={k:100*n/bbe if bbe else None for k,n in counts.items()},
            diagnostics=dict(ev90=cell(x['ev90'],raw['ev_n'],'tracked non-bunt BBE; reference only'),sweet_spot_pct=cell(raw['sweet_spot_pct'],raw['la_n'],'tracked LA BBE; reference only'),
                k_minus_bb_pct=cell(raw['k_minus_bb_pct'],raw['pa'],'terminal PA; outcome, not a selection input'))))
    return sorted(rows,key=lambda r:r['player_id']),snapshot

def build(year=2026,root=None):
    root=Path(root or settings.data_dir)
    if year!=2026:raise ValueError('v1 initial study is 2026 only; historical tracking missingness must not be imputed')
    rows,snapshot=assemble(year,root);source=signature(year,root)
    if snapshot['source']!=source:raise RuntimeError('Source changed while assembling inputs; retry offline, prior study preserved')
    code_hash=hashlib.sha256(Path(__file__).read_bytes()+Path(gmm.__file__).read_bytes()).hexdigest()
    libraries={name:version(name) for name in ['numpy','scipy','scikit-learn','duckdb','pandas']}
    run_id=gmm.digest(dict(protocol=gmm.PROTOCOL,source=source,rows=rows,code=code_hash,libraries=libraries))
    folder=gmm.base(root)/str(year)/'runs'/run_id;folder.mkdir(parents=True,exist_ok=True)
    protocol=dict(**gmm.PROTOCOL,run_id=run_id,code_sha256=code_hash,source=source,input_sha256=gmm.digest(rows),
        libraries=libraries)
    protocol_path=folder/'protocol.json'
    if not protocol_path.exists():atomic_json(protocol_path,protocol)
    elif json.loads(protocol_path.read_text(encoding='utf-8'))!=protocol:raise ValueError('Frozen protocol differs')
    result_path=folder/'result.json'
    if result_path.exists():
        result=json.loads(result_path.read_text(encoding='utf-8'))
    else:
        facets=[]
        for facet in gmm.FEATURES:
            print(f'Fitting {facet}: {len(rows)} observed players',flush=True)
            fitted=gmm.fit_facet(rows,facet);facets.append(fitted)
            print(f'{facet}: fit={fitted["fit_n"]}, projected={fitted["projection_n"]}, selected={fitted.get("selected",{})}',flush=True)
        if source!=signature(year,root):raise RuntimeError('Source changed; new result not published, prior study preserved')
        result=dict(version=gmm.VERSION,run_id=run_id,year=year,generated_at=datetime.now(timezone.utc).isoformat(),data_through=snapshot['sources']['local']['source_through'],
            protocol=protocol,sources=snapshot['sources'],players=len(rows),facets=facets,
            warnings=['完整球季描述性研究，不是能力評分、未來預測或因果結論。',
                '20筆是本輪分群參考的操作設定，不是可靠性認證；不足20但數值完整仍投影，原始樣本不隱藏。',
                '群號與顏色沒有好壞順序；membership是模型歸屬比例，不是正確率或球員能力機率。',
                '型態輸入以方向及型態皆已知BBE為分母；全部BBE比例及未知數另保留。0.5僅用於log-ratio計算，不改原始觀測。',
                '每面向獨立擬合，並非同一套四群；允許BIC選一群，沒有硬湊球員類型。',
                '本次沒有六種對戰情境模型、Stuff校正、跨年穩定驗證或雷達能力分數。'])
        atomic_json(folder/'inputs.json',rows)
        with (folder/'assignments.csv').open('w',encoding='utf-8-sig',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=['facet','player_id','name','teams','pa','bbe','group','membership','fit_reference','reason','values_json']);writer.writeheader()
            for facet in facets:
                for r in facet['rows']:writer.writerow({**{k:r.get(k) for k in ['player_id','name','pa','bbe','group','membership','fit_reference','reason']},'facet':facet['key'],'teams':'/'.join(r['teams']),'values_json':json.dumps(r['values'],ensure_ascii=False)})
        atomic_json(result_path,result)
    if source!=signature(year,root):raise RuntimeError('Source changed before publication; current study unchanged')
    atomic_json(gmm.base(root)/str(year)/'current.json',dict(version=gmm.VERSION,run_id=run_id,result_sha256=gmm.digest(result)))
    evidence={**{k:result[k] for k in ['version','run_id','year','generated_at','data_through','players','warnings']},'artifact_directory':str(folder),
        'facets':[{k:v for k,v in f.items() if k not in ['rows','model']} for f in result['facets']],
        'example_680779':{f['key']:next((r for r in f['rows'] if r['player_id']==680779),None) for f in result['facets']}}
    atomic_json(root/'sample/petehub_batter_core_gmm_2026_v1.json',evidence)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,default=2026,choices=[2026]);args=parser.parse_args()
    result=build(args.year);print(json.dumps(dict(version=result['version'],run_id=result['run_id'],players=result['players']),ensure_ascii=True),flush=True)
