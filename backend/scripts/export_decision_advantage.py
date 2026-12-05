"""Publish16.9 A/B/C evidence without promoting unvalidated recommendations."""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_advantage as a
from scripts.export_decision_model_patch import load_project, change_field

SAMPLE = a.ROOT / 'data/sample/petehub_pitcher_decision_advantage_v1.json'


def build():
    folds = [a.m.read(a.OUT / f'evaluation_{year}.json') for year in [2023, 2024]]
    qualification = []
    for policy in ['B', 'C']:
        annual = []
        for fold in folds:
            value = next(x for x in fold['values'] if x['policy'] == policy and x['metric'] == 'wpa')
            increment = next(x for x in fold['contrasts'] if x['comparison'] == policy + '_minus_A' and x['metric'] == 'wpa')
            gate = value['estimates']['DR'] >= .0005 and value['intervals95']['DR'][0] > 0 and increment['intervals95']['DR'][0] > 0
            annual.append({'year': fold['year'], 'effect_gate': gate, 'full_joint_balance': fold['full_joint_balance_passed'],
                           'wpa_vs_continue': value['estimates']['DR'], 'wpa_vs_A': increment['estimates']['DR']})
        qualification.append({'policy': policy, 'folds': annual,
                              'nominal_signal_passed': all(x['effect_gate'] and x['full_joint_balance'] for x in annual)})
    rule_review = {
        'validated_rules': [],
        'reason': 'No rule is promoted while joint/observation balance fails. Fixed strata and coefficient summaries are descriptive diagnostics, not discovered causal substitution thresholds.',
        'predeclared_strata': ['role_phase', 'early', 'load', 'maturity', 'pool_quality', 'prediction_bin'],
        'C_rule': 'A risk high AND forward B_wpa>.005, then common persistence/cooldown; predeclared, not learned from2024 results'}
    shadow = []
    for year in [2023, 2024]:
        full = pd.read_parquet(a.OUT / f'shadow_all_{year}.parquet')
        panel = full[full.study_support]
        shadow.append({'year': year, 'boundaries': len(full), 'study_n': len(panel), 'original_A_all_alerts': int(full.A_original_alert.sum()),
                       'A_alerts': int(panel.A.sum()), 'B_alerts': int(panel.B.sum()), 'C_alerts': int(panel.C.sum()),
                       'B_positive': int(panel.B_wpa.gt(0).sum()), 'B_above_threshold': int(panel.B_wpa.gt(a.MIN_GAIN).sum()),
                       'B_wpa_outside_physical_range': int(panel.B_wpa.abs().gt(1).sum()),
                       'readiness_unknown': len(panel), 'recommendations': 0})
    full = pd.read_parquet(a.OUT / 'shadow_all_2024.parquet')
    # All supported anchor points in first8 previously hash-selected games;
    # no filtering games by new predictions, outcomes or effect direction.
    old = a.m.read(a.ROOT / 'data/sample/petehub_pitcher_decision_exploratory_v1.json')
    lookup = full.set_index('decision_id')
    timeline = []
    for original in old['timeline'][:8]:
        game = copy.deepcopy(original)
        game['researchPoints'] = []
        game['scenarios'] = []
        game['shadowWarnings'] = []
        game['exploratory'] = False
        game['advantageStudy'] = True
        rows = []
        for point in game['points']:
            key = point['decisionId']
            if point['phase'] != 'anchor' or key not in lookup.index:
                continue
            row = lookup.loc[key]
            if not row.study_support:
                continue
            rows.append({'decisionId': key, 'x': point['x'], 'role': row.role,
                         'aRisk': float(row.hgb_full_run), 'aThreshold': float(row.risk_threshold),
                         'bWpa': float(row.B_wpa), 'bRe24': float(row.B_re24),
                         'aAlert': bool(row.A), 'bAlert': bool(row.B), 'cAlert': bool(row.C),
                         'poolN': int(row.supported_pool_n), 'trainedThrough': float(row.B_training_cutoff),
                         'anchorAt': float(row.anchor_at), 'decisionState': 'unknown_readiness_or_unvalidated_benefit'})
        game['advantagePoints'] = rows
        timeline.append(game)
    data = full[full.study_support].copy()
    data['hash'] = data.decision_id.astype(str).map(lambda x: __import__('hashlib').md5(x.encode()).hexdigest())
    # Fixed6 per A-common alert stratum, no future outcome/value selection.
    examples = pd.concat([g.sort_values('hash').head(6) for _, g in data.groupby('A')])
    keys = ['decision_id', 'game_pk', 'outgoing_pitcher_id', 'role', 'phase', 'anchor_at', 'B_training_cutoff',
            'hgb_full_run', 'risk_threshold', 'B_wpa', 'B_re24', 'A', 'B', 'C', 'supported_pool_n',
            'pool_quality_fraction', 'pool_match_fraction', 'research_value_state', 'decision_state']
    report = {'version': a.OUT.name, 'updatedAt': '2026-11-21', 'completed_slices': [f'16.9.{i}' for i in range(1, 9)],
              'progress_at_completion': {'done': 68, 'total': 74}, 'protocol': a.m.read(a.OUT / 'protocol.json'),
              'A_frozen_files': len(a.m.read(a.OUT / 'frozen_A_manifest.json')),
              'nuisance': [a.m.read(a.OUT / f'nuisance_{y}.json') for y in [2022, 2023, 2024]],
              'dr_flow': [a.m.read(a.OUT / f'dr_{y}.json') for y in [2022, 2023, 2024]],
              'B_fits': [a.m.read(a.OUT / f'B_fit_{y}.json') for y in [2023, 2024]],
              'B_core_fits': [a.m.read(a.OUT / f'B_core_fit_{y}.json') for y in [2023, 2024]],
              'feature_ablation': a.m.read(a.OUT / 'feature_ablation_addendum.json'),
              'folds': folds, 'qualification': qualification, 'rule_review': rule_review, 'shadow': shadow,
              'examples': examples[keys].replace({np.nan: None}).to_dict('records'), 'timeline': timeline,
              'selected_for_research_reference': 'A',
              'selection_reason': 'A retained as frozen reference. B/C remain separate research branches; no superiority promoted from fixed-nuisance/reused diagnostics or unconfirmed availability.',
              'formal_efficacy_passed': False, 'slice17_entry_allowed': False, 'recommendation_allowed': False,
              'test2025_outcomes_examined': False,
              'methodNotes': [
                  'A為原特徵／風險／Q流程，266份基準與來源保持原樣。A_common在共同支持點重播相同風險，原全邊界A提醒另存，數量不能混成同口徑。',
                  'B用原始截點前特徵與候補池摘要學習連續相對收益，沒有A預測當輸入。C固定為A風險達門檻且B增益>.005，再套共同持續性／冷卻；沒有新訓練堆疊器，也不讓B回寫原A。',
                  '另有B_core相同DR標籤／split／Ridge／校準、只移除新增候補摘要的純特徵消融，四個額外擬合；原Q-only是不同目標的基準，不冒稱純特徵比較。沒有依此改選模型或調2024門檻。',
                  '2022只作B的前推pseudo-label暖機。B2023用2022閉合資料，B2024用2022／23；所有補值、尺度與校準限過去，整場分組、跨界排除，沒有隨機OOF洩漏。2023開發、2024重用診斷、2025封存。',
                  '目標為原固定支持母體的前推h=e(1-e)加權，換人仍按原q支持池等機率；新e／池歸屬m／人選c／觀測g都在過去訓練。joint包含池外殘餘且總和1。16.8熵校準權重沒有當成行動機率或直接塞入DR。',
                  'DR偽結果包含實際joint人選機率、q及g；R未知保留模型項，不把未知當零失分。偽結果可能超過實體收益範圍，這是加權噪聲，不是單次真實換投效果或正確標籤。',
                  '重新檢查行動overlap、可觀測續投對h目標、實際人選對h×q目標的完整狀態／自身候補特徵SMD與缺失；16.8已測邊際平衡通過不代表新joint／觀測權重通過。',
                  '同一個index做政策選擇後沿歷史自然調度到半局末；不是整場照提醒改寫，也沒估後續比賽的牛棚資源成本。歷史母體／cohort不是可直接部署的即時篩選器。',
                  'A／B／C／Q差／球數／LI使用同支持重設、兩相鄰PA、一登板一次、同隊2PA冷卻。Direct／SNIPS／DR對相同h／q／終點，另有對歷史行為與A的配對差。不得加總重疊截點成整季收益。',
                  '區間為200次比賽×離場投手重抽樣、固定nuisance與B，未包含完整重訓及多重比較；條件分組至少200點及30場才報區間，不提供個別因果CI。',
                  '權重caps10／20／50、替代價值偏移及休息>=24h／72h<=40球且至少2候補的池敏感度另列。後者沿原B分數、改q及不支持則續投，是假設情境，不等於已確認可用。',
                  '來源案例按既有MD5前8場及A提醒分層固定12點，沒有按新收益挑選。曲線是事後官方局面研究WE；A／B／C指標只讀共同截點前預測，與實際換投事件分開。',
                  '收益資格／推薦／17仍false。可先用作狀態與條件價值的研究展示；B不確定度、joint支持及熱身／醫療資料尚未支持直接實戰換投。UI由使用者驗收。']}
    a.m.old.b.save_json(SAMPLE, report)
    print('16.9 evidence published; A retained, B/C research only', flush=True)


def update():
    path, text, begin, end, project, decoder = load_project()
    segment = text[begin:end]
    notes = {
        '16.9.1': '協定、固定母體／q／半局終點與實務門檻已凍結，266份A／來源指紋保存。',
        '16.9.2': '四年自身候補摘要及2022–24雙行動DR帳本完成，官方半局標籤／未知／時點保留。',
        '16.9.3': '21個新前推nuisance擬合，行動／池歸屬／條件人選／觀測機率及joint和1核對；相容h目標與三類完整平衡覆核，失敗保留。',
        '16.9.4': '四個主要Ridge DR-learner及四個同標籤／同split原始特徵消融擬合，2023／24前推WPA／RE與Q基準診斷完成；偽標籤不是真實正確率。',
        '16.9.5': '預定角色／局間／早局／負荷／成熟度／候補資料與預測區間分層、年度方向與稀疏支持覆核完成，邊際區間及探索限制揭露。',
        '16.9.6': 'A_common、B、固定單向規則C與Q／球數／LI同支持／持續性／冷卻重播完成，原A未覆寫；所有B分數來自過去年份。',
        '16.9.7': '相同h／q／終點Direct／SNIPS／DR、對A及歷史行為配對、200次相依區間、caps與替代池／價值敏感度完成；收益不自動晉升。',
        '16.9.8': '研究狀態／相對收益／支持三類展示及固定案例／WPA曲線資料完成；保留A，B／C另版研究，正式收益／推薦與17資格false，UI待使用者。'}
    for sid, note in notes.items():
        match = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(sid)) + r'\s*,', segment)
        start = segment.rfind('{', 0, match.start())
        item, finish = decoder.raw_decode(segment, start)
        block = change_field(segment[start:finish], 'status', 'done', decoder)
        block = change_field(block, 'verification', '2026-11-21：' + note, decoder)
        if 'evidence' in item:
            block = change_field(block, 'evidence', SAMPLE.relative_to(a.ROOT).as_posix(), decoder)
        else:
            block = block[:-1].rstrip() + ',\n      "evidence": "' + SAMPLE.relative_to(a.ROOT).as_posix() + '"\n    }'
        segment = segment[:start] + block + segment[finish:]
    segment = change_field(segment, 'summary', '16.9.1–16.9.8研究交付68/74。保留A、另建B相對收益與單向整合C，前推joint／DR／同母體策略回測、敏感度與研究燈號完成；B／C維持研究，正式收益／推薦及17資格false，2025封存。', decoder)
    segment = change_field(segment, 'next_step', '檢視Lab#decision-advantage的A／B／C同母體收益、joint／觀測平衡、重尾偽結果、前推時點及固定案例；UI由使用者驗收。A保留、B／C研究分支不直接實戰套用；下一研究修訂需處理支持／權重穩定性與可用性，不自動開封17／2025或開始19–20。', decoder)
    result = text[:begin] + segment + text[end:]
    parsed = json.loads(result)
    assert [p for p in parsed['projects'] if p['id'] != project['id']] == [p for p in json.loads(text)['projects'] if p['id'] != project['id']]
    active = next(p for p in parsed['projects'] if p['id'] == project['id'])
    assert len(active['slices']) == 74 and sum(s['status'] == 'done' for s in active['slices']) == 68
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print('Tracker68/74,17 planned and2025 sealed', flush=True)


def audit():
    frozen = a.m.read(a.OUT / 'frozen_A_manifest.json')
    for name, sha in frozen.items():
        assert a.r.digest(a.ROOT / name) == sha, name
    report = a.m.read(SAMPLE)
    assert not any(report[k] for k in ['recommendation_allowed', 'formal_efficacy_passed', 'slice17_entry_allowed', 'test2025_outcomes_examined'])
    assert a.m.read(a.ROOT / 'frontend/data/pitcherDecisionPlan.json')['advantageStudy'] == report
    cases = 0
    for year in [2022, 2023, 2024]:
        fit = a.m.read(a.OUT / f'nuisance_{year}.json')
        assert fit['fit_last_label'] < fit['cal_first_anchor'] < fit['cal_last_label'] < fit['validation_first_anchor']
        frame = pd.read_parquet(a.OUT / f'dr_panel_{year}.parquet')
        ids = pd.read_parquet(a.r.OUT / f'panel_{year}.parquet').decision_id.tolist()
        assert frame.decision_id.tolist() == ids
        assert np.allclose(frame.h, frame.e_new * (1 - frame.e_new))
        for metric in ['wpa', 're24']:
            phi = a.dr_score(frame['y_' + metric].to_numpy(), frame['mu_actual_' + metric].to_numpy(),
                frame['mu_pool_' + metric].to_numpy(), frame['mu_continue_' + metric].to_numpy(), frame.w1.to_numpy(), frame.w0.to_numpy(), frame.endpoint_observed.eq(1).to_numpy())
            assert np.allclose(phi, frame['phi_' + metric])
        choices = pd.read_parquet(a.OUT / f'choice_scores_{year}.parquet')
        assert np.allclose(choices.groupby('decision_id').c_new.sum(), 1)
        original = pd.read_parquet(a.m.OUT / f'choices_{year}.parquet', columns=['decision_id', 'pitcher_id', 'q'])
        check = choices[['decision_id', 'pitcher_id', 'q']].merge(original, on=['decision_id', 'pitcher_id'], validate='one_to_one', suffixes=('_new', '_old'))
        assert np.array_equal(check.q_new, check.q_old)
        for key in ['recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at', 'ability_at', 'pitch_at', 'snapshot_at']:
            assert (choices[key].isna() | choices[key].lt(choices.anchor_at)).all(), (year, key)
        cases += len(frame)
    for year in [2023, 2024]:
        split = a.m.read(a.OUT / f'B_fit_{year}.json')
        assert split['fit_last_label'] < split['cal_first_anchor'] < split['cal_last_label'] < split['validation_first_anchor']
        frame = pd.read_parquet(a.OUT / f'shadow_panel_{year}.parquet')
        assert frame.B_training_cutoff.lt(frame.anchor_at).all()
        assert a.m.read(a.OUT / f'B_core_fit_{year}.json')['training_cutoff'] < frame.anchor_at.min()
        assert not frame.recommendation_allowed.any()
        fold = next(f for f in report['folds'] if f['year'] == year)
        for row in fold['values']:
            arrays = a.policy_arrays(frame, None if row['policy'] == 'historical_behavior' else frame[row['policy']].to_numpy(float), row['metric'], behavior=row['policy'] == 'historical_behavior')
            point = a.ev.estimators(*arrays, weights=frame.h)
            for key in point:
                assert np.isclose(point[key], row['estimates'][key])
    for game in report['timeline']:
        for row in game['advantagePoints']:
            assert row['trainedThrough'] < row['anchorAt']
            assert any(p['decisionId'] == row['decisionId'] and p['phase'] == 'anchor' for p in game['points'])
    p = a.m.read(a.ROOT / 'frontend/data/pitcherDecisionPlan.json')['project']
    assert len(p['slices']) == 74 and sum(s['status'] == 'done' for s in p['slices']) == 68
    assert next(s for s in p['slices'] if s['id'] == '17')['status'] == 'planned'
    a.save('audit.json', {'passed': True, 'A_files_unchanged': len(frozen), 'DR_cases': cases,
                          'nuisance_fits': 21, 'B_fits': 4, 'B_core_fits': 4, 'chronology_violations': 0, 'q_changed': False,
                          'UI_acceptance': 'pending_user', 'test2025_outcomes_examined': False})
    files = [p for p in a.OUT.iterdir() if p.is_file() and p.name != 'manifest.json']
    files += [Path(a.__file__), Path(__file__), SAMPLE, a.ROOT / 'backend/tests/test_decision_advantage.py']
    a.save('manifest.json', {'files': {p.relative_to(a.ROOT).as_posix(): a.r.digest(p) for p in files}})
    print(f'16.9 audit passed: {len(frozen)} A files unchanged, {cases:,} DR rows,29 new fits', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['build', 'update', 'audit'])
    globals()[parser.parse_args().stage]()
