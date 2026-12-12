"""A3 actual-data reference construction, not an API/search/UI release."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.services.similarity_data import get_summary,atomic_json
from app.services.similarity_core import fit_reference,compare_vectors,IneligibleVector,CORE_KEYS,FEATURES,VERSION

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--year',type=int,required=True);args=parser.parse_args()
    start=time.perf_counter();summary=get_summary(args.year,settings.data_dir);reports=[]
    for mode,keys,hand_mode,hand in [('core_R',CORE_KEYS,'same','R'),('core_L',CORE_KEYS,'same','L'),
        ('core_arm_side',CORE_KEYS,'arm_side',None),('spin_observed',CORE_KEYS+('rpm','spin_direction','direction_deviation'),'arm_side',None),
        ('pose',CORE_KEYS+('arm_angle','extension'),'same','R')]:
        try:reference=fit_reference(summary['profiles'],year=args.year,dataset_version=summary['dataset_version'],keys=keys,hand_mode=hand_mode,query_hand=hand)
        except ValueError as error:
            reports.append(dict(mode=mode,state='unavailable',reason=str(error)));continue
        candidates=[]
        for row in summary['profiles']:
            if not row['eligible_core']:continue
            try:compare_vectors(row,row,reference,dataset_version=summary['dataset_version'])
            except IneligibleVector:continue
            candidates.append(row)
            if len(candidates)==3:break
        comparisons=[dict(query=dict(player_id=candidates[0]['player_id'],pitch_type=candidates[0]['pitch_type']),
            candidate=dict(player_id=row['player_id'],pitch_type=row['pitch_type']),
            result=compare_vectors(candidates[0],row,reference,dataset_version=summary['dataset_version'])) for row in candidates]
        result=dict(mode=mode,state='available',reference=reference,comparisons=comparisons,
            note='Three deterministic eligible profile checks, possibly same player across pitch types. No player search, ranking, tuning or UI acceptance.')
        atomic_json(settings.data_dir/f'research/player_similarity_v1/references/{args.year}-{mode}.json',result)
        reports.append(dict(mode=mode,state='available',reference_id=reference['reference_id'],profiles=reference['reference_n'],excluded=reference['excluded']))
    evidence=dict(version=VERSION,year=args.year,dataset_version=summary['dataset_version'],modes=reports,seconds=time.perf_counter()-start)
    atomic_json(settings.data_dir/f'research/player_similarity_v1/references/{args.year}-checks.json',evidence)
    print(json.dumps(evidence),flush=True)

if __name__=='__main__':main()
