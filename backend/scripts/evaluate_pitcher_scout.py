"""Generate C1 source coverage and C5 strictly chronological research evidence."""

from collections import defaultdict, deque
from datetime import date
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.services.pitcher_scout_service import get_pitcher_scout
from app.services.pitcher_scout_source import appearance_rows, source_inventory, source_stamp

YEARS = (2024, 2025, 2026)
METHODS = ('last', 'rolling5', 'equal_blend')
METRICS = ('velocity', 'mix')


def _outings(rows):
    data = rows.groupby(['pitcher', 'role', 'game_pk', 'pitch_type'], as_index=False).agg(
        day=('day', 'max'), pitches=('pitches', 'sum'), velo_sum=('velo_sum', 'sum'), velo_n=('velo_n', 'sum'))
    data['day'] = data.groupby(['pitcher', 'game_pk']).day.transform('max')
    return data.sort_values(['pitcher', 'role', 'day', 'game_pk', 'pitch_type'], kind='stable')


def _mapping(rows):
    return {row.pitch_type: (row.pitches, row.velo_sum, row.velo_n) for row in rows.itertuples(index=False)}


def _predictions(history, actual):
    last = history[-1]
    pooled = defaultdict(lambda: np.zeros(3))
    for outing in history:
        for code, counts in outing.items():
            pooled[code] += counts
    codes = sorted(actual.keys() | last.keys() | pooled.keys())
    mix = np.array([[mapping.get(code, (0, 0, 0))[0] for code in codes] for mapping in (last, pooled, actual)], float)
    mix /= mix.sum(axis=1, keepdims=True)
    mix_error = np.abs(np.stack((mix[0], mix[1], mix[:2].mean(axis=0))) - mix[2])
    velocity_error = []
    for code, (_, speed, n) in actual.items():
        if code in ('UN', 'PO') or n < 3 or code not in last or last[code][2] < 3 or pooled[code][2] < 10:
            continue
        a, b = last[code][1] / last[code][2], pooled[code][1] / pooled[code][2]
        velocity_error.append(np.abs(np.array([a, b, (a + b) / 2]) - speed / n))
    return mix_error.sum(axis=1) / 2, mix_error.T, velocity_error


def _walk_forward(rows):
    cases = defaultdict(lambda: {'mix': [], 'shares': [], 'velocity': [], 'outings': 0, 'without_history': 0,
                                 'velocity_targets': 0})
    for (_, role), group in _outings(rows).groupby(['pitcher', 'role'], sort=False):
        history = deque(maxlen=5)
        part = cases[role]
        for _, same_day in group.groupby('day', sort=True):
            today = []
            for _, rows_today in same_day.groupby('game_pk', sort=True):
                actual = _mapping(rows_today)
                today.append(actual)
                part['outings'] += 1
                part['velocity_targets'] += sum(code not in ('UN', 'PO') and values[2] >= 3 for code, values in actual.items())
                if len(history) < 2:
                    part['without_history'] += 1
                    continue
                tv, shares, velocity = _predictions(history, actual)
                part['mix'].append(tv)
                part['shares'].extend(shares)
                part['velocity'].extend(velocity)
            history.extend(today)
    return cases


def _mean(cases):
    return {name: round(float(value), 6) for name, value in zip(METHODS, np.asarray(cases).mean(axis=0), strict=True)}


def _calibration(calibration, test, index, scale):
    radius = float(np.quantile(np.asarray(calibration)[:, index], .8, method='higher'))
    observed = np.asarray(test)[:, index]
    return {'nominal': .8, 'half_width': round(radius * scale, 4), 'calibration_n': len(calibration),
            'diagnostic_n': len(observed), 'diagnostic_coverage': round(float(np.mean(observed <= radius)), 5)}


def _comparison(results):
    report = {}
    for role in ('SP', 'RP'):
        dev, cal, test = (results[year][role] for year in YEARS)
        metrics = {}
        for target, unit in (('velocity', 'mph'), ('mix', 'total variation')):
            dev_scores = _mean(dev[target])
            selected = min(METHODS, key=lambda method: dev_scores[method])
            residual = 'velocity' if target == 'velocity' else 'shares'
            metrics[target] = {
                'selected_on_2024': selected, 'error_unit': unit, '2024': dev_scores,
                '2025': _mean(cal[target]), '2026': _mean(test[target]),
                'interval': _calibration(cal[residual], test[residual], METHODS.index(selected), 1 if target == 'velocity' else 100),
                'interval_unit': 'mph' if target == 'velocity' else 'percentage points per pitch type',
            }
        report[role] = {'metrics': metrics, 'support': {year: {'outings': results[year][role]['outings'],
            'outings_excluded_history': results[year][role]['without_history'],
            'usage_cases': len(results[year][role]['mix']), 'velocity_cases': len(results[year][role]['velocity']),
            'observed_velocity_targets': results[year][role]['velocity_targets']} for year in YEARS}}
    return report


def run(root):
    stamps = {year: source_stamp(year, root) for year in range(2021, 2027)}
    inventories = [source_inventory(year, stamp) for year, stamp in stamps.items()]
    results, sources = {}, {}
    for year in YEARS:
        rows = appearance_rows(year, date(year, 12, 31), stamps[year])
        sources[year] = {'appearance_pitch_type_rows': len(rows),
                         'sha256': sha256(pd.util.hash_pandas_object(rows, index=False).values.tobytes()).hexdigest()}
        results[year] = _walk_forward(rows)
    examples = []
    for year, player, role in ((2026, 805299, 'RP'), (2026, 622608, 'RP'), (2025, 622608, 'SP')):
        report = get_pitcher_scout(year, player, role, root=root)
        examples.append({key: report[key] for key in ('name', 'year', 'pitcher_id', 'role', 'hand', 'through',
                         'pitches', 'games', 'tags', 'repertoire', 'contexts', 'recent', 'evidence')})
    if any(stamp != source_stamp(year, root) for year, stamp in stamps.items()):
        raise RuntimeError('Source changed during evaluation. Rerun on stable data.')
    path = Path(__file__).resolve().parents[1]
    code = ('scripts/evaluate_pitcher_scout.py', 'app/services/pitcher_scout_source.py',
            'app/services/pitcher_scout_service.py')
    output = {
        'version': 'pitcher-scout-c1-c5-v1', 'sources': sources, 'inventory': inventories, 'cases': examples,
        'code_sha256': {name: sha256((path / name).read_bytes()).hexdigest() for name in code},
        'forecast': {'status': 'research_only', 'scheme': '2024 selection / 2025 interval calibration / 2026 retrospective diagnostics',
                     'protocol': 'Actual role is a condition. Histories reset by calendar year and role; only earlier game dates, '
                                 'at least two prior outings and up to five, no opponent context. Usage targets include all observed '
                                 'pitch codes and unseen codes score as zero predicted. Velocity cases require at least 3 tracked '
                                 'pitches in target and last outing and 10 in rolling history. Intervals are marginal empirical '
                                 'absolute residual bands. 2026 data has prior diagnostic exposure.',
                     'comparison': _comparison(results)},
    }
    output['evidence_sha256'] = sha256(json.dumps(output, ensure_ascii=False, sort_keys=True,
                                                 separators=(',', ':')).encode()).hexdigest()
    return output


if __name__ == '__main__':
    target = Path(__file__).resolve().parents[2] / 'data/sample/petehub_pitcher_scout_c1_c5_v1.json'
    target.write_text(json.dumps(run(settings.data_dir), ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(target)
