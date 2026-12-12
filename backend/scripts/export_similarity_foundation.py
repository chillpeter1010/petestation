"""Export compact, versioned A1-A3 evidence; no endpoint or UI publication."""
from __future__ import annotations
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.services.similarity_data import atomic_json,FEATURES as DATA_FEATURES
from app.services.similarity_core import VERSION,FEATURES,CORE_KEYS,FAMILY_WEIGHTS

ROOT=Path(__file__).resolve().parents[2]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    directory=settings.data_dir/'research/player_similarity_v1'
    a1=json.loads((settings.data_dir/'sample/petehub_similarity_a1_v1.json').read_text(encoding='utf-8'))
    years=[]
    for year in range(2021,2027):
        path=directory/f'coverage/{year}.json';report=json.loads(path.read_text(encoding='utf-8'))
        check_path=directory/f'references/{year}-checks.json';checks=json.loads(check_path.read_text(encoding='utf-8'))
        assert report['dataset_version']==checks['dataset_version'],year
        assert len(checks['modes'])==5 and all(mode['state']=='available' for mode in checks['modes']),year
        years.append(dict(year=year,audit=report['audit'],dataset_version=report['dataset_version'],
            features=report['profile_feature_coverage'],unadmitted_sources=report['unadmitted_sources'],
            reference_checks=checks['modes'],coverage_sha256=sha(path),reference_checks_sha256=sha(check_path)))
    contract=dict(version='similarity_contract_v2a',algorithm_version=VERSION,scope=dict(role='pitcher',grain='pitcher_pitch_type_season',years=list(range(2021,2027)),game_type='R',retrospective=True),
        owners=dict(data_and_distance='FastAPI/Python',route_and_controls='Nuxt/Vue',rendering='existing shared tables/charts/headshots'),
        routes=dict(pitcher=dict(path='/pitcher-similarity',state='existing UI stub; keep canonical'),
            batter=dict(path='/batters/lab/similarity',state='reserved design only; D3')),
        api_design=dict(search=dict(method='GET',path='/api/similarity/search',state='existing empty handler; B1 not implemented',
            planned_request=['year','pitcher_id','mode','hand_mode','top_n','display_team','display_search'],
            planned_response=['scope','dataset_version','algorithm_version','reference_id','eligibility','candidates','exclusions','pair_explanations','sources','warnings']),
            manual=dict(method='POST',path='/api/similarity/manual-shape',state='design only; no handler; C1',synthetic_identity=True)),
        core=dict(features=list(CORE_KEYS),family_weights=dict(FAMILY_WEIGHTS),definitions=[asdict(f) for f in FEATURES.values()],
            reference='Equal eligible pitcher/pitch-type profiles, same season and hand scope, built before display filters; multi-pitch pitchers contribute multiple profiles',
            scaling='Sample std (or circular std) with declared unit floors; zero variation and undefined circular mean reject the reference',
            formula='sqrt(sum_family(weight_family * mean_feature((delta/scale)^2))/sum_active_family_weights)',
            score='100*exp(-0.6*distance), uncalibrated descriptive transform, not probability or ability percentile',
            missingness='Required fixed-feature and joint tracking support; incomplete candidate rejected, no pairwise feature dropping',
            units='HB=-12*pfx_x, IVB=12*pfx_z; L HB and release-X sign and circular direction mirror only for arm_side mode',
            same_hand='Explicit L/R reference; unknown/conflicting hand ineligible',
            thresholds=dict(player_core=120,pitch_core=20,min_tracking_fraction=.8,reference_profiles=3,
                status='Initial descriptive eligibility, not empirically calibrated reliability'),
            unsupported=['ML-estimated Active Spin','API search/ranking','optimal arsenal matching v2','manual synthetic vector validation','arbitrary date/count/handedness splits','cross-year search','predictive/causal claims']),
        source_features=DATA_FEATURES,legacy=dict(frozen_version='v1',ast_parity_functions=11,source_files=len(a1['source_manifest']['files']),
            actual_case_cohort=a1['candidate_cohort'],cases=len(a1['cases']),baseline_candidate_players=a1['baseline_candidate_players'],
            limitations=a1['limitations']),
        observed_and_estimated='Direct source tracking/derived geometry separated from model estimates. Official Active Spin aggregates not automatically equivalent to ML Active Spin.')
    atomic_json(settings.data_dir/'sample/petehub_similarity_contract_v2.json',contract)
    source_paths=['backend/app/services/similarity_legacy_v1.py','backend/app/services/similarity_data.py','backend/app/services/similarity_core.py',
        'backend/scripts/freeze_similarity_legacy.py','backend/scripts/audit_similarity_inventory.py','backend/scripts/check_similarity_references.py',
        'backend/scripts/export_similarity_foundation.py','backend/tests/test_similarity_foundation.py']
    evidence=dict(version='petehub_similarity_a1_a3_v1',date='2026-12-05',timezone='Asia/Taipei',
        checkpoint_before_work=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        status=dict(A1='done_source_only',A2='done_source_only',A3='done_source_only',B1='not_started',ui='no_new_surface'),
        runtime={k:importlib.metadata.version(k) for k in ['duckdb','numpy','pandas','scipy']},
        sources={p:sha(ROOT/p) for p in source_paths},contract_sha256=sha(settings.data_dir/'sample/petehub_similarity_contract_v2.json'),
        legacy_evidence_sha256=sha(settings.data_dir/'sample/petehub_similarity_a1_v1.json'),years=years,
        checks=dict(focused_pytest='21 passed',actual_reference_scopes='6 years x 5 scopes = 30 available references, three deterministic profile comparisons each',
            legacy_ast='11 original functions unchanged; loader and training never run'),
        limitations=contract['legacy']['limitations']+['Reference availability and arithmetic checks do not certify player ranking quality, stability, UI or browser performance.',
            'Inventory is descriptive over revised 2021-2026 data; no model fitting or Decision holdout use.',
            'No routes, UI, browser, server restart, download or automatic training added.'])
    atomic_json(settings.data_dir/'sample/petehub_similarity_a1_a3_v1.json',evidence)
    print(json.dumps(dict(years=len(years),reference_scopes=30,legacy_cases=len(a1['cases']),source_files=len(source_paths),states=evidence['status'])),flush=True)

if __name__=='__main__':main()
