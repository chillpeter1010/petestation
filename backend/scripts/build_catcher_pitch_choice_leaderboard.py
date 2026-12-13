"""Compare the frozen D3 predictions with a same-temperature pair ablation by catcher."""

from hashlib import sha256
from pathlib import Path
import json
import sys

import duckdb
import numpy as np
import pandas as pd

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.config import settings
from app.services.catcher_descriptive_metrics_service import metrics_json_path
from app.services.catcher_pitch_choice_leaderboard_service import VERSION, SEASON, artifact_path
from app.services.pipeline_reliability_service import write_json_atomic
from app.services.pitch_choice_v2_d3_service import (
    PITCH_CODES, _calibrate, _fit_priors, _load_batch, _logloss, _predict, _read, _review_manifest, _train_counts,
)
from app.services.player_archetype_slice4_service import _sha256

MIN_PITCHES = 1000
MIN_GAMES = 20
MIN_PITCHERS = 5
MIN_PAIR_PITCHES = 200
MIN_PAIR_PITCHERS = 3
BOOTSTRAP_SAMPLES = 1000


def _interval(frame, rng):
    sums = frame.groupby('pitcher_id').pair_gain.agg(['sum', 'size'])
    draws = rng.integers(len(sums), size=(BOOTSTRAP_SAMPLES, len(sums)))
    means = sums['sum'].to_numpy()[draws].sum(axis=1) / sums['size'].to_numpy()[draws].sum(axis=1)
    return (1000 * np.quantile(means, [.05, .95])).round(6).tolist()


def summarize(frame, names):
    rng = np.random.default_rng(20261213)
    rows = []
    for catcher, samples in frame.groupby('catcher_id', sort=True):
        n, games, pitchers = len(samples), samples.game_pk.nunique(), samples.pitcher_id.nunique()
        pair_n = int(samples.pair_supported.sum())
        pair_pitchers = int(samples.loc[samples.pair_supported, 'pitcher_id'].nunique())
        qualified = n >= MIN_PITCHES and games >= MIN_GAMES and pitchers >= MIN_PITCHERS
        pair_qualified = qualified and pair_n >= MIN_PAIR_PITCHES and pair_pitchers >= MIN_PAIR_PITCHERS
        reference = float(samples.baseline_loss.mean())
        exact = float(samples.exact_loss.mean())
        identity = names.get(int(catcher), {})
        rows.append(dict(catcher_id=int(catcher), catcher_name=identity.get('catcher_name') or f'#{catcher}',
                         teams=identity.get('teams') or [], pitches=n, games=int(games), pitchers=int(pitchers),
                         pair_supported_n=pair_n, pair_supported_pitchers=pair_pitchers, qualified=qualified, pair_qualified=pair_qualified,
                         exact_log_loss=round(exact, 6), baseline_log_loss=round(reference, 6),
                         exact_top1_pct=round(100 * samples.hit.mean(), 4),
                         pair_gain_per_1000=round(1000 * float(samples.pair_gain.mean()), 6) if pair_qualified else None,
                         pair_interval90=_interval(samples, rng) if pair_qualified else None))
    return sorted(rows, key=lambda row: (not row['qualified'], row['exact_log_loss'], row['catcher_id']))


def build(root):
    evidence = json.loads((root / 'sample/petehub_pitch_choice_d3_v1.json').read_text(encoding='utf-8'))
    evidence_hash = evidence.pop('evidence_sha256')
    if sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest() != evidence_hash:
        raise RuntimeError('D3 evidence fingerprint mismatch')
    sources, data_hash = _review_manifest(root)
    if data_hash != evidence['input_fingerprint']:
        raise RuntimeError('D3 and D2 refer to different input snapshots')
    selection = evidence['selection']
    selected, params = selection['selected'], selection['params']
    parts = selection['variants'][selected]
    if 'pair' not in parts:
        raise RuntimeError('D3 did not select a model with a pitcher-catcher pair component')
    temperature = selection['temperatures'][selected]
    prediction = evidence['predictions_2026']
    derived = root / 'derived' / evidence['version'] / evidence['run_id']
    prediction_path = derived / prediction['path']
    if _sha256(prediction_path) != prediction['sha256'] or _sha256(derived / 'selection.json') != evidence['selection_sha256']:
        raise RuntimeError('Frozen D3 predictions or selection do not match their contract')

    with duckdb.connect() as conn:
        conn.execute('SET threads=4; SET memory_limit="2GB"')
        priors = _fit_priors(_train_counts(conn, sources))
        batch = _load_batch(conn, sources[SEASON], "f.split='exposed_retrospective'", priors)
        columns = ', '.join(f'p.p_type_{code}' for code in PITCH_CODES)
        joined = conn.execute(f"""SELECT p.decision_id, f.catcher_id, {columns}
            FROM {_read(prediction_path)} p JOIN {_read(sources[SEASON]['features'])} f USING (decision_id)
            ORDER BY f.game_date, f.game_pk, f.at_bat_number, f.pitch_number""").fetchdf()
        through = conn.execute(f"SELECT max(game_date)::VARCHAR FROM {_read(sources[SEASON]['features'])}").fetchone()[0]
    if not np.array_equal(joined.decision_id.to_numpy(), batch.frame.decision_id.to_numpy()):
        raise RuntimeError('Catcher identity join does not match the frozen D3 pitch rows')
    exact = joined.iloc[:, 2:].to_numpy(dtype='float32')
    exact_check = _calibrate(_predict(batch, priors[0], selected, parts, params), temperature)
    if not np.allclose(exact, exact_check, rtol=1e-5, atol=1e-7):
        raise RuntimeError('Rebuilt probabilities differ from the frozen D3 model')
    baseline = _calibrate(_predict(batch, priors[0], selected, [part for part in parts if part != 'pair'], params), temperature)
    support = batch.counts['pair'].sum(axis=1) > 0
    baseline[~support] = exact[~support]
    loss = _logloss(batch.exact, exact)
    pair_loss = _logloss(batch.exact, baseline)
    frame = batch.frame.assign(catcher_id=joined.catcher_id, exact_loss=loss.astype('float64'),
                               baseline_loss=pair_loss.astype('float64'), pair_gain=(pair_loss - loss).astype('float64'),
                               pair_supported=support, hit=exact.argmax(axis=1) == batch.exact)
    names_path = metrics_json_path(SEASON, root)
    names = json.loads(names_path.read_text(encoding='utf-8'))['rows']
    rows = summarize(frame.dropna(subset=['catcher_id']), {row['catcher_id']: row for row in names})
    payload = dict(version=VERSION, year=SEASON, status='ready', available_years=[SEASON],
                   source={'d3_run_id': evidence['run_id'], 'd3_evidence_sha256': evidence_hash,
                           'predictions_sha256': prediction['sha256'], 'catcher_identity_sha256': _sha256(names_path)},
                   scope='exposed_retrospective_observed_catcher',
                   thresholds=dict(pitches=MIN_PITCHES, games=MIN_GAMES, pitchers=MIN_PITCHERS,
                                   pair_pitches=MIN_PAIR_PITCHES, pair_pitchers=MIN_PAIR_PITCHERS),
                   pitches=int(frame.catcher_id.notna().sum()), unmatched_catcher_pitches=int(frame.catcher_id.isna().sum()),
                   through=through, rows=rows)
    payload['evidence_sha256'] = sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return payload


if __name__ == '__main__':
    report = build(settings.data_dir)
    destination = artifact_path(settings.data_dir)
    write_json_atomic(destination, report)
    print(f"{len(report['rows'])} catchers, {report['pitches']} pitches: {destination}")
