"""Planning only: split19 without fitting, replaying or changing frozen18 data."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project, change_field

ROOT = Path(__file__).resolve().parents[2]
DATE = '2026-11-23'
OUT = ROOT / 'data/research/pitcher_battery_integration_plan_v1'
SPECS = [
    ('19.1', '任務、覆蓋與增益驗收契約', ['18.8'],
     '凍結18倍率1與15.5原風險模型對照；稽核共同PA身分、SP／RP及局中／局間母體、標籤／特徵可用時點、歷史支持和缺值。主任務擬沿用15.5實際續投可觀測的下一PA失分風險；九分類PA與未來十球球質另列次要任務，不互換成功標準。',
     '在訓練前凍結主要指標、有限候選、時間折、角色分開裁決、支持下限、實務改善與群聚區間／多重比較規則。規劃建議Brier相對完整負荷改善至少1%，仍須在此正式確認，不是已通過結果。2021–23開發、2024已暴露單次診斷、2025封存；觀測續投母體不外推被換下者反事實。'),
    ('19.2', '逐打席體力前綴與舊特徵對接', ['19.1'],
     '以18凍結引擎逐實際投球重建PA截點前的短期／慢性負荷、容量、恢復餘裕及來源支持；接入13近期球質／控球、14多燈負荷資料與15.5共同時點特徵。輸出decision_id、game／pitcher／appearance／anchor及feature_available_at可追溯帳本與覆蓋。',
     '不得將退場體力、本場最終球數、未來球種／標籤回填過去；容量證據也只用當時已閉合歷史。零球、跨角色、明星賽與暖機／來源未知規則保留，負荷摘要不重複扣除；新增未來資料不能改變過去截點。候補只能讀自己的歷史，不把未登板當日球質／熱身／醫療可用性補正常。'),
    ('19.3', '舊模型重現與有限特徵消融', ['19.2'],
     '先核對15.5 hgb_base／hgb_full凍結預測，再以相同PA／任務比較R0原特徵、R1完整原始負荷、Rcap加容量證據、R2再加短期／慢性及餘裕；以固定同等容量HGB對照，分SP／RP作2021→2022及2021–22→2023開發與整場fit／cal分離，保存選擇紀錄。',
     '不只對線性弱基準比較，也不靠更多演算法搜尋勝出；補值、尺度、個人參考、校準與警示閾值只fit允許的過去。主要比較R2對R1，R2對Rcap解釋恢復狀態額外作用；同案例與各自原覆蓋分列。先封存開發選擇及hash才可開始19.4，不以2024選參。'),
    ('19.4', '凍結候選與2024共同樣本診斷', ['19.3'],
     '對已凍結候選作2024共同任務／案例的Brier、校準、PA次要指標及配對比賽×投手群聚區間；完整列2022／23開發方向、SP／RP、早局、休息／連投、用法／長先發轉RP、來源支持與未知。區分原始負荷、容量與恢復的增益。',
     '2024是已暴露診斷，不能稱新獨立測試或看完再重選；未達門檻保留負面／不確定結果。預先定義主要角色與比較的多重性，樣本不足不報穩定分組效應；固定模型bootstrap與重擬合不確定性分開。次要指標或事後最佳子群不能救回失敗主指標，無標籤者不補正常。'),
    ('19.5', '持續預警與早局提醒負擔回放', ['19.4'],
     '沿16原研究預警的持續、去重及冷卻規則回放同一批PA，比較原版與新版的首次警示時間、每場／每登板警示、早局負擔、共同可觀測事件捕捉及漏報；以開發集預先固定的相同提醒預算或敏感度對照，輸出可接20的研究提示帳本。',
     '不把所有早局警示直接當雜訊刪除，不由2024最少提醒挑閾值；未知結果獨立列出。實際換投只作歷史對照，不是正確／錯誤真值；19僅狀態提示，不能據此開啟換投推薦。預測負面也須保存完整提醒負擔診斷，避免只挑成功場次。'),
    ('19.6', '分角色採用裁決與20／21交接', ['19.5'],
     '整合預測增益、校準、覆蓋、早局提醒與特徵消融，分角色裁決採用R2、僅補原始負荷、限定事先定義母體，或只保留體力展示。發布版本／欄位／灰燈及拒絕原因，列明與14.2.4多燈、20時間軸、21效益研究的接口及停止條件。',
     '研究交付完成不等於增益通過；沒有穩定增益可保留較簡單模型，不能無限堆模型。舊15.5／16 A/B/C/D與失敗資格留版，SMD／ESS不是19的預測通過替代證據；xWPA／xRE24與換投效益另定任務／終點，不自動開始20、21或開封2025。畫面驗收仍由使用者處理。'),
]


def main():
    path, text, begin, end, project, decoder = load_project()
    assert next(s for s in project['slices'] if s['id'] == '18')['status'] == 'done'
    segment = text[begin:end]
    nl = '\r\n' if '\r\n' in segment else '\n'

    def span(sid):
        match = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(sid)) + r'\s*,', segment)
        assert match, sid
        at = segment.rfind('{', 0, match.start())
        item, finish = decoder.raw_decode(segment, at)
        return at, finish, item

    def formatted(item):
        lines = json.dumps(item, ensure_ascii=False, indent=2).splitlines()
        return lines[0] + nl + nl.join('      ' + line for line in lines[1:])

    at, finish, parent = span('19')
    assert parent['status'] == 'planned', 'Do not overwrite active or completed19'
    parent['deliverable'] = '依19.1–19.6完成任務／覆蓋與驗收凍結、逐PA體力前綴、15.5舊模型重現及負荷／容量／恢復消融、2024固定診斷、預警負擔回放與分角色採用裁決，再交接20／21。'
    parent['acceptance'] = '預測、狀態展示與換投收益分開；同任務／同案例、完整原始負荷與同等容量非線性基準。2021–23開發、2024已暴露診斷、2025封存；負面結論也可完成19，不自動開啟20／21。'
    parent['verification'] = '2026-11-23：19.1–19.6已規劃、全部planned；本輪無fit、逐PA重建或回測，18及舊模型／資格均未改動。'
    segment = segment[:at] + formatted(parent) + segment[finish:]
    previous = '19'
    for sid, label, deps, deliverable, acceptance in SPECS:
        item = dict(id=sid, phase='validation', label=f'Slice {sid} · {label}', status='planned',
                    depends_on=deps, deliverable=deliverable, acceptance=acceptance, verification='Pending')
        if any(s['id'] == sid for s in project['slices']):
            at, finish, existing = span(sid)
            assert existing['status'] == 'planned', sid
            segment = segment[:at] + formatted(item) + segment[finish:]
        else:
            _, finish, _ = span(previous)
            segment = segment[:finish] + ',' + nl + '      ' + formatted(item) + segment[finish:]
        previous = sid
    for sid in ['20', '21']:
        at, finish, item = span(sid)
        assert item['status'] == 'planned'
        block = change_field(segment[at:finish], 'depends_on', list(dict.fromkeys(item['depends_on'] + ['19.6'])), decoder)
        segment = segment[:at] + block + segment[finish:]
    segment = change_field(segment, 'summary', '18研究交付完成；19已細分19.1–19.6且全部planned，88/106。新增6項規劃使分母增加，完成數未變，本輪未fit／逐PA回放／回測。先驗證補齊負荷及體力的預測增益，再分角色決定是否接回多燈與In game；2025封存，舊收益失敗資格留版。', decoder)
    segment = change_field(segment, 'next_step', '下一執行項19.1：先正式凍結主任務、共同母體、覆蓋及通過／停止門檻；19.2才做逐PA前綴，19.3才訓練／開發，19.4固定2024診斷，19.5預警回放，19.6採用裁決。僅規劃未開跑；18畫面pending_user，20／21等待19.6。', decoder)
    segment = change_field(segment, 'updated_at', DATE, decoder)
    result = change_field(text[:begin] + segment + text[end:], 'updated_at', DATE, decoder)
    before, after = json.loads(text), json.loads(result)
    current = next(p for p in after['projects'] if p['id'] == project['id'])
    assert len(current['slices']) == 106 and sum(s['status'] == 'done' for s in current['slices']) == 88
    assert all(s['status'] == 'planned' for s in current['slices'] if s['id'] == '19' or s['id'].startswith('19.'))
    assert [p for p in before['projects'] if p['id'] != project['id']] == [p for p in after['projects'] if p['id'] != project['id']]
    for old in project['slices']:
        if old['id'] not in ['19', '20', '21'] and not old['id'].startswith('19.'):
            assert old == next(s for s in current['slices'] if s['id'] == old['id']), old['id']
    seen = set()
    for s in current['slices']:
        assert s['id'] not in seen and set(s['depends_on']) <= seen, s['id']
        seen.add(s['id'])
    OUT.mkdir(parents=True, exist_ok=True)
    if not (OUT / 'project_before_planning.json').exists():
        (OUT / 'project_before_planning.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print('Planning19.1-19.6:88/106; completed count unchanged; no model execution.')


if __name__ == '__main__':
    main()
