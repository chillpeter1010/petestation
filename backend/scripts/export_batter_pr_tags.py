"""Readable Chinese evidence report for the two PR-tag examples; no UI automation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from app.core.config import settings
from app.services.batter_pr_tag_service import METRICS,TIMING,percentiles

FAMILY={'fastball':'速球系','breaking':'變化球系','offspeed':'變速系'}
HAND={'R':'右投','L':'左投'}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def band(c):
    if c is None or c['pr'] is None:return '未知'
    p=c['pr'];kind=METRICS[c['metric']]['kind']
    i=0 if p>=80 else 1 if p>=60 else 2 if p>=40 else 3 if p>20 else 4
    return (['較多','略多','中段','略少','較少'] if kind=='tendency' else ['高','中高','中等','中低','低'])[i]


def pr_text(pr):return str(int(np.floor(pr+.5)))


def format_cell(c):
    if c is None or c['value'] is None or c['pr'] is None:return '—'
    definition=METRICS[c['metric']];v=c['value'];unit=definition['unit']
    value=f'{v:.3f}' if unit=='rate' else f'{v:.1f}'+('%' if unit=='%' else ' mph' if unit=='mph' else '°')
    return f"{value}／PR{pr_text(c['pr'])}（{band(c)}）／n={c['n']}"+('（小樣本觀察）' if c['status']!='reference' else '')


def export(run):
    if len(run)!=64 or any(c not in '0123456789abcdef' for c in run):raise ValueError('Invalid run identity')
    out=Path(settings.data_dir)/'research/batter_pr_tags_v1/2026/runs'/run
    data=json.loads((out/'examples.json').read_text(encoding='utf-8'));protocol=data['protocol']
    for f,h in protocol['source_sha256'].items():assert sha(Path(f))==h,'Source changed'
    allcells=pd.read_csv(out/'league_pr.csv',float_precision='round_trip');counts=pd.read_csv(out/'context_counts.csv',float_precision='round_trip')
    assert not allcells.duplicated(['player_id','context','metric']).any()
    assert allcells.pr.dropna().between(0,100).all()
    # Independently check shared tie ranks on every fixed reference, not only examples.
    checked=0
    for (_,key),g in allcells.groupby(['context','metric']):
        ref=g[g.reference_member]
        if ref.empty:continue
        ranks=(ref.value.rank(method='average')-1)/(len(ref)-1)*100 if len(ref)>1 else pd.Series(50.,index=ref.index)
        if METRICS[key]['direction']=='lower':ranks=100-ranks
        assert np.allclose(ranks,ref.pr,atol=1e-8)
        assert (g.reference_n==len(ref)).all();checked+=len(ref)
    contexts={c['context']:c for c in protocol['contexts']}
    examples=list(data['examples'].values())
    for ex in examples:
        for c in ex['cells']:c['pr_band']=band(c)
    lookups=[{(c['context'],c['metric']):c for c in ex['cells']} for ex in examples]
    overview=['avg_bat_speed','avg_ev','ev90','max_ev','hard_hit_pct','barrel_pct','contact_pct','k_pct','sweet_spot_pct','avg_la',
        'centered_pct','lined_up_pct','on_time_pct','zone_swing_pct','chase_pct','first_pitch_swing_pct',
        'gb_pct','fb_pct','ld_pct','pu_pct','air_pct','pull_pct','straight_pct','oppo_pct','pull_air_pct','avg','obp','slg','ops','iso','bb_pct']
    lines=['# 中文聯盟PR標籤試作：Henry Davis／Nolan Arenado','',
        '本版為描述性規則標籤，沒有重新分群或能力總分。以下PR為本站依聯盟同情境計算，並非直接取得的Savant官方PR。','',
        f"2026例行賽本地資料截至{data['audit']['through']}，共{data['audit']['players']}位打者、{data['audit']['pitches']:,}球。棒速及擊球點沿原官方摘要來源；來源時間不等同本地截止日。",'',
        '## PR與標籤如何看','',
        '- 每項以相同年度、投手左右手、球種家族／好球數情境的打者比較；該欄支持量至少20者作固定母體。每位打者等權，搜尋或挑選範例不重算母體。',
        '- 一般表現PR高表示較高；三振率／揮空率反轉，PR高代表較少。傾向PR高只代表較常出現，不使用能力好壞色階；擊球角度的平均仰角也是傾向，甜蜜角度比例另列。',
        '- 候選標籤先用未四捨五入PR>=80或<=20；中段保留原值與PR，不為了填滿而命名類型。門檻是起始規則，不是驗證過的能力等級。',
        '- 每項另顯示五段：PR80以上高、60–80中高、40–60中等、20–40中低、20以下低；傾向改寫較多／略多／中段／略少／較少。精確邊界依未四捨五入PR：80、60、40歸上一段，20歸最低段。',
        '- 少於20仍列原值及對固定母體的觀察PR，但不進母體，標明小樣本；母體少於30人的候選標籤也標為暫定。無有效分母／來源缺值則為—，不補零。',
        '- n是可用支持量，可能與實際比例分母不同：方向及型態比例以全部BBE為分母，另保留已分類支持量。每格完整母體人數／分母／來源可查例子JSON及聯盟CSV。',
        '- 擊球點是Savant的球棒／球相對位置分類，不是進壘位置、落點或推定逐球標籤。九分類仍保留水平、垂直、時機三個面向。',
        '- 球種家族／好球數的AVG、OPS等成績，按打席終結那球分類，不能解讀成打席所有來球的獨立效果。左右投的PR各與同樣面對該手投手的打者相比。',
        '- 無官方拆分棒速時維持缺值；不混用本地追蹤棒速冒充官方競爭棒速。兩好球拆分也沒有把官方整季擊球點摘要展成逐球。',
        '- 本輪不產生腳程、防守、腰帶／內外角位置敘述、連續球序判斷或投手應戰建議。','',
        '## 整季對照','', '| 指標 | PR性質 | Henry Davis：原值／PR／支持量 | Nolan Arenado：原值／PR／支持量 |','| --- | --- | --- | --- |']
    for key in overview:
        note='傾向：高代表較多' if METRICS[key]['kind']=='tendency' else '表現：低原值較佳' if METRICS[key]['direction']=='lower' else '表現：高原值'
        lines.append(f"| {METRICS[key]['label']} | {note} | {format_cell(lookups[0].get(('All_all',key)))} | {format_cell(lookups[1].get(('All_all',key)))} |")
    narratives={};primary=['avg_bat_speed','ev90','contact_pct','sweet_spot_pct','centered_pct','lined_up_pct','zone_swing_pct','chase_pct','first_pitch_swing_pct','pull_pct','pull_air_pct']
    for ex,lookup in zip(examples,lookups):
        pid=ex['player_id'];name=ex['name'];base=counts[(counts.context=='All_all')&(counts.player_id==pid)].iloc[0]
        tags=[t for t in ex['tags'] if t['context']=='All_all' and t['metric'] in primary and not t['provisional']]
        summary='；'.join(f"{t['label']}（PR{pr_text(t['pr'])}，n={t['n']}）" for t in sorted(tags,key=lambda t:primary.index(t['metric']))) or '目前沒有超過候選門檻的主要特徵，保留各欄PR觀察。'
        narratives[str(pid)]=dict(name=name,overall_summary=summary)
        lines += ['',f'## {name}','',f"{int(base.pa)} PA、{int(base.bbe)}顆BBE；{summary}",'',
            '### 面對左右投表現','', '| 指標 | 面對右投 | 面對左投 |','| --- | --- | --- |']
        for key in ['avg','obp','slg','ops','iso','contact_pct','k_pct','chase_pct','ev90','sweet_spot_pct']:
            lines.append(f"| {METRICS[key]['label']} | {format_cell(lookup.get(('R_all',key)))} | {format_cell(lookup.get(('L_all',key)))} |")
        lines += ['','### 球種家族的擊球點與時機','','| 指標 | 速球系 | 變化球系 | 變速系 |','| --- | --- | --- | --- |']
        for key in TIMING:
            lines.append('| '+METRICS[key]['label']+' | '+' | '.join(format_cell(lookup.get(('All_'+f,key))) for f in FAMILY)+' |')
        lines += ['','### 左右投×球種家族擊球點','','| 條件 | 水平居中 | 垂直對準 | 出棒準時 |','| --- | --- | --- | --- |']
        for hand in HAND:
            for family in FAMILY:
                ctx=hand+'_'+family
                lines.append('| '+HAND[hand]+'・'+FAMILY[family]+' | '+' | '.join(format_cell(lookup.get((ctx,key))) for key in ['centered_pct','lined_up_pct','on_time_pct'])+' |')
        lines += ['','完整的左右投×家族九分類已列於各球員CSV；此處只摘要三個居中／對準／準時指標。','',
            '### 兩好球前後的觀察','','| 指標 | 兩好球前 | 兩好球後 |','| --- | --- | --- |']
        for key in ['contact_pct','foul_continue_pct','swing_pct','chase_pct','pull_pct','oppo_pct','air_pct']:
            lines.append('| '+METRICS[key]['label']+' | '+' | '.join(format_cell(lookup.get(('All_all_'+ctx,key))) for ctx in ['pre2','two'])+' |')
        lines += ['','界外延續＝非觸擊、非終結打席的界外球／揮棒；可描述纏鬥現象，不能單憑此指標斷言球棒控制能力。','',
            '### 各情境主要候選標籤（不含中段或不足支持）','']
        narrative_contexts={}
        for ctx in ['R_all','L_all',*[h+'_'+f for h in ['All','R','L'] for f in FAMILY]]:
            wanted=['ops','contact_pct','zone_swing_pct','chase_pct','centered_pct','lined_up_pct','on_time_pct','tied_up_pct','flail_pct','over_pct','under_pct']
            found=[t for t in ex['tags'] if t['context']==ctx and t['metric'] in wanted and not t['provisional']]
            text='；'.join(f"{t['label']}（PR{pr_text(t['pr'])}，n={t['n']}）" for t in sorted(found,key=lambda t:wanted.index(t['metric']))) or '無超過本版候選門檻的主要特徵。'
            lines.append('- '+contexts[ctx]['label']+'：'+text)
            narrative_contexts[ctx]=text
        narratives[str(pid)]['context_summaries']=narrative_contexts
        frame=allcells[allcells.player_id==pid].copy()
        frame.insert(0,'指標中文',frame.metric.map(lambda k:METRICS[k]['label']))
        frame.insert(1,'條件中文',frame.context.map(lambda k:contexts[k]['label']))
        frame.insert(2,'PR解讀',frame.metric.map(lambda k:METRICS[k]['pr_note']))
        frame.insert(3,'PR分段',[band(c) for c in ex['cells']])
        frame.to_csv(out/f'{pid}_pr_zh.csv',index=False,encoding='utf-8-sig')
    lines += ['','## 資料缺值與口徑','',
        'wOBA在部分情境缺少完整來源貢獻或分母，本版不自行補權重；原資料與缺值仍保留於CSV／JSON，摘要採可完整計算的AVG、OBP、SLG、OPS等。',
        '速球系＝FF/SI/FC；變化球系＝SL/ST/CU/KC/SV；變速系＝CH/FS/FO。其他或未知球種保留於整季／左右投合計，不強塞進三家族。',
        f"本地共有{data['audit']['unknown_or_other_family']:,}球屬其他或未知家族。三家族不是所有來球的完整分割。",'',
        f'凍結run：`{run}`。沒有網站/API更新、分群模型訓練或人工畫面驗收。']
    (out/'comparison_zh.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    summary=dict(version=data['version'],run_id=run,directory=str(out.relative_to(Path(settings.data_dir).parent)),
        audit={**data['audit'],'reference_rank_rows_verified':checked},narratives=narratives,examples=data['examples'],
        report=str((out/'comparison_zh.md').relative_to(Path(settings.data_dir).parent)))
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    (Path(settings.data_dir)/'sample/petehub_batter_pr_tags_2026_v1.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    files={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='manifest.json'}
    (out/'manifest.json').write_text(json.dumps(dict(run_id=run,files=files,export_code_sha256=sha(Path(__file__))),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(out/'comparison_zh.md'),reference_rank_rows_verified=checked,narratives=narratives),ensure_ascii=True),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);a=p.parse_args();export(a.run)
