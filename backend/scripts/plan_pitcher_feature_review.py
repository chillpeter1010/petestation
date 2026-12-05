"""Revise pending21 in place for feature lineage/representation checks. Planning only."""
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
OUT=ROOT/'data/research/pitcher_feature_review_plan_v1'
VERSION=OUT.name
DATE='2026-11-25'
PREVIOUS='pitcher_next_route_plan_v1'
CHANGES={
 '21':('特徵表示精簡與有限預警修訂',['20.7'],
   '依21.1–21.6先查上游特徵血緣、時間、衍生重複與失敗漏斗，再凍結摘要／原始／混合表示比較；選定表示後才有限比較提醒政策與低球質風險目標，最後採用／監測／停止。',
   '完成0–20.7與正式Plus不重寫；重複資訊不等已證洩漏，不能因高相關直接刪欄或把低SMD版當回退。若上游定義／時點確有錯誤，先停受影響新分支、另版修復再重驗。2025封存，原警示／推薦仍關閉。'),
 '21.1':('特徵血緣、重複與失敗拆帳',['20.7'],
   '逐欄列原始量測、Plus衍生、個人基準／預期曲線、觀測偏離、支持與未知旗標；核對正式Stuff共同情境、正式Location排除物理量、研究Stuff的Location殘差目標。檢查摘要與原始量、觀測／預期／偏離的代數重複、跨窗口差異及多燈同源，同時保留原分數／持續／一次提醒／冷卻／未知漏斗。',
   '只讀既有開發與暴露診斷，不fit或改門檻。相關／VIF／樹分裂次數只能診斷，不能直接判定無效或獨立證據；按角色／球種／時間窗與缺值分母列來源，不拿跨群組相關替代增量驗證。'),
 '21.2':('時間安全、年度用途與表示比較協定',['21.1'],
   '核對上游訓練截止、reference／尺度、同列in-sample預測與時間前推／cross-fit、全網站年度暴露及新資料可取得性；先凍結共同情境／負荷／支持欄位，再定三組表示A摘要、B原始量測、C兩者混合，特徵白名單、同案例、同模型／標籤／校準與精簡容忍界線。另預定最多三種提醒政策及一種正則化風險分類模型的有限比較。',
   '2025不讀；2024已暴露不能選欄／窗口或冒充乾淨test。A/B/C只更動表示層，原完整S2／S0為凍結參照；不使用當場／未來物理量預測較早截點。以未來研究Stuff作標籤時，原始表示不等換成真實體力標籤。確認洩漏／量測錯誤則阻斷受影響21.3，先另立修復版本；不因疑慮自動重訓正式Plus。'),
 '21.3':('固定任務的特徵表示精簡對照',['21.2'],
   '在同一球質水準任務與可比案例，最多比較預定A摘要、B原始、C混合三組表示；共同情境／負荷／支持固定，正則化與模型容量、時間折、校準一致，保留原完整模型參照。對成組冗餘與觀測／預期／偏離採預先選定表示，不以逐欄事後挑選搜尋。',
   '先確認21.2上游門檻可用；按過去開發折的預定非劣／實務增益界線、校準、覆蓋與部署依賴決定是否精簡，不能只比訓練分數或單欄重要性。未知與未完成未來窗不補值／不刪成完整樣本母體；不改提醒政策或風險目標，2024只診斷。'),
 '21.4':('固定表示的提醒規則與風險目標對照',['21.3'],
   '先封存21.3選定表示，再分開兩組有限比較：固定球質回歸分數，原規則P0＋最多兩個各改一項規則；固定表示與原政策，只新增一種正則化低球質機率模型，對照既有回歸排序。所有必要聯用方案須在21.2預定，不做表示×規則×模型全組合搜尋。',
   '每個主比較只改一個因素，特徵／標籤／樣本／校準時鐘一致。完整角色stream後再分主要母體，固定負擔約束下報捕捉／可觀測誤提醒／未知；機率只fit過去並檢查校準，不能增加提醒後只報recall或稱被換下者反事實。'),
 '21.5':('精簡、預警與同源燈號的共同裁決',['21.3','21.4'],
   '分開報表示精簡、提醒規則、目標函數的預定比較，含時間前推誤差／AP／校準、支持、群聚區間、負擔與未知敏感度；檢查同源的Stuff／球速／Physical等燈號是否重複表決，獨立貢獻與組合證據分列。',
   '不把三個同源燈當三份獨立支持，不因重要性低就刪整組資訊；區間與學習曲線分辨過擬合、訊號不足及規則限制，不能靠更多bootstrap或相鄰樣本假增證據。未知／離場造成選擇性缺失仍明列，不以機器學習補成真值。'),
 '21.6':('分層保留、精簡發布與條件回退',['21.5'],
   '分別裁決球質表示、風險機率、觀測狀態與提醒政策；若精簡版達預定界線，另版保存與完整基準差異及依賴圖，再交22。若均無增益，保留原SP S2／RP S0有限研究候選及原19 R0，停止新預警搜尋。',
   '不得回寫20.7或正式Plus。只有已證上游錯誤才標記受影響證據需替代，定位到Slice7量測或20.2／20.3基準／prefix的最早受影響層，另版修復後重驗下游；舊工作done不等證據有效。無實際錯誤不全面退版，產品／收益／生理資格不自動晉升。'),
 '22.1':('完整模型鏈、特徵血緣與發布版本',['21.6'],
   '打包獲准表示的完整上游模型／個人reference／曲線／前處理／最後模型與校準，記錄原始量到衍生量的依賴圖、訓練截止與版本；區分推論必要依賴與僅標籤評分使用的研究Plus。',
   '減少最後模型欄位不等移除上游依賴，必須能追溯每個輸入；研究／正式Plus不混用，特徵與標籤生成分離。原歷史模型不覆蓋，新發布另版存hash／schema／適用母體。'),
 '22.3':('特徵血緣與批次逐球重播一致性',['22.2'],
   '固定跨角色／局次／換投／延遲／中斷／缺值案例，核對批次與逐球入口的相同特徵表示、known與預測；對每個衍生分數核對來源截止，加入未來資料不得改既有輸出。',
   '只拿到當下資料也可運作；不把reference重測in-sample當獨立驗證，不用整場或季末基準回填。依預定容差重現，事後修訂另版，輸入指紋、時間與拒絕理由可追溯。'),
 '23.1':('特徵選擇凍結、時間切分與test用途',['21.2','22.5'],
   '依年度稽核固定上游量測與表示選擇、正則化／校準／更新政策、train／validation／test用途與指標門檻；必要的獨立實際結果副指標須在測試前限定，不用它們事後替換主目標。',
   '2024不重命名乾淨test；不讓上游模型看過test結果，特徵選擇不能用test／未來樣本；同時使用分數與物理量不自動等於洩漏。研究分數的可預測性不等真實疲勞／WPA或收益，2025仍封存。'),
 '23.2':('同表示推論validation與代理量限制',['23.1'],
   '用22統一入口在預定時間資料驗證精簡／保留模型，報預測損失、校準、覆蓋、冷啟動、角色與漂移，與凍結簡單基準同案例比較；分清預測研究Plus代理量與預先限定實際結果的證據。',
   '已用開發／診斷年不稱獨立確認，教師模型與同源量測誤差不視為已消失；沒有實際結果增益不能宣稱換投收益。被換下／缺未來結果仍未知；有必要修改先另版並重凍結，不能看test再挑表示。'),
}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    path,text,begin,end,project,decoder=load_project()
    if project.get('workflow_replan',{}).get('version')==VERSION:
        assert all(s['status'] in ['planned','deferred'] for s in project['slices'] if s['id'].split('.')[0].isdigit() and int(s['id'].split('.')[0])>=21),'Do not overwrite active future work'
        print('Feature review plan already registered; read-only unchanged.');return
    assert project['workflow_replan']['version']==PREVIOUS
    assert len(project['slices'])==134 and sum(s['status']=='done' for s in project['slices'])==106
    assert all(s['status']=='planned' for s in project['slices'] if s['id'] in CHANGES)
    prior=ROOT/'data/research'/PREVIOUS
    frozen=json.loads((prior/'frozen_research_inputs.json').read_text('utf8'))
    frozen.update(json.loads((prior/'manifest.json').read_text('utf8'))['files'])
    frozen[(prior/'manifest.json').relative_to(ROOT).as_posix()]=sha(prior/'manifest.json')
    for name,digest in frozen.items():assert sha(ROOT/name)==digest,name
    segment=text[begin:end]
    for sid,(title,deps,delivery,acceptance) in CHANGES.items():
        match=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment);assert match
        at=segment.rfind('{',0,match.start());old,finish=decoder.raw_decode(segment,at);block=segment[at:finish]
        for key,value in dict(label=f'Slice {sid} · {title}',depends_on=deps,deliverable=delivery,acceptance=acceptance).items():block=change_field(block,key,value,decoder)
        segment=segment[:at]+block+segment[finish:]
    meta=copy.deepcopy(project['workflow_replan'])
    meta.update(version=VERSION,date=DATE,previous_version=PREVIOUS,publisher='backend/scripts/plan_pitcher_feature_review.py',
        next='21.1',planning_only=True,execution_started=False,
        rollback='從未執行的21.1回到特徵血緣／表示精簡檢查；0–20.7全部留版，正式Plus與原19 R0、SP S2／RP S0有限研究候選不改。未證明上游錯誤不全面退版，警示／推薦仍關閉。',
        execution_summary='21.1先查原始／Plus／衍生血緣、代數重複與失敗漏斗；21.2時間與年度稽核後凍結方案；21.3只比摘要／原始／混合表示；21.4固定表示才有限比較規則與一種風險模型；21.6裁決，不跑全組合。',
        feature_review=dict(
            scope='pending21 revised in place; no IDs/status/count changes, no execution',
            representations=['A共同基準＋摘要','B相同共同基準＋原始量測','C相同共同基準＋摘要及原始量測'],
            comparisons='同任務／案例／時間折／模型容量與校準，原完整S2／S0僅凍結參照；先表示、再政策／目標，不全交叉搜尋。',
            rollback_if='經稽核證明上游時點洩漏、量測定義或尺度錯誤，才停止受影響分支並另版修復最早來源；代數冗餘與相關不自動等於錯誤。',
            source_layers=['正式Stuff共同情境與實際Location不同','研究Stuff以Location模型殘差為目標','摘要／原始／Q=觀測-預期與多燈同源','上游時間前推、in-sample reference與教師代理標籤限制'],
            stop='21.2上游不合格則21.3不執行，先另立有界修復；無表示／預警增益可在21.6停止並保留舊研究候選。'))
    for stage in meta['stages']:
        if stage['id']=='21':stage.update(title='特徵表示精簡與有限預警',scope='21.1血緣／重複／漏斗→21.2時間／年度／協定→21.3表示比較→21.4固定表示規則／風險→21.5裁決→21.6保留／停止')
        if stage['id']=='22':stage['scope']='完整模型與特徵血緣→單一入口→逐球一致→未知／年度更新→22.5研究套件'
        if stage['id']=='23':stage['scope']='凍結特徵／上游與test用途→同表示validation→合資格一次test或未執行→分用途發布'
    segment=change_field(segment,'workflow_replan',meta,decoder)
    segment=change_field(segment,'summary','106/134維持，完成至20.7與凍結模型不改；2026-11-25從未執行21.1加入特徵血緣、代數冗餘／同源燈號與摘要／原始／混合表示的有限比較，再固定表示檢查規則與風險目標。22封裝、23驗證、24展示／25收益另線不變；只規劃，警示關閉、2025封存。',decoder)
    segment=change_field(segment,'next_step','下一可執行21.1：先查原始／Plus／衍生特徵血緣、Q與觀測／預期的重複、多燈同源及原失敗漏斗；只診斷，不fit／改門檻。21.2先完成時間／年度稽核與三種表示協定，21.3才精簡比較，21.4固定表示後檢查規則與風險。若確認上游錯誤先另版修復；本輪僅改規劃，不開始實驗。',decoder)
    segment=change_field(segment,'updated_at',DATE,decoder)
    result=change_field(text[:begin]+segment+text[end:],'updated_at',DATE,decoder)
    current=next(p for p in json.loads(result)['projects'] if p['id']==project['id'])
    assert len(current['slices'])==134 and sum(s['status']=='done' for s in current['slices'])==106
    for old in project['slices']:
        now=next(s for s in current['slices'] if s['id']==old['id'])
        assert now['status']==old['status']
        if old['id'] not in CHANGES:assert old==now,old['id']
    assert [p for p in json.loads(text)['projects'] if p['id']!=project['id']]==[p for p in json.loads(result)['projects'] if p['id']!=project['id']]
    seen=set()
    for s in current['slices']:assert s['id'] not in seen and set(s['depends_on'])<=seen,s['id'];seen.add(s['id'])
    OUT.mkdir(parents=True,exist_ok=True)
    save('project_before_plan.json',project);save('project_after_plan.json',current)
    save('plan.json',dict(meta=meta,revised_slices=[s for s in current['slices'] if s['id'] in CHANGES]));save('frozen_inputs.json',frozen)
    save('audit.json',dict(passed=True,date=DATE,planning_only=True,changed_slice_ids=list(CHANGES),tasks_before=134,tasks_after=134,done_before=106,done_after=106,all_statuses_unchanged=True,completed_and_other_slices_unchanged=True,other_projects_unchanged=True,frozen_files_unchanged=len(frozen),new_model_fits=0,test2025_outcomes_examined=False,execution_started=False))
    with path.open('w',encoding='utf8',newline='') as stream:stream.write(result)
    print(f'Planning-only106/134;{len(CHANGES)} pending slice definitions revised;all statuses/models unchanged;21.1 not executed')

if __name__=='__main__':main()
