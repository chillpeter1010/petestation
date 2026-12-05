"""Planning-only subdivision of Slice18; does not run calibration or alter v0."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project, change_field

DATE = '2026-11-23'
SPECS = [
    ('18.1', '資料範圍、刻度與校準契約',
     '凍結17原型與9030/15201觸底診斷；盤點前場／近三場／近期／季內／年齡的實際欄位傳遞、來源時點與覆蓋。定義負荷容量、當日恢復比例及慢性上限的尺度，限定2021–23內層開發、2024已暴露診斷；較早生涯履歷另定有界補取範圍。',
     '百分比沒有生理真值；不能把退場或0當耗盡。容量／每球耗損／恢復不能全自由調到不可識別；固定負荷單位與必要尺度錨點，先列可識別參數、先驗與觀測目標。未取得生涯履歷表示未知，不等於從未先發；2025與2026案例不回流調參。'),
    ('18.2', '動態牛棚用法與真正長先發證據',
     '以嚴格過去已閉合登板建立長中繼／bulk、短後援、晚局setup／closer型的可變用法與支持度；結合重複長局數、用球、BF、出局與距今時間辨識長先發證據，區分opener及角色轉任。',
     '不以GS或單次長投直接認定耐力；單場打爆早退也不直接改判假先發。用法標籤不是正式角色或生理能力，優先保留連續支持量／混合型態；缺save／hold／當時局面則明示代理。禁止用當季最後角色回填過去。'),
    ('18.3', '個人負荷容量與跨角色承接',
     '建立獨立於當日體力百分比的個人容量尺度，分層收縮整合過去長先發、多局RP、近期歷史與角色先驗；SP轉RP保留有時效的容量證據，輸出來源、支持量與先驗回退。',
     '平常一局12–15球不是最大耐力；不再直接以慣常用球中位數當容量真值。不因曾先發永久加成，不替Senzatela或任何姓名硬設45球門檻。歷史過久、長空窗或資料不足須降低信心；高容量不等於可連投或當日滿格。'),
    ('18.4', '短期消耗、恢復與連續登板',
     '逐事件研究休息時數、前場負荷、近三場／三五日與連投對短期負荷的共同影響；先檢查正常排班下的固定漂移，再限定少量消耗／恢復候選，保留完整債務與跨日／跨角色延續。',
     '共同負荷不重複扣除；不得為消除觸底把休息後一律補滿或丟棄超額債務。修正v0正常一次扣60、每日回24的配置須有前定義理由與敏感度；不能把實際被派上場當作恢復完成標籤。'),
    ('18.5', '賽季累積、年齡與長假恢復',
     '研究長短期負荷時間尺度、季內登板與用球、個人基準及年齡的有限調整；按實際間隔處理明星賽、長休息與跨季，分開已知投球及未知熱身／訓練／春訓等負荷。',
     '不以月份直接扣體力，不硬編年輕95／年長85。明星賽參賽者計入實際負荷，沒有統一補滿；較早生涯及季外缺漏不冒充完整休息。短期／慢性與年齡效應避免重複懲罰，不能把季末曲線當疲勞真值。'),
    ('18.6', '有限參數校準與可識別性裁決',
     '依18.1先固定的觀測目標與時間切分校準少量參數：固定規則v1為主候選，只有支持及可識別性足夠才加入一種受限GAM／階層收縮對照。記錄選擇與失敗，資料不足維持明示先驗及敏感度範圍。',
     '不以最少0%、漂亮曲線、教練換投或WPA正負挑參數；不無限搜尋模型。前處理／尺度／個人效應只fit過去，整場分離fit／cal，2024僅既有診斷，2025封存。容量與恢復若無法分別識別，保留規則原型而不宣稱估得生理參數。'),
    ('18.7', 'v0／v1共同回放與分層敏感度',
     '在相同可用登板回放v0與凍結v1，完整列出月份、角色、連投、休息、長局數、年齡／歷史支持及SP轉RP的開場／退場分布、上下限飽和、未知與參數敏感度。',
     '不得刪除難例讓觸底率好看；分開共同案例與新增覆蓋，群組支持不足另列。零分變少不等於預測變好；來源時鐘、負荷守恆、角色承接、缺值、未來資料不改過去等檢查必須通過，舊17產物保留。'),
    ('18.8', '新版研究展示與19交接',
     '另版交付v0／v1可切換的開場／退場／上限曲線、容量及恢復拆解、角色／先發歷史證據與參數／未知說明；整理19同任務／同案例的預測增益契約與完整特徵輸入。',
     '畫面由使用者驗收，來源檢查與人工驗收分開。18只交付有界校準原型，19才判預測增益，21收益裁決、22保留測試仍獨立；不能用原型完成宣稱生理體力或換投有效，不自動開始19。'),
]


def main():
    path, text, begin, end, project, decoder = load_project()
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

    at, finish, parent = span('18')
    assert parent['status'] == 'planned', 'Planning publisher cannot overwrite active/completed18'
    parent['deliverable'] = '依18.1–18.8完成資料／刻度契約、動態用法與長先發證據、跨角色容量、短期恢復、賽季／年齡調整、有限校準、共同回放與新版展示；保留17固定原型對照。'
    parent['acceptance'] = '容量、恢復與角色分開，無法識別的生理參數保留明示先驗；不把退場／0／慣常一局用量當耐力真值，不為壓低觸底率無限調參。2025封存，19預測及21收益資格分開，UI驗收由使用者執行。'
    parent['verification'] = '2026-11-23：已拆分18.1–18.8，全部planned；本輪僅規劃，沒有校準／fit／改動17參數或分數。'
    segment = segment[:at] + formatted(parent) + segment[finish:]
    previous = '18'
    for sid, label, deliverable, acceptance in SPECS:
        deps = [previous]
        if sid == '18.6':
            deps = ['18.1', '18.3', '18.4', '18.5']
        item = {'id': sid, 'phase': 'models', 'label': f'Slice {sid} · {label}', 'status': 'planned',
                'depends_on': deps, 'deliverable': deliverable, 'acceptance': acceptance, 'verification': 'Pending'}
        try:
            at, finish, existing = span(sid)
        except AssertionError:
            _, finish, _ = span(previous)
            segment = segment[:finish] + ',' + nl + '      ' + formatted(item) + segment[finish:]
        else:
            assert existing['status'] == 'planned', sid
            segment = segment[:at] + formatted(item) + segment[finish:]
        previous = sid
    at, finish, item = span('19')
    block = change_field(segment[at:finish], 'depends_on', list(dict.fromkeys(item['depends_on'] + ['18.8'])), decoder)
    segment = segment[:at] + block + segment[finish:]
    summary = 'Slice18已重新分配18.1–18.8，進度79/100；完成數未變，本輪只規劃。依序處理資料刻度、角色／長先發、容量承接、短期恢復、賽季年齡、有限校準、v0/v1共同回放及19交接。17原型與失敗資格留版，2025封存，未fit或改動體力分數；19預測、21收益、22保留測試分流。'
    next_step = '下一執行項18.1：先凍結v0對照、資料時點／覆蓋與容量／恢復刻度及可識別性，再依18.2–18.8推進。本輪僅完成規劃，不自動開跑；17人工畫面驗收仍pending_user，2025未開。'
    segment = change_field(segment, 'summary', summary, decoder)
    segment = change_field(segment, 'next_step', next_step, decoder)
    segment = change_field(segment, 'updated_at', DATE, decoder)
    result = change_field(text[:begin] + segment + text[end:], 'updated_at', DATE, decoder)
    before, after = json.loads(text), json.loads(result)
    current = next(p for p in after['projects'] if p['id'] == project['id'])
    assert len(current['slices']) == 100 and sum(s['status'] == 'done' for s in current['slices']) == 79
    assert all(s['status'] == 'planned' for s in current['slices'] if s['id'] == '18' or s['id'].startswith('18.'))
    assert [p for p in before['projects'] if p['id'] != project['id']] == [p for p in after['projects'] if p['id'] != project['id']]
    for old in project['slices']:
        if old['id'] not in ['18', '19'] and not old['id'].startswith('18.'):
            assert old == next(s for s in current['slices'] if s['id'] == old['id']), old['id']
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print('Planning updated:18.1–18.8 all planned;79/100, no model execution or v0 changes.')


if __name__ == '__main__':
    main()
