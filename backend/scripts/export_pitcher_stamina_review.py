"""Publish only20.6/20.7 and complete parent20 after research audit."""
import argparse
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field
from scripts import review_pitcher_stamina_bridge as r

def main(stage):
    path,text,begin,end,project,decoder=load_project()
    original=r.read(r.OUT/'project_at_start.json')
    if stage=='finish':
        assert r.read(r.OUT/'audit.json')['passed']
        for name,sha in r.read(r.OUT/'manifest.json')['files'].items():assert r.b.digest(r.ROOT/name)==sha,name
    segment=text[begin:end]
    for sid in ['20','20.6','20.7']:
        match=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert match
        at=segment.rfind('{',0,match.start());item,finish=decoder.raw_decode(segment,at)
        state='done' if stage=='finish' else 'planned' if sid=='20.7' else 'in_progress'
        block=change_field(segment[at:finish],'status',state,decoder)
        if state!='planned':block=change_field(block,'verification','2026-11-23：20.6完整角色stream警示／解除／未知／提前值比較及20.7分通道裁決完成，研究交付與增益旗標分開。原19 R0與20.1–5凍結；未晉升產品／生理／換投效益，21+未開，2025封存，UI待使用者。' if stage=='finish' else '2026-11-23：使用者授權20.6–20.7；另版凍結警示與採用協定，沿用20.5模型不重fit，止於20.7。',decoder)
        segment=segment[:at]+block+segment[finish:]
    total=106 if stage=='finish' else 103
    segment=change_field(segment,'summary',f'20.1–20.7 Stamina橋接{"研究完成" if stage=="finish" else "警示與採用裁決進行中"}，{total}/117。凍結模型同預算持續警示、尚未低球質的未來事件與提醒負擔分開評估；分通道用途見研究結果，正式Stamina及原19 R0留版，2025封存。',decoder)
    segment=change_field(segment,'next_step','止於20.7；下一可授權21.1為研究狀態／單場時間軸的版本化展示，僅依本輪通道用途與灰燈契約；預警與換投建議仍關閉。22收益須另查因果支持，23年度使用稽核／保留測試未開，不自動開始21+。' if stage=='finish' else '完成20.6警示比較與20.7逐通道研究採用／描述／灰燈裁決；無新模型fit，未來窗口結束延遲不冒充提前價值，止於20.7。',decoder)
    segment=change_field(segment,'updated_at','2026-11-23',decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at','2026-11-23',decoder)
    parsed=json.loads(result);p=next(x for x in parsed['projects'] if x['id']==project['id'])
    assert len(p['slices'])==117 and sum(s['status']=='done' for s in p['slices'])==total
    for old in original['slices']:
        if old['id'] not in ['20','20.6','20.7']:assert old==next(s for s in p['slices'] if s['id']==old['id'])
    assert [p for p in parsed['projects'] if p['id']!=project['id']]==[p for p in json.loads(text)['projects'] if p['id']!=project['id']]
    with path.open('w',encoding='utf8',newline='') as f:f.write(result)
    print(f'Tracker {total}/117;20.6-7 {stage};21+ unchanged')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['start','finish']);main(p.parse_args().stage)
