"""Publish16.8 diagnostics, source-only dashboard and historical shadow ledger."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_revision as r


def build():
    selection = r.m.read(r.OUT / 'selection.json')
    folds, shadow, examples = [], [], []
    for year in [2022, 2023, 2024]:
        pred = pd.read_parquet(r.OUT / f'Q_predictions_{year}.parquet')
        panel = pd.read_parquet(r.OUT / f'panel_{year}.parquet')
        ledger = pd.read_parquet(r.m.OUT / f'evaluation_ledger_{year}.parquet')
        assert panel.decision_id.tolist() == ledger.decision_id.tolist()
        pairs = []
        for metric in ['wpa', 're24']:
            for scope, mask in [('all_known', pred.endpoint_observed.eq(1)), ('observed_nominal_change', pred.endpoint_observed.eq(1) & pred.changed.eq(1) & pred.pool_member.eq(1)), ('fixed_panel_known', pred.endpoint_observed.eq(1) & pred.decision_id.isin(panel.decision_id))]:
                group = pred[mask]
                truth = group['y_' + metric].to_numpy()
                baseline = (group['base_actual_' + metric].to_numpy() - truth) ** 2
                for variant in ['quality', 'matchup']:
                    loss = (group[f'{variant}_actual_{metric}'].to_numpy() - truth) ** 2
                    delta = r.m.old.pe.cluster_delta(group, loss - baseline, reps=200, seed=r.SEED)
                    pairs.append({'variant': variant, 'metric': metric, 'scope': scope,
                                  'base_mse': float(baseline.mean()), 'mse': float(loss.mean()), 'paired_delta': delta})
        balances = r.m.read(r.OUT / f'balance_{year}_{selection["selected_ridge"]}.json')
        folds.append({'year': year, 'n': len(panel), 'q_comparison': pairs, 'balance': balances})
        selected = selection['selected_q']
        keep = ['decision_id', 'game_pk', 'team_id', 'outgoing_pitcher_id', 'role', 'phase', 'anchor_at',
                'alert_risk', 'hgb_full_run', 'supported_pool_n', 'forecast1_id', 'endpoint_observed', 'endpoint_at', 'y_wpa', 'y_re24', 'changed']
        monitor = ledger[keep].merge(pred[['decision_id'] + [f'{selected}_{kind}_{metric}' for kind in ['continue', 'pool'] for metric in ['wpa', 're24']]], on='decision_id', validate='one_to_one')
        monitor['version'] = r.OUT.name
        monitor['q_variant'] = selected
        monitor['candidate_readiness'] = 'unknown'
        monitor['monitoring_mode'] = 'retrospective_shadow'
        monitor['recommendation_allowed'] = False
        actors = pd.read_parquet(r.OUT / f'actors_{year}.parquet', columns=['decision_id', 'pitcher_id', 'own_recent_stuff', 'own_recent_location', 'match_nonout'])
        nominal = pd.read_parquet(r.m.OUT / f'candidates_{year}.parquet', columns=['decision_id', 'pitcher_id']).merge(actors, on=['decision_id', 'pitcher_id'], validate='one_to_one')
        nominal['own_recent_quality_known'] = nominal.own_recent_stuff.notna() & nominal.own_recent_location.notna()
        nominal['forecast_matchup_known'] = nominal.match_nonout.notna()
        coverage = nominal.groupby('decision_id')[['own_recent_quality_known', 'forecast_matchup_known']].mean()
        for key in coverage:
            monitor[key + '_fraction'] = monitor.decision_id.map(coverage[key])
        for metric in ['wpa', 're24']:
            monitor['conditional_delta_' + metric] = monitor[f'{selected}_pool_{metric}'] - monitor[f'{selected}_continue_{metric}']
        for variant in r.VARIANTS:
            delta = pred.set_index('decision_id')[f'{variant}_pool_wpa'] - pred.set_index('decision_id')[f'{variant}_continue_wpa']
            monitor[f'{variant}_delta_wpa'] = monitor.decision_id.map(delta)
        monitor.to_parquet(r.OUT / f'shadow_{year}.parquet', index=False, compression='zstd')
        shadow.append({'year': year, 'n': len(monitor), 'risk_alerts': int(monitor.alert_risk.sum()),
                       'positive_q_contrasts': int(monitor.conditional_delta_wpa.gt(0).sum()),
                       'negative_q_contrasts': int(monitor.conditional_delta_wpa.lt(0).sum()),
                       'zero_q_contrasts': int(monitor.conditional_delta_wpa.eq(0).sum()),
                       'unknown_q_contrasts': int(monitor.conditional_delta_wpa.isna().sum()),
                       'unknown_readiness': len(monitor), 'allowed_recommendations': 0})
        if year == 2024:
            # Fixed hash order within signal/no-signal groups; never select by outcome/value.
            import hashlib
            monitor['selection_hash'] = monitor.decision_id.astype(str).map(lambda x: hashlib.md5(x.encode()).hexdigest())
            case = pd.concat([g.sort_values('selection_hash').head(6) for _, g in monitor.groupby('alert_risk')])
            columns = ['decision_id', 'game_pk', 'outgoing_pitcher_id', 'role', 'phase', 'anchor_at', 'alert_risk', 'hgb_full_run', 'supported_pool_n',
                       'conditional_delta_wpa', 'conditional_delta_re24', 'base_delta_wpa', 'quality_delta_wpa', 'matchup_delta_wpa', 'candidate_readiness',
                       'own_recent_quality_known_fraction', 'forecast_matchup_known_fraction']
            examples = case[columns].replace({np.nan: None}).to_dict('records')
    report = {'version': r.OUT.name, 'protocol': r.m.read(r.OUT / 'protocol.json'), 'selection': selection,
              'completed_slices': ['16.8.1', '16.8.2', '16.8.3', '16.8.4'],
              'coverage': [r.m.read(r.OUT / f'coverage_{y}.json') for y in range(2021, 2025)],
              'folds': folds, 'shadow': shadow, 'examples': examples,
              'formal_efficacy_passed': False, 'slice17_entry_allowed': False, 'recommendation_allowed': False,
              'test2025_outcomes_examined': False,
              'methodNotes': [
                  '固定16.7同一批支持點，完整檢查所有傾向輸入／缺失及預定交互作用。新舊SMD只在同年同角色同情境同列比較，不與15.4不同母體的最大值比較。',
                  '平衡校準的矩用該診斷母體中位數補值並另列缺失旗標；覆核還納入原本僅量測有效者的數值SMD，避免補值稀釋失衡。不改原模型的缺失處理，新清單加入交互作用，與先前補充清單最大值仍可能不同。',
                  '熵校準只看該歷史年度的行動／截點前X，不看結果Y；它是回溯性的共同overlap目標平衡，不是可部署的前推傾向機率。SMD／ESS通過也不證明沒有未測混雜。',
                  '未把校準權重塞回原joint／觀測機率公式，原Direct／SNIPS／DR留版。新的策略效益需要與新目標相容的joint、人選和觀測權重，再作獨立評估。',
                  '候補近期球質、手別與球路／預定下一棒相性屬於候補自己。只用已閉合、anchor以前可用歷史；不借現任當場Stuff／Location，不推測已熱身或健康。',
                  '相性僅用第一個預定棒次。打者手別分割不足回既有預測率，類型強度50／BvP強度20逐層收縮；自身支持數保留，零支持不是零殺傷力。',
                  'Q消融使用相同訓練ID／標籤、架構及驗證列。2022／23平均WPA MSE選版本；2024已重用診斷。配對95%區間為200次比賽×投手重抽樣、固定模型，不含重訓及多重比較。',
                  '半局Q預測的是單次index行動後沿歷史自然調度的條件均值。替代池均值減續投均值是研究情境差，不能解讀為已識別個別換投收益或加總成整季收益。',
                  '影子帳本分開保存截點、預測版本、風險與Q差；事後半局結果另外存欄。示例按提醒／未提醒各取MD5前六，不依收益或實際換投挑案例。這是歷史影子紀錄，前瞻監測仍待21。',
                  '正式收益、推薦及17資格維持關閉，2025封存；畫面／互動由使用者驗收。']}
    r.m.old.b.save_json(r.SAMPLE, report)
    print('16.8 evidence and historical shadow ledgers published', flush=True)


def audit():
    protocol = r.m.read(r.OUT / 'protocol.json')
    checked = 0
    for name, expected in protocol['sources'].items():
        path = r.ROOT / name
        if path.resolve() == Path(r.__file__).resolve():
            path = r.OUT / 'attempt0_unsegmented/build_decision_revision.py'
        assert r.digest(path) == expected, name
        checked += 1
    report = r.m.read(r.SAMPLE)
    original = r.m.read(r.m.OUT / 'manifest.json')
    for name, expected in original['files'].items():
        assert r.digest(r.m.OUT / name) == expected, name
    clock_rows = 0
    for year in range(2021, 2025):
        actors = pd.read_parquet(r.OUT / f'actors_{year}.parquet', columns=['decision_id', 'pitcher_id', 'anchor_at', 'recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at'])
        assert not actors.duplicated(['decision_id', 'pitcher_id']).any()
        for key in ['recent_at', 'arsenal_at', 'batter_at', 'type_at', 'pair_at']:
            assert (actors[key].isna() | actors[key].lt(actors.anchor_at)).all(), (year, key)
        clock_rows += len(actors)
    for year in [2022, 2023, 2024]:
        panel = pd.read_parquet(r.OUT / f'panel_{year}.parquet')
        shadow = pd.read_parquet(r.OUT / f'shadow_{year}.parquet')
        assert panel.decision_id.tolist() == shadow.decision_id.tolist()
        assert shadow.decision_id.is_unique and not shadow.recommendation_allowed.any()
        assert shadow.candidate_readiness.eq('unknown').all()
        predictions = pd.read_parquet(r.OUT / f'Q_predictions_{year}.parquet')
        old = pd.read_parquet(r.m.OUT / f'scored_{year}.parquet')
        assert predictions.decision_id.tolist() == old.decision_id.tolist()
        for metric in ['wpa', 're24']:
            assert np.allclose(predictions[f'base_actual_{metric}'], old['mu_actual_' + metric], atol=1e-12)
        ridge = report['selection']['selected_ridge']
        weights = pd.read_parquet(r.OUT / f'weights_{year}_{ridge}.parquet')
        ledger = pd.read_parquet(r.m.OUT / f'evaluation_ledger_{year}.parquet').merge(weights, on='decision_id', validate='one_to_one')
        assert len(ledger) == len(panel)
        assert np.isfinite(ledger.calibrated_weight).all() and ledger.calibrated_weight.gt(0).all()
        for row in next(f['balance'] for f in report['folds'] if f['year'] == year):
            detail = pd.read_parquet(r.OUT / f"balance_fields_{year}_{row['role']}_{row['phase']}_{row['scheme']}_{ridge}.parquet")
            assert np.isclose(detail.after.abs().max(), row['max_smd'])
            if row['scheme'] == 'calibrated_overlap':
                group = ledger[ledger.role.eq(row['role']) & ledger.phase.eq(row['phase'])]
                for action, name in [(1, 'change'), (0, 'continue')]:
                    w = group.loc[group.changed.eq(action), 'calibrated_weight'].to_numpy()
                    assert abs(w.mean() - 1) < 1e-8
                    assert np.isclose(w.sum() ** 2 / (w @ w), row[name]['ess'])
        fit = r.m.read(r.OUT / f'Q_fit_{year}.json')
        assert fit['last_fit_label'] < fit['first_cal_anchor']
        assert fit['last_cal_label'] < fit['first_valid_anchor']
    assert report['selection']['selection2024'] is False
    assert not any(report[k] for k in ['formal_efficacy_passed', 'slice17_entry_allowed', 'test2025_outcomes_examined', 'recommendation_allowed'])
    snapshot = r.m.read(r.ROOT / 'frontend/data/pitcherDecisionPlan.json')
    assert snapshot['decisionRevision'] == report
    project = snapshot['project']
    assert len(project['slices']) == 66 and sum(s['status'] == 'done' for s in project['slices']) == 60
    assert next(s for s in project['slices'] if s['id'] == '17')['status'] == 'planned'
    files = list(r.OUT.glob('*.json')) + list(r.OUT.glob('*.parquet')) + list(r.OUT.glob('*.joblib'))
    files += list((r.OUT / 'attempt0_unsegmented').glob('*')) + list((r.OUT / 'attempt1_imputed_benchmark').glob('*'))
    files += [Path(r.__file__), Path(__file__), r.SAMPLE, r.ROOT / 'backend/tests/test_decision_revision.py']
    r.save('manifest.json', {'files': {p.relative_to(r.ROOT).as_posix(): r.digest(p) for p in files if p.name != 'manifest.json'}})
    r.save('audit.json', {'passed': True, 'frozen_sources_checked': checked,
                          'original_final_artifacts_unchanged': len(original['files']), 'own_actor_rows_clock_checked': clock_rows,
                          'common_ids_and_order': True, 'old_ope_preserved': True,
                          'candidate_clock_violations': 0, 'baseline_reproduced_all_folds': True,
                          'ui_acceptance': 'pending_user', 'test2025_outcomes_examined': False})
    print(f'16.8 audit passed; {checked} original source hashes preserved', flush=True)


def update():
    import json
    import re
    from scripts.export_decision_model_patch import load_project, change_field
    path, text, begin, end, project, decoder = load_project()
    segment = text[begin:end]
    definitions = [
        ('16.8.1', '固定比較母體與完整平衡清單', '16.7', '凍結三年原支持點與順序，完整NUM／CAT、缺失及預定交互作用，共同分母比較IPW／overlap／校準。'),
        ('16.8.2', '候補自身近期球質與打者相性消融', '16.8.1', '四年候補自身ASOF近期Stuff／Location／球速、手別／球路、預定下一棒手別／類型／BvP收縮；同fit／標籤／架構Q消融與群聚區間。'),
        ('16.8.3', '針對失衡欄位的權重校準診斷', '16.8.2', '2022／23限制ridge選擇、2024重用診斷；同overlap矩目標校準，保存ESS／最大權重／完整SMD，不把回溯校準當部署機率或改寫原OPE。'),
        ('16.8.4', '風險與相對價值研究儀表板', '16.8.3', '整合coverage、同母體比較與歷史影子帳本／固定hash案例；風險及Q差分列，可用性未知保留灰燈，人工畫面待驗收。')]
    anchor = '16.7'
    for sid, label, dependency, deliverable in definitions:
        if not any(s['id'] == sid for s in project['slices']):
            match = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(anchor)) + r'\s*,', segment)
            start = segment.rfind('{', 0, match.start())
            _, finish = decoder.raw_decode(segment, start)
            item = {'id': sid, 'phase': 'validation', 'label': f'Slice {sid} · {label}', 'status': 'done',
                    'depends_on': [dependency], 'deliverable': deliverable,
                    'verification': '2026-11-21：研究產物與來源檢查完成；模型／正式收益不因工作done而晉升，畫面待使用者。',
                    'acceptance': '固定原評估母體，2024已使用診斷，2025封存；候補熱身／健康未知，正式收益／推薦／17資格false。',
                    'evidence': r.SAMPLE.relative_to(r.ROOT).as_posix()}
            block = json.dumps(item, ensure_ascii=False, indent=2).replace('\n', '\n    ')
            segment = segment[:finish] + ',\n    ' + block + segment[finish:]
        anchor = sid
    segment = change_field(segment, 'summary', '16.8.1–16.8.4四段修訂交付60/66。固定母體／完整平衡、候補自身狀態與相性消融、回溯權重校準及風險／相對價值影子儀表板完成；正式效益及17資格仍false，2025封存。', decoder)
    segment = change_field(segment, 'next_step', '檢視Lab#decision-revision的相同母體診斷、Q增益與候補coverage，人工畫面待驗收。校準SMD只檢查已測特徵的回溯平衡；仍待相容目標的joint／觀測權重、未測可用性與穩健收益證據，17–21不自動開始。', decoder)
    # The prospective test must also wait for this revision review.
    match = re.search(r'"id"\s*:\s*"17"\s*,', segment)
    start = segment.rfind('{', 0, match.start())
    item, finish = decoder.raw_decode(segment, start)
    block = change_field(segment[start:finish], 'depends_on', list(dict.fromkeys(item['depends_on'] + ['16.8.4'])), decoder)
    segment = segment[:start] + block + segment[finish:]
    result = text[:begin] + segment + text[end:]
    parsed = json.loads(result)
    assert [p for p in parsed['projects'] if p['id'] != project['id']] == [p for p in json.loads(text)['projects'] if p['id'] != project['id']]
    active = next(p for p in parsed['projects'] if p['id'] == project['id'])
    assert len(active['slices']) == 66 and sum(s['status'] == 'done' for s in active['slices']) == 60
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print('Tracker60/66; no17 entry or2025 outcomes', flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['build', 'audit', 'update'])
    globals()[parser.parse_args().stage]()
