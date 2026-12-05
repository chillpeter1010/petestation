"""Publish the finite 16.11 feasibility/exit plan without changing prior studies."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project, change_field
from scripts import audit_decision_feasibility as a

SLICES = [
    {'id': '16.11.1', 'label': '資料支持上限與篩選瓶頸稽核', 'status': 'done',
     'deliverable': '凍結D與無結果值欄位清單，重建完整篩選／持續性／去重漏斗、實際人選對應、Kish ESS上限、獨立群聚數及手別／球路支持缺口。',
     'verification': '2026-11-22完成：D偏向換人211／213點，已觀測目標27／35、ESS24.94／32.36；原ESS500與固定設計不相容。較寬支持情境1252／1419筆僅為數量診斷，原回放與ESS完全重現，未讀收益值／訓練／開封2025。',
     'acceptance': '承認固定D不可能靠重加權達門檻；分開介入數、觀測匹配、群聚與有效樣本。較寬情境有資料不能冒稱新策略有利或整個專案可行。'},
    {'id': '16.11.2', 'label': '效應量、檢定力與資料成本可行性', 'status': 'planned',
     'deliverable': '以2023開發資料及群聚依賴評估實務收益目標、可偵測效應與樣本／資料成本；2024明列已暴露診斷。盤點可用額外閉合歷史及可改善可比性的資料，提出go／narrow／stop。',
     'verification': 'Pending',
     'acceptance': 'ESS500不是自然常數；不得為讓舊D過關事後降門檻。新研究須事先論證目標、群聚區間、可用樣本與成本；不把線性yield外推當power、不讀2025結果。若資料／成本／未測混雜無法支持收益問題，直接進16.11.4，不跑16.11.3。'},
    {'id': '16.11.3', 'label': '一次限定修訂或補資料實驗（條件式）', 'status': 'planned',
     'deliverable': '僅16.11.2判定可行時，前定義一個有理由的修訂或補資料實驗，另版凍結策略、母體、終點與主要指標，對同案例歷史基準比較。',
     'verification': 'Pending',
     'acceptance': '最多一次限定實驗，不反覆調lambda／持續性／門檻挑最好；不得拿fallback或重複候補列湊ESS，不用2025調參。無go則不執行模型，不虛報完成，於16.11.4記錄停止／不適用。'},
    {'id': '16.11.4', 'label': '繼續／縮限／結案裁決與Slice17定位', 'status': 'planned',
     'deliverable': '整合可行性及有條件實驗，明確裁決收益研究繼續、縮限至有支持問題，或結束現有資料下的超越歷史策略路線；保留A／B／C／D及失敗門檻，重定後續Slices。',
     'verification': 'Pending',
     'acceptance': '投入成本不能作繼續理由。未能證明勝過歷史不等於證明無效；觀測燈號／案例工具與效益研究分開。只有事前合理且實際通過的研究資格才可進17一次保留測試，不自動解封或宣稱推薦。'}]


def update():
    report = a.d.a.m.read(a.SAMPLE)
    assert report['completed_slices'] == ['16.11.1'] and not report['slice17_entry_allowed']
    path, text, begin, end, project, decoder = load_project()
    segment = text[begin:end]
    nl = '\r\n' if '\r\n' in segment else '\n'

    def span(sid):
        match = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(sid)) + r'\s*,', segment)
        assert match, sid
        start = segment.rfind('{', 0, match.start())
        item, finish = decoder.raw_decode(segment, start)
        return start, finish, item

    anchor = '16.10.4'
    for spec in SLICES:
        item = dict(spec, phase='validation', label='Slice ' + spec['id'] + ' · ' + spec['label'], depends_on=[anchor], evidence=a.SAMPLE.relative_to(a.ROOT).as_posix() if spec['status'] == 'done' else '')
        formatted = json.dumps(item, ensure_ascii=False, indent=2).splitlines()
        block = formatted[0] + nl + nl.join('    ' + line for line in formatted[1:])
        if any(row['id'] == spec['id'] for row in project['slices']):
            start, finish, _ = span(spec['id'])
            segment = segment[:start] + block + segment[finish:]
        else:
            _, finish, _ = span(anchor)
            segment = segment[:finish] + ',' + nl + '    ' + block + segment[finish:]
        anchor = spec['id']
    start, finish, item = span('17')
    block = change_field(segment[start:finish], 'depends_on', list(dict.fromkeys(item['depends_on'] + ['16.11.4'])), decoder)
    block = change_field(block, 'deliverable', '依16.11.4可行性裁決及實際通過的事前研究資格，鎖定策略／歷史基準／支持範圍與評估方法並記錄指紋；才執行一次2025受限名義池研究測試。若路線縮限／結束，17相應重定或不執行，不自動解封。', decoder)
    segment = segment[:start] + block + segment[finish:]
    segment = change_field(segment, 'updated_at', a.DATE, decoder)
    segment = change_field(segment, 'summary', '16.11.1可行性稽核完成，73/82。固定D偏向換人211／213點與原ESS500規範不相容，不能靠換模型通過；較寬支持情境1252／1419筆僅為數量診斷。16.11.2先評效應量、群聚檢定力及資料成本，僅可行才做一次16.11.3實驗，16.11.4必須繼續／縮限／結案裁決。A／B／C／D與失敗結果保留，17未開、2025封存。', decoder)
    segment = change_field(segment, 'next_step', '下一步16.11.2：評估可偵測實務收益、群聚依賴、有效樣本及補資料成本，先裁決是否值得一次限定實驗；若不可行直接16.11.4縮限／結束效益研究，不無限調模型。這輪止於16.11.1；沒有讀新收益值、訓練或開封2025，畫面由使用者驗收。', decoder)
    result = change_field(text[:begin] + segment + text[end:], 'updated_at', a.DATE, decoder)
    before, after = json.loads(text), json.loads(result)
    p = next(x for x in after['projects'] if x['id'] == 'pitcher-decision-support')
    assert len(p['slices']) == 82 and sum(s['status'] == 'done' for s in p['slices']) == 73
    assert [x for x in before['projects'] if x['id'] != p['id']] == [x for x in after['projects'] if x['id'] != p['id']]
    for old in project['slices']:
        if old['id'] != '17' and not old['id'].startswith('16.11.'):
            assert old == next(s for s in p['slices'] if s['id'] == old['id'])
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print('16.11 finite plan updated:73/82, next16.11.2; prior completed slices/other projects preserved')


if __name__ == '__main__':
    update()
