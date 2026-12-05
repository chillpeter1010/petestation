"""Plan-only Stamina+ bridge20; shift pending20-25 to21-26. No fitting."""
from __future__ import annotations
import copy
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'data/research/pitcher_stamina_bridge_plan_v1'
VERSION='pitcher_stamina_bridge_plan_v1'
DATE='2026-11-23'
SPECS=[
 ('20.1','舊Stamina成果、歷年來源與時點盤點',
  '核對Stamina+ trait、Observed Game Quality、Physical Stability+、Command Retention+各版目標／驗證／發布限制，與目前13–19欄位逐一對照；列2021–24可重建來源、前置季履歷、模型訓練截止、feature／label availability與各角色覆蓋，界定最小補資料成本。',
  '把已用原始訊號、重建近似狀態、尚未接入正式方法分開。只查來源／metadata，不能把2025–26成品回填2021–24；正式Plus訓練截止及跨專案2025既有暴露須入帳，Decision Support2025結果仍不開封。無法重建須明示縮限／停止，不假裝全季齊全。'),
 ('20.2','時間安全個人保留特性與預期曲線',
  '以截點前已完成合格季／登板重建角色及精確球種的個人保留特性、階層收縮、預期球數曲線、支持及不確定性；先核對可重現的舊Stamina方法，再另版產生可ASOF引用的trait／curve帳本。',
  '舊Stamina排序／保留斜率驗證不能等同恢復率或剩餘體力驗證。prior、量測模型與尺度只fit過去；不得用本季完整斜率／季末排名／後來角色回填。缺兩季或個人支持時明示群體回退及未知，不將100當已測正常，不更改正式Stamina+。'),
 ('20.3','逐PA Quality／Physical／Command對接',
  '接入截點前預期曲線與觀測偏離，分別重建Quality retention、速度／位移／轉速／出手等Physical漂移、Location價值的Command retention代理；保留精確球種、固定球種混合、樣本量、可靠度、區間、source age及每項known／unknown。',
  '整場分數不得回填場中；前20球或RP較短基準未觀測齊前不得借未來球補齊。遵守各通道最低量測／缺球種規則；Command不是捕手目標誤差真值。三項Plus尺度與新版負荷餘裕分開，不平均成綜合體力、不因已被派上場推定實際可用。'),
 ('20.4','量測可靠度、角色窗口與任務凍結',
  '先檢查個人基準／狀態偏離的跨窗口一致性、量測誤差、回歸均值與資料缺漏，依20.1覆蓋預定SP／短RP／長RP適用窗口；分開表現水準、持續偏離與下滑速率，凍結有限主要任務、比較、角色母體及停止門檻。',
  '不得沿用後窗減前窗卻將回歸均值全當疲勞；主要目標優先明定未來合格窗口的調整後表現水準，變化量／原19失分各自另列。窗口依過去資料支持與量測可靠度選定，不能按2024最佳預測挑窗口；無可靠標籤可只保留描述用途，不硬跑增益。'),
 ('20.5','Stamina橋接特徵的有限增益比較',
  '同任務／同案例比較完整原負荷＋觀測基準、加過去Stamina trait／預期曲線、加prefix Quality偏離，以及Physical／Command的分開增量；是否加入一個共同模型上限由20.4預先限定，保留原19 R0與體力條作固定參照。',
  '有限非線性同容量對照與前處理／校準只fit過去，候選及主要比較先凍結。2021–23開發、2024已暴露診斷，必要縮限須在結果前說明，2025封存。個人曲線、樣本支持與新欄位的增益分開；三項可作模型輸入但不因此發布合成Plus。無增益保留簡單版。'),
 ('20.6','狀態訊號、提前量與提醒負擔',
  '用凍結模型／閾值及完整原角色stream比較既有觀測與加入Stamina橋接後的持續偏離訊號、正確事件捕捉、早局／短登板提醒、未知與解除／冷卻；檢查前定義預警窗口與相同提醒預算。',
  '真正提前價值需對同一前定義事件／預測窗口有增量技巧與提醒負擔支持，不能拿未來量測完成的等待時間冒充。實際換投不當正確標籤；不同角色不能為讓提醒變少直接刪早局。若只解釋已發生狀態，明示監測用途，不稱預警或換投有效。'),
 ('20.7','分通道採用裁決與產品／效益交接',
  '按trait／預期曲線、Quality、Physical、Command分別裁決採用／只描述／灰燈／停止，發布有來源版本的欄位與共同投球身份契約；交接21研究展示及22收益可行性，保留原19失敗結果與Stamina各正式發布決定。',
  '單一通道有效不強迫合成，Command弱支持不得被平均掩蓋。20研究交付不等於生理／醫療／收益或正式Plus晉升；不以新任務成功改寫原19失分未過。無支持可保留R0＋描述狀態，不自動開始21／22，不開封2025。'),
]

def renumber(sid):
    head,*tail=sid.split('.')
    if head.isdigit() and int(head)>=20:return '.'.join([str(int(head)+1)]+tail)
    return sid

def is_future(sid):return sid.split('.')[0].isdigit() and int(sid.split('.')[0])>=20

def main():
    path,text,begin,end,project,decoder=load_project()
    if project.get('stamina_bridge_plan',{}).get('version')==VERSION:
        assert all(s['status']=='planned' for s in project['slices'] if s['id']=='20' or s['id'].startswith('20.')),'Do not replan active20'
        print('Stamina bridge plan already present; unchanged.');return
    assert len(project['slices'])==109 and sum(s['status']=='done' for s in project['slices'])==98
    assert all(s['status'] in ['planned','deferred'] for s in project['slices'] if is_future(s['id']))
    segment=text[begin:end];nl='\r\n' if '\r\n' in segment else '\n'
    def span(sid):
        m=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert m,sid
        at=segment.rfind('{',0,m.start());item,finish=decoder.raw_decode(segment,at);return at,finish,item
    def fmt(item):
        lines=json.dumps(item,ensure_ascii=False,indent=2).splitlines();return lines[0]+nl+nl.join('      '+l for l in lines[1:])
    parent=dict(id='20',phase='models',label='Slice 20 · Stamina+時間安全對接與增益驗證',status='planned',depends_on=['19.9'],
        deliverable='依20.1–20.7釐清舊成果及來源，重建歷史個人保留特性／預期曲線與prefix Quality／Physical／Command，先確認量測可靠度，再有限比較預測／預警增益及採用裁決。',
        acceptance='舊Stamina成功範圍、原19體力條失敗及新橋接研究各自留版；不直接引用完整本季／整場／2026成品，不強制合成。2025封存，無增益可完成研究並保留描述用途，不自動整合或發布決策。',
        verification='2026-11-23：只完成20.1–20.7規劃；未補資料、重建、fit或評估。')
    new=[parent];previous='19.9'
    for sid,label,delivery,acceptance in SPECS:
        new.append(dict(id=sid,phase='models',label=f'Slice {sid} · {label}',status='planned',depends_on=[previous],deliverable=delivery,acceptance=acceptance,verification='Pending'));previous=sid
    mapping={}
    for old in project['slices']:
        if not is_future(old['id']):continue
        item=copy.deepcopy(old);sid=renumber(old['id']);mapping[old['id']]=sid
        item.update(id=sid,label=re.sub(r'^Slice '+re.escape(old['id'])+r'(?=\s|$)','Slice '+sid,item['label']),
                    depends_on=[renumber(d) for d in old['depends_on']],previous_plan_id=old['id'])
        if sid in ['21','22']:item['depends_on']=list(dict.fromkeys(item['depends_on']+['20','20.7']))
        if sid=='21.1':
            item['depends_on']=['20.7']
            item['deliverable']='依20.7准許版本，在Personal／In game呈現個人預期曲線、當時觀測偏離、分開的Quality／Physical／Command與描述性負荷；同場WPA軸分開標記實際換投及研究提示，保留共同game／pitcher／pitch鍵與來源時點。'
            item['acceptance']='研究狀態及已知實際WPA可展示；替代xWPA／xRE24與決策層須經22收益／可用性另外裁決，未過則明示未知。畫面與互動由使用者驗收，不把整合當模型驗證。'
        if sid=='21.2':
            item['deliverable']='依20.7分通道裁決接回狀態燈，Quality／Physical／Command及負荷灰燈／解除／冷卻保留；決策燈另列替代收益、合法／實際可用性與證據支持，預設未具資格。'
        if sid=='22.1':item['depends_on']=['20.7'];item['deliverable']='以2023開發與20.7准許訊號評估受限續投／換投問題的效應、支持及資料成本；2024明列已暴露診斷，實際牛棚可用性與共同比較終點另核對，提出go／narrow／stop。'
        if sid=='23':
            item['depends_on']=list(dict.fromkeys(item['depends_on']+['20.7']))
            item['deliverable']='凍結通過各自資格的預測／策略，先盤點Stamina／Performance State及本專案既有年度使用與來源版本，再事先分配2025可評估用途；允許時一次評估，已暴露用途降級診斷或改等待真正未觸及資料。'
            item['acceptance']='2025目前仍封存；不得用訓練含2025的Stamina／Plus模型回填2025開季特徵，不能因別專案用過仍稱全網站未觸及。預測與收益分流，舊收益未過不改，必要保留2027+獨立驗證。'
        new.append(item)
    start,_,_=span('20');_,finish,_=span('25')
    segment=segment[:start]+(','+nl+'      ').join(fmt(s) for s in new)+segment[finish:]
    migration=copy.deepcopy(project['roadmap_migration'])
    migration['old_to_new']={k:renumber(v) for k,v in migration['old_to_new'].items()}
    migration['note']='已完成至19.9全部留版；最新追加20 Stamina橋接，原20–25順延21–26。歷史舊17收益資格現對應23，原false不改；歷史快照內編號依本映射解讀。'
    migration['stamina_bridge_revision']=dict(version=VERSION,date=DATE,previous_to_current=mapping)
    segment=change_field(segment,'roadmap_migration',migration,decoder)
    meta=dict(version=VERSION,date=DATE,planning_only=True,old_to_new=mapping,
        old_results_preserved_through='19.9',next='20.1',stop='planning;20.1 not executed',
        bridge='prior-only Stamina trait and expected curves -> prefix separate Quality/Physical/Command -> measurement reliability -> bounded prediction/warning ablations -> adoption',
        holdout='2025 sealed; cross-project prior use and source training cutoffs audited before any future test')
    segment=segment[:-1].rstrip()+','+nl+'      "stamina_bridge_plan": '+json.dumps(meta,ensure_ascii=False)+nl+'    }'
    summary='原19與釐清結果留版，R0採用不變；新增20.1–20.7 Stamina+時間安全橋接規劃，原20–25順延21–26，98/117（完成數未變）。先補來源／個人預期曲線／prefix三通道與可靠度，再驗增益／預警；本輪只規劃，2025封存。'
    nxt='下一執行項20.1：先核對舊Stamina成果、正式成品與目前近似訊號的差異，盤點2021–24可重建來源／時點／角色覆蓋與跨專案年度使用。只規劃未開跑；20.7採用裁決後才考慮21整合／22收益，23保留測試另行核准，既有UI待使用者驗收。'
    segment=change_field(segment,'summary',summary,decoder);segment=change_field(segment,'next_step',nxt,decoder);segment=change_field(segment,'updated_at',DATE,decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at',DATE,decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==117 and sum(s['status']=='done' for s in current['slices'])==98
    for old in project['slices']:
        if not is_future(old['id']):assert old==next(s for s in current['slices'] if s['id']==old['id'])
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    seen=set()
    for s in current['slices']:assert s['id'] not in seen and set(s['depends_on'])<=seen,s['id'];seen.add(s['id'])
    OUT.mkdir(parents=True,exist_ok=True)
    if not (OUT/'project_before_plan.json').exists():(OUT/'project_before_plan.json').write_text(json.dumps(project,ensure_ascii=False,indent=2)+'\n','utf8')
    (OUT/'plan.json').write_text(json.dumps(dict(meta=meta,slices=new),ensure_ascii=False,indent=2)+'\n','utf8')
    with path.open('w',encoding='utf8',newline='') as stream:stream.write(result)
    print('Planning updated98/117: new20.1-20.7 all planned; old20-25 moved21-26; no execution.')

if __name__=='__main__':main()
