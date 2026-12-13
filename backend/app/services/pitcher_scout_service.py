"""Transparent season and recent-form pitcher profiles with observed pitch evidence."""

from datetime import date
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from app.core.config import settings
from app.services.batter_pr_tag_service import percentiles
from app.services.batter_report_service import period_bounds
from app.services.pitcher_scout_source import MEAN_FIELDS, RATE_FIELDS, appearance_rows, evidence_rows, source_stamp

VERSION = 'pitcher-scout-v1'
PITCH_NAMES = {'FF': '四縫線', 'SI': '伸卡', 'FC': '卡特', 'FT': '二縫線', 'FA': '速球', 'SL': '滑球',
               'ST': '橫掃球', 'SV': '滑曲球', 'CU': '曲球', 'KC': '彈指曲球', 'CS': '慢曲球',
               'CH': '變速球', 'FS': '指叉球', 'FO': '叉球', 'UN': '未分類'}
FAMILIES = {
    '速球系': ('FF', 'SI', 'FC', 'FT', 'FA'), '變化球系': ('SL', 'ST', 'SV', 'CU', 'KC', 'CS'),
    '變速系': ('CH', 'FS', 'FO', 'SC'),
}
LABELS = {
    'velo': ('均速', 'mph', 35, 1.0), 'hb': ('水平位移', 'in', 35, 1.5),
    'ivb': ('誘導垂直位移', 'in', 35, 1.5), 'extension': ('延伸', 'ft', 60, .2),
    'arm': ('出手角', '°', 60, 3), 'whiff': ('揮空率', '%', 35, 6),
    'chase': ('追打率', '%', 50, 6), 'ground': ('滾地球率', '%', 30, 8),
    'hard': ('強勁擊球率', '%', 30, 8), 'high': ('高位置比例', '%', 40, 8),
    'low': ('低位置比例', '%', 40, 8), 'edge': ('左右邊緣比例', '%', 60, 8),
    'heart': ('紅中比例', '%', 60, 4),
}
SUM_COLUMNS = ['pitches', *(f'{key}_{suffix}' for key in (*MEAN_FIELDS, *RATE_FIELDS) for suffix in ('sum', 'n'))]


def _measure(row, metric):
    n = int(row[f'{metric}_n'])
    return {'value': float(row[f'{metric}_sum'] / n) if n else None, 'n': n}


@lru_cache(maxsize=4)
def _populations(year, through, stamp):
    rows = appearance_rows(year, through, stamp)
    groups = ['pitcher', 'role', 'hand']
    roles = rows.groupby(groups, observed=True)[SUM_COLUMNS].sum()
    shapes = rows.groupby([*groups, 'pitch_type'], observed=True)[SUM_COLUMNS].sum()
    return roles, shapes


def _pr(rows, row, metric, *, absolute=False, direction='higher'):
    sample = _measure(row, metric)
    minimum = LABELS[metric][2]
    denominator = rows[f'{metric}_n']
    pool = rows.loc[denominator.ge(minimum) & rows.pitches.ge(35)]
    if sample['n'] < minimum or len(pool) < 20:
        return {**sample, 'pr': None, 'reference_n': len(pool)}
    values = pool[f'{metric}_sum'] / pool[f'{metric}_n']
    current = sample['value']
    rank = percentiles([abs(current) if absolute else current], values.abs() if absolute else values, direction)[0]
    return {**sample, 'pr': float(rank), 'reference_n': len(pool)}


def _season_tags(player, total, ranked_role, ranked_shape, role, hand):
    tags = []
    arsenal = player.groupby('pitch_type')[SUM_COLUMNS].sum().sort_values('pitches', ascending=False, kind='stable')
    usable = arsenal.drop(index=['UN', 'PO'], errors='ignore')
    for code, values in arsenal.iterrows():
        yield_row = {'pitch_type': code, 'label': PITCH_NAMES.get(code, code), 'n': int(values.pitches),
                     'usage': 100 * values.pitches / total.pitches}
        for key in ('velo', 'hb', 'ivb', 'whiff'):
            yield_row[key] = _measure(values, key)
        yield_row['shape_pr'] = {}
        if values.pitches >= 35 and code not in ('UN', 'PO'):
            ref = ranked_shape.loc[(ranked_shape.role == role) & (ranked_shape.hand == hand) & (ranked_shape.pitch_type == code)]
            for key in ('velo', 'hb', 'ivb'):
                yield_row['shape_pr'][key] = _pr(ref, values, key, absolute=key == 'hb')
        tags.append(yield_row)

    features = []
    if total.pitches >= 100 and not usable.empty:
        code = usable.index[0]
        share = 100 * usable.iloc[0].pitches / total.pitches
        top_two = 100 * usable.head(2).pitches.sum() / total.pitches
        if share >= 55:
            features.append(_tag('球種組合', f'{PITCH_NAMES.get(code, code)}主導', share, '%', int(total.pitches)))
        elif top_two >= 80 and len(usable) >= 2:
            features.append(_tag('球種組合', '雙球種集中', top_two, '%', int(total.pitches)))
        elif (usable.pitches >= .12 * total.pitches).sum() >= 4:
            features.append(_tag('球種組合', '多球種分散', top_two, '%', int(total.pitches)))

        role_ref = ranked_role.loc[(ranked_role.role == role) & (ranked_role.hand == hand) & (ranked_role.pitches >= 100)]
        for group, key, top, bottom, direction in (
            ('出手與球路', 'arm', '高出手角', '低出手角', 'higher'),
            ('出手與球路', 'extension', '延伸長', '延伸短', 'higher'),
            ('進壘分布', 'high', '進壘偏高', None, 'higher'), ('進壘分布', 'low', '進壘偏低', None, 'higher'),
            ('進壘分布', 'edge', '左右邊緣偏多', None, 'higher'), ('進壘分布', 'heart', '紅中偏多', None, 'higher'),
            ('壓制效果', 'whiff', '揮空多', '揮空少', 'higher'), ('壓制效果', 'chase', '追打多', '追打少', 'higher'),
            ('壓制效果', 'ground', '滾地球多', '滾地球少', 'higher'),
            ('壓制效果', 'hard', '強勁擊球少', '強勁擊球多', 'lower'),
        ):
            metric = _pr(role_ref, total, key, direction=direction)
            rank = metric['pr']
            label = top if rank is not None and rank >= 80 else bottom if rank is not None and rank <= 20 else None
            if label:
                features.append(_tag(group, label, metric['value'], LABELS[key][1], metric['n'], rank, metric['reference_n']))
        for pitch in tags[:3]:
            for key, label in (('velo', '球速快'), ('hb', '橫移大'), ('ivb', '誘導垂直位移高')):
                metric = pitch['shape_pr'].get(key, {})
                if metric.get('pr') is not None and metric['pr'] >= 80:
                    features.append(_tag('出手與球路', f"{pitch['label']}{label}", metric['value'], LABELS[key][1],
                                         metric['n'], metric['pr'], metric['reference_n']))
    return tags, features


def _tag(group, label, value, unit, n, pr=None, reference_n=None, reference=None, baseline_n=None):
    return dict(group=group, label=label, value=round(value, 3), unit=unit, n=n, pr=pr,
                reference_n=reference_n, reference=reference, baseline_n=baseline_n)


def _context(raw):
    previous = raw.groupby(['game_pk', 'at_bat_number'])[['pitch_type', 'pitch_number']].shift()
    raw = raw.assign(previous=previous.pitch_type.where(raw.pitch_number.eq(previous.pitch_number + 1)))
    valid_count = raw.balls.between(0, 3) & raw.strikes.between(0, 2)
    partitions = [
        ('面對左打', raw.stand.eq('L'), raw.stand.eq('R')), ('面對右打', raw.stand.eq('R'), raw.stand.eq('L')),
        ('首球', raw.pitch_number.eq(1), raw.pitch_number.gt(1)),
        ('兩好球後', raw.strikes.eq(2), raw.strikes.lt(2)),
        ('投手落後時', valid_count & raw.balls.gt(raw.strikes), valid_count & raw.balls.le(raw.strikes)),
        ('前一球為速球系時', raw.previous.isin(FAMILIES['速球系']), raw.previous.notna() & ~raw.previous.isin(FAMILIES['速球系'])),
    ]
    contexts = []
    for label, a, b in partitions:
        n, ref_n = int(a.sum()), int(b.sum())
        if min(n, ref_n) < 35:
            continue
        for family, codes in FAMILIES.items():
            mask = raw.pitch_type.isin(codes)
            pct, reference = 100 * (a & mask).sum() / n, 100 * (b & mask).sum() / ref_n
            if pct < 20 or pct - reference < 12:
                continue
            tag = _tag('情境用球', f'{label}增加{family}', pct, '%', n, reference=round(reference, 2), baseline_n=ref_n)
            tag['evidence'] = _evidence(raw.loc[a & mask], 3)
            contexts.append(tag)
    return sorted(contexts, key=lambda item: -(item['value'] - item['reference']))


def _evidence(raw, limit):
    rows = raw.tail(limit).copy().iloc[::-1]
    rows['day'] = rows.day.dt.strftime('%Y-%m-%d')
    rows['pitch_label'] = rows.pitch_type.map(PITCH_NAMES).fillna(rows.pitch_type)
    return rows.astype(object).where(rows.notna(), None).to_dict('records')


def _recent(player, through, period):
    if period == 'recent':
        games = player[['day', 'game_pk']].drop_duplicates('game_pk', keep='last').tail(5)
        recent = player.loc[player.game_pk.isin(games.game_pk)]
        baseline = player.loc[player.day.lt(games.day.min())]
    else:
        start, _ = period_bounds(through, period)
        recent = player.loc[player.day.ge(start.isoformat())]
        baseline = player.loc[player.day.lt(start.isoformat())]
    changes = []
    old, new = baseline[SUM_COLUMNS].sum(), recent[SUM_COLUMNS].sum()
    for key in ('whiff', 'chase', 'hard', 'heart', 'arm', 'extension'):
        _add_change(changes, key, new, old)
    if min(old.pitches, new.pitches) >= 35:
        for code, rows in recent.groupby('pitch_type'):
            if code in ('UN', 'PO'):
                continue
            earlier = baseline.loc[baseline.pitch_type.eq(code), SUM_COLUMNS].sum()
            label = PITCH_NAMES.get(code, code)
            current = rows[SUM_COLUMNS].sum()
            for key in ('velo', 'hb', 'ivb'):
                _add_change(changes, key, current, earlier, label)
            a, b = 100 * current.pitches / new.pitches, 100 * earlier.pitches / old.pitches
            if earlier.pitches >= 20 and current.pitches >= 10 and abs(a - b) >= 8:
                changes.append(_tag('近期狀態', f'{label}使用率' + ('上升' if a > b else '下降'), a, '%',
                                    int(new.pitches), reference=round(b, 2), baseline_n=int(old.pitches)))
    start_day = recent.day.min()
    return dict(pitches=int(new.pitches), baseline_pitches=int(old.pitches), games=int(recent.game_pk.nunique()),
                start=None if recent.empty else start_day.date().isoformat(), through=through.isoformat(), changes=changes[:10])


def _add_change(changes, metric, current, baseline, pitch_label=''):
    label, unit, minimum, threshold = LABELS[metric]
    a, b = _measure(current, metric), _measure(baseline, metric)
    if min(a['n'], b['n']) >= minimum and abs(a['value'] - b['value']) >= threshold:
        changes.append(_tag('近期狀態', pitch_label + label + ('上升' if a['value'] > b['value'] else '下降'),
                            a['value'], unit, a['n'], reference=round(b['value'], 3), baseline_n=b['n']))


def get_pitcher_scout(year, pitcher_id, role=None, period='recent', anchor=None, root=None):
    root = Path(root or settings.data_dir)
    stamp = source_stamp(year, root)
    ceiling = date(year, 12, 31)
    all_rows = appearance_rows(year, ceiling, stamp)
    if all_rows.empty:
        raise FileNotFoundError('此年度沒有投手資料。')
    source_through = all_rows.day.max().date()
    through = min(anchor, source_through) if anchor else source_through
    player = all_rows.loc[all_rows.pitcher.eq(pitcher_id) & all_rows.day.le(through.isoformat())]
    if player.empty:
        raise FileNotFoundError('這個日期以前沒有此投手的例行賽資料。')
    roles = player.groupby('role').pitches.sum().sort_values(ascending=False, kind='stable')
    role = role or roles.index[0]
    player = player.loc[player.role.eq(role)]
    if player.empty:
        raise FileNotFoundError('此投手沒有該角色的登板。')
    hands = player.loc[player.hand.isin(['L', 'R']), 'hand'].unique()
    hand = str(hands[0]) if len(hands) == 1 else 'S' if len(hands) == 2 else '—'
    role_population, shape_population = _populations(year, through if through < source_through else ceiling, stamp)
    total = player[SUM_COLUMNS].sum()
    arsenal, features = _season_tags(player, total, role_population.reset_index(), shape_population.reset_index(), role, hand)
    raw = evidence_rows(year, through, stamp, pitcher_id, role)
    context = _context(raw)
    recent = _recent(player, through, period)
    candidates = [*features, *context, *recent['changes']]
    groups = ['球種組合', '出手與球路', '進壘分布', '壓制效果', '情境用球', '近期狀態']
    headlines = [tag for group in groups if (tag := next((item for item in candidates if item['group'] == group), None))]
    if source_stamp(year, root) != stamp:
        raise RuntimeError('逐球來源更新中，請重試。')
    name = player.name.dropna().iloc[-1] if player.name.notna().any() else str(pitcher_id)
    if ', ' in name:
        last, first = name.split(', ', 1)
        name = f'{first} {last}'
    return dict(version=VERSION, source_version=sha256(repr(stamp).encode()).hexdigest(), year=year, pitcher_id=pitcher_id,
                name=name, role=role, hand=hand, through=through.isoformat(), period=period,
                available_roles=[{'role': r, 'pitches': int(n)} for r, n in roles.items()], pitches=int(total.pitches),
                games=int(player.game_pk.nunique()), tags=headlines, profiles=features, repertoire=arsenal, contexts=context,
                recent=recent, evidence=_evidence(raw, 8))
