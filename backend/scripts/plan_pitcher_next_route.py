"""Plan-only revision after20.7. Preserve completed studies; no model execution."""
from __future__ import annotations
import copy
import hashlib
import json
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project,change_field

ROOT=Path(__file__).resolve().parents[2]
VERSION='pitcher_next_route_plan_v1'
OUT=ROOT/'data/research'/VERSION
DATE='2026-11-23'
MAPPING={'21':'24','21.1':'24.1','21.2':'24.2','22':'25','22.1':'25.1','22.2':'25.2','22.3':'25.3','23':'23','24':'26','25':'27','26':'28'}

def spec(sid,phase,title,deps,delivery,acceptance):
    return dict(id=sid,phase=phase,label=f'Slice {sid} · {title}',status='planned',depends_on=deps,
                deliverable=delivery,acceptance=acceptance,verification='Pending')

def future_slices(project):
    items=[
      spec('21','models','問題拆解與有限預警修訂',['20.7'],
        '依21.1–21.6先核對訊號、規則、量測與結果缺失，再分開比較固定模型提醒規則與同特徵風險目標，最後採用／僅監測／停止。原20研究及模型保留。',
        '只有有限、預先凍結比較；不因有正點估就放行，不降低原20門檻或重寫失敗。無預警增益仍可交付球質預測套件，2025封存，UI與換投收益另線。'),
      spec('21.1','models','失敗漏斗、量測與未知結果拆帳',['20.7'],
        '對20.6原完整角色stream區分未達分數門檻、高分未啟動、相鄰持續不足、每登板一次／解除／冷卻／跨局重置、啟動時已低球質及真正提前捕捉；同時盤點SP／短RP／長RP窗口可靠度與未來不可觀測原因。',
        '同時檢查正例與負例／未知，不只看漏報。2024僅探索機制診斷，58個高分未啟動不能直接當58個可新增正確提醒；不fit、不改閾值、不把換下後未知補正常。'),
      spec('21.2','models','年度用途稽核與有限比較協定',['21.1'],
        '先盤點全網站Plus／Stamina／Performance State／Decision各年來源、訓練截止、開發／診斷／測試暴露；凍結角色、同端點低球質事件、特徵、三種以內提醒規則、一種新增風險模型、主要比較與提醒負擔／校準／不確定性門檻。',
        '不讀2025封存結果。2021–23為已使用開發、2024為已暴露診斷，不宣稱重新切分就獲得乾淨test；先定每100登板提醒／可觀測誤提醒及未知上限，再做21.3／21.4，不按2024結果挑窗口。'),
      spec('21.3','models','固定預測分數的提醒規則消融',['21.2'],
        '固定20.5模型、案例、特徵與原規則P0；最多新增兩個各只改一項的方案，例如解除後可再提醒、或以二取三替代連續兩次。角色主模型SP S2／RP S0，其他原版僅固定診斷；閾值與預算只用過去校準。',
        '先完整stream再算主要母體，在相同負擔約束下比較提前捕捉、可觀測PPV／誤提醒、未知、解除與冷卻；不得增加提醒後只報recall。缺結果仍未知；有限方案跑完即停，不進行全組合搜尋。'),
      spec('21.4','models','同特徵低球質風險模型',['21.2'],
        '在同一資料、時鐘、角色與未來SP20／RP5窗口下，以原回歸分數作固定基準，只新增一種正則化機率分類模型，直接預測低球質事件。特徵白名單、正則化與校準方法先凍結，不同時擴特徵或換多種架構。',
        '前處理／機率校準只fit過去，保留原球質回歸。AP、Brier／log loss、校準與固定提醒負擔分開；條件於實際續投可觀測母體，不稱被換下者反事實／生理疲勞。過採樣或類別權重不得使評估母體失真。'),
      spec('21.5','models','共同案例與提醒成本的有限裁決',['21.3','21.4'],
        '依21.2固定主要比較，分開歸因規則與目標函數，報支持、校準、群聚區間、負擔與未知敏感度；檢查高風險排序、啟動與當下尚未低球質事件的同端點捕捉。',
        '不按最後最佳組合追加搜尋；若新分類分數與新規則聯用，必須已列在21.2有限比較。時間到窗口完成不當提前價值；區間跨0明示不確定，不靠增加相鄰樣本或bootstrap次數冒充獨立證據。'),
      spec('21.6','models','研究分支封存與停止裁決',['21.5'],
        '分開凍結球質水準預測、低球質機率、觀測狀態、提醒政策的採用／只研究／灰燈／停止清單，產生交22的版本／特徵／適用母體／未知與時間契約。',
        '無新預警增益可保留原SP S2／RP S0及原19 R0進22，不強迫繼續加模型。產品警示、換投推薦、生理與收益資格維持各自門檻；不回寫20.7凍結裁決，2025不開封。'),
      spec('22','models','統一推論封裝與逐球一致性',['21.6'],
        '依22.1–22.5將獲准研究分支封裝成可對新截點資料運作的完整流程，歷史回放、validation、test與未來資料使用同一入口。',
        '可執行不等於預測／預警／收益通過。僅消費截至截點可知輸入，整場／退場／未來結果不是推論必要欄位；不依25收益研究通過才能封裝。'),
      spec('22.1','models','完整模型鏈與發布版本',['21.6'],
        '打包上游量測模型、個人reference／trait、預期曲線、特徵順序／類別、補值與未知規則、最後模型、校準及提醒策略，附訓練截止、資料範圍、套件版本與hash。',
        '不能只交單一joblib；禁止訓練研究Plus、推論偷偷改正式Plus。原歷史模型不覆蓋，發布版以新路徑與manifest保存，研究預測與預警允許範圍各自標記。'),
      spec('22.2','models','單一截點特徵與推論入口',['22.1'],
        '建立只需歷史快照＋本場已發生事件＋anchor的特徵／predict入口；模型推論與未來標籤計分兩端分離，批次歷史與逐球流共用實作。',
        '沒有未來結果、整場結束或退場總球數也可運作；不靠回溯完成檔才能算當下狀態。身份、source availability、source age與拒絕原因可追溯，不在請求端重訓模型。'),
      spec('22.3','models','歷史批次與逐球重播一致性',['22.2'],
        '固定跨角色／跨局／換投／延遲來源／中斷／缺資料案例，核對歷史批次與逐球stream相同截點的特徵、known旗標與預測；加入未來資料不得改既有輸出。',
        '預定數值容差、身份與嚴格時鐘全部通過；事後修訂分版本，不重寫當時已發出預測。新預測逐筆保存版本與輸入指紋，驗證不需要開browser。'),
      spec('22.4','models','新投手、角色變更與年度更新政策',['22.3'],
        '定義新投手／球種、SP-RP轉換、暖機不足、短登板、模型過期與來源漂移的回退／拒絕；凍結個人reference更新頻率與是否年度重訓，驗證時重現相同政策。',
        '量測模型與尺度改版不能直接混用；不支持案例保留灰燈，不補100。依當時資料決定更新，不能看test結果後補訓或改參數。'),
      spec('22.5','models','可重現推論套件交付',['22.4'],
        '交付可重跑的批次／單截點／逐球使用入口、schema與範例、必要依賴、model card、manifest和驗收報告，完成23 validation與test的執行介面。',
        '從乾淨程序載入套件可重現範例，輸入缺結果仍能預測；功能交付與獨立測試通過分列。此步即可初步套用新資料作研究預測，不開自動換投建議。'),
      spec('23','validation','預測validation／test與發布裁決',['21.2','22.5'],
        '依23.1–23.4凍結可評估用途，先做同流程驗證，再於年度用途稽核許可範圍一次測試，最後裁決研究／產品資格。預測測試與25換投收益分流。',
        '不必等收益研究成功才驗球質模型。2025目前仍封存，既有暴露不抹除；不合獨立test條件時明示未執行／降級診斷，必要等待真正未用新資料。'),
      spec('23.1','validation','時間切分、指標與test用途凍結',['21.2','22.5'],
        '依年度用途稽核固定train／calibration／validation／test範圍、角色、標籤可用時點、更新政策、主要指標、實務門檻與停止條件，記錄各年暴露。',
        '2024不得重命名乾淨test；訓練含2025的上游成品不可回填2025。此階段只凍結協定，不讀封存結果；預測與收益使用權分開，不以放寬門檻換通過。'),
      spec('23.2','validation','同推論流程的validation與適用性',['23.1'],
        '以22統一入口在既定開發／validation資料依時間回放，檢查預測損失、機率／區間校準、覆蓋、冷啟動及漂移，與固定簡單基準同案例比較。',
        '已用開發／診斷年度仍明列暴露，不當新獨立確認。窗口未完成或被換下者未知，驗證範圍不外推；有必要修改則另版並重凍結，不碰test。'),
      spec('23.3','validation','一次封存test或不具資格裁決',['23.2'],
        '只有協定、年度使用與上游截止均允許時，執行一次預定test；否則明確記錄test未執行、何者僅可診斷，以及等待新資料的條件。',
        '本輪規劃不授權開封2025。未執行不能記test通過；看完test不調參後重測同一份稱獨立，選擇／重訓／閾值使用紀錄完整。'),
      spec('23.4','validation','預測發布範圍與監測交接',['23.3'],
        '按球質預測、機率、觀測監測與提醒政策各自裁決研究可用／待驗／可晉升／停止，記錄未知、限制及26歷史／27前瞻監測規格。',
        '無獨立test可保留研究套件但不宣稱泛化通過；預測成功不等換投收益。25收益失敗不抹除球質成果；正式產品／自動警示另需各自證據。'),
    ]
    old={s['id']:s for s in project['slices']}
    def moved(sid,title,deps,delivery,acceptance):
        item=copy.deepcopy(old[sid]);item.update(id=MAPPING[sid],label=f'Slice {MAPPING[sid]} · {title}',depends_on=deps,
            deliverable=delivery,acceptance=acceptance,previous_plan_id=sid)
        item['plan_history']=list(dict.fromkeys(old[sid].get('plan_history',[])+[old[sid].get('previous_plan_id',sid),sid]))
        return item
    items.extend([
      moved('21','Personal／In game研究展示',['21.6','22.5','23.2'],
        '依24.1／24.2展示經封裝的個人預期、觀測狀態與研究預測；同場WPA軸分列實際換投，研究用途及決策資格分開。',
        '統一身份與來源時點，UI由使用者驗收。研究展示可先於獨立test資格，但不能當正式模型晉升；自動提醒依最新裁決保持關閉。'),
      moved('21.1','Personal儀表板與In game同步',['21.6','22.5','23.2'],
        '以22推論版本在Personal／In game呈現預期曲線、當下偏離、Q／P／C／負荷及准許的研究預測，同WPA時間軸標實際換投與有資格的研究訊號。',
        '沿共用game／pitcher／pitch與anchor，不用整場分數回填。替代xWPA／xRE24與決策層須25另評；畫面與互動由使用者驗收，不把整合當驗證。'),
      moved('21.2','觀測狀態與決策雙層燈號',['24.1'],
        '狀態層依21.6／23裁決展示觀測、可靠度、未知／解除／冷卻；決策層另列替代收益、合法／實際可用性及支持，未具資格維持灰燈。',
        '不把多燈同亮或體力百分比直接變成換投指令；展示、預警與收益資格分開，產品UI待使用者驗收。'),
      moved('22','換投效益可行性與退出',['20.7','21.6'],
        '依25.1–25.3檢查受限續投／換投的支持、效應與資料成本，只允許一次有理由的實驗，再go／narrow／stop；可另線執行，不阻塞22／23球質推論與驗證。',
        'A／B／C／D與原失敗門檻留版。球質／警示改善不證明替代投手可用或換投有效；不無限新增模型。'),
      moved('22.1','效應量、支持與資料成本',['21.6'],
        '用准許研究訊號與已使用開發資料評估受限換投效應、行動／候補overlap、SMD／ESS、共同終點及實際牛棚可用性，提出go／narrow／stop。2024已暴露。',
        '不事後降低舊D門檻。無go則25.2不執行、直接25.3裁決；不可用其他投手／未觀測結果湊支持。'),
      moved('22.2','一次限定修訂或補資料',['25.1'],
        '僅25.1判定可行時，事先限定一項修訂或補資料，凍結母體、策略與終點，在相同案例評估。',
        '無go明列未執行，不偽報實驗完成；不反覆挑贏家，不拿fallback湊ESS，不用2025調參。'),
      moved('22.3','繼續／縮限／結案',['25.1'],
        '根據25.1可行性及有go才執行的25.2，裁決收益研究繼續／縮限／停止；若需策略test另立用途協定，不挪用23預測test結果選策略。',
        '25.2可因no-go不執行，25.3仍需記錄停止理由；不虛報實驗完成。停止收益路線不抹除預測成果，推薦資格不能由球質代替。'),
      moved('24','2026歷史影子回放',['22.5','23.4'],
        '用凍結推論套件依時間回放2026，保存當時預測、版本與事後標籤；檢查覆蓋、校準、漂移與准許提醒負擔。',
        '這是已暴露歷史診斷，不能稱新獨立test或回流調參。預測／事後結果分開，無支持或未來不足留未知。'),
      moved('25','凍結後前瞻與產品晉升',['26'],
        '用發布凍結後、年度使用稽核確認未觸及的2027+新資料append-only影子監測；球質、機率、提醒及收益各自評估與晉升。',
        '不得把已存在／已用資料當前瞻；記錄資料實際到達與修訂。只有各自證據足夠才開產品能力，無收益證據仍不啟用換投推薦。'),
      moved('26','代打、跑壘與防守擴充',['27'],
        '沿用身份／狀態／行動／價值契約，各自補事件、選項、能力與歸屬模型。',
        '維持deferred，未授權不執行；各自定義時鐘／終點與支持，不把投手研究直接套成已驗證策略。'),
    ])
    return items

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    path,text,begin,end,project,decoder=load_project()
    if project.get('workflow_replan',{}).get('version')==VERSION:
        assert all(s['status'] in ['planned','deferred'] for s in project['slices'] if s['id'].split('.')[0].isdigit() and int(s['id'].split('.')[0])>=21),'Active future work must not be overwritten'
        print('Next-route plan already registered; read-only unchanged.');return
    assert len(project['slices'])==117 and sum(s['status']=='done' for s in project['slices'])==106
    future=[s for s in project['slices'] if s['id'] in MAPPING]
    assert len(future)==11 and all(s['status'] in ['planned','deferred'] for s in future)
    old_hashes=json.loads((ROOT/'data/research/pitcher_stamina_bridge_review_v1/frozen_inputs.json').read_text('utf8'))
    old_hashes.update(json.loads((ROOT/'data/research/pitcher_stamina_bridge_review_v1/manifest.json').read_text('utf8'))['files'])
    for name,expected in old_hashes.items():assert sha(ROOT/name)==expected,name
    new=future_slices(project);assert len(new)==28
    meta=dict(version=VERSION,date=DATE,planning_only=True,next='21.1',execution_started=False,previous_to_current=MAPPING,
        preserved_through='20.7',rollback='僅將下一步從產品整合退回問題拆解；原19 R0、SP S2／RP S0研究候選、20.7分通道裁決與全部凍結模型留版。自動警示／換投推薦保持關閉，不恢復舊低SMD版，不把done研究改成未完成。',
        staged_gates=['22.5可對新資料作研究推論','23.2同流程validation完成','23.3依資格一次test或明列未執行','27真正未觸及新資料的前瞻與產品晉升'],
        stages=[dict(id=i,title=t,scope=s) for i,t,s in [
            ('21','問題拆解與有限修訂','21.1拆帳→21.2協定／年度稽核→21.3規則／21.4同特徵風險→21.5比較→21.6停止裁決'),
            ('22','統一推論封裝','完整模型鏈→單一入口→批次／逐球一致→冷啟動與更新→可重現套件'),
            ('23','validation／test','用途凍結→同流程validation→合資格一次test或不執行→發布範圍'),
            ('24','研究畫面整合','原21移此，接推論套件與狀態燈，使用者人工驗收'),
            ('25','換投收益另線','原22移此；go／narrow／stop，不阻塞22／23預測'),
            ('26','2026歷史影子','原24，回溯不稱獨立測試'),('27','真正前瞻與晉升','原25，凍結後未觸及2027+資料'),('28','其他決策','原26，deferred')]],
        test_policy='2025維持封存；21.2先查全網站年度用途，23依協定裁決，不保證2025能稱獨立test。此輪不讀結果、不fit、不回測、不執行21。',
        baseline_roles=dict(run='R0',quality_SP='S2 limited research',quality_RP='S0',alerts='off',recommendations='off'))
    segment=text[begin:end];nl='\r\n' if '\r\n' in segment else '\n'
    def span(sid):
        m=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert m
        at=segment.rfind('{',0,m.start());item,finish=decoder.raw_decode(segment,at);return at,finish
    first,_=span('21');_,last=span('26')
    def fmt(item):
        lines=json.dumps(item,ensure_ascii=False,indent=2).splitlines();return lines[0]+nl+nl.join('      '+s for s in lines[1:])
    segment=segment[:first]+(','+nl+'      ').join(fmt(s) for s in new)+segment[last:]
    migration=copy.deepcopy(project['roadmap_migration'])
    migration['old_to_new']={k:MAPPING.get(v,v) for k,v in migration['old_to_new'].items()}
    migration['next_route_revision']=dict(version=VERSION,date=DATE,previous_to_current=MAPPING)
    migration['note']='完成至20.7全部留版；新21拆問題、22封裝、23預測validation/test、24研究UI、25收益另線、26歷史、27前瞻、28其他。歷史舊17收益資格不因預測驗證放行，原false保留；編號依映射解讀。'
    segment=change_field(segment,'roadmap_migration',migration,decoder)
    segment=change_field(segment,'summary','完成106/134；保留至20.7研究及模型，新增21問題拆解與有限修訂、22統一推論、23預測validation/test；原研究UI／收益移24／25，26歷史、27前瞻、28其他。規劃完成但未執行21；警示／推薦關閉，2025封存。',decoder)
    segment=change_field(segment,'next_step','下一可執行21.1：對正例／負例／未知拆分數、持續、解除後一次限制、冷卻與量測缺失；只診斷，不fit／改門檻。21.2先協定與年度用途稽核；之後有限規則與同特徵風險比較。22.5先交可套新資料研究套件，23驗證不需等待25收益；本輪只重排，未開跑。',decoder)
    segment=change_field(segment,'updated_at',DATE,decoder)
    segment=segment[:-1].rstrip()+','+nl+'      "workflow_replan": '+json.dumps(meta,ensure_ascii=False)+nl+'    }'
    result=change_field(text[:begin]+segment+text[end:],'updated_at',DATE,decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==134 and sum(s['status']=='done' for s in current['slices'])==106
    for old in project['slices']:
        if old['id'] not in MAPPING:assert old==next(s for s in current['slices'] if s['id']==old['id'])
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    seen=set()
    for s in current['slices']:assert s['id'] not in seen and set(s['depends_on'])<=seen,s['id'];seen.add(s['id'])
    assert next(s for s in current['slices'] if s['id']=='28')['status']=='deferred'
    OUT.mkdir(parents=True,exist_ok=True)
    write(OUT/'project_before_plan.json',project);write(OUT/'project_after_plan.json',current)
    write(OUT/'plan.json',dict(meta=meta,slices=new));write(OUT/'frozen_research_inputs.json',old_hashes)
    write(OUT/'audit.json',dict(passed=True,old_completed_slices_unchanged=True,old_research_files_unchanged=len(old_hashes),done_before=106,done_after=106,tasks_before=117,tasks_after=134,other_projects_unchanged=True,new_model_fits=0,test2025_outcomes_examined=False,execution_started=False))
    with path.open('w',encoding='utf8',newline='') as stream:stream.write(result)
    print('Planning-only106/134; completed0-20.7 preserved;21 diagnosis,22 inference,23 predictive validation; no execution.')

if __name__=='__main__':main()
