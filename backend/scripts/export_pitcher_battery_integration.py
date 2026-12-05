"""Publish19 research progress; never change legacy gates or start20/21."""
import argparse
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field
from scripts import build_pitcher_battery_integration as b

def main(stage):
    path,text,begin,end,project,decoder=load_project()
    if not (b.OUT/'project_at_start.json').exists():b.save('project_at_start.json',project)
    if stage=='finish':assert b.read(b.OUT/'audit.json')['passed']
    segment=text[begin:end]
    for sid in ['19']+[f'19.{i}' for i in range(1,7)]:
        match=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment)
        at=segment.rfind('{',0,match.start());item,finish=decoder.raw_decode(segment,at)
        status='done' if stage=='finish' or sid=='19.1' else 'in_progress' if sid in ['19','19.2'] else 'planned'
        block=change_field(segment[at:finish],'status',status,decoder)
        if status!='planned':
            note='2026-11-23：19.1任務／1% Brier門檻與時間切分凍結；使用者授權19.1–6，依序執行，2025封存。' if stage=='start' else '2026-11-23：逐PA體力、共同案例HGB消融、開發凍結及2024診斷／持續預警回放與分角色裁決交付；研究完成不等於預測或收益通過。舊模型／資格保留，20／21未開，UI待使用者。'
            block=change_field(block,'verification',note,decoder)
        segment=segment[:at]+block+segment[finish:]
    done=95 if stage=='finish' else 89
    selected=''
    if stage=='finish':selected='；採用裁決'+','.join(d['role']+':'+d['adopted'] for d in b.read(b.SAMPLE)['decisions'])
    segment=change_field(segment,'summary',f'19.1–19.6{"研究交付完成" if stage=="finish" else "執行中"}，{done}/106{selected}。依同任務／同案例辨識完整負荷、容量與恢復狀態的增益；舊15.5／16與18留版，2025封存，預測／收益資格分開。',decoder)
    segment=change_field(segment,'next_step','止於19.6；依19分角色採用結果交接20研究展示與21效益可行性，未自動開始。原體力條與研究UI仍由使用者驗收；不因有原型而開啟換投建議或2025測試。' if stage=='finish' else '19.1已凍結；接著19.2逐PA前綴、19.3開發及選擇封存、19.4固定2024診斷、19.5預警回放、19.6裁決。止於19.6，20／21未開。',decoder)
    segment=change_field(segment,'updated_at','2026-11-23',decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at','2026-11-23',decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==106 and sum(s['status']=='done' for s in current['slices'])==done
    original=b.read(b.OUT/'project_at_start.json')
    for old in original['slices']:
        if old['id']!='19' and not old['id'].startswith('19.'):
            assert old==next(s for s in current['slices'] if s['id']==old['id'])
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    with path.open('w',encoding='utf8',newline='') as stream:stream.write(result)
    print(f'Tracker{done}/106;20/21 not started')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['start','finish']);main(p.parse_args().stage)
