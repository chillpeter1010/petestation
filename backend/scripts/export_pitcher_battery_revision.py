"""Record18.6-18.8 delivery only, preserving other projects and later tasks."""
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field
from scripts import build_pitcher_battery_revision as b

def main():
    assert b.old.read(b.OUT/'audit.json')['passed']
    path,text,begin,end,project,decoder=load_project()
    if not (b.OUT/'project_before_delivery.json').exists():b.save('project_before_delivery.json',project)
    segment=text[begin:end]
    for sid in ['18','18.6','18.7','18.8']:
        match=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment)
        at=segment.rfind('{',0,match.start())
        item,finish=decoder.raw_decode(segment,at)
        block=change_field(segment[at:finish],'status','done',decoder)
        block=change_field(block,'verification','2026-11-23：有限球質代理量校準比較、三倍率同案例回放與新版展示交付；未通過改速門檻，保留倍率1。凍結v0／18.1–5不變，來源／型別檢查通過；UI pending_user，非生理／預測增益或收益資格，19未開、2025封存。',decoder)
        segment=segment[:at]+block+segment[finish:]
    segment=change_field(segment,'summary','18.1–18.8研究交付完成，88/100；共同回放修正RP尺度過度觸底，有限校準未支持改變恢復倍率，保留1。預測增益尚未確立，UI待使用者驗收，19仍planned，2025封存。',decoder)
    segment=change_field(segment,'next_step','使用者驗收/lab/decision-support#battery-prototype的v0/v1同投手同登板比較；19先凍結同任務／同樣本的球數、完整原始負荷、加體力三組消融與群聚不確定性，檢查是否僅重述負荷。未自動開始19，21收益與22保留測試另行裁決。',decoder)
    segment=change_field(segment,'updated_at',b.old.DATE,decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at',b.old.DATE,decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==100 and sum(s['status']=='done' for s in current['slices'])==88
    for item in project['slices']:
        if item['id'] not in ['18','18.6','18.7','18.8']:
            assert item==next(s for s in current['slices'] if s['id']==item['id'])
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    with path.open('w',encoding='utf-8',newline='') as stream:stream.write(result)
    print('Research delivery88/100; UI pending_user;19 planned')

if __name__=='__main__':main()
