"""Publish the authorized start of16 formal evaluation without promoting efficacy."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project, change_field

ROOT = Path(__file__).resolve().parents[2]
STEPS = [
    ('16.4','共同半局結果與支持範圍修訂','in_progress',['16.3'],
     '重建共同截點到實際半局終點標籤，揭露後續換人。另版研究歷史樣本數的飽和／有界表示，檢查訓練範圍拒絕與覆蓋。',
     '標籤只在半局結束後可用；實際後續行為與留同投手策略須有相容性旗標。表示修訂以開發年重訓／比較驗證。'),
    ('16.5','比較基準與策略回放契約','planned',['16.4'],
     '固定續投、局面／球數／LI簡單提醒及歷史教練策略的比較問題，區分風險預測與換投收益，凍結人選、持續性／冷卻、終點與最低實務差異。',
     '風險提醒採同樣本／提醒負擔比較；策略效益須同起點、可用選項與後續規則，2024重用診斷揭露。'),
    ('16.6','共同截點人選機率與平衡覆核','planned',['16.5'],
     '對齊續投／換投及人選聯合機率，估計共同後續行為策略，盤點名義池與實際可用性限制；依前推資料重估SMD／ESS／權重和支持範圍。',
     '依固定主要母體評估；受限母體需開發年定義與明列適用範圍。未知可用性採明確假設／敏感度，支持不足保留無法估計。'),
    ('16.7','Direct／SNIPS／DR與穩健性','planned',['16.6'],
     '在相容終點及支持下計算direct／SNIPS／DR，處理半局內序列行動或明示另版單步估計；附比賽／投手群聚區間、權重及未觀測混雜敏感度。',
     '可識別估計、支持人口與實務收益共同覆核，正式效益與模型情境分列。完成後才凍結17保留測試協定。'),
]


def main():
    evidence = json.loads((ROOT/'data/sample/petehub_pitcher_decision_formal_start_v1.json').read_text('utf-8'))
    path,text,begin,end,project,decoder = load_project()
    segment = text[begin:end]
    def span(sid):
        match = re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,', segment)
        start = segment.rfind('{',0,match.start())
        item,finish = decoder.raw_decode(segment,start)
        return start,finish,item
    anchor = '16.3'
    for sid,title,status,deps,deliverable,acceptance in STEPS:
        if sid not in {s['id'] for s in project['slices']}:
            _,finish,_ = span(anchor)
            item = {'id':sid,'phase':'validation','label':'Slice '+sid+' · '+title,'status':status,
                    'depends_on':deps,'deliverable':deliverable,'acceptance':acceptance,
                    'verification': '2026-11-21：共同截點138074例，實際半局標籤137715例，留同投手相容111210例；歷史數量表示與完整正式覆核進行中。' if sid=='16.4' else 'Pending'}
            if sid=='16.4': item['evidence']='data/sample/petehub_pitcher_decision_formal_start_v1.json'
            block = json.dumps(item,ensure_ascii=False,indent=2).replace('\n','\n    ')
            segment = segment[:finish]+',\n    '+block+segment[finish:]
        anchor = sid
    start,finish,item = span('16')
    block = segment[start:finish]
    for key,value in [('status','in_progress'),('deliverable','探索16.1–16.3已交付；正式主項依16.4共同終點／支持表示、16.5比較基準／策略、16.6聯合機率／平衡、16.7離線效益與敏感度推進。'),
        ('verification','2026-11-21：使用者授權開啟正式主項，16.4已建立2024共同半局實際結果標籤並盤點後續換人，效益估計準備中。')]:
        block = change_field(block,key,value,decoder)
    segment = segment[:start]+block+segment[finish:]
    for key,value in [('summary','四項共用技能完成；換投正式16主項啟動，16.4共同半局標籤與支持修訂進行中。研究工作51/62，2025封存。'),
        ('next_step','16.4研究歷史樣本數有界表示與前推支持；接16.5固定風險／策略比較基準，再進16.6平衡與16.7效益。')]:
        segment = change_field(segment,key,value,decoder)
    with path.open('w',encoding='utf-8',newline='') as stream:
        stream.write(text[:begin]+segment+text[end:])
    handoff = ROOT/'docs/NEXT_CHAT_HANDOFF.md'
    content = handoff.read_text('utf-8')
    heading = '## 2026-11-21：共用技能完成與正式Slice16啟動（最新）'
    if heading not in content:
        section = f'''{heading}

使用者授權建立四項共用skill及開啟16主項。`.codex/skills/`新增research-display、research-evaluation、ingame-integration、data-operations四個petehub命名技能，包含agents/openai.yaml，display另有chart/table參考。AGENTS及AGENT_WORKFLOW已接技能入口，.gitignore放行新技能版控。排行榜／圖表沿現有共用PR／色階／DataTable及canonical display contract，沒有全站畫面遷移；既有四個Ballpark技能繼續各自適用。四項quick_validate通過。

正式16主項延續in_progress，新增16.4–16.7四子項，進度51/62，16.4進行中。`prepare_decision_formal_review.py`及`data/research/decision_formal_review_v1/`已凍結來源與半局標籤。2024共{evidence['boundaries']}共同截點、{evidence['observed_half_endpoints']}可觀測半局結果、{evidence['hold_pitcher_compatible']}在實際第一投手留到半局末的actor檢查相容，{evidence['actual_later_actor_changes']}例期間有actor變動。這是觀測後續策略結果；不能直接用全部標籤驗證16.3留同投手模擬。採凍結2024WE／RE，三出局殘壘歸零，未觀測仍空值，半局標籤時鐘晚於anchor。此資料目前只2024診斷，正式跨年前推標籤及缺值／獨立跑者事件驗證仍待16.4續作。

16.4下一步以開發年修訂自然累積歷史N的有界表示，重新驗證範圍。16.5固定風險提醒及策略比較基準／名義人選與後續策略，16.6聯合行動人選傾向／後續行為與平衡支持，16.7相容direct／SNIPS／DR及群聚／未觀測混雜敏感度。正式效益尚未估計、推薦關閉、2025封存，17–21未開始。原1699+182研究產物及16.3摘要留版；其舊audit含51/58狀態斷言，是當時快照，不能在新tracker原位重跑為當前進度。上次已push ed29935，本輪修改尚未commit/push。

'''
        index = content.index('## ')
        handoff.write_text(content[:index]+section+content[index:],encoding='utf-8')
    print('16 formal work started;16.4 in_progress,51/62 completed')


if __name__=='__main__':
    main()
