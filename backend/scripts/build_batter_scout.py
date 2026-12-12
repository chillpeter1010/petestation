"""Export A1-A3 scouting snapshots; GET requests never build or rank data."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
import pandas as pd
from app.core.config import settings
from app.services.batter_scout_service import VERSION,FACETS,VOCABULARY,digest,player_report

SOURCE_RUN = '5cada92a1a3404b1d690e5008ee42c4ac70225de2174fca2e21f88368640bb25'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf-8')


def build():
    root = Path(settings.data_dir)
    source = root/'research/batter_pr_tags_v1/2026/runs'/SOURCE_RUN
    manifest = json.loads((source/'manifest.json').read_text(encoding='utf-8'))
    for name in ['league_pr.csv','protocol.json']:
        if sha(source/name) != manifest['files'][name]: raise ValueError(f'Source hash mismatch: {name}')
    protocol = json.loads((source/'protocol.json').read_text(encoding='utf-8'))
    identities_path = root/'research/batter_core_gmm_v1/2026/runs'/protocol['source_run']/'inputs.json'
    if sha(identities_path) not in protocol['source_sha256'].values():
        raise ValueError('Identity source differs from frozen PR inputs')
    identities = json.loads(identities_path.read_text(encoding='utf-8'))
    fingerprints = dict(source_run=SOURCE_RUN, source_manifest=sha(source/'manifest.json'),
                        service=sha(ROOT/'backend/app/services/batter_scout_service.py'), builder=sha(Path(__file__)),
                        identities=sha(identities_path))
    run = digest(fingerprints)
    out = root/'research'/VERSION/'2026/runs'/run
    out.mkdir(parents=True,exist_ok=True)
    frame = pd.read_csv(source/'league_pr.csv',float_precision='round_trip')
    if frame.duplicated(['player_id','context','metric']).any(): raise ValueError('Duplicate evidence cell')
    groups = dict(tuple(frame.groupby('player_id')))
    if set(groups) != {p['player_id'] for p in identities}: raise ValueError('Roster mismatch')
    hashes, roster, examples = {}, [], []
    through = '2026-09-27'
    for identity in identities:
        pid = identity['player_id']
        rows = json.loads(groups[pid].to_json(orient='records',double_precision=15))
        # Keep round-trip PR boundaries, including exact ties, instead of decimal JSON re-rounding.
        for row, original in zip(rows,groups[pid].to_dict('records')):
            for key in ['value','pr','coverage']:
                row[key] = None if pd.isna(original[key]) else float(original[key])
        data = dict(version=VERSION,run_id=run,year=2026,source_run=SOURCE_RUN,
                    **player_report(identity,rows,protocol['contexts'],through))
        write(out/f'{pid}.json',data)
        hashes[str(pid)] = digest(data)
        roster.append({k:data[k] for k in ['player_id','name','teams','pa','bbe']})
        if pid in [680779,571448]: examples.append(data)
    index = dict(version=VERSION,run_id=run,year=2026,source_run=SOURCE_RUN,data_through=through,
                 roster=sorted(roster,key=lambda r:(r['name'],r['player_id'])),
                 facets=FACETS,vocabulary=VOCABULARY,contexts=protocol['contexts'],
                 player_hashes=hashes,source_fingerprints=fingerprints,
                 warnings=['本地逐球截至2026-09-27；官方棒速／擊球點摘要未提供相同截止日，來源分開顯示。',
                           '聯盟PR按固定年度×情境×指標、支持量至少20建立；搜尋／選人不改母體。',
                           '傾向PR高只表示較常出現，不表示較好；小樣本／小參考群體另標示。',
                           '球種及球數成績以打席終結球分類；不是單球效果或最佳配球。',
                           '標籤未湊滿四項時保留較少項；原值、缺值與反證仍可查看。',
                           '擊球點是官方摘要比例，不能當逐球位置；本頁不提供虛構影片連結。'])
    write(out/'index.json',index)
    # Preserve source and code identity alongside immutable derived observations.
    write(out/'manifest.json',dict(run_id=run,index_sha256=digest(index),player_hashes=hashes))
    pointer = out.parent.parent/'current.json'
    temp = pointer.with_suffix('.tmp')
    write(temp,dict(run_id=run,index_sha256=digest(index)))
    temp.replace(pointer)
    sample = dict(version=VERSION,run_id=run,source_run=SOURCE_RUN,players=len(roster),labels=len(VOCABULARY),
                  examples=[dict(player_id=p['player_id'],name=p['name'],report=p['reports']['All_all']) for p in examples])
    write(root/'sample/petehub_batter_scout_a1_a3_v1.json',sample)
    print(json.dumps(dict(run_id=run,players=len(roster),labels=len(VOCABULARY)),ensure_ascii=True))


if __name__ == '__main__': build()
