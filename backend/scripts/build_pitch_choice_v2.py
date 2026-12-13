"""Materialize D1/D2 research cases without changing the frozen v1 study."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.repositories.pitch_repository import get_season_duckdb_path
from app.services.pipeline_reliability_service import write_json_atomic
from app.services.pitch_choice_v2_service import FAMILIES, PROTOCOL, VERSION, YEARS, build_year
from app.services.player_archetype_slice4_service import _sha256

OLD_STUDIES = ('slice4', 'slice5', 'slice5a_location', 'slice6ab', 'slice6c', 'slice6d')


def _signature(path):
    stat = path.stat()
    wal = path.with_suffix('.duckdb.wal')
    wal_stat = wal.stat() if wal.exists() else None
    return (stat.st_size, stat.st_mtime_ns, wal_stat.st_size if wal_stat else 0, wal_stat.st_mtime_ns if wal_stat else 0)


def _old_studies(root):
    inventory = {}
    for name in OLD_STUDIES:
        path = root / 'derived' / f'player_archetype_{name}.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        inventory[name] = {'version': data['contract_version'], 'sha256': _sha256(path), 'scope': data['scope']}
    return inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', type=int, choices=YEARS, action='append')
    parser.add_argument('--schedule-manifest', type=Path)
    args = parser.parse_args()
    root = settings.data_dir
    venue_root = root / 'venues'
    manifest = args.schedule_manifest or venue_root / json.loads((venue_root / 'current.json').read_text(encoding='utf-8'))['snapshot_path']
    years = sorted(set(args.year or YEARS))
    old_studies = _old_studies(root)
    code_root = Path(__file__).resolve().parents[1]
    code = {name: _sha256(code_root / name) for name in ('scripts/build_pitch_choice_v2.py', 'app/services/pitch_choice_v2_service.py')}
    source_manifest = _sha256(manifest)
    output = root / 'derived' / VERSION
    audits = []
    for year in years:
        source_years = (year - 1, year) if year > YEARS[0] else (year,)
        paths = {source: get_season_duckdb_path(source, root) for source in source_years}
        stamps = {source: _signature(path) for source, path in paths.items()}
        if any(stamp[2] for stamp in stamps.values()):
            raise RuntimeError('The pitch database has an active WAL. Rerun after the writer commits and checkpoints.')
        sources = {source: {'file': path.name, 'sha256': _sha256(path)} for source, path in paths.items()}
        identity = sha256(json.dumps([code, source_manifest, sources], sort_keys=True).encode()).hexdigest()
        directory = output / identity
        audit = build_year(root, year, manifest, directory)
        if any(stamps[source] != _signature(path) for source, path in paths.items()):
            raise RuntimeError(f'{year}: pitch sources changed while building')
        audit.update({'sources': sources, 'snapshot': identity})
        write_json_atomic(directory / 'year_audit.json', audit)
        audits.append(audit)
        print(f"{year}: {audit['audit']['decisions']} decisions, {audit['audit']['previous_mismatches']} predecessor mismatches", flush=True)
    if _old_studies(root) != old_studies or _sha256(manifest) != source_manifest:
        raise RuntimeError('Frozen contracts or schedule manifest changed while building')
    report = {'version': VERSION, 'protocol': PROTOCOL, 'families': FAMILIES, 'frozen_studies': old_studies,
              'code_sha256': code, 'schedule_manifest_sha256': source_manifest, 'years': audits}
    report['evidence_sha256'] = sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    write_json_atomic(output / ('manifest.json' if years == list(YEARS) else 'partial_manifest.json'), report)
    if years == list(YEARS):
        target = code_root.parent / 'data/sample/petehub_pitch_choice_d1_d2_v1.json'
        write_json_atomic(target, report)
        print(target, flush=True)


if __name__ == '__main__':
    main()
