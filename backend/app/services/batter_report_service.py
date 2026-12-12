"""Week and month reports built from versioned local Statcast event snapshots."""
from dataclasses import asdict
from datetime import date, timedelta
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path, resolve_pitch_table
from app.services.batter_direction_service import attach_directions, direction_path
from app.services.batter_metric_contract import FORMULA_VERSION
from app.services.batter_report_metrics import (
    CATALOG, DIRECTION_METRICS, MIX, PITCH_KEYS, TRACKING_COLUMNS,
    calculate_metrics, metric_comparison, prepare_rows, select_insights,
)

VERSION = 'batter-period-report-v4'
DAY = timedelta(days=1)
# Explicit event payload for the shared chart/video flows in B6–B7.
TEXT = ('description','events','stand','p_throws','pitch_type','pitch_name','bb_type',
        'batter_team','offense_team','player_name','play_id','video_url','inning_topbot','des')
NUMERIC = ('balls','strikes','zone','inning','pitcher','plate_x','plate_z','sz_top','sz_bot','release_speed','pfx_x','pfx_z',
           'launch_speed','launch_angle','launch_speed_angle','bat_speed','swing_length','attack_angle',
           'woba_value','woba_denom','estimated_woba_using_speedangle')
REQUIRED = (*PITCH_KEYS, 'game_date','game_type','batter','description','events')
DETAIL_FIELDS = (*PITCH_KEYS,'game_date','selected_key','batter','pitcher','player_name','p_throws',
                 'stand','pitch_type','pitch_name','family','balls','strikes','count','zone','inning','inning_topbot',
                 'plate_x','plate_z','sz_top','sz_bot','release_speed','description','events','terminal',
                 'bat_speed','launch_speed','launch_angle','launch_speed_angle','estimated_woba_using_speedangle',
                 'play_id','video_url','is_swing','is_whiff',
                 'zone_known','zone_inside','batted_direction','batter_team','offense_team')


class ReportSourceChanged(RuntimeError):
    """Source files changed while a report was being assembled."""


class ReportDataError(RuntimeError):
    """Required pitch source fields or event identities are unusable."""


def _stamp(path):
    try:
        stat = path.stat()
    except FileNotFoundError:
        return (str(path),0,0)
    return (str(path),stat.st_size,stat.st_mtime_ns)


def source_signature(year, root):
    path = get_season_duckdb_path(year,root)
    return tuple(_stamp(p) for p in (path,path.with_suffix('.duckdb.wal'),direction_path(year,root)))


def _source_version(signature):
    return sha256(repr((VERSION,FORMULA_VERSION,signature)).encode()).hexdigest()


def period_bounds(anchor, period):
    if period=='week':
        start = anchor-timedelta(days=anchor.weekday())
        return start,start+timedelta(days=7)
    start = anchor.replace(day=1)
    return start,(start.replace(day=28)+timedelta(days=4)).replace(day=1)


def period_windows(period, anchor, through, reference, season_start):
    cutoff = through+DAY
    if anchor is None:
        start,end = period_bounds(through,period)
        if end > cutoff:
            start,end = period_bounds(start-DAY,period)
    else:
        start,end = period_bounds(anchor,period)
        if start >= cutoff:
            raise ValueError('指定期間晚於資料截止日。')
    effective_end = min(end,cutoff)
    if reference=='previous_period':
        ref_start,ref_end = period_bounds(start-DAY,period)
    else:
        ref_end = start if reference=='season_before' else effective_end
        ref_start = min(season_start,ref_end)
    def window(low, high, observed_end):
        return dict(start=low.isoformat(),end_exclusive=high.isoformat(),
                    observed_end_exclusive=observed_end.isoformat(),complete=observed_end==high)
    return window(start,end,effective_end),window(ref_start,ref_end,ref_end)


def _scope(rows, bounds, hand, family, count):
    chosen = rows.game_date.ge(bounds['start']) & rows.game_date.lt(bounds['observed_end_exclusive'])
    if hand!='All':
        chosen &= rows.p_throws.eq(hand)
    if family!='all':
        chosen &= rows.family.eq(family)
    if count=='pre2':
        chosen &= rows.strikes.between(0,1)
    elif count=='two':
        chosen &= rows.strikes.eq(2)
    elif count=='first':
        chosen &= rows.pitch_number.eq(1)
    return rows.loc[chosen]


def _table(conn):
    table = resolve_pitch_table({row[0] for row in conn.execute('SHOW TABLES').fetchall()})
    if not table:
        raise FileNotFoundError('該年度沒有逐球資料表。')
    columns = {row[0] for row in conn.execute(f'DESCRIBE {table}').fetchall()}
    if not set(REQUIRED).issubset(columns):
        raise ReportDataError('逐球資料缺少必要的球次或事件欄位。')
    return table,columns


@lru_cache(maxsize=12)
def _source(year, signature):
    path = Path(signature[0][0])
    if not path.is_file():
        raise FileNotFoundError('該年度沒有逐球資料。')
    with duckdb.connect(str(path),read_only=True) as conn:
        table,columns = _table(conn)
        # Check actual valid tracking data, since older seasons may have null-only columns.
        checks = {key:f'count(*) FILTER (WHERE isfinite(try_cast({key} AS DOUBLE)))'
                  for key in set(TRACKING_COLUMNS.values()) if key in columns}
        query = ','.join(['min(try_cast(game_date AS DATE))','max(try_cast(game_date AS DATE))',*checks.values()])
        first,last,*counts = conn.execute(
            f"SELECT {query} FROM {table} WHERE game_type='R' AND year(try_cast(game_date AS DATE))=?",[year]
        ).fetchone()
    if first is None:
        raise FileNotFoundError('該年度沒有例行賽逐球資料。')
    return first,last,columns,dict(zip(checks,counts))


def support_matrix(columns, tracking_counts, has_directions):
    conditional = {
        'woba': ({'woba_value','woba_denom'}, '當期每個納入打席須具備貢獻與有效分母。'),
        'zone_swing_pct': ({'plate_x','plate_z','sz_top','sz_bot'}, '使用逐球座標與當球好球帶上下界。'),
        'chase_pct': ({'plate_x','plate_z','sz_top','sz_bot'}, '只納入可判斷好球帶內外的球。'),
        'in_zone_contact_pct': ({'plate_x','plate_z','sz_top','sz_bot'}, '以有好球帶位置的區內揮棒為分母。'),
        'out_zone_contact_pct': ({'plate_x','plate_z','sz_top','sz_bot'}, '以有好球帶位置的區外揮棒為分母。'),
        'barrel_pct': ({'launch_speed_angle'}, '以具官方擊球品質分類的球核對覆蓋率。'),
        'weak_contact_pct': ({'launch_speed_angle'}, '官方 Weak 分類球數除以全部擊球數，另列有效分類量。'),
        'xwoba_contact': ({'estimated_woba_using_speedangle'}, '以有預期值的擊球為分母，另列全部擊球的覆蓋率。'),
        'two_strike_foul_pct': ({'strikes'}, '非終結普通界外球除以兩好球非觸擊揮棒。'),
        **{k: ({'launch_speed'}, '需要有效擊球初速。') for k in ('avg_ev','ev90','max_ev','hard_hit_pct')},
        **{k: ({'launch_angle'}, '需要有效擊球仰角。') for k in ('avg_la','sweet_spot_pct')},
        **{k: ({'bb_type'}, '需要已知擊球型態。') for k in
           ('gb_pct','fb_pct','ld_pct','pu_pct','air_pct','gb_fb','pull_air_pct','pull_gb_pct')},
    }
    result = []
    for spec in CATALOG:
        key = spec.key
        state,note,source = 'available','以帶日期的例行賽逐球資料計算。','local_pitch'
        if key in DIRECTION_METRICS and not has_directions:
            state,note,source = 'unsupported','該年度缺官方逐球擊球方向來源。',None
        elif key in TRACKING_COLUMNS:
            field = TRACKING_COLUMNS[key]
            if tracking_counts.get(field,0):
                state,note = 'conditional','比較同口徑的有效非觸擊追蹤揮棒。'
            else:
                state,note,source = 'unsupported','該年度沒有有效的逐球揮棒追蹤。',None
        elif key in conditional and not conditional[key][0].issubset(columns):
            state,note,source = 'unsupported','該年度缺必要的逐球欄位。',None
        elif key in DIRECTION_METRICS:
            state,note,source = 'conditional','方向依官方逐球事件身分接合，分開顯示覆蓋率。','official_direction_events'
        elif key in conditional:
            state,note = 'conditional',conditional[key][1]
        result.append({**asdict(spec),'status':state,'source':source,'note':note})
    return result


def report_options(year, root=None):
    root = Path(root or settings.data_dir)
    signature = source_signature(year,root)
    start,through,columns,tracking = _source(year,signature)
    if signature != source_signature(year,root):
        raise ReportSourceChanged('來源更新中，請重試。')
    return dict(version=VERSION,year=year,season_start=start.isoformat(),data_through=through.isoformat(),
                source_version=_source_version(signature),date_basis='MLB game_date',
                metrics=support_matrix(columns,tracking,bool(signature[2][1])),
                tracking_rows=tracking)


@lru_cache(maxsize=12)
def _player_rows(year,batter_id,signature,root):
    with duckdb.connect(signature[0][0],read_only=True) as conn:
        table,columns = _table(conn)
        fields = [*PITCH_KEYS,'batter','game_date']
        fields.extend(f'"{key}"' if key in columns else f'NULL AS "{key}"' for key in (*TEXT,*NUMERIC))
        raw = conn.execute(
            f"SELECT {','.join(fields)} FROM {table} WHERE game_type='R' AND batter=? AND year(try_cast(game_date AS DATE))=?",
            [batter_id,year]).fetchdf()
    if raw.empty:
        raise FileNotFoundError('這位打者於該年度沒有例行賽逐球資料。')
    try:
        return prepare_rows(attach_directions(raw,year,root))
    except ValueError as error:
        raise ReportDataError('逐球事件身分或方向資料無法核對。') from error


def _totals(rows):
    return dict(pitches=len(rows),games=int(rows.game_pk.nunique()),pa=int(rows.terminal.sum()),
                swings=int(rows.is_swing.sum()),bbe=int(rows.is_bbe.sum()),
                unlocated=int((~(rows.plate_x.notna() & rows.plate_z.notna())).sum()))


def _mix(rows):
    def share(frame):
        n = len(frame)
        return dict(pitches=n,families={k:dict(n=int(frame.family.eq(k).sum()),
                    pct=float(frame.family.eq(k).mean()*100) if n else None) for k in MIX})
    return dict(all=share(rows),L=share(rows.loc[rows.p_throws.eq('L')]),
                R=share(rows.loc[rows.p_throws.eq('R')]))


def _mix_difference(current, reference):
    if min(len(current),len(reference))<20:
        return []
    changed = []
    for column in ('p_throws','family'):
        groups = MIX if column=='family' else ('L','R')
        for group in groups:
            a,b = (float(frame[column].eq(group).mean()*100) for frame in (current,reference))
            if abs(a-b)>=10:
                changed.append(dict(dimension=column,group=group,current_pct=a,reference_pct=b,delta_pp=a-b))
    return changed


@lru_cache(maxsize=32)
def _report_json(year,batter_id,period,anchor,baseline,hand,family,count,root,signature):
    start,through,columns,tracking = _source(year,signature)
    rows = _player_rows(year,batter_id,signature,root)
    current_window,reference_window = period_windows(period,anchor,through,baseline,start)
    current = _scope(rows,current_window,hand,family,count)
    reference = _scope(rows,reference_window,hand,family,count)
    season = reference if baseline == 'season_through' else _scope(rows, {
        'start': start.isoformat(), 'observed_end_exclusive': current_window['observed_end_exclusive'],
    }, hand, family, count)
    independent = reference.loc[~reference.index.isin(current.index)]
    a,evidence = calculate_metrics(current)
    b,_ = calculate_metrics(reference)
    independent_metrics = b if len(independent)==len(reference) else calculate_metrics(independent)[0]
    comparisons = metric_comparison(a,b)
    mix_changes = _mix_difference(current,reference)
    insights = select_insights(comparisons,current,independent_metrics,evidence,bool(mix_changes))
    teams = current.batter_team.where(current.batter_team.ne(''),current.offense_team)
    details = current[list(DETAIL_FIELDS)].copy()
    for target, source, scale in (('h_break','pfx_x',-12), ('v_break','pfx_z',12)):
        values = pd.to_numeric(current[source], errors='coerce') * scale
        details[target] = values.where(np.isfinite(values))
    pitches = json.loads(details.to_json(orient='records',double_precision=15))
    for pitch in pitches:
        pitch['pitcher_display'] = pitch['player_name'] or str(pitch['pitcher'] or '')
        for key in ('play_id','video_url'):
            if str(pitch[key]).strip().lower() in {'','nan','none'}:
                pitch[key] = None
    avail = support_matrix(columns,tracking,bool(signature[2][1]))
    for spec in avail:
        if spec['status']=='unsupported':
            for part in ('current','reference'):
                comparisons[spec['key']][part]['missing_reason'] = spec['note']
        comparisons[spec['key']]['source'] = spec['source']
    payload = dict(version=VERSION,year=year,batter_id=batter_id,source_version=_source_version(signature),
                   date_basis='MLB game_date',data_through=through.isoformat(),
                   analysis_through=(date.fromisoformat(current_window['observed_end_exclusive'])-DAY).isoformat(),
                   period=period,window=current_window,reference_window=reference_window,baseline=baseline,
                   context=dict(hand=hand,family=family,count=count),teams=sorted(set(teams)-{''}),
                   totals=_totals(current),reference_totals=_totals(reference),overlap_pitches=len(reference)-len(independent),
                   metrics=comparisons,pitch_mix=_mix(current),season_pitch_mix=_mix(season),
                   mix_changes=mix_changes,insights=insights,pitches=pitches,
                   insight_empty_reason=None if insights else '目前差異或可比較樣本不足，請查看原值及分母。',
                   status='ready' if len(current) else 'no_pitches')
    return json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def get_batter_report(year,batter_id,period='week',anchor=None,baseline='season_through',
                      hand='All',family='all',count='all',source_version=None,root=None):
    root = Path(root or settings.data_dir)
    signature = source_signature(year,root)
    if source_version is not None and source_version!=_source_version(signature):
        raise ReportSourceChanged('報告來源已更新，請重讀期間選項。')
    result = _report_json(year,batter_id,period,anchor,baseline,hand,family,count,str(root),signature)
    if signature != source_signature(year,root):
        raise ReportSourceChanged('來源更新中，請重試。')
    return json.loads(result)
