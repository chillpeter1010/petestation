"""Publish completed16.4-7 diagnostic review and its negative promotion decision."""
from pathlib import Path
import json
import re
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import build_decision_formal_evaluation as model
from scripts.export_decision_model_patch import load_project,change_field

ROOT=model.ROOT
OUT=model.OUT
SAMPLE=ROOT/'data/sample/petehub_pitcher_decision_formal_evaluation_v1.json'


def build():
    folds=[model.read(OUT/f'evaluation_{y}.json') for y in [2022,2023,2024]]
    strong_baselines=[]
    for role in ['SP','RP']:
        frame=pd.read_parquet(model.old.pe.OUT/f'scored_2024_{role}.parquet')
        valid=frame[frame.target_observed].copy()
        truth=valid.y_run.to_numpy(int)
        base=valid.hgb_base_run.to_numpy();full=valid.hgb_full_run.to_numpy()
        from sklearn.metrics import roc_auc_score
        delta=model.old.pe.cluster_delta(valid,(truth-full)**2-(truth-base)**2,reps=200,seed=model.SEED)
        strong_baselines.append({'role':role,'n':len(valid),'base_auc':float(roc_auc_score(truth,base)),
            'full_auc':float(roc_auc_score(truth,full)),'base_brier':float(np.mean((truth-base)**2)),
            'full_brier':float(np.mean((truth-full)**2)),'paired_brier_delta':delta,
            'scope':'same known incumbent continuation PA, whole-role population; existing frozen HGB base/full predictions,2024 reused diagnostic'})
    sensitivity=[]
    for fold in folds:
        ledger=pd.read_parquet(OUT/f'evaluation_ledger_{fold["year"]}.parquet')
        for row in fold['policy_values']:
            if row['metric']!='wpa':continue
            fraction=float(ledger.propensity.mean()) if row['policy']=='historical_behavior' else row['policy_change_points']/row['n']
            sensitivity.append({'year':fold['year'],'policy':row['policy'],'changed_fraction':fraction,
                'interpretation':'additive shift in mean replacement-vs-continue value at changed index; exploratory effect-model sensitivity, not a hidden-confounding identification bound',
                'values':[{'replacement_value_shift':shift,'DR_scenario':row['estimates']['DR']+shift*fraction} for shift in [-.01,-.005,.005,.01]]})
    report={'version':OUT.name,'completed_slices':['16.4','16.5','16.6','16.7'],'progress':{'done':56,'total':62},
        'protocol':model.read(OUT/'protocol.json'),'coverage':[model.read(OUT/f'coverage_{y}.json') for y in range(2021,2025)],
        'fits':[model.read(OUT/f'fit_{y}.json') for y in [2022,2023,2024]],'folds':folds,'strong_baseline_comparison':strong_baselines,'replacement_sensitivity':sensitivity,
        'nominal_balance_passed':all(f['formal_nominal_balance_passed'] for f in folds),
        'formal_efficacy_passed':False,'original_policy_status':'not_identified_confirmed_availability_and_multilight_value_support_missing',
        'slice17_entry_allowed':False,'recommendation_allowed':False,'individual_ranking_allowed':False,'test2025_outcomes_examined':False,
        'methodNotes':['研究交付包含正式資格覆核及名義池的單次干預診斷；原15.4確認可用性／多燈價值策略仍缺識別條件。',
            '比較問題為一個共同截點續投或換人，之後沿歷史自然調度到相同半局末；不同於16.3選定投手留局末，也不是照提醒重寫整場路徑。',
            '主要母體固定SP全部及RP局中short_profile，逐截點試驗互相重疊，區間按比賽×離場投手重抽樣。',
            '2021上半年缺WE／RE研究參考，整個窗口在共同訓練中排除；先前可用的原始投球仍可作截點前歷史。2024已重用診斷，2025封存。',
            '共同半局標籤包含零球／IBB及獨立跑者play；三出局殘壘歸零。未完成、時鐘或終點不足仍保留未知。',
            '歷史N固定200上限後轉換，重新擬合並與原尺度Q比較。改善MSE幅度有限，沒有把舊16.3支持數改算成新值。',
            '續投、換投池內及池外機率總和1。候補能力／72小時負荷／休息嚴格在anchor以前，快照欄位附資料年齡。實際熱身／健康仍未知。',
            '風險、球數及LI提醒共用持續性／冷卻規則，門檻用過去calibration90百分位；實際提醒數不同。AUC採相同可觀測原投手PA，PPV須同看負擔，未知後續不算誤報。',
            '主要效益只對先前分格支持、e介於.05與.95、半局觀測機率>=.1且至少2支持人選的固定母體計算。這是受限母體，不能外推全聯盟。',
            'Direct、SNIPS、DR使用同一終點／母體／聯合人選機率／觀測機率。需要一致性、可交換性、足夠支持及MAR；模型擬合與double robustness無法驗證這些假設。',
            '200次群聚區間固定nuisance模型，未納完整重訓誤差、多重比較或不可觀測可用性；Direct區間較窄僅反映固定模型均值。',
            '原始共同殘差平移敏感度保存在folds；另列replacement_value_shift對換投相對價值的偏移情境。這些都不是未觀測混雜的正式識別界。',
            '本輪9個主要年度／角色／情境的平衡覆核未全通過。估計值供診斷，收益晉升及17保留測試資格維持false。']}
    model.old.b.save_json(SAMPLE,report)
    print('16.4-7 evidence published, no promotion',flush=True)


def update():
    path,text,begin,end,project,decoder=load_project();segment=text[begin:end]
    for sid in ['16','16.4','16.5','16.6','16.7']:
        match=re.search(r'"id"\s*:\s*'+re.escape(json.dumps(sid))+r'\s*,',segment)
        start=segment.rfind('{',0,match.start());item,finish=decoder.raw_decode(segment,start);block=segment[start:finish]
        block=change_field(block,'status','done',decoder)
        notes={'16':'16.4–16.7研究交付完成，名義單次干預Direct／SNIPS／DR與資格覆核已做，主要平衡失敗，原確認可用性策略未識別。17進入資格false。',
            '16.4':'四年共同半局標籤、零球／跑者事件盤點、固定200歷史N表示、raw／bounded半局Q前推對照完成；2021H1參考暖機排除。',
            '16.5':'凍結單次干預＋後續歷史行為契約，續投／風險／球數／LI／歷史行為基準，同PA母體風險對照與負擔完整保存。',
            '16.6':'三年前推33個最終模型，重建共同截點換投／池歸屬／條件人選及半局觀測機率，聯合機率和與來源時鐘通過；主要SMD仍未過。',
            '16.7':'同支持母體計算Direct／SNIPS／DR、比賽×投手200次區間、權重上限與價值偏移情境；名義估計為假設依賴診斷，正式效益及17資格未通過。'}
        block=change_field(block,'verification','2026-11-21：'+notes[sid],decoder)
        if 'evidence' in item:block=change_field(block,'evidence',SAMPLE.relative_to(ROOT).as_posix(),decoder)
        else:block=block[:-1].rstrip()+',\n      "evidence": "'+SAMPLE.relative_to(ROOT).as_posix()+'"\n    }'
        segment=segment[:start]+block+segment[finish:]
    for key,value in [('summary','16.4–16.7與16主項研究評估交付56/62。共同終點／有界表示／聯合人選與Direct／SNIPS／DR完成，主要平衡及正式收益未通過，2025封存。'),
        ('next_step','檢視Lab#formal-evaluation的基準、估計差異與失敗門檻。原確認可用性策略仍待資料與研究修訂，17凍結測試尚未具資格，先不開封2025。')]:segment=change_field(segment,key,value,decoder)
    with path.open('w',encoding='utf-8',newline='') as stream:stream.write(text[:begin]+segment+text[end:])
    print('Research work56/62 complete; original efficacy and17 entry false',flush=True)


def docs():
    report=model.read(SAMPLE)
    heading='## 2026-11-21：16.4–16.7正式資格與名義策略診斷完成（最新）'
    path=ROOT/'docs/NEXT_CHAT_HANDOFF.md';text=path.read_text('utf-8')
    if heading not in text:
        section=f'''{heading}

使用者授權完成16.4–16.7。四子項及16主項研究工作結案，進度56/62；formal_efficacy_passed=false、slice17_entry_allowed=false、推薦／個別排名false，17–21仍planned、2025封存，未commit/push。本輪估計版本為名義支持池的單次干預，之後回歷史自然調度到半局末；與原15.4確認熱身／健康／多燈／價值策略不同，原策略仍未識別。不能將研究工作done當作模型／推薦晉升。

`build_decision_formal_evaluation.py`（revision3）與`evaluate_decision_formal.py`，資料`decision_formal_evaluation_v1/`；四年共同anchor重新接actual half endpoint、候選早於anchor的快照與自身RP能力／72h／休息，排除已進場投手。所有半局play納入，三出局殘壘歸零，零球／跑者及未知旗標保存。2021H1缺WE／RE研究參考，從整個共同訓練窗口排除，以免研究參考暖機被學成一般缺失。歷史logN固定cap200、actor／候選N有界，原尺度半局Q作同樣本對照，無2024參數選擇。

33個最終模型：每fold4個role/phase行動HGB、池歸屬HGB、半局觀測HGB（單類回Laplace常數）、conditional softmax choice、raw/bounded各WPA／RE半局Q，共11×3。fit整場80/20、跨界排除、Q fit自然cap100000；choiceL2=.01，所有前處理與晚期cal只過去。初輪candidateN未一致cap與2021參考暖機修訂，source／protocol／試fit分存attempt0_choice_count_scope、attempt1_reference_warmup；回放過寬及類別adapter／初始化競態修訂存在attempt2_replay_width、attempt3_balance_category_adapter。這些不是獨立模型增益證據。

16.5風險沿15.5 full輔助run模型；球數／共同局面LI用過去cal90百分位，三者同持續性／同隊冷卻但實際提醒負擔不同。AUC限同可觀測續投PA，PPV不等於策略合理率。策略是單個index做選擇後沿歷史行為；沒有重寫整場、後續調度不是16.3留局末。主要SP全部及RP局中short_profile；過去cell>=10各action、e∈[.05,.95]、g>=.1、至少2個自身n>=30／開發期selected>=20／joint>=.005人選才進共同支持。每個policy的q為支持池uniform，人選未知可用性是一項尚未驗證假設。

機率(1-e)+e*m*sum(c)+e*(1-m)=1，包括池外殘餘；OPE用actual joint与g，未知標籤無殘差。Direct／SNIPS／DR對續投及風險對歷史教練機制另報，200次game×outgoing-pitcher配對multinomial區間、caps10/20/50與replacement價值±.005／.01偏移。固定nuisance、沒有完整重訓或多重比較保證；原fold共同residual平移與新replacement偏移都不是正式隱藏混雜界。

'''
        for fold in report['folds']:
            row=next(r for r in fold['policy_values'] if r['policy']=='risk' and r['metric']=='wpa')
            section+=f"{fold['year']}共同支持{fold['support_n']}點／風險換投點{row['policy_change_points']}；DR對續投{100*row['estimates']['DR']:.5f}pp、區間{[round(100*v,5) for v in row['intervals95']['DR']]}。名義主要平衡pass={fold['formal_nominal_balance_passed']}。\n\n"
        section+='摘要`petehub_pitcher_decision_formal_evaluation_v1.json`、audit另存；Lab#formal-evaluation，畫面待使用者驗收。重跑依序build freeze→prepare2021..24→train2022..24；evaluate --freeze一次後再分年evaluate；export build→update→docs→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit。凍結版本改動須另版或明確留attempt，不能重跑舊16.3狀態audit覆寫新進度。\n\n'
        index=text.index('## ');path.write_text(text[:index]+section+text[index:],encoding='utf-8')


def manifest():
    sources=[Path(__file__),Path(model.__file__),ROOT/'backend/scripts/evaluate_decision_formal.py',ROOT/'backend/scripts/audit_decision_formal_evaluation.py',ROOT/'backend/tests/test_decision_formal_evaluation.py',SAMPLE]
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name not in ['manifest.json','audit.json'])
    model.save('manifest.json',{'version':OUT.name,'files':{p.relative_to(OUT).as_posix():model.old.b.digest(p) for p in files},
        'sources':{p.relative_to(ROOT).as_posix():model.old.b.digest(p) for p in sources},'progress':'56/62','test2025_outcomes_examined':False})
    print(f'{len(files)} final+retained-attempt artifacts hashed',flush=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['build','update','docs','manifest']);globals()[parser.parse_args().stage]()
