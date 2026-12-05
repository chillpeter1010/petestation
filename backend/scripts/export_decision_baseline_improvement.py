"""Publish16.10 factual baseline/D evidence and explicit17 research gates."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_baseline_improvement as d
from scripts.export_decision_model_patch import load_project, change_field

SAMPLE = d.ROOT / 'data/sample/petehub_pitcher_decision_baseline_improvement_v1.json'


def build():
    folds = [d.a.m.read(d.OUT / f'evaluation_{y}.json') for y in [2023, 2024]]
    frame = pd.read_parquet(d.OUT / 'panel_2024.parquet')
    import hashlib
    frame['hash'] = frame.decision_id.astype(str).map(lambda x: hashlib.md5(x.encode()).hexdigest())
    examples = pd.concat([g.sort_values('hash').head(4) for _, g in frame.groupby('D_direction')])
    columns = ['decision_id', 'game_pk', 'outgoing_pitcher_id', 'role', 'phase', 'anchor_at', 'B_training_cutoff',
               'B_wpa', 'D_direction', 'D_fraction', 'D_pool_n', 'D_pool_mass', 'e_new', 'D_change_probability']
    report = {
        'version': d.OUT.name, 'updatedAt': '2026-11-21', 'completed_slices': [f'16.10.{i}' for i in range(1, 5)],
        'progress_at_completion': {'done': 72, 'total': 78},
        'protocol': d.protocol(), 'flows': [d.a.m.read(d.OUT / f'flow_{y}.json') for y in [2023, 2024]],
        'folds': folds, 'examples': examples[columns].replace({np.nan: None}).to_dict('records'),
        'slice17_research_entry_allowed': all(f['entry_screen_passed'] for f in folds),
        'slice17_entry_allowed': all(f['entry_screen_passed'] for f in folds),
        'original_confirmed_readiness_strategy_ready': False,
        'recommendation_allowed': False, 'test2025_outcomes_examined': False,
        'frozen_study_files': len(d.a.m.read(d.OUT / 'frozen_16_9_manifest.json')),
        'methodNotes': [
            '本輪主要問題是新策略相對歷史調度的增量。實際基準使用已發生事件與相同凍結研究WE／RE口徑，並非另站官方WPA或實際增加勝場。共同研究母體及h加權與16.9一致，不能外推全聯盟／整季。',
            '分列已知結果均值、觀測HT／normalized實際回報、模型歷史均值與模型增強歷史值。bridge揭露模型增強歷史值與實際HT的差，不把它算成介入獲利。D0完全不介入的paired Direct／SNIPS／DR必須精確為0。',
            'D保留前推估計的歷史策略機率，介入時只有25%改為目標、75%保留基準。當筆實際換投只用於評估，從未當作事前已知的基準行動；這是研究機率策略，非每次提示都一定換人。',
            'B正值>.005偏向換人、負值<-.005偏向續投；B只作篩選，不冒稱它已預測新q_D收益。目標人選限原支持池、自身n>=100／休息24h／72h<=40球／手別已知等，q_D按既有c重新正規化，c總質量>=.5且e*m*質量>=.05，target/behavior比<=20。',
            '支持格只用過去forward panels的行動計數，每種action至少30筆；當年不看Y／R／實際行動決定介入。B截止早於anchor；同方向兩相鄰PA、一登板一次與同隊2PA冷卻，支持不足回基準而非一律續投。',
            '這是受基準約束的小幅策略改動，借鏡baseline fallback思想；沒有直接實作SPIBB或主張其理論保證適用本資料。仍依賴可交換性、機率估計、MAR與名義可用性假設。',
            'active balance只檢查真的介入之分布，不拿大量fallback案例湊ESS。分別檢查參考觀測、續投目標與換人目標的原始特徵／缺失／自身候補差異，有限權重不等於有足夠對照。',
            '主DR為相對前推歷史參考策略的paired增量；用觀測修正實際回報加上該增量產生anchored值。未錨定DR對實際HT的差另列，等於paired增量加bridge；兩者都不能當真實個別效果。',
            '200次比賽×投手bootstrap固定nuisance與B，bridge看90%區間、收益看邊際95%；未含完整重訓與多重比較。lambda縮小會一起縮小均值／區間，不能靠少介入保證顯著。',
            '17門檻先定：兩年active SMD<=.1、各臂ESS>=500、normalized max<=20；bridge90落在±.05pp；DR平均至少+.05pp且95%下界>0；Direct／SNIPS同方向、caps及不利.5pp介入價值情境不轉負。這是研究決策規範，不是統計自然常數，不看結果後下修。',
            '17若通過只代表可規劃一次受限名義池保留測試，並非已贏大盤或可推薦。實際熱身／醫療確認是正式產品策略另外的門檻；研究可以揭露未知繼續，但不能宣稱實戰可用。2024已暴露診斷、2025保持封存。',
            'A／B／C與16.8／16.9原研究完整保留，本輪沒有重訓模型或搜尋D門檻。工作done與17資格分開；畫面與操作由使用者驗收。']}
    d.a.m.old.b.save_json(SAMPLE, report)
    print(f'16.10 evidence published, nominal17 entry={report["slice17_entry_allowed"]}', flush=True)


def update():
    path, text, begin, end, project, decoder = load_project()
    segment = text[begin:end]
    definitions = [
        ('16.10.1', '歷史實際基準與收益契約核對', '16.9.8',
         '凍結歷史實際同口徑WPA／RE24與模型歷史值分列、paired增量、零介入身份及bridge，預先定義17研究資格。',
         '實際事件回報、觀測修正與模型基準不能混稱；D0 paired增量精確0，模型bridge另外揭露，2025封存。'),
        ('16.10.2', '開發期支持界定與低機率人選控制', '16.10.1',
         '用過去行動計數固定支持格，候補依自身歷史／前推機率／休息負荷篩選，q_D按c重新正規化，約束target/behavior比並檢查active分布。',
         '當年結果／觀測旗標／實際行動不作介入特徵；不以fallback案例湊ESS，有限權重仍須足夠可比樣本。'),
        ('16.10.3', '保留歷史策略的有限介入D', '16.10.2',
         '固定D為基準策略與目標的75%／25%混合；B正向支持換人、負向支持續投，過去支持及同方向持續／冷卻約束，非介入維持基準機率。',
         '不把當筆事後實際換投當事前策略，B不是新q_D的真實收益；單次index自然後續與名義可用性限制揭露，不主張SPIBB保證。'),
        ('16.10.4', 'D對歷史增益與17進入資格覆核', '16.10.3',
         '同母體比較A／B／C／D及控制策略，計算paired Direct／SNIPS／DR、實際錨定值／bridge、分方向貢獻、相依區間、權重／價值敏感度與17逐條門檻。',
         '收益、可比性、ESS及baseline核對均須通過才建議17受限研究測試；工作完成不等於效益／推薦晉升，未知實際可用性屬產品額外門檻。')]
    previous = '16.9.8'
    for sid, label, dep, deliverable, acceptance in definitions:
        if not any(s['id'] == sid for s in project['slices']):
            match = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(previous)) + r'\s*,', segment)
            start = segment.rfind('{', 0, match.start())
            _, finish = decoder.raw_decode(segment, start)
            item = {'id': sid, 'phase': 'validation', 'label': f'Slice {sid} · {label}', 'status': 'done',
                    'depends_on': [dep], 'deliverable': deliverable, 'acceptance': acceptance,
                    'verification': '2026-11-21：研究計算與來源核對完成；D正點估但區間跨0、換人端支持不足，17資格false。UI待使用者。',
                    'evidence': SAMPLE.relative_to(d.ROOT).as_posix()}
            block = json.dumps(item, ensure_ascii=False, indent=2).replace('\n', '\n    ')
            segment = segment[:finish] + ',\n    ' + block + segment[finish:]
        previous = sid
    match = re.search(r'"id"\s*:\s*"17"\s*,', segment)
    start = segment.rfind('{', 0, match.start())
    item, finish = decoder.raw_decode(segment, start)
    block = change_field(segment[start:finish], 'depends_on', list(dict.fromkeys(item['depends_on'] + ['16.10.4'])), decoder)
    block = change_field(block, 'deliverable', '依16.10.4覆核鎖定通過資格的策略／基準／支持範圍與評估方法，記錄指紋；才執行一次2025受限名義池研究測試，歷史實際調度為主要比較。', decoder)
    block = change_field(block, 'acceptance', '保留測試不回流調參或挑A／B／C／D贏家。研究測試資格與原確認熱身／醫療的實戰推薦資格分開；揭露2025其他研究已暴露及2024已診斷。此輪收益／支持未過，17維持planned與封存。', decoder)
    segment = segment[:start] + block + segment[finish:]
    segment = change_field(segment, 'summary', '16.10.1–16.10.4研究交付72/78。歷史實際基準核對、有限介入D及對大盤增量／17門檻完成；D兩年正點估但區間跨0、換人目標有效支持不足，17研究資格與推薦仍false，2025封存。', decoder)
    segment = change_field(segment, 'next_step', '查看Lab#baseline-improvement的實際基準／D0身份、D收益與active ESS及17逐項結果；UI由使用者驗收。優先處理換人介入區域的可比資料與有效支持，不能只靠縮lambda或低SMD晉升。17尚未就緒，不開封2025。', decoder)
    result = text[:begin] + segment + text[end:]
    parsed = json.loads(result)
    assert [p for p in parsed['projects'] if p['id'] != project['id']] == [p for p in json.loads(text)['projects'] if p['id'] != project['id']]
    active = next(p for p in parsed['projects'] if p['id'] == project['id'])
    assert len(active['slices']) == 78 and sum(s['status'] == 'done' for s in active['slices']) == 72
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print('Tracker72/78,17 remains planned', flush=True)


def audit():
    frozen = d.a.m.read(d.OUT / 'frozen_16_9_manifest.json')
    for name, sha in frozen.items():
        assert d.a.r.digest(d.ROOT / name) == sha, name
    report = d.a.m.read(SAMPLE)
    assert report['protocol'] == d.protocol()
    assert d.a.m.read(d.ROOT / 'frontend/data/pitcherDecisionPlan.json')['baselineImprovement'] == report
    cases = 0
    for year in [2023, 2024]:
        f = pd.read_parquet(d.OUT / f'panel_{year}.parquet')
        original = pd.read_parquet(d.a.OUT / f'shadow_panel_{year}.parquet')
        assert f.decision_id.tolist() == original.decision_id.tolist()
        assert np.array_equal(f.h, original.h)
        flow = d.a.m.read(d.OUT / f'flow_{year}.json')
        assert flow['history_available_at'] < flow['first_anchor']
        assert f.B_training_cutoff.lt(f.anchor_at).all()
        assert np.array_equal(d.predecision_direction(f), f.D_proposed)
        full = pd.read_parquet(d.OUT / f'shadow_all_{year}.parquet', columns=['decision_id', 'game_pk', 'team_id', 'appearance_id', 'inning', 'half', 'anchor_at', 'seen_pa_count', 'D_proposed', 'D_direction'])
        assert np.array_equal(d.replay_d(full, full.D_proposed), full.D_direction)
        assert np.allclose(f.loc[f.D_direction.eq(0), 'D_ratio'], 1 / f.loc[f.D_direction.eq(0), 'g_new'])
        fraction = f.D_fraction.to_numpy()
        p_continue = (1 - fraction) * (1 - f.e_new) + fraction * f.D_direction.lt(0)
        p_pool = (1 - fraction) * f.e_new * f.m_new + fraction * f.D_direction.gt(0)
        p_outside = (1 - fraction) * f.e_new * (1 - f.m_new)
        assert np.allclose(p_continue + p_pool + p_outside, 1)
        for metric in ['wpa', 're24']:
            arrays = d.paired_arrays(f, 'D0', metric)
            assert all(abs(v) < 1e-12 for v in d.a.ev.estimators(*arrays, weights=f.h).values())
        fold = next(row for row in report['folds'] if row['year'] == year)
        for row in fold['values']:
            arrays = d.paired_arrays(f, row['policy'], row['metric'])
            point = d.a.ev.estimators(*arrays, weights=f.h)
            assert all(np.isclose(point[key], row['estimates'][key]) for key in point)
        for row in fold['values']:
            if row['policy'] in ['A', 'B', 'C']:
                previous = d.a.m.read(d.a.OUT / f'evaluation_{year}.json')
                expected = next(v for v in previous['contrasts'] if v['comparison'] == row['policy'] + '_minus_historical_behavior' and v['metric'] == row['metric'])
                assert all(np.isclose(row['estimates'][key], expected['estimates'][key]) for key in row['estimates'])
        candidate = pd.read_parquet(d.OUT / f'candidate_policy_{year}.parquet')
        sums = candidate.groupby('decision_id').q_D.sum()
        assert np.allclose(sums[sums.gt(0)], 1)
        positive = f[f.D_direction.gt(0)]
        assert positive.D_pool_n.ge(2).all() and positive.D_pool_mass.ge(.5).all()
        assert positive.D_target_raw_ratio.le(20 + 1e-8).all()
        for key in ['ability_at', 'pitch_at', 'snapshot_at', 'recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at']:
            assert (candidate[key].isna() | candidate[key].lt(candidate.anchor_at)).all()
        cases += len(f)
    project = d.a.m.read(d.ROOT / 'frontend/data/pitcherDecisionPlan.json')['project']
    assert len(project['slices']) == 78 and sum(row['status'] == 'done' for row in project['slices']) == 72
    assert next(row for row in project['slices'] if row['id'] == '17')['status'] == 'planned'
    assert report['slice17_entry_allowed'] == all(row['entry_screen_passed'] for row in report['folds'])
    assert not report['test2025_outcomes_examined'] and not report['recommendation_allowed']
    d.save('audit.json', {'passed': True, 'frozen_16_9_files': len(frozen), 'cases': cases, 'new_model_fits': 0,
                          'D0_exact_zero': True, 'D_mixture_mass_one': True, 'history_cutoff_violations': 0,
                          'UI_acceptance': 'pending_user', 'test2025_outcomes_examined': False})
    files = [p for p in d.OUT.iterdir() if p.is_file() and p.name != 'manifest.json']
    files += [Path(d.__file__), Path(__file__), SAMPLE, d.ROOT / 'backend/tests/test_decision_baseline_improvement.py']
    d.save('manifest.json', {'files': {p.relative_to(d.ROOT).as_posix(): d.a.r.digest(p) for p in files}})
    print(f'16.10 audit passed, {len(frozen)} frozen files unchanged, {cases} matched cases', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['build', 'update', 'audit'])
    globals()[parser.parse_args().stage]()
