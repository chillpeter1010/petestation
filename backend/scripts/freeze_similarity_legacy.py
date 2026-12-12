"""A1 source freeze and numerical baselines. Never imports the Streamlit app."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from app.core.config import settings
from app.services import similarity_legacy_v1 as legacy
from app.services.similarity_data import get_summary,atomic_json,_clean

ROOT=Path(__file__).resolve().parents[2]
FUNCTIONS={'build_pitch_lookup','build_query_from_player','build_query_from_manual','build_query_pose_from_player',
    'compute_pose_similarity','circular_gap_degrees','calculate_pitch_feature_distance','compute_shape_assignment','compute_similarity_table'}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def freeze_sources(old:Path,directory:Path):
    page=old/'pages/27_pitcher_similarity.py';pending=[page];paths=set()
    while pending:
        path=pending.pop()
        if path in paths:continue
        paths.add(path);tree=ast.parse(path.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            modules=[node.module] if isinstance(node,ast.ImportFrom) and node.module else [n.name for n in node.names] if isinstance(node,ast.Import) else []
            for name in modules:
                local=old/(name.replace('.','/')+'.py');package=old/name.replace('.','/')/'__init__.py'
                if local.exists():pending.append(local)
                elif package.exists():pending.append(package)
    for name in ['24_pitcher_comparison.py','25_pitcher_period_comparison.py']:
        if (old/'pages'/name).exists():paths.add(old/'pages'/name)
    picker=old/'interactive_pitch_picker/frontend'
    for relative in ['package.json','package-lock.json','vite.config.js','src/main.jsx','src/style.css']:
        if (picker/relative).exists():paths.add(picker/relative)
    records=[]
    for path in sorted(paths):
        relative=path.relative_to(old);destination=directory/'sources'/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists() and sha(destination)!=sha(path):raise RuntimeError('Frozen source changed; use a new legacy evidence version')
        if not destination.exists():shutil.copyfile(path,destination)
        records.append(dict(path=str(relative),sha256=sha(path),bytes=path.stat().st_size))
    frozen=ROOT/'backend/app/services/similarity_legacy_v1.py'
    frozen_ast={n.name:n for n in ast.parse(frozen.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)}
    for path,names in [(page,FUNCTIONS),(old/'pitch_movement_shared.py',{'normalize_pitch_name','display_pitch_name'})]:
        original={n.name:n for n in ast.parse(path.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef)}
        for name in names:
            assert ast.dump(original[name],include_attributes=False)==ast.dump(frozen_ast[name],include_attributes=False),name
    return dict(version='similarity_legacy_freeze_v1',root=str(old),files=records,numerical_module=dict(path=str(frozen.relative_to(ROOT)),sha256=sha(frozen),ast_parity_functions=11),
        scope='Frozen local source and exact numerical functions; no original Streamlit loader, training or UI executed',
        runtime={k:importlib.metadata.version(k) for k in ['numpy','pandas','scipy']})


def baseline(summary):
    players={p['player_id']:p for p in summary['players']};rows=[]
    for p in summary['profiles']:
        if not p['eligible_core']:continue
        r=dict(p);r['display_name']=players[p['player_id']]['name'];r['team']=players[p['player_id']]['latest_team'] or ''
        r['p_throws']=r['hand'];r['release_speed']=r['velocity'];r['release_spin_rate']=r['rpm']
        r['ml_active_spin_pct']=np.nan;r['arm_side_hb']=r['arm_side_hb_in'];r['spin_based_direction']=r['spin_direction']
        rows.append(r)
    pitches=pd.DataFrame(rows);lookup=legacy.build_pitch_lookup(pitches)
    player_rows=[]
    for player_id,group in pitches.groupby('player_id'):
        p=players[int(player_id)];player_rows.append(dict(player_id=int(player_id),display_name=p['name'],team=p['latest_team'] or '',
            p_throws=p['hand'],arm_angle=float(group['arm_angle'].mean()),release_extension=float(group['extension'].mean()),
            pitch_types=group['pitch_name'].nunique(),tracked_pitches=int(group['core_n'].sum())))
    pool=pd.DataFrame(player_rows)
    scale=pitches.groupby('pitch_name').agg(hb_std=('hb_in','std'),ivb_std=('ivb_in','std'),velo_std=('release_speed','std'),spin_rate_std=('rpm','std'),deviation_std=('direction_deviation','std'))
    for k,fallback,floor in [('hb_std',1.5,1.5),('ivb_std',1.5,1.5),('velo_std',1.2,1.),('spin_rate_std',150.,100.),('deviation_std',10.,7.5)]:scale[k]=scale[k].fillna(fallback).clip(lower=floor)
    scale['active_spin_std']=10.;scales=scale.to_dict('index')
    def pick(predicate):return next((int(r.player_id) for r in pool.itertuples() if predicate(r,players[int(r.player_id)])),None)
    chosen={'right':pick(lambda r,p:r.p_throws=='R'),'left':pick(lambda r,p:r.p_throws=='L'),
        'three_or_fewer':pick(lambda r,p:r.pitch_types<=3),'four_or_more':pick(lambda r,p:r.pitch_types>=4),
        'transferred':pick(lambda r,p:len(p['teams'])>1),'mixed_appearances':pick(lambda r,p:0<p['starts']<p['games']),
        'low_arm_slot':pick(lambda r,p:r.arm_angle<25)}
    full_pool_n=len(pool)
    candidate_ids=set(sorted(pool.player_id.tolist())[::max(1,len(pool)//64)][:64]) | {p for p in chosen.values() if p is not None}
    pool=pool[pool.player_id.isin(candidate_ids)].copy()
    cases=[]
    for case,player_id in chosen.items():
        if player_id is None:continue
        query=legacy.build_query_from_player(player_id,lookup);pose=legacy.build_query_pose_from_player(player_id,pool)
        result=legacy.compute_similarity_table(query,pool,lookup,scales,exclude_player_id=player_id,query_pose=pose)
        cases.append(dict(case=case,player_id=player_id,name=players[player_id]['name'],query=_clean(query.to_dict('records')),pose=_clean(pose),
            top10=_clean(result.head(10).to_dict('records')),ranked=len(result)))
    manual=legacy.build_query_from_manual([dict(pitch_name='Four-Seam',hb_in=10.,arm_side_hb=10.,ivb_in=16.,release_speed=95.,p_throws='R'),
        dict(pitch_name='Slider',hb_in=-5.,arm_side_hb=-5.,ivb_in=2.,release_speed=85.,p_throws='R')])
    result=legacy.compute_similarity_table(manual,pool,lookup,scales)
    cases.append(dict(case='synthetic_manual',synthetic=True,query=_clean(manual.to_dict('records')),top10=_clean(result.head(10).to_dict('records')),ranked=len(result)))
    missing_query=pd.Series(dict(pitch_name='Four-Seam',hb_in=5.,ivb_in=12.,release_speed=90.,release_spin_rate=2000.))
    missing_candidate=missing_query.copy();missing_candidate['release_spin_rate']=2500.
    with_spin=legacy.calculate_pitch_feature_distance(missing_query,missing_candidate,{},'movement_spin')[0]
    missing_candidate['release_spin_rate']=np.nan
    missing_spin=legacy.calculate_pitch_feature_distance(missing_query,missing_candidate,{},'movement_spin')[0]
    return dict(version='similarity_legacy_baselines_v1',year=2026,dataset_version=summary['dataset_version'],pool=_clean(pool.to_dict('records')),
        full_reference_players=full_pool_n,candidate_cohort='Deterministic up-to-64 ID-strided candidates plus representative query IDs; not whole-league top matches',
        synthetic_missing_feature_probe=dict(synthetic=True,complete_spin_distance=with_spin,missing_spin_distance=missing_spin,
            finding='Frozen v1 missing spin receives a distance discount; v2 rejects the incomplete fixed-feature candidate'),
        profiles=_clean(pitches.to_dict('records')),scales=_clean(scales),cases=cases,
        limitations=['Exact frozen numerical algorithm on the new shared A2 cohort; NOT end-to-end parity with the old loader.',
            'A2 scope/identity/team/complete-core aggregation differ from the old live loader; no historical full-pool ranking certification.',
            'ML Active Spin left unavailable; no calibrator trained. Old missing-term and unmatched-shape behavior intentionally preserved.',
            'Current revised local data and current numerical runtime, not original historical as-of data.',
            'Baseline rankings use a bounded representative candidate cohort, not whole-league top matches.'])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--legacy-root',type=Path,default=Path.home()/'Desktop'/'實習個案'/'abs2025'/'claude');args=parser.parse_args()
    directory=settings.data_dir/'research/player_similarity_v1/legacy_v1';directory.mkdir(parents=True,exist_ok=True)
    manifest=freeze_sources(args.legacy_root,directory);atomic_json(directory/'manifest.json',manifest)
    summary=get_summary(2026,settings.data_dir);result=baseline(summary);atomic_json(directory/'baselines_2026.json',result)
    compact=dict(version='similarity_a1_freeze_v1',source_manifest=manifest,baseline_sha256=sha(directory/'baselines_2026.json'),
        candidate_cohort=result['candidate_cohort'],full_reference_players=result['full_reference_players'],baseline_candidate_players=len(result['pool']),
        synthetic_missing_feature_probe=result['synthetic_missing_feature_probe'],
        dataset_version=summary['dataset_version'],cases=[{k:v for k,v in case.items() if k in ['case','player_id','name','synthetic','top10','ranked']} for case in result['cases']],limitations=result['limitations'])
    atomic_json(settings.data_dir/'sample/petehub_similarity_a1_v1.json',compact)
    print(json.dumps(dict(source_files=len(manifest['files']),ast_parity_functions=11,cases=len(result['cases']),players=len(result['pool']))),flush=True)

if __name__=='__main__':main()
