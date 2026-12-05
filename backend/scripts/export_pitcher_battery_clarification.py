"""Bounded follow-up19.7-19.9; preserve the19.1-6 findings and20/21 boundary."""
import argparse
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field
from scripts import build_pitcher_battery_clarification as b

SPECS=[('19.7','開場／本場負荷分解與表達檢查','19.6','核對承接負荷與本場新增負荷的守恆，顯式開場／本場分解另版對照原19失分模型；保留原結果。'),
       ('19.8','球質／控球下滑與提前訊號診斷','19.7','前定義未來十球相對前十球Stuff／Location下降，固定非重疊監測、時間前推與B／O／OB消融，區分預測增益與量測完成延遲。'),
       ('19.9','角色容量／恢復觀測支持與釐清裁決','19.8','分角色檢查開場分布、可觀測性及個人年內條件關聯；彙整三疑點，無法識別的生理容量／速率維持假設，不調參追成功。')]

def main(stage):
    path,text,begin,end,project,decoder=load_project();segment=text[begin:end];nl='\r\n' if '\r\n' in segment else '\n'
    if not (b.OUT/'project_at_start.json').exists():b.save('project_at_start.json',project)
    def span(sid):
        m=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert m,sid
        at=segment.rfind('{',0,m.start());item,finish=decoder.raw_decode(segment,at);return at,finish,item
    def fmt(item):
        lines=json.dumps(item,ensure_ascii=False,indent=2).splitlines();return lines[0]+nl+nl.join('      '+l for l in lines[1:])
    if stage=='finish':assert b.read(b.OUT/'audit.json')['passed']
    for sid,label,dep,delivery in SPECS:
        item=dict(id=sid,phase='validation',label=f'Slice {sid} · {label}',status='done' if stage=='finish' else 'in_progress' if sid=='19.7' else 'planned',
            depends_on=[dep],deliverable=delivery,
            acceptance='另版固定有限任務與候選，2021–23開發、2024已暴露診斷、2025封存；未知不補正常，舊19採用／失敗資格留版；沒有支持同樣可交付，不自動開始20／21。',
            verification='2026-11-23：釐清研究完成；結果以新版本摘要為準，非生理／因果或策略晉升。' if stage=='finish' else '2026-11-23：使用者授權三疑點釐清；有限補充研究，不改舊19。' if sid=='19.7' else 'Pending')
        if any(s['id']==sid for s in json.loads(segment)['slices']):
            at,finish,existing=span(sid);assert existing['status']!='done' or stage=='finish';segment=segment[:at]+fmt(item)+segment[finish:]
        else:
            _,finish,_=span(dep);segment=segment[:finish]+','+nl+'      '+fmt(item)+segment[finish:]
    at,finish,item=span('19');block=change_field(segment[at:finish],'status','done' if stage=='finish' else 'in_progress',decoder)
    block=change_field(block,'deliverable','依19.1–19.6完成原模型／完整負荷／體力的預測整合與採用裁決，再以19.7–19.9釐清開場／本場分解、直接球質／控球下滑與角色容量／恢復支持；原版結果與新診斷分開留存，交接20／21。',decoder)
    block=change_field(block,'verification','2026-11-23：原19.1–6與追加19.7–9釐清均交付，採用／預測增益與研究完成分開。' if stage=='finish' else '2026-11-23：原19.1–6完成留版；追加19.7–9釐清執行中。',decoder)
    segment=segment[:at]+block+segment[finish:]
    for sid in ['20','21']:
        at,finish,item=span(sid);assert item['status']=='planned'
        block=change_field(segment[at:finish],'depends_on',list(dict.fromkeys(item['depends_on']+['19.9'])),decoder)
        segment=segment[:at]+block+segment[finish:]
    done=98 if stage=='finish' else 94
    segment=change_field(segment,'summary',f'19.7–19.9三疑點釐清{"已交付" if stage=="finish" else "執行中"}，{done}/109；原19.1–6凍結結果及R0採用留版。另查分解表達、直接球質／控球下滑與角色支持，2025封存，20／21未開。',decoder)
    segment=change_field(segment,'next_step','止於19.9；依釐清結果決定是否只整合描述狀態或另訂有界研究，未自動開始20／21。原19採用不被新目標事後改寫，人工UI驗收pending_user。' if stage=='finish' else '依19.7守恆／表達、19.8固定品質下滑任務、19.9角色支持與裁決完成本輪釐清，止於19.9，不更改舊模型或開封2025。',decoder)
    segment=change_field(segment,'updated_at','2026-11-23',decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at','2026-11-23',decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==109 and sum(s['status']=='done' for s in current['slices'])==done
    original=b.read(b.OUT/'project_at_start.json')
    for old in original['slices']:
        if old['id'] not in ['19','20','21']:assert old==next(s for s in current['slices'] if s['id']==old['id'])
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    seen=set()
    for s in current['slices']:assert set(s['depends_on'])<=seen;seen.add(s['id'])
    with path.open('w',encoding='utf8',newline='') as stream:stream.write(result)
    print(f'19 clarification tracker{done}/109; prior19.1-6 retained,20/21 planned')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['start','finish']);main(p.parse_args().stage)
