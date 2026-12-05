"""Start16.4 with common-anchor actual half endpoints and support diagnostics."""
from pathlib import Path
import sys
import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_exploratory as study

ROOT = study.ROOT
OUT = ROOT / 'data/research/decision_formal_review_v1'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_decision_formal_start_v1.json'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sources = [Path(__file__), study.OUT / 'manifest.json', study.f.OUT / 'features_2024.parquet',
               study.FOUND / 'plays_2024.parquet', study.FOUND / 'decisions_2024.parquet', study.context(2024)]
    protocol = {
        'version': OUT.name,
        'source_hashes': {str(p.relative_to(ROOT)): study.b.digest(p) for p in sources},
        'scope': '16.4 start,2024 common-anchor actual half-ending labels and diagnostics only',
        'target': 'defensive WE(actual half end)-WE(common anchor); RE(anchor)-actual runs-RE(endpoint)',
        'policy': 'Actual subsequent managerial behavior. Later substitutions flagged explicitly. Hold-pitcher simulator compatibility requires single observed actor throughout remaining plays.',
        'label_clock': 'Actual outcomes are retrospective labels available at half_end_at. Never predictors.',
        'status': '16.4 in progress; joint action/candidate propensity and behavior policy evaluation pending',
        'test2025_outcomes_examined': False,
    }
    path = OUT / 'protocol.json'
    if path.exists():
        assert study.read(path) == protocol, 'Use a versioned revision for changed frozen inputs/code'
    study.b.save_json(path, protocol)
    print('16.4 protocol frozen, reconstructing actual half endpoints', flush=True)
    columns = ['decision_id','game_pk','team_id','outgoing_pitcher_id','appearance_id','role','phase',
               'at_bat_number','anchor_at','game_closed_at','inning','half','scheduled_innings','outs','base_state','defense_lead']
    frame = pd.read_parquet(study.f.OUT / 'features_2024.parquet', columns=columns)
    for column in ['inning','scheduled_innings','outs','base_state']:
        frame[column] = pd.to_numeric(frame[column])
    with study.b.connection() as connection:
        connection.register('anchors', frame)
        connection.read_parquet(str(study.FOUND / 'plays_2024.parquet')).create_view('plays')
        connection.read_parquet(str(study.FOUND / 'decisions_2024.parquet')).create_view('decisions')
        endpoints = connection.execute('''
            WITH ends AS (
                SELECT game_pk,inning,half,arg_max(struct_pack(
                    ab:=at_bat_number,closed:=epoch(try_cast(end_time AS TIMESTAMPTZ)),
                    complete:=is_complete,outs:=outs_after,bases:=base_state_after,
                    home:=home_score_after,away:=away_score_after),at_bat_number) endpoint
                FROM plays GROUP BY game_pk,inning,half
            ), remaining AS (
                SELECT q.decision_id,count(*) remaining_plays,
                    count(*) FILTER(WHERE NOT p.is_complete OR p.is_complete IS NULL) incomplete_plays,
                    count(*) FILTER(WHERE epoch(try_cast(p.end_time AS TIMESTAMPTZ)) IS NULL
                        OR epoch(try_cast(p.end_time AS TIMESTAMPTZ))<q.anchor_at) bad_clock_plays,
                    count(*) FILTER(WHERE p.initial_pitcher_id<>d.incoming_pitcher_id
                        OR p.terminal_pitcher_id<>d.incoming_pitcher_id
                        OR p.initial_pitcher_id IS NULL OR p.terminal_pitcher_id IS NULL) actor_mismatch_plays
                FROM anchors q JOIN decisions d USING(decision_id)
                JOIN plays p ON p.game_pk=q.game_pk AND p.inning=q.inning AND p.half=q.half AND p.at_bat_number>=q.at_bat_number
                GROUP BY q.decision_id
            ) SELECT q.decision_id,e.endpoint.closed half_end_at,e.endpoint.outs end_outs,
                e.endpoint.bases end_bases,e.endpoint.home final_home,e.endpoint.away final_away,
                e.endpoint.complete endpoint_complete,r.*,d.incoming_pitcher_id actual_first_actor
            FROM anchors q JOIN ends e ON e.game_pk=q.game_pk AND e.inning=q.inning AND e.half=q.half
            JOIN remaining r USING(decision_id) JOIN decisions d ON d.decision_id=q.decision_id
        ''').fetchdf()
    endpoints = endpoints.loc[:, ~endpoints.columns.duplicated()]
    result = frame.merge(endpoints, on='decision_id', validate='one_to_one')
    final_lead = np.where(result.half.eq('top'), result.final_home-result.final_away, result.final_away-result.final_home)
    runs = result.defense_lead.to_numpy() - final_lead
    terminal = result.end_outs.ge(3) | (result.half.eq('bottom') & result.inning.ge(result.scheduled_innings) & (final_lead<0))
    valid = (terminal & result.endpoint_complete & result.incomplete_plays.eq(0) & result.bad_clock_plays.eq(0)
             & result.half_end_at.ge(result.anchor_at) & result.half_end_at.le(result.game_closed_at)
             & result.end_outs.between(0,3) & result.end_bases.between(0,7) & (runs>=0)).fillna(False)
    result.loc[result.end_outs.ge(3),'end_bases'] = 0
    result['endpoint_observed'] = valid
    result['actual_runs'] = np.where(valid, runs, np.nan)
    result['half_defense_wpa'] = np.nan
    result['half_defense_re24'] = np.nan
    result['hold_pitcher_compatible'] = valid & result.actor_mismatch_plays.eq(0)
    with threadpool_limits(limits=2):
        bundle = joblib.load(study.context(2024))
        selected = result[valid].reset_index(drop=True)
        initial = study.value_state(selected, bundle)
        wpa, re24 = study.event_values(initial, selected.actual_runs.to_numpy(int),
                                     selected.end_outs.to_numpy(int), selected.end_bases.to_numpy(int), bundle)
    result.loc[valid,'half_defense_wpa'] = wpa
    result.loc[valid,'half_defense_re24'] = re24
    assert result.decision_id.is_unique
    assert result.loc[valid,'half_end_at'].ge(result.loc[valid,'anchor_at']).all()
    assert result.loc[~valid,['half_defense_wpa','half_defense_re24']].isna().all().all()
    result.to_parquet(OUT / 'actual_half_endpoints_2024.parquet', index=False, compression='zstd')
    exploration = study.read(ROOT / 'data/sample/petehub_pitcher_decision_exploratory_v1.json')
    evidence = {
        'version': OUT.name, 'status': 'in_progress', 'slice': '16.4',
        'boundaries': len(result), 'observed_half_endpoints': int(valid.sum()),
        'hold_pitcher_compatible': int(result.hold_pitcher_compatible.sum()),
        'actual_later_actor_changes': int((valid & result.actor_mismatch_plays.gt(0)).sum()),
        'groups': [{'role': role, 'phase': phase, 'n': len(group),
                    'endpoint_observed': int(group.endpoint_observed.sum()),
                    'hold_compatible': int(group.hold_pitcher_compatible.sum())}
                   for (role,phase),group in result.groupby(['role','phase'])],
        'range_diagnostics': exploration['rangeDiagnostics'],
        'formal_efficacy_status': 'not_estimated', 'recommendation_allowed': False,
        'next': 'Past-only bounded history-count representation, baseline risk/action policy contract and common-clock candidate/behavior probabilities; recompute forward balance before compatible OPE.',
        'test2025_outcomes_examined': False,
    }
    study.b.save_json(SAMPLE, evidence)
    files = [OUT/'protocol.json', OUT/'actual_half_endpoints_2024.parquet', SAMPLE]
    study.b.save_json(OUT/'manifest.json', {'files': {str(p.relative_to(ROOT)): study.b.digest(p) for p in files}})
    print({k:v for k,v in evidence.items() if k not in ['groups','range_diagnostics']}, flush=True)


if __name__ == '__main__':
    main()
