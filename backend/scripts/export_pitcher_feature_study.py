"""Publish authorized21.1-21.6 only; preserve0-20.7 and22+ definitions/status."""
import argparse
import copy
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field
from scripts import build_pitcher_feature_study as s

def main(stage):
    path,text,begin,end,project,decoder=load_project();original=s.read(s.OUT/'project_at_start.json')
    if stage=='finish':
        assert s.read(s.OUT/'audit.json')['passed']
        for name,sha in s.read(s.OUT/'manifest.json')['files'].items():assert s.digest(s.ROOT/name)==sha,name
    segment=text[begin:end]
    for sid in ['21']+[f'21.{i}' for i in range(1,7)]:
        match=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert match
        at=segment.rfind('{',0,match.start());item,finish=decoder.raw_decode(segment,at)
        status='done' if stage=='finish' or sid in ['21.1','21.2'] else 'in_progress' if sid in ['21','21.3'] else 'planned'
        block=change_field(segment[at:finish],'status',status,decoder)
        if status!='planned':block=change_field(block,'verification','2026-11-25：21.1–21.6來源／重複與漏斗、有限表示、固定表示規則／風險、學習診斷與分層裁決交付；研究工作完成與增益分開，原研究留版，22+未開始，2025封存，UI待使用者。' if stage=='finish' else '2026-11-25：使用者授權跑完21。21.1／21.2已查來源／時點與凍結協定，正在有限實驗；不讀2025，止於21。',decoder)
        segment=segment[:at]+block+segment[finish:]
    total=113 if stage=='finish' else 108
    meta=copy.deepcopy(project['workflow_replan']);meta.update(planning_only=False,execution_started=True,execution_stage='21_completed' if stage=='finish' else '21_running',next='22.1' if stage=='finish' else '21.3')
    meta['execution_summary']='21.1–21.6已完成，摘要／原始／混合與原完整基準的證據、固定表示提醒規則、單一風險分類及採用結果另列；下一22.1只作推論封裝，未開始22+。' if stage=='finish' else '21.1／21.2完成來源、時間與有限協定，21.3表示比較執行中；接續固定表示政策／風險與停止裁決，止於21。'
    if stage=='finish':
        meta['publisher']='backend/scripts/export_pitcher_feature_study.py finish'
        meta['rollback']='21已完成來源／時點稽核與有限表示／預警比較，保留原SP S2／RP S0及19 R0。0–20.7與正式Plus留版；未證明上游錯誤不全面退版，警示／推薦仍關閉。'
        meta['test_policy']='2025維持封存；21已查年度暴露並完成有限開發／診斷。2024早已暴露，不能稱獨立test；23依凍結協定裁決test資格，22+尚未執行。'
    segment=change_field(segment,'workflow_replan',meta,decoder)
    segment=change_field(segment,'summary',f'{total}/134；21特徵表示／規則／風險有限研究{"完成" if stage=="finish" else "執行中"}。原0–20.7與正式Plus留版，實驗增益與研究完成分開；採用裁決見新研究，不啟用產品警示／換投推薦，2025封存。',decoder)
    segment=change_field(segment,'next_step','止於21；下一可授權22.1為依本輪裁決打包完整模型與特徵血緣，22.2單一入口、22.3逐球一致、22.5可重現研究推論套件。23預測validation/test另按協定，24展示／25收益未開；不因研究done開警示或讀2025。' if stage=='finish' else '完成有限A/B/C表示比較並封存選擇，再跑最多三種固定表示規則與一種正則化風險模型；21.5共同案例評估、21.6保留／停止。此輪止於21，不自動22或開封2025。',decoder)
    segment=change_field(segment,'updated_at','2026-11-25',decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at','2026-11-25',decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==134 and sum(s['status']=='done' for s in current['slices'])==total
    for old in original['slices']:
        if old['id'] not in ['21']+[f'21.{i}' for i in range(1,7)]:assert old==next(s for s in current['slices'] if s['id']==old['id'])
    assert [p for p in json.loads(result)['projects'] if p['id']!=project['id']]==[p for p in json.loads(text)['projects'] if p['id']!=project['id']]
    with path.open('w',encoding='utf8',newline='') as f:f.write(result)
    print(f'Tracker{total}/134;21 {stage};0-20.7 and22+ unchanged')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['start','finish']);main(p.parse_args().stage)
