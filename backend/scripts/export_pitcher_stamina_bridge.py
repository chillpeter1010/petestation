"""Record20.1-20.5 only, preserving later planned work and all old studies."""
import argparse
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field
from scripts import build_pitcher_stamina_bridge as b

def main(stage):
    path,text,begin,end,project,decoder=load_project()
    if not (b.OUT/'project_at_start.json').exists():b.save('project_at_start.json',project)
    if stage=='finish':assert b.read(b.OUT/'audit.json')['passed']
    segment=text[begin:end]
    for sid in ['20']+[f'20.{i}' for i in range(1,6)]:
        m=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert m
        at=segment.rfind('{',0,m.start());item,finish=decoder.raw_decode(segment,at)
        status='in_progress' if sid=='20' else 'done' if stage=='finish' or sid=='20.1' else 'in_progress' if sid=='20.2' else 'planned'
        block=change_field(segment[at:finish],'status',status,decoder)
        if status!='planned':block=change_field(block,'verification','2026-11-23：20.1–20.5研究交付完成；預測增益另列，不代表正式Stamina／收益／生理晉升，20.6／20.7與21+未開，2025封存。' if stage=='finish' else '2026-11-23：使用者授權20.1–20.5，來源稽核與方法範圍凍結，依序執行；止於20.5。',decoder)
        segment=segment[:at]+block+segment[finish:]
    done=103 if stage=='finish' else 99
    segment=change_field(segment,'summary',f'20.1–20.5 Stamina橋接{"已交付" if stage=="finish" else "執行中"}，{done}/117，20父項in_progress；嚴格過去量測／曲線／個人斜率與prefix三通道，來源範圍及研究改編明列。原19與正式Stamina均留版，2025封存。',decoder)
    segment=change_field(segment,'next_step','止於20.5；依本輪量測可靠度及預測比較結果，下一可授權項20.6為狀態／提前價值與提醒負擔，20.7採用裁決仍待執行。21整合及22效益不自動開始，2025不開封。' if stage=='finish' else '20.1完成來源／時點盤點；20.2過去曲線與個人保留、20.3 prefix三通道、20.4可靠度／任務凍結、20.5有限增益依序執行。止於20.5，20.6之後未授權。',decoder)
    segment=change_field(segment,'updated_at','2026-11-23',decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at','2026-11-23',decoder)
    p=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(p['slices'])==117 and sum(s['status']=='done' for s in p['slices'])==done
    for old in b.read(b.OUT/'project_at_start.json')['slices']:
        if old['id'] not in ['20']+[f'20.{i}' for i in range(1,6)]:assert old==next(s for s in p['slices'] if s['id']==old['id'])
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    with path.open('w',encoding='utf8',newline='') as stream:stream.write(result)
    print(f'Tracker{done}/117;20 parent in_progress;20.6+ not started')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['start','finish']);main(p.parse_args().stage)
