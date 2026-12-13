"""Offline D3 pitch-family and exact-code probability comparison."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json

import duckdb
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import logsumexp

from app.services.pipeline_reliability_service import write_json_atomic
from app.services.pitch_choice_v2_service import FAMILIES, VERSION as INPUT_VERSION, YEARS
from app.services.player_archetype_slice4_service import _sha256, _sql_path
from app.services.player_archetype_slice5_service import _metrics
from app.services.player_archetype_slice6ab_service import _copy_atomic

VERSION = 'pitch-choice-v2-d3-v1'
FAMILY_NAMES = tuple(FAMILIES)
PITCH_CODES = tuple(code for codes in FAMILIES.values() for code in codes)
TYPE_INDEX = {code: i for i, code in enumerate(PITCH_CODES)}
TYPE_FAMILY = {code: i for i, codes in enumerate(FAMILIES.values()) for code in codes}
FAMILY_MEMBERS = [tuple(TYPE_INDEX[code] for code in codes) for codes in FAMILIES.values()]
BASELINES = ('frequency', 'context', 'pitcher_only', 'pitcher_context')
COMPONENTS = ('catcher', 'pair', 'h2h', 'tags')
MAPS = {
    'old': 'old_mix', 'pitcher': 'prior_pitcher_mix', 'game': 'prior_game_mix',
    'context': 'prior_pitcher_context_mix', 'catcher': 'prior_catcher_context_mix',
    'pair': 'prior_pair_context_mix', 'h2h': 'prior_h2h_mix',
}
TAG_FIELDS = ('pitcher_prior_tag', 'batter_prior_tag')
CONTEXT = ('role', 'balls', 'strikes', 'batter_side', 'prior_pitch_family')
GAIN = .0005
BOOTSTRAP_N = 1000
PROTOCOL = {
    'development': '2021–2024 league exact-code priors; nested role, count/side, preceding family, and past-tag strata.',
    'tuning': '2025-03-18 through 2025-05-15. Fixed grids for pitcher strength and positive optional weights, minimize family log loss.',
    'calibration': '2025-05-16 through 2025-06-30. Exact-code scalar temperature fitted for each variant; family sums use the same vector.',
    'selection': '2025-07-01 onward. Compare pitcher-only and pitcher-context, then add optional components only to the winning pitcher-context family.',
    'gate': {'minimum_absolute_family_log_loss_gain': GAIN, 'maximum_exact_log_loss_regression': GAIN,
             'paired_family_interval': '90% percentile interval of pitch-weighted loss differences, clustered by pitcher',
             'bootstrap_resamples': BOOTSTRAP_N},
    'diagnostics': '2026 was previously exposed. Kept out of D3 fitting and selection. No independent holdout claim.',
    'target_support': 'Common full-vocabulary cases, including cold starts and actual codes outside the candidate set.',
    'hierarchy': 'Smoothed empirical counts, with previous-role-season and earlier-game counts in the pitcher layer. Context, catcher, pair and H2H may share observations, so these are predictive adjustments, not independent evidence or caller attribution.',
}


@dataclass
class Batch:
    frame: pd.DataFrame
    exact: np.ndarray
    family: np.ndarray
    context: np.ndarray
    tagged: np.ndarray
    counts: dict[str, np.ndarray]
    cold_candidate: np.ndarray
    outside_candidate: np.ndarray
    cold_pitcher: np.ndarray


def _probability(counts, parent, strength):
    combined = np.asarray(counts) + strength * parent
    return combined / combined.sum(axis=-1, keepdims=True)


def family_probabilities(exact):
    return np.column_stack([exact[:, indexes].sum(axis=1) for indexes in FAMILY_MEMBERS])


def _review_manifest(root):
    directory = root / 'derived' / INPUT_VERSION
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    fingerprint = manifest.pop('evidence_sha256')
    if sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest() != fingerprint:
        raise RuntimeError('D2 manifest fingerprint mismatch')
    by_year = {}
    for year in manifest['years']:
        paths = {name: directory / year['snapshot'] / f['name'] for name, f in year['files'].items()}
        if any(_sha256(path) != year['files'][name]['sha256'] for name, path in paths.items()):
            raise RuntimeError(f"D2 data changed for {year['year']}")
        by_year[year['year']] = paths
    if tuple(sorted(by_year)) != YEARS:
        raise RuntimeError('D2 must contain all six fixed seasons')
    return by_year, fingerprint


def _read(path):
    return f"read_parquet('{_sql_path(path)}')"


def _source(paths):
    return f"{_read(paths['features'])} f JOIN {_read(paths['labels'])} l USING (decision_id)"


def _context_sql():
    return "f.role, f.balls, f.strikes, coalesce(f.batter_side,'?') AS batter_side, coalesce(f.prior_pitch_family,'?') AS prior_pitch_family"


def _train_counts(conn, sources):
    sql = [f"""SELECT {_context_sql()}, coalesce(f.pitcher_prior_tag,'') AS pitcher_prior_tag,
                coalesce(f.batter_prior_tag,'') AS batter_prior_tag, l.target_pitch_type AS code, count(*) AS n
                FROM {_source(sources[year])} WHERE f.split='development' GROUP BY ALL""" for year in range(2021, 2025)]
    return conn.execute('SELECT * FROM (' + ' UNION ALL '.join(sql) + ')').fetchdf()


def _multicount(frame, keys):
    data = frame.pivot_table(index=list(keys), columns='code', values='n', aggfunc='sum', fill_value=0)
    data = data.reindex(columns=PITCH_CODES, fill_value=0)
    return {key if isinstance(key, tuple) else (key,): row for key, row in zip(data.index, data.to_numpy(), strict=True)}


def _fit_priors(frame):
    counts = frame.groupby('code').n.sum().reindex(PITCH_CODES, fill_value=0).to_numpy(dtype='float32') + .5
    frequency = counts / counts.sum()
    parents = {(): frequency}
    for width, strength in ((1, 50), (4, 80), (5, 120)):
        for key, values in _multicount(frame, CONTEXT[:width]).items():
            parent_width = {1: 0, 4: 1, 5: 4}[width]
            parents[key] = _probability(values, parents[key[:parent_width]], strength).astype('float32')
    tagged = {key: _probability(values, parents[key[:5]], 150).astype('float32')
              for key, values in _multicount(frame, (*CONTEXT, *TAG_FIELDS)).items() if key[5] or key[6]}
    return frequency, parents, tagged


def _context_probability(key, priors):
    for width in (5, 4, 1, 0):
        result = priors.get(key[:width])
        if result is not None:
            return result
    raise RuntimeError('Missing league frequency prior')


def _load_batch(conn, paths, where, priors):
    _, context, tagged = priors
    arrays = ', '.join(f"coalesce(f.{source}['{code}'],0)::FLOAT AS {name}_{code}"
                       for name, source in MAPS.items() for code in PITCH_CODES)
    frame = conn.execute(f"""
        SELECT f.decision_id, f.pitcher_id, f.game_pk, {_context_sql()},
               coalesce(f.pitcher_prior_tag,'') AS pitcher_prior_tag, coalesce(f.batter_prior_tag,'') AS batter_prior_tag,
               l.target_pitch_type, l.target_pitch_family, len(f.candidate_pitch_types) = 0 AS cold_candidate,
               NOT list_contains(f.candidate_pitch_types, l.target_pitch_type) AS outside_candidate,
               f.old_pitcher_n = 0 AND f.prior_pitcher_pitches = 0 AND cardinality(f.prior_game_mix) = 0 AS cold_pitcher,
               {arrays}
        FROM {_source(paths)} WHERE {where}
        ORDER BY f.game_date, f.game_pk, f.at_bat_number, f.pitch_number
    """).fetchdf()
    if frame.empty or frame.decision_id.duplicated().any():
        raise RuntimeError('Empty or duplicated decision split')
    certainty = {name: frame[[f'{name}_{code}' for code in PITCH_CODES]].to_numpy(dtype='float32') for name in MAPS}
    exact = frame.target_pitch_type.map(TYPE_INDEX).to_numpy(dtype=int)
    family = frame.target_pitch_type.map(TYPE_FAMILY).to_numpy(dtype=int)
    if not np.array_equal(np.asarray(FAMILY_NAMES)[family], frame.target_pitch_family.to_numpy()):
        raise RuntimeError('D2 exact/family vocabulary mismatch')
    cache = {}
    context_rows, tag_rows = [], []
    for key in frame[[*CONTEXT, *TAG_FIELDS]].itertuples(index=False, name=None):
        if key not in cache:
            base = _context_probability(key, context)
            cache[key] = base, tagged.get(key, base)
        base, tag_base = cache[key]
        context_rows.append(base)
        tag_rows.append(tag_base)
    return Batch(frame[['decision_id', 'pitcher_id', 'game_pk', 'role']], exact, family,
                 np.asarray(context_rows), np.asarray(tag_rows), certainty,
                 frame.cold_candidate.to_numpy(dtype=bool), frame.outside_candidate.to_numpy(dtype=bool),
                 frame.cold_pitcher.to_numpy(dtype=bool))


def _history(batch):
    counts = batch.counts
    return .25 * counts['old'] + counts['pitcher'] + 2 * counts['game']


def _options():
    variants = {key: () for key in BASELINES}
    for count in range(1, len(COMPONENTS) + 1):
        for subset in combinations(COMPONENTS, count):
            variants['pitcher_context+' + '+'.join(subset)] = subset
    return variants


def _predict(batch, frequency, model, components, params):
    if model == 'frequency':
        return np.broadcast_to(frequency, batch.context.shape)
    if model == 'context':
        return batch.context
    if model == 'pitcher_only':
        return _probability(_history(batch), frequency, params['pitcher_strength'])
    base = batch.context
    if 'tags' in components:
        w = params['tags']
        base = (1 - w) * base + w * batch.tagged
    player = _probability(_history(batch), base, params['pitcher_strength'])
    player = _probability(batch.counts['context'] * params['context'], player, 20.)
    for key in ('catcher', 'pair', 'h2h'):
        if key in components:
            player = _probability(batch.counts[key] * params[key], player, 30.)
    return player


def _logloss(target, p):
    return -np.log(np.clip(p[np.arange(len(target)), target], 1e-12, 1))


def _tune(batch, frequency):
    params = {'pitcher_strength': 30., 'context': 0., 'catcher': 0., 'pair': 0., 'h2h': 0., 'tags': 0.}
    scores = {}
    for key, grid in {'pitcher_strength': (10., 30., 75.), 'context': (0., .25, .75, 1.5),
                      'catcher': (.025, .10, .30), 'pair': (.1, .5, 1.), 'h2h': (.1, .5, 1.),
                      'tags': (.25, .5, 1.)}.items():
        components = (key,) if key in COMPONENTS else ()
        values = []
        for value in grid:
            p = _predict(batch, frequency, 'pitcher_context', components, {**params, key: value})
            values.append((float(_logloss(batch.family, family_probabilities(p)).mean()), value))
        scores[key] = {str(value): loss for loss, value in values}
        params[key] = min(values)[1]
    return params, scores


def _temperature(p, target):
    logits = np.log(np.clip(p, 1e-12, 1.0))
    truth = logits[np.arange(len(target)), target]

    def objective(value):
        return float((logsumexp(logits / value, axis=1) - truth / value).mean())

    return float(minimize_scalar(objective, bounds=(.5, 3.), method='bounded', options={'xatol': .001}).x)


def _calibrate(p, temperature):
    logits = np.log(np.clip(p, 1e-12, 1.0)) / temperature
    e = np.exp(logits - logits.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def _evaluate(batch, frequency, variants, params, temperatures):
    records = {}
    pitcher_ids, groups, counts = np.unique(batch.frame.pitcher_id.to_numpy(), return_inverse=True, return_counts=True)
    for name, components in variants.items():
        exact = _calibrate(_predict(batch, frequency, name, components, params), temperatures[name])
        family = family_probabilities(exact)
        exact_loss, family_loss = _logloss(batch.exact, exact), _logloss(batch.family, family)
        cohorts = {'SP': batch.frame.role.to_numpy() == 'SP', 'RP': batch.frame.role.to_numpy() == 'RP',
                   'cold_pitcher': batch.cold_pitcher, 'cold_candidates': batch.cold_candidate,
                   'actual_outside_candidates': batch.outside_candidate}
        metrics = {label: {'family': _metrics(batch.family[mask], family[mask]), 'exact': _metrics(batch.exact[mask], exact[mask])}
                   for label, mask in cohorts.items()}
        metrics['overall'] = {'family': _metrics(batch.family, family), 'exact': _metrics(batch.exact, exact),
                              'conditional_exact_log_loss': float((exact_loss - family_loss).mean())}
        clusters = {key: np.bincount(groups, weights=loss) for key, loss in [('family', family_loss), ('exact', exact_loss)]}
        records[name] = (metrics, clusters)
    return records, counts, pitcher_ids


def _contrast(records, first, baseline, counts, draws):
    deltas = {}
    for key in ('family', 'exact'):
        sums = records[first][1][key] - records[baseline][1][key]
        resampled = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
        deltas[key] = {'delta': float(sums.sum() / counts.sum()), 'interval90': np.quantile(resampled, [.05, .95]).tolist()}
    return deltas


def _passes(contrast):
    family, exact = contrast['family'], contrast['exact']
    return family['delta'] <= -GAIN and family['interval90'][1] < 0 and exact['delta'] <= GAIN


def _select(records, counts, variants):
    rng = np.random.default_rng(20261213)
    draws = rng.integers(len(counts), size=(BOOTSTRAP_N, len(counts)))
    trace = []
    selected = 'pitcher_only'
    stage = _contrast(records, 'pitcher_context', selected, counts, draws)
    trace.append({'from': selected, 'to': 'pitcher_context', 'contrast': stage, 'passes': _passes(stage)})
    if not _passes(stage):
        return selected, trace
    selected = 'pitcher_context'
    while True:
        chosen = variants[selected]
        neighbors = [(name, parts) for name, parts in variants.items()
                     if len(parts) == len(chosen) + 1 and set(chosen).issubset(parts)]
        passed = []
        for name, _ in neighbors:
            comparison = _contrast(records, name, selected, counts, draws)
            success = _passes(comparison)
            trace.append({'from': selected, 'to': name, 'contrast': comparison, 'passes': success})
            if success:
                passed.append((comparison['family']['delta'], name))
        if not passed:
            break
        selected = min(passed)[1]
    return selected, trace


def _ablations(records, counts, variants, selected):
    draws = np.random.default_rng(20261213).integers(len(counts), size=(BOOTSTRAP_N, len(counts)))
    pairs = [('pitcher_context', 'pitcher_only'), *((f'pitcher_context+{name}', 'pitcher_context') for name in COMPONENTS)]
    full = 'pitcher_context+' + '+'.join(COMPONENTS)
    pairs.extend((full, 'pitcher_context+' + '+'.join(key for key in COMPONENTS if key != removed)) for removed in COMPONENTS)
    pairs.append((selected, 'pitcher_only'))
    return [{'model': first, 'compared_with': baseline, **_contrast(records, first, baseline, counts, draws)}
            for first, baseline in dict.fromkeys(pairs) if first in variants and baseline in variants and first != baseline]


def _predict_file(conn, batch, priors, selection, path):
    name, variants, params, temperatures = (selection[key] for key in ('selected', 'variants', 'params', 'temperatures'))
    exact = _calibrate(_predict(batch, priors[0], name, variants[name], params), temperatures[name])
    family = family_probabilities(exact)
    records = {'decision_id': batch.frame.decision_id, 'pitcher_id': batch.frame.pitcher_id, 'game_pk': batch.frame.game_pk}
    records.update({f'p_type_{code}': exact[:, i] for i, code in enumerate(PITCH_CODES)})
    records.update({f'p_family_{code.lower()}': family[:, i] for i, code in enumerate(FAMILY_NAMES)})
    conn.register('prediction_table', pd.DataFrame(records))
    _copy_atomic(conn, 'SELECT * FROM prediction_table', path)
    conn.unregister('prediction_table')
    return {'path': path.name, 'rows': len(exact), 'sha256': _sha256(path),
            'max_probability_sum_error': float(np.max(abs(exact.sum(axis=1) - 1)))}


def run(root: Path, code_root: Path):
    sources, data_hash = _review_manifest(root)
    dependencies = ('app/services/pitch_choice_v2_d3_service.py', 'app/services/player_archetype_slice5_service.py',
                    'scripts/evaluate_pitch_choice_v2.py')
    code = {name: _sha256(code_root / name) for name in dependencies}
    run_id = sha256(json.dumps([VERSION, code, data_hash], sort_keys=True).encode()).hexdigest()
    output = root / 'derived' / VERSION / run_id
    variants = _options()
    with duckdb.connect() as conn:
        conn.execute('SET threads=4; SET memory_limit="2GB"')
        train = _train_counts(conn, sources)
        priors = _fit_priors(train)
        tuning = _load_batch(conn, sources[2025], "f.split='calibration' AND f.game_date <= DATE '2025-05-15'", priors)
        params, grid_scores = _tune(tuning, priors[0])
        tuning_n = len(tuning.exact)
        del tuning
        calibration = _load_batch(conn, sources[2025], "f.split='calibration' AND f.game_date > DATE '2025-05-15'", priors)
        temperatures = {name: _temperature(_predict(calibration, priors[0], name, parts, params), calibration.exact)
                        for name, parts in variants.items()}
        calibration_n = len(calibration.exact)
        del calibration
        print('Development priors, weights and temperatures ready', flush=True)
        validation = _load_batch(conn, sources[2025], "f.split='validation'", priors)
        val_records, val_counts, val_pitchers = _evaluate(validation, priors[0], variants, params, temperatures)
        selected, trace = _select(val_records, val_counts, variants)
        selection = dict(selected=selected, variants=variants, params=params, temperatures=temperatures,
                         grid_scores=grid_scores, trace=trace, validation_cases=len(validation.exact),
                         validation_pitchers=len(val_pitchers), input_fingerprint=data_hash, code_sha256=code)
        write_json_atomic(output / 'selection.json', selection)
        val_ablation = _ablations(val_records, val_counts, variants, selected)
        del validation
        print('2025 validation selection frozen: ' + selected, flush=True)
        diagnostic = _load_batch(conn, sources[2026], "f.split='exposed_retrospective'", priors)
        diag_names = dict.fromkeys((*BASELINES, *(f'pitcher_context+{key}' for key in COMPONENTS), selected))
        diagnostic_variants = {key: variants[key] for key in diag_names}
        diag_records, diag_counts, diag_pitchers = _evaluate(diagnostic, priors[0], diagnostic_variants, params, temperatures)
        diag_ablation = _ablations(diag_records, diag_counts, diagnostic_variants, selected)
        prediction = _predict_file(conn, diagnostic, priors, selection, output / 'predictions_2026.parquet')
    if prediction['max_probability_sum_error'] > 1e-5:
        raise RuntimeError('Invalid D3 probabilities')
    evidence = dict(version=VERSION, run_id=run_id, protocol=PROTOCOL, code_sha256=code, input_fingerprint=data_hash,
                    support=dict(development=int(train.n.sum()), tuning=tuning_n, calibration=calibration_n,
                                 validation=int(val_counts.sum()), retrospective=int(diag_counts.sum()),
                                 retrospective_pitchers=len(diag_pitchers)),
                    selection=selection, selection_sha256=_sha256(output / 'selection.json'),
                    validation_2025={key: value[0] for key, value in val_records.items()}, validation_ablations=val_ablation,
                    retrospective_2026={key: value[0] for key, value in diag_records.items()}, retrospective_ablations=diag_ablation,
                    predictions_2026=prediction)
    evidence['evidence_sha256'] = sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()
    write_json_atomic(output / 'evidence.json', evidence)
    return evidence
