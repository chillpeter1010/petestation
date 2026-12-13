"""Fit the D3 pitch-choice study and save its offline comparison and predictions."""

from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.core.config import settings
from app.services.pipeline_reliability_service import write_json_atomic
from app.services.pitch_choice_v2_d3_service import run


if __name__ == '__main__':
    report = run(settings.data_dir, BACKEND)
    path = BACKEND.parent / 'data/sample/petehub_pitch_choice_d3_v1.json'
    write_json_atomic(path, report)
    print(path, flush=True)
