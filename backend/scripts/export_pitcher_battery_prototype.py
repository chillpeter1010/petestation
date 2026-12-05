"""Replan unfinished slices, retaining all completed work and legacy gate evidence."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project, change_field
from scripts import build_pitcher_battery_prototype as b

MIGRATION = {'16.11.2': '21.1', '16.11.3': '21.2', '16.11.4': '21.3',
             '17': '22', '18': '23', '19': '20.1', '20': '20.2', '21': '24', '22': '25'}


def task(sid, label, phase, deps, deliverable, acceptance, legacy=None):
    return {'id': sid, 'phase': phase, 'label': f'Slice {sid} · {label}', 'status': 'deferred' if sid == '25' else 'planned',
            'depends_on': deps, 'deliverable': deliverable, 'acceptance': acceptance, 'verification': 'Pending',
            **({'legacy_id': legacy} if legacy else {})}


def new_tasks(legacy):
    rows = [
        task('17', '投手開場／退場體力條prototype', 'features', ['16.11.1'],
             '完成17.1–17.5：來源與刻度、雙負荷狀態引擎、先發／後援逐場回放與研究頁；只為固定參數原型。',
             '原型交付與人工畫面驗收／預測效度分開；不受舊17收益資格阻擋，不宣稱生理體力或推薦。'),
        task('17.1', '體力尺度、資料與初始化契約', 'features', ['17'],
             '凍結參數、DOB歷史年齡、實際投球與明星賽來源、暖機與缺值、固定樣本及時間契約。',
             '未知不補100；DOB是描述資料，不用currentAge；只讀2021–24負荷，禁止WPA／RE24／2025結果與事後體力真值。'),
        task('17.2', '共同消耗與恢復引擎', 'features', ['17.1'],
             '建立短期線性恢復、慢性衰減上限、逐球負荷與進場前個人正常用量；保留每項變化明細。',
             '百分比範圍、超額負荷債務、連續時鐘、零球與角色切換正確；摘要不重複扣球，未以輸出調參。'),
        task('17.3', '先發開場與退場體力回放', 'features', ['17.2'],
             '以賽季用球／登板、前場／近三場、休息、近期負荷與年齡驅動同一狀態；輸出每場開場／退場／恢復上限。',
             '開場不能讀本場最終球數、未來個人基準或季末量；年輕95／年長85不是硬編目標，假期依真實時距恢復。'),
        task('17.4', '後援連投與近期負荷體力回放', 'features', ['17.3'],
             '同一引擎採後援角色及過去自身用量，保存近三場／三五日／連投／賽季資訊；跨日及跨角色承接狀態。',
             '不因再次登板重設100；重複負荷只記一次，休息較短承接未恢復債務，不把名義可用當健康。'),
        task('17.5', '逐場體力條與整季研究頁', 'product', ['17.4'],
             '展示2024全部投手可選的開場／退場與上限曲線、單場條與負荷明細、固定MD5示例、來源及參數。',
             '來源／型別檢查與UI人工驗收分開記錄；圖是模型刻度非效益，未知留空；未進18或正式In game同步。'),
        task('18', '體力參數校準與個人差異', 'models', ['17.5'],
             '檢查負荷欄位階段傳遞，依過去資料研究GAM／階層個人恢復與消耗參數，保留17固定規則對照。',
             '先定義可觀測目標與模型刻度；不以退場等於零體力作標籤，不宣稱已識別生理疲勞；2025封存。'),
        task('19', '完整負荷與體力條預測增益', 'validation', ['18'],
             '同案例／任務比較原模型、完整負荷、加入體力條，檢查校準、群聚區間、開場／早局與提醒負擔。',
             '2021–23開發、2024已暴露診斷；預先凍結候選，無增益可保留簡單模型，預測通過不代表換投有效。'),
        task('20', '研究狀態與In game整合', 'product', ['19'],
             '依20.1–20.2分開交付時間軸與多燈；研究狀態可展示，決策提示須另外通過收益／可用性資格。',
             '沿共用投球身份與路由，不把研究prototype升格正式Plus；畫面由使用者驗收。'),
        task('20.1', 'Personal儀表板與In game同步', 'product', ['20'], legacy['19']['deliverable'],
             '以新19預測覆核分流；未通過收益時只呈現狀態與假設。共享game／pitcher／pitch鍵，人工驗收另列。', '19'),
        task('20.2', '狀態與決策雙層燈號', 'product', ['20.1'], legacy['20']['deliverable'],
             '狀態燈與收益／名義合法／實際可用／證據支持分開；保留灰燈及拒絕原因，不用百分比門檻自動換投。', '20'),
        task('21', '換投效益可行性與停止裁決', 'validation', ['19'],
             '依21.1–21.3對受限換投問題作樣本／實務收益／資料成本評估，只允許一次有理由的實驗，再繼續／縮限／結案。',
             '不因有體力條假設策略有效；所有A／B／C／D與失敗門檻留版，不無限新增模型。'),
        task('21.1', '效應量、支持與資料成本可行性', 'validation', ['21'], legacy['16.11.2']['deliverable'],
             'ESS500不是自然常數，不事後降低舊D門檻。檢查完整負荷／受限時機問題是否可行；無go直接21.3，不跑21.2。', '16.11.2'),
        task('21.2', '一次限定修訂或補資料實驗', 'validation', ['21.1'],
             '僅21.1判定可行時，事先限定一項修訂或補資料，凍結母體、策略與終點並對相同歷史案例評估。',
             '不反覆調門檻挑贏家，不拿fallback湊ESS；無go記錄不執行，原研究未過留版，2025不調參。', '16.11.3'),
        task('21.3', '繼續／縮限／結案與測試分流', 'validation', ['21.1', '21.2'],
             '裁決策略研究繼續、縮限或停止；預測與收益資格分流，明定22一次保留測試允許的目標。',
             '停止收益路線不抹除預測成果；不能以工作完成數當晉升。21.2可因預定no-go不執行，不虛報完成。', '16.11.4'),
        task('22', '凍結與保留測試：預測／收益分流', 'validation', ['19', '21.3'],
             '鎖定通過各自研究資格的預測與／或策略、來源版本及主要指標，事先分配2025測試用途後一次評估。',
             '舊17收益未過仍保留；不能用預測通過替收益通關或反覆共享2025挑策略。預測分支可獨立報告，實戰推薦另需可用性證據。', '17'),
        task('23', '2026歷史部署與影子紀錄', 'validation', ['22'], legacy['18']['deliverable'],
             '回溯影子部署不是新獨立測試，不依2026回流調模型；未知與覆蓋、提醒負擔分列。', '18'),
        task('24', '前瞻監測與產品晉升', 'product', ['23'], legacy['21']['deliverable'],
             '凍結後2027+只追加；預測與因果收益分流，不把prototype或回溯資料當前瞻通過。', '21'),
        task('25', '代打、跑壘與防守擴充', 'product', ['24'], legacy['22']['deliverable'],
             '各自定義行動／時鐘／終點與支持，未授權前保留deferred。', '22'),
    ]
    return rows


def update(stage):
    path, text, begin, end, project, decoder = load_project()
    archive_path = b.OUT / 'legacy_future_slices.json'
    if not archive_path.exists():
        legacy = {s['id']: s for s in project['slices'] if s['id'] in MIGRATION}
        assert len(legacy) == len(MIGRATION) and all(s['status'] in ['planned', 'deferred'] for s in legacy.values())
        b.save(archive_path, {'date': b.DATE, 'migration': MIGRATION, 'slices': legacy})
        b.save(b.OUT / 'completed_before_replan.json', [s for s in project['slices'] if s['status'] == 'done'])
    legacy = b.read(archive_path)['slices']
    old_done = b.read(b.OUT / 'completed_before_replan.json')
    rows = new_tasks(legacy)
    if stage == 'start':
        rows[0]['status'] = rows[1]['status'] = 'in_progress'
    else:
        report = b.read(b.SAMPLE)
        assert report['completed_slices'] == [f'17.{i}' for i in range(1, 6)]
        assert b.read(b.OUT / 'audit.json')['passed']
        for row in rows:
            if row['id'] == '17' or row['id'].startswith('17.'):
                row.update(status='done', evidence=b.SAMPLE.relative_to(b.ROOT).as_posix(),
                           verification='2026-11-23：固定參數研究原型與來源／時鐘／型別檢查完成；model_fits=0，UI人工驗收pending_user，未驗證生理體力或策略收益。')
    target = dict(project)
    target['slices'] = old_done + rows
    target['updated_at'] = b.DATE
    target['roadmap_migration'] = {'date': b.DATE, 'old_to_new': MIGRATION, 'legacy_archive': archive_path.relative_to(b.ROOT).as_posix(),
                                  'note': '已完成0–16.11.1保持原樣；只有尚未開始項目重排。歷史研究中的17收益資格現對應22，原false不改。'}
    done = sum(s['status'] == 'done' for s in target['slices'])
    target['summary'] = f'2026-11-23重排後{done}/92。17為開場／退場體力prototype；18參數校準、19預測增益、20研究頁與In game、21效益裁決、22保留測試分流、23歷史部署、24前瞻、25其他決策。舊17收益資格移至22且仍未通過；A／B／C／D及2025封存保留。' + ('17.1–17.5已交付固定雙負荷模型，UI待使用者；百分比未驗證，沒有模型fit。' if stage == 'finish' else '目前進行17.1–17.5，不自動開始18。')
    target['next_step'] = '使用者驗收Lab#battery-prototype的先發／後援、逐場開場／退場、恢復上限與明星賽紀錄。後續18再校準參數／個人差異，19驗預測增益；本輪止於17.5，不自動執行18或開封2025。' if stage == 'finish' else '依17.1–17.5分段完成固定參數體力原型；原未執行16.11.2–4移至21.1–3，2025仍封存。'
    assert len(target['slices']) == 92
    assert [s for s in target['slices'] if s['id'] in {x['id'] for x in old_done}] == old_done
    # Replace only this project's JSON span; all other projects remain byte-for-byte untouched.
    formatted = json.dumps(target, ensure_ascii=False, indent=2).splitlines()
    segment = formatted[0] + '\n' + '\n'.join('    ' + line for line in formatted[1:])
    result = change_field(text[:begin] + segment + text[end:], 'updated_at', b.DATE, decoder)
    before, after = json.loads(text), json.loads(result)
    assert [p for p in before['projects'] if p['id'] != project['id']] == [p for p in after['projects'] if p['id'] != project['id']]
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print(f'Roadmap {done}/92;17prototype, legacy17->22; completed history/other projects preserved', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['start', 'finish'])
    update(parser.parse_args().stage)
