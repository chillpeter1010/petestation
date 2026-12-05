"""Official MLB regular-season Standard table, read from local snapshots only."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
from copy import deepcopy

from app.core.config import settings

COUNTS={'G':'gamesPlayed','PA':'plateAppearances','AB':'atBats','R':'runs','H':'hits','2B':'doubles','3B':'triples',
        'HR':'homeRuns','RBI':'rbi','BB':'baseOnBalls','SO':'strikeOuts','SB':'stolenBases','CS':'caughtStealing',
        'HBP':'hitByPitch','SF':'sacFlies','SH':'sacBunts','TB':'totalBases'}
RATES={'AVG':'avg','OBP':'obp','SLG':'slg','OPS':'ops'}


def stat_row(stat):
    return {**{key:stat.get(field) for key,field in COUNTS.items()},
            **{key:stat.get(field) for key,field in RATES.items()}}


def sum_rows(rows):
    # Missing source counts stay missing instead of being silently replaced by 0.
    result={key:sum(row[key] for row in rows) if rows and all(row.get(key) is not None for row in rows) else None for key in COUNTS}
    def divide(numerator,denominator):
        return str((Decimal(numerator)/Decimal(denominator)).quantize(Decimal('.001'),rounding=ROUND_HALF_UP)) if numerator is not None and denominator else None
    result['AVG']=divide(result['H'],result['AB'])
    result['SLG']=divide(result['TB'],result['AB'])
    obp_keys=['H','BB','HBP','AB','SF']
    result['OBP']=divide(result['H']+result['BB']+result['HBP'],result['AB']+result['BB']+result['HBP']+result['SF']) if all(result[k] is not None for k in obp_keys) else None
    if result['OBP'] is not None and result['SLG'] is not None:
        # Add the unrounded rates, not the rounded strings.
        denom=result['AB']+result['BB']+result['HBP']+result['SF']
        result['OPS']=str((Decimal(result['H']+result['BB']+result['HBP'])/Decimal(denom)+Decimal(result['TB'])/Decimal(result['AB'])).quantize(Decimal('.001'),rounding=ROUND_HALF_UP)) if denom and result['AB'] else None
    else:result['OPS']=None
    return result


def normalize_person(person):
    groups={group['type']['displayName']:group.get('splits',[]) for group in person.get('stats',[]) if group.get('group',{}).get('displayName')=='hitting'}
    seasons={}
    for split in groups.get('yearByYear',[]):
        if split.get('sport',{}).get('id',1)!=1:continue
        seasons.setdefault(int(split['season']),[]).append(split)
    rows=[]
    for year,splits in sorted(seasons.items()):
        overall=next((split for split in splits if split.get('numTeams',1)>1 or not split.get('team')),None)
        if overall or len(splits)==1:
            split=overall or splits[0];row=stat_row(split['stat'])
        else:row=sum_rows([stat_row(split['stat']) for split in splits])
        rows.append(dict(year=year,teams='／'.join(dict.fromkeys(split.get('team',{}).get('name','TOT') for split in splits)),**row))
    career=groups.get('career',[])
    return dict(player_id=person['id'],name=person.get('fullName',''),rows=rows,
                career=stat_row(career[0]['stat']) if len(career)==1 else None)


@lru_cache(maxsize=128)
def _read_json(path,modified,size):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _read(path):
    stat=path.stat()
    return _read_json(str(path),stat.st_mtime_ns,stat.st_size)


def get_batter_standard(player_id,through_year):
    root=settings.data_dir/'Batter/standard';pointer=root/'current.json'
    if not pointer.exists():
        return dict(schema='batter_standard_v1',player_id=player_id,through_year=through_year,rows=[],total=None,state='unavailable',source=None)
    index=_read(root/_read(pointer)['snapshot_path']);entry=index['players'].get(str(player_id))
    if not entry:
        return dict(schema='batter_standard_v1',player_id=player_id,through_year=through_year,rows=[],total=None,state='unavailable',source=None)
    person=_read(root/entry['path']);rows=[row for row in person['rows'] if row['year']<=through_year]
    use_career=bool(person['rows']) and max(row['year'] for row in person['rows'])<=through_year and person['career'] is not None
    total=person['career'] if use_career else sum_rows(rows) if rows else None
    return deepcopy(dict(schema='batter_standard_v1',player_id=player_id,through_year=through_year,rows=rows,total=total,
                seasons=len(rows),total_method='official_career' if use_career else 'sum_count_fields_through_selected_year',
                state='available',source=entry['source'],
                version=sha256(f"{entry['sha256']}:{through_year}".encode()).hexdigest()))
