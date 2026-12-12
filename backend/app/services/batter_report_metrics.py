"""Period metric definitions and evidence for the batter scouting report."""
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from app.services.batter_direction_service import TYPE_FILTERS
from app.services.batter_metric_contract import IN_PLAY_DESCRIPTIONS, bunt_mask
from app.services.batter_period_comparison_service import normalize_batter_period_rows, PITCH_FAMILIES
from app.services.batter_pr_tag_service import METRICS
from app.services.research_season_features import HITS, NON_AB

PITCH_KEYS = ['game_pk', 'at_bat_number', 'pitch_number']
FAMILIES = {code: family.lower() for code, family in PITCH_FAMILIES.items()}
STYLE = ('gb_pct', 'fb_pct', 'ld_pct', 'pu_pct', 'air_pct', 'pull_pct', 'straight_pct',
         'oppo_pct', 'pull_air_pct', 'pull_gb_pct', 'gb_fb')
DIRECTION_METRICS = {'pull_pct', 'straight_pct', 'oppo_pct', 'pull_air_pct', 'pull_gb_pct'}
TRACKING_COLUMNS = {'avg_bat_speed':'bat_speed', 'fast_swing_pct':'bat_speed',
                    'avg_swing_length':'swing_length', 'avg_attack_angle':'attack_angle'}


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str
    group: str
    minimum: int
    change: float


def definitions(keys, group, minimum, change, extra=None):
    definitions_by_key = {**METRICS, **(extra or {})}
    return [Metric(key, definitions_by_key[key]['label'], definitions_by_key[key]['unit'],
                   group, minimum, change) for key in keys]


EXTRA = {key: dict(label=label, unit=unit) for key, label, unit in [
    ('in_zone_contact_pct','好球帶內觸球率','%'), ('out_zone_contact_pct','好球帶外觸球率','%'),
    ('bbe_pa','每百打席擊球數','%'), ('gb_fb','滾飛比','ratio'),
    ('avg_bat_speed','有效追蹤揮棒平均棒速','mph'), ('fast_swing_pct','有效追蹤揮棒達 75 mph 比例','%'),
    ('avg_swing_length','平均揮棒長度','ft'), ('avg_attack_angle','平均攻擊角度','deg'),
    ('hr_pct','全壘打率','%'), ('xbh_pct','長打占打席比（XBH／PA）','%'),
    ('babip','場內球打擊率（BABIP）','rate'),
    ('csw_pct','看好球加揮空率（CSW%）','%'), ('swstr_pct','揮空／投球（SwStr%）','%'),
    ('two_strike_foul_pct','兩好球界外延續率','%'), ('in_play_per_swing_pct','揮棒形成場內擊球率','%'),
    ('weak_contact_pct','軟弱擊球比例','%'), ('xwoba_contact','擊球 xwOBA','rate'),
]}
CATALOG = [
    *definitions(('avg','obp','slg','ops','iso','woba'), 'results', 20, .040),
    *definitions(('bb_pct','k_pct'), 'results', 20, 5),
    *definitions(('hr_pct','xbh_pct'), 'results', 25, 5, EXTRA),
    *definitions(('babip',), 'results', 20, .075, EXTRA),
    *definitions(('swing_pct','zone_swing_pct','chase_pct','first_pitch_swing_pct','contact_pct',
                  'whiff_pct','in_zone_contact_pct','out_zone_contact_pct'), 'discipline', 20, 5, EXTRA),
    *definitions(('csw_pct','swstr_pct','two_strike_foul_pct','in_play_per_swing_pct'), 'discipline', 20, 5, EXTRA),
    *definitions(('avg_ev','ev90','max_ev'), 'quality', 15, 2),
    *definitions(('hard_hit_pct','barrel_pct','sweet_spot_pct','bbe_pa'), 'quality', 20, 6, EXTRA),
    *definitions(('avg_la',), 'quality', 20, 3),
    *definitions(('weak_contact_pct',), 'quality', 20, 6, EXTRA),
    *definitions(('xwoba_contact',), 'quality', 20, .060, EXTRA),
    *definitions(STYLE[:-1], 'style', 20, 8),
    *definitions(('gb_fb',), 'style', 20, .5, EXTRA),
    *definitions(('avg_bat_speed',), 'tracking', 20, 1, EXTRA),
    *definitions(('fast_swing_pct',), 'tracking', 20, 6, EXTRA),
    *definitions(('avg_swing_length',), 'tracking', 20, .25, EXTRA),
    *definitions(('avg_attack_angle',), 'tracking', 20, 3, EXTRA),
]
MIX = ('fastball', 'breaking', 'offspeed', 'other')


def prepare_rows(raw):
    """Find completed PA on the full game event sequence before any context filter."""
    if raw[PITCH_KEYS].isna().any().any() or raw.duplicated(PITCH_KEYS).any():
        raise ValueError('逐球資料有缺失或重複的球次身分。')
    rows = normalize_batter_period_rows(raw).sort_values(['game_date', *PITCH_KEYS]).reset_index(drop=True)
    for column in ('launch_speed','launch_angle','bat_speed','swing_length','attack_angle','plate_x','plate_z',
                   'sz_top','sz_bot','woba_value','woba_denom','launch_speed_angle','estimated_woba_using_speedangle'):
        data = pd.to_numeric(rows[column], errors='coerce')
        rows[column] = data.where(np.isfinite(data))
    rows['terminal'] = (~rows.duplicated(PITCH_KEYS[:2], keep='last') &
                        ~rows.events.isin({'', 'truncated_pa'}))
    rows['family'] = rows.pitch_type.str.upper().map(FAMILIES).fillna('other')
    rows['is_bbe'] = rows.description.isin(IN_PLAY_DESCRIPTIONS)
    rows['is_bunt'] = bunt_mask(rows)
    rows['zone_known'] = rows.plate_x.notna() & rows.plate_z.notna() & rows.sz_top.gt(rows.sz_bot)
    rows['zone_inside'] = rows.zone_known & rows.plate_x.abs().le(.83) & rows.plate_z.between(rows.sz_bot, rows.sz_top)
    rows['selected_key'] = rows[PITCH_KEYS].astype('int64').astype(str).agg('-'.join, axis=1)
    return rows


def calculate_metrics(rows):
    measures, evidence = {}, {}

    def metric(key, value, sample, denominator, opportunities, mask, numerator=None, reason=None):
        value = float(value) if pd.notna(value) and math.isfinite(value) else None
        measures[key] = dict(value=value, n=int(sample), denominator=int(denominator),
                             numerator=numerator, opportunities=int(opportunities),
                             coverage=sample/opportunities if opportunities else None,
                             missing_reason=None if value is not None else reason or '這個期間或情境沒有有效樣本。')
        evidence[key] = mask

    def ratio(key, hit, eligible, *, scale=100, possible=None, total=None):
        denominator = int(eligible.sum())
        observed = int(possible.sum()) if possible is not None else denominator
        opportunities = int(total.sum()) if total is not None else denominator
        numerator = int((hit & eligible).sum())
        metric(key, scale*numerator/denominator if denominator and observed else None,
               observed, denominator, opportunities, eligible, numerator)

    def numeric(key, series, mask, opportunities, operation='mean'):
        values = series[mask]
        value = values.quantile(.9) if operation == 'ev90' else getattr(values, operation)()
        metric(key, value, len(values), len(values), int(opportunities.sum()), mask,
               float(values.sum()) if len(values) and operation == 'mean' else None)

    all_rows = pd.Series(True,index=rows.index)
    terminal = rows.terminal
    events = rows.events
    ab = terminal & ~events.isin(NON_AB)
    hits = terminal & events.isin(HITS)
    walks = terminal & events.isin({'walk','intent_walk'})
    hbp = terminal & events.eq('hit_by_pitch')
    sf = terminal & events.isin({'sac_fly','sac_fly_double_play'})
    obp = ab | walks | hbp | sf
    bases = int(events[ab].map({'single':1,'double':2,'triple':3,'home_run':4}).fillna(0).sum())
    ratio('avg', hits, ab, scale=1)
    ratio('obp', hits | walks | hbp, obp, scale=1)
    ab_n = int(ab.sum())
    metric('slg', bases/ab_n if ab_n else None, ab_n, ab_n, ab_n, ab, bases)
    for key, left, sign in [('ops','obp',1), ('iso','avg',-1)]:
        a,b = measures[left]['value'],measures['slg']['value']
        support = min(ab_n, measures[left]['denominator'])
        mask = obp if key=='ops' else ab
        metric(key, b+sign*a if a is not None and b is not None else None,
               support, support, support, mask)
        measures[key]['components'] = [left,'slg']
    ratio('bb_pct', walks, terminal)
    strikeouts = terminal & events.isin({'strikeout','strikeout_double_play'})
    home_runs = terminal & events.eq('home_run')
    ratio('k_pct', strikeouts, terminal)
    ratio('hr_pct', home_runs, terminal)
    ratio('xbh_pct', events.isin({'double','triple','home_run'}), terminal)
    ratio('babip', hits & ~home_runs, (ab & ~strikeouts & ~home_runs) | sf, scale=1)
    woba_pool = terminal & ~events.isin({'intent_walk','sac_bunt','sac_bunt_double_play'})
    woba_known = woba_pool & rows.woba_denom.gt(0) & rows.woba_value.notna()
    woba_n, woba_support = int(woba_pool.sum()), int(woba_known.sum())
    woba_denominator = float(rows.loc[woba_known,'woba_denom'].sum())
    woba_sum = float(rows.loc[woba_known,'woba_value'].sum())
    metric('woba', woba_sum/woba_denominator if woba_denominator and woba_support==woba_n else None,
           woba_support, woba_denominator, woba_n, woba_pool,
           woba_sum if woba_support==woba_n and woba_n else None, '打席缺少 wOBA 貢獻或分母。')

    swings, whiffs = rows.is_swing, rows.is_whiff
    inside = rows.zone_inside
    outside = rows.zone_known & ~inside
    ratio('swing_pct', swings, all_rows)
    ratio('zone_swing_pct', swings, inside)
    ratio('chase_pct', swings, outside)
    ratio('first_pitch_swing_pct', swings, rows.pitch_number.eq(1))
    ratio('contact_pct', ~whiffs, swings)
    ratio('whiff_pct', whiffs, swings)
    ratio('in_zone_contact_pct', ~whiffs, swings & inside)
    ratio('out_zone_contact_pct', ~whiffs, swings & outside)

    bbe = rows.is_bbe
    ratio('csw_pct', rows.description.eq('called_strike') | whiffs, all_rows)
    ratio('swstr_pct', whiffs & ~rows.description.isin({'foul_tip','bunt_foul_tip'}), all_rows)
    two_strike_swings = swings & rows.strikes.eq(2) & ~rows.is_bunt
    ratio('two_strike_foul_pct', rows.description.eq('foul') & ~terminal, two_strike_swings)
    ratio('in_play_per_swing_pct', bbe, swings)
    ev, angle = rows.launch_speed, rows.launch_angle
    tracked_ev = bbe & ev.gt(0) & ~rows.is_bunt
    for key, operation in [('avg_ev','mean'), ('ev90','ev90'), ('max_ev','max')]:
        numeric(key, ev, tracked_ev, bbe & ~rows.is_bunt, operation)
    ratio('hard_hit_pct', ev.ge(95), bbe, possible=bbe & ev.gt(0), total=bbe)
    quality_known = bbe & rows.launch_speed_angle.between(1,6)
    ratio('barrel_pct', rows.launch_speed_angle.eq(6), bbe, possible=quality_known, total=bbe)
    ratio('weak_contact_pct', rows.launch_speed_angle.eq(1), bbe, possible=quality_known, total=bbe)
    expected = rows.estimated_woba_using_speedangle
    numeric('xwoba_contact', expected, bbe & expected.notna(), bbe)
    ratio('sweet_spot_pct', angle.between(8,32), bbe & angle.notna(), total=bbe)
    numeric('avg_la', angle, bbe & angle.notna(), bbe)
    ratio('bbe_pa', bbe, terminal)
    known_type = bbe & rows.bb_type.isin(set().union(*TYPE_FILTERS.values()))
    direction = rows.batted_direction
    known_direction = bbe & direction.notna()
    for key in ('GB','FB','LD','PU','AIR'):
        ratio(key.lower()+'_pct', rows.bb_type.isin(TYPE_FILTERS[key]), bbe, possible=known_type, total=bbe)
    for key in ('Pull','Straight','Oppo'):
        ratio(key.lower()+'_pct', direction.eq(key), bbe, possible=known_direction, total=bbe)
    for key in ('GB','AIR'):
        ratio('pull_'+key.lower()+'_pct', direction.eq('Pull') & rows.bb_type.isin(TYPE_FILTERS[key]),
              bbe, possible=known_direction & known_type, total=bbe)
    # GB and FB are separate counts, so this ratio's numerator is not a subset of its denominator.
    gb = int((bbe & rows.bb_type.eq('ground_ball')).sum())
    fly = int((bbe & rows.bb_type.eq('fly_ball')).sum())
    metric('gb_fb', gb/fly if fly else None, int(known_type.sum()), fly, int(bbe.sum()),
           bbe & rows.bb_type.isin({'ground_ball','fly_ball'}), gb, '沒有飛球分母。')

    non_bunt_swings = swings & ~rows.is_bunt
    tracked_speed = non_bunt_swings & rows.bat_speed.gt(0)
    numeric('avg_bat_speed', rows.bat_speed, tracked_speed, non_bunt_swings)
    ratio('fast_swing_pct', rows.bat_speed.ge(75), tracked_speed, total=non_bunt_swings)
    for key,column in [('avg_swing_length','swing_length'),('avg_attack_angle','attack_angle')]:
        eligible = non_bunt_swings & (rows[column].gt(0) if column=='swing_length' else rows[column].notna())
        numeric(key, rows[column], eligible, non_bunt_swings)
    return measures, evidence


def metric_comparison(current, reference):
    result = {}
    for spec in CATALOG:
        a,b = current[spec.key],reference[spec.key]
        delta = a['value']-b['value'] if a['value'] is not None and b['value'] is not None else None
        result[spec.key] = dict(label=spec.label, group=spec.group, unit=spec.unit, current=a, reference=b,
                                delta=delta, delta_unit='pp' if spec.unit=='%' else spec.unit,
                                relative_change_pct=100*delta/b['value'] if delta is not None and b['value']>0 else None)
    return result


def select_insights(comparisons, current, independent, evidence, mix_changed):
    candidates = []
    for spec in CATALOG:
        entry = comparisons[spec.key]
        delta = entry['delta']
        if delta is None or abs(delta)<spec.change or spec.key=='max_ev':
            continue
        mask = evidence[spec.key]
        if entry['current']['n'] < spec.minimum or independent[spec.key]['n'] < spec.minimum:
            continue
        if min(entry['current']['coverage'] or 0, entry['reference']['coverage'] or 0) < .8:
            continue
        candidates.append((abs(delta)/spec.change, spec, entry, mask))
    selected, used, groups = [], set(), {}
    merge = {'avg':'batting_line','obp':'batting_line','slg':'batting_line','ops':'batting_line','iso':'batting_line','woba':'batting_line',
             'contact_pct':'contact','whiff_pct':'contact','in_zone_contact_pct':'contact','out_zone_contact_pct':'contact',
             'csw_pct':'contact','swstr_pct':'contact',
             'hr_pct':'extra_base','xbh_pct':'extra_base',
             'in_play_per_swing_pct':'in_play','bbe_pa':'in_play',
             'avg_ev':'exit_velocity','ev90':'exit_velocity','hard_hit_pct':'exit_velocity',
             'pull_pct':'direction','straight_pct':'direction','oppo_pct':'direction','pull_air_pct':'direction','pull_gb_pct':'direction',
             'gb_pct':'shape','air_pct':'shape','gb_fb':'shape','avg_bat_speed':'bat_speed','fast_swing_pct':'bat_speed'}
    for _,spec,entry,mask in sorted(candidates,key=lambda item:(-item[0],item[1].key)):
        family = merge.get(spec.key,spec.key)
        if family in used or groups.get(spec.group,0)>=2:
            continue
        used.add(family)
        groups[spec.group] = groups.get(spec.group,0)+1
        digits = 3 if spec.unit=='rate' else 1
        unit = '' if spec.unit in {'rate','ratio'} else spec.unit
        a,b = (entry[name]['value'] for name in ['current','reference'])
        delta_unit = ' 個百分點' if entry['delta_unit']=='pp' else f' {unit}' if unit else ''
        relative = entry['relative_change_pct']
        relative_text = f'，相對 {relative:+.1f}%' if relative is not None else ''
        text = f'{spec.label}由 {b:.{digits}f}{unit} 變為 {a:.{digits}f}{unit}（{entry["delta"]:+.{digits}f}{delta_unit}{relative_text}）。'
        selected.append(dict(metric=spec.key,text=text,pitch_keys=current.loc[mask,'selected_key'].tolist(),
                             independent_reference_n=independent[spec.key]['n'],
                             mix_caveat='兩期來球組成不同，宜一併看同手別與球種。' if mix_changed else None))
        if len(selected)==6:
            break
    return selected
