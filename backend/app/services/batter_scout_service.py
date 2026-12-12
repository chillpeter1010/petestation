"""Evidence-bound Chinese scouting over immutable, precomputed PR observations."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path

from app.core.config import settings
from app.services.batter_pr_tag_service import METRICS

VERSION = 'batter_scout_v1'
FACETS = dict(power='棒速與擊球初速', contact='觸球與擊球角度', decision='出棒習慣',
              style='方向與型態', point='擊球點與時機', outcome='對戰表現')
# Twenty-eight basic labels; hand, pitch family and count are context, not labels.
_RULES = [
    ('power','avg_bat_speed','high','高棒速'), ('power','avg_bat_speed','low','棒速偏低'),
    ('power','ev90','high','高擊球初速'), ('power','ev90','low','擊球初速偏低'),
    ('contact','contact_pct','high','高觸球'), ('contact','contact_pct','low','觸球偏少'),
    ('contact','sweet_spot_pct','high','甜蜜擊球角度偏多'), ('contact','sweet_spot_pct','low','甜蜜擊球角度偏少'),
    ('decision','zone_swing_pct','high','好球帶內積極'), ('decision','zone_swing_pct','low','好球帶內出棒偏少'),
    ('decision','chase_pct','high','好球帶外追打偏多'), ('decision','chase_pct','low','好球帶外追打偏少'),
    ('decision','first_pitch_swing_pct','high','首球積極'), ('decision','first_pitch_swing_pct','low','首球觀望'),
    ('style','pull_pct','high','拉打傾向'), ('style','oppo_pct','high','反方向傾向'),
    ('style','air_pct','high','空中球偏多'), ('style','gb_pct','high','滾地球偏多'),
    ('point','centered_pct','high','水平擊球點居中偏多'),
    ('point','lined_up_pct','high','垂直擊球點對準偏多'), ('point','lined_up_pct','low','垂直擊球點對準偏少'),
    ('point','tied_up_pct','high','水平擊球點擠壓偏多'), ('point','flail_pct','high','水平擊球點外側偏多'),
    ('point','early_pct','high','出棒偏早'), ('point','late_pct','high','出棒偏晚'),
    ('outcome','ops','high','情境OPS偏高'), ('outcome','ops','low','情境OPS偏低'),
    ('outcome','bb_pct','high','保送比例偏高'),
]
VOCABULARY = [dict(id=f'{metric}:{level}', facet=facet, metric=metric, level=level, label=label)
              for facet, metric, level, label in _RULES]
SOURCE_LABELS = dict(local_pitch='本地逐球計算', official_competitive_summary='官方競爭揮棒摘要',
                     official_timing_summary='官方擊球點摘要')


def digest(data):
    return sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()).hexdigest()


def valid(cell):
    return bool(cell and cell.get('value') is not None and math.isfinite(cell['value']) and cell.get('n', 0) > 0)


def supported(cell):
    return valid(cell) and cell.get('status') == 'reference' and cell.get('reference_n', 0) >= 30


def enrich_cells(rows, through):
    result = []
    for row in rows:
        definition = METRICS[row['metric']]
        source = row['source']
        # Official summaries do not supply the same event cutoff as local pitches.
        result.append({**row, 'id': f"{row['context']}:{row['metric']}",
                       'label': definition['label'], 'unit': definition['unit'],
                       'kind': definition['kind'], 'direction': definition['direction'],
                       'pr_note': definition['pr_note'],
                       'source_label': SOURCE_LABELS.get(source, source),
                       'source_through': through if source == 'local_pitch' else None,
                       'provisional': not supported(row)})
    return result


def select_tags(cells, context, limit=6):
    by = {c['metric']: c for c in cells if c['context'] == context}
    candidates = []
    for rule in VOCABULARY:
        c = by.get(rule['metric'])
        if not valid(c) or c.get('pr') is None:
            continue
        if not (c['pr'] >= 80 if rule['level'] == 'high' else c['pr'] <= 20):
            continue
        related = {'avg_bat_speed': ['ev90'], 'ev90': ['avg_bat_speed'],
                   'contact_pct': ['whiff_pct', 'k_pct'],
                   'pull_pct': ['pull_air_pct', 'oppo_pct'], 'ops': ['obp', 'slg']}.get(rule['metric'], [])
        evidence = [c] + [by[k] for k in related if valid(by.get(k))]
        candidates.append({**rule, 'context': context, 'pr': c['pr'], 'provisional': not supported(c),
                           'evidence_ids': [x['id'] for x in evidence]})
    candidates.sort(key=lambda t: (t['provisional'], -abs(t['pr']-50), t['id']))
    # Weak observations do not displace adequately supported observations.
    eligible = [t for t in candidates if not t['provisional']] or candidates[:2]
    selected, counts = [], {}
    for tag in eligible:
        cap = 1 if tag['facet'] == 'power' else 2
        if counts.get(tag['facet'], 0) >= cap:
            continue
        selected.append(tag)
        counts[tag['facet']] = counts.get(tag['facet'], 0)+1
        if len(selected) == limit:
            break
    return selected


def describe(cell):
    value = cell['value']
    unit = cell['unit']
    display = f'{value:.3f}' if unit == 'rate' else f'{value:.1f}'
    if unit == '%': display += '%'
    elif unit == 'mph': display += ' mph'
    elif unit == 'deg': display += '°'
    pr = f"PR{cell['pr']:.1f}" if cell.get('pr') is not None else 'PR未提供'
    note = '；小樣本／參考支持有限' if cell['provisional'] else ''
    return f"{cell['label']} {display}（{pr}，支持 n={cell['n']}{note}）"


def paragraphs(cells, context):
    lookup = {c['id']: c for c in cells}
    def claim(keys, prefix='', suffix='。'):
        chosen = [lookup[f'{ctx}:{metric}'] for ctx, metric in keys
                  if valid(lookup.get(f'{ctx}:{metric}'))]
        if not chosen: return None
        return dict(text=prefix+'；'.join(describe(c) for c in chosen)+suffix,
                    evidence_ids=[c['id'] for c in chosen], kind='observation')
    def own(metrics, prefix='', suffix='。'):
        return claim([(context, m) for m in metrics], prefix, suffix)
    profile = [own(['avg_bat_speed','ev90'], '棒速與擊球初速：'),
               own(['contact_pct','sweet_spot_pct'], '觸球與擊球角度：'),
               own(['pull_pct','air_pct'], '方向與型態：')]
    speed, angle = lookup.get(f'{context}:avg_bat_speed'), lookup.get(f'{context}:sweet_spot_pct')
    if supported(speed) and supported(angle) and speed.get('pr',0) >= 80 and angle.get('pr',100) <= 20:
        profile.insert(0,dict(text='棒速較快，但甜蜜擊球角度比例偏少；這兩項特徵並存，不能只由棒速推論擊球結果。',
                              evidence_ids=[speed['id'],angle['id']],kind='observation'))
    habits = [own(['zone_swing_pct','chase_pct'], '好球帶內外的出棒分布：'),
              own(['first_pitch_swing_pct'], '首球習慣：')]
    if context == 'All_all':
        before, after = lookup.get('All_all_pre2:oppo_pct'), lookup.get('All_all_two:oppo_pct')
        if valid(before) and valid(after):
            habits.append(dict(text=f"兩好球前反方向比例 {before['value']:.1f}%（n={before['n']}），"
                               f"兩好球後 {after['value']:.1f}%（n={after['n']}）；這是方向觀察，不能直接推論刻意破壞或跟球。",
                               evidence_ids=[before['id'],after['id']], kind='observation'))
    hand, family = ('All','all') if context.endswith(('_pre2','_two')) else context.split('_',1)
    matchup = []
    if hand == 'All' and not context.endswith(('_pre2','_two')):
        for h, label in [('L','左投'),('R','右投')]:
            matchup.append(claim([(f'{h}_{family}','ops')], f'面對{label}：'))
    if context == 'All_all':
        for f, label in [('fastball','速球系'),('breaking','變化球系'),('offspeed','變速系')]:
            matchup.append(claim([(f'All_{f}','ops')], f'{label}終結打席：'))
    else:
        matchup.append(own(['ops'], '本情境終結打席：'))
        matchup.append(own(['centered_pct','lined_up_pct','on_time_pct'], '擊球點與時機：'))
    sections = []
    for title, sentences in [('球員類型',profile),('攻擊習慣',habits),('對戰差異與待複查方向',matchup)]:
        sentences = [s for s in sentences if s]
        sections.append(dict(title=title, sentences=sentences,
                             empty_reason=None if sentences else '這個情境沒有足夠的可用觀察，未補寫結論。'))
    return sections


def player_report(identity, rows, contexts, through):
    cells = enrich_cells(rows, through)
    reports = {c['context']: dict(tags=select_tags(cells,c['context']),
                                 paragraphs=paragraphs(cells,c['context'])) for c in contexts}
    return dict(player_id=identity['player_id'], name=identity['name'], teams=identity.get('teams',[]),
                pa=identity.get('pa'), bbe=identity.get('bbe'), cells=cells, reports=reports)


def _directory(year, root=None):
    path = Path(root or settings.data_dir)/'research'/VERSION/str(year)/'current.json'
    if not path.exists(): raise FileNotFoundError('該年度中文情蒐尚未建立，請先執行離線匯出。')
    pointer = json.loads(path.read_text(encoding='utf-8'))
    run = pointer['run_id']
    if len(run) != 64 or any(c not in '0123456789abcdef' for c in run):
        raise ValueError('情蒐版本識別不符。')
    return path.parent/'runs'/run, pointer


@lru_cache(maxsize=24)
def _read(path, mtime, size, expected):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if digest(data) != expected: raise ValueError('情蒐快照完整性檢查失敗。')
    return data


def read_scout(year=2026, player_id=None, root=None):
    directory, pointer = _directory(year,root)
    meta_path = directory/'index.json'
    stat = meta_path.stat()
    meta = _read(str(meta_path),stat.st_mtime_ns,stat.st_size,pointer['index_sha256'])
    if meta['version'] != VERSION or meta['year'] != year or meta['run_id'] != pointer['run_id']:
        raise ValueError('情蒐年度或快照不符。')
    if player_id is None:
        return {k:v for k,v in meta.items() if k != 'player_hashes'}
    key = str(player_id)
    expected = meta['player_hashes'].get(key)
    if expected is None: raise KeyError('該快照沒有這位打者。')
    path = directory/f'{int(player_id)}.json'
    stat = path.stat()
    data = _read(str(path),stat.st_mtime_ns,stat.st_size,expected)
    if data['player_id'] != player_id or data['run_id'] != meta['run_id']:
        raise ValueError('情蒐球員身分或版本不符。')
    return data
