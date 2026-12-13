"""Serve the offline, versioned catcher pitch-choice diagnostic."""

from functools import lru_cache
from pathlib import Path
import json

from app.core.config import settings

VERSION = 'catcher-pitch-choice-v1'
SEASON = 2026


def artifact_path(root: Path) -> Path:
    return root / 'sample' / 'petehub_catcher_pitch_choice_v1.json'


@lru_cache(maxsize=2)
def _read(path: Path, modified_ns: int) -> dict:
    payload = json.loads(path.read_text(encoding='utf-8'))
    if payload.get('version') != VERSION or payload.get('year') != SEASON:
        raise ValueError('Catcher pitch-choice artifact has an incompatible version')
    return payload


def get_catcher_pitch_choice_leaderboard(year: int, data_dir: Path | None = None) -> dict:
    if year != SEASON:
        return {'version': VERSION, 'year': year, 'status': 'unavailable', 'available_years': [SEASON], 'rows': []}
    path = artifact_path(Path(data_dir or settings.data_dir))
    return _read(path, path.stat().st_mtime_ns)
