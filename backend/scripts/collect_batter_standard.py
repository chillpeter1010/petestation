"""Batch official yearByYear/career snapshots for every local batter, no GET I/O."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
from hashlib import sha256
import argparse,json,sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen,Request
import duckdb
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.repositories.pitch_repository import available_db_years,get_season_duckdb_path,resolve_pitch_table
from app.services.batter_standard_service import normalize_person

ROOT=settings.data_dir/'Batter/standard'
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');temporary.replace(path)

def batch(ids,refresh):
    url='https://statsapi.mlb.com/api/v1/people?'+urlencode({'personIds':','.join(map(str,ids)),
        'hydrate':'stats(group=[hitting],type=[yearByYear,career],sportId=1,gameType=R)'})
    key=sha256(url.encode()).hexdigest();pointer=ROOT/'batch_index'/f'{key}.json'
    if pointer.exists() and not refresh:
        source=json.loads(pointer.read_text(encoding='utf-8'));raw=(ROOT/source['path']).read_bytes()
        if sha256(raw).hexdigest()!=source['sha256']:raise ValueError('Standard source hash mismatch')
    else:
        with urlopen(Request(url,headers={'User-Agent':'Petehub official baseball research'}),timeout=18) as response:raw=response.read()
        digest=sha256(raw).hexdigest();path=ROOT/'raw'/f'{digest}.json';path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():path.write_bytes(raw)
        source=dict(url=url,path=path.relative_to(ROOT).as_posix(),sha256=digest,fetched_at=datetime.now(timezone.utc).isoformat(),provider='MLB StatsAPI',game_type='R')
        write(pointer,source)
    people=json.loads(raw)['people'];found={person['id'] for person in people}
    if set(ids)-found:raise ValueError(f'Missing player identities: {sorted(set(ids)-found)}')
    entries={}
    for person in people:
        normalized=normalize_person(person);content=json.dumps(normalized,sort_keys=True,ensure_ascii=False).encode();digest=sha256(content).hexdigest()
        path=ROOT/'players'/f'{digest}.json'
        if not path.exists():write(path,normalized)
        entries[str(person['id'])]=dict(path=path.relative_to(ROOT).as_posix(),sha256=digest,source=source)
    return entries

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--players',type=int,nargs='+');parser.add_argument('--refresh',action='store_true');args=parser.parse_args()
    ids=set(args.players or [])
    if not ids:
        for year in available_db_years(settings.data_dir):
            if not 2021<=year<=2026:continue
            with duckdb.connect(str(get_season_duckdb_path(year,settings.data_dir)),read_only=True) as conn:
                table=resolve_pitch_table({row[0] for row in conn.execute('SHOW TABLES').fetchall()})
                ids.update(int(row[0]) for row in conn.execute(f"SELECT DISTINCT batter FROM {table} WHERE game_type='R' AND batter IS NOT NULL").fetchall())
    ordered=sorted(ids);groups=[ordered[i:i+50] for i in range(0,len(ordered),50)];entries={}
    print(f'Collecting {len(ids)} batters in {len(groups)} official batches',flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(batch,group,args.refresh) for group in groups]
        for future in as_completed(futures):
            entries.update(future.result());print(f'Standard snapshots: {len(entries)}/{len(ids)}',flush=True)
    manifest=dict(schema='batter_standard_sources_v1',players=entries)
    version=sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest();manifest['version']=version
    path=ROOT/'snapshots'/f'{version}.json'
    if not path.exists():write(path,manifest)
    write(ROOT/'current.json',dict(snapshot_path=path.relative_to(ROOT).as_posix(),version=version))
    print(f'Published Standard snapshots for {len(entries)} batters',flush=True)

if __name__=='__main__':main()
