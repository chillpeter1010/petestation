"""Fixed worker entrypoint. No shell commands, free paths, uploads or pickles."""
from __future__ import annotations
import hashlib,json,os,re,sys,threading,time
from uuid import uuid4
from pathlib import Path
from app.core.config import settings


def atomic(path,value):
    temporary=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    try:
        temporary.write_text(json.dumps(value,allow_nan=False,separators=(',',':')),encoding='utf-8')
        for attempt in range(12):
            try:temporary.replace(path);return
            except PermissionError:
                if attempt==11:
                    if path.name=='progress.json':return # telemetry cannot invalidate a model run
                    raise
                time.sleep(.025)
    finally:temporary.unlink(missing_ok=True)


def main(job_id):
    if not re.fullmatch(r'[0-9a-f]{32}',job_id):raise ValueError('Invalid job ID')
    root=Path(settings.data_dir)/'research/workbench_eg_v1/jobs';directory=root/job_id
    source_root=Path(__file__).resolve().parents[3]
    manifest=json.loads((directory/'code_manifest.json').read_text(encoding='utf-8'))
    def verify_code():
        if any(hashlib.sha256((source_root/name).read_bytes()).hexdigest()!=digest for name,digest in manifest.items()):raise RuntimeError('Research code/protocol changed after submission; submit a new version')
    verify_code()
    timer=threading.Timer(55,lambda:os._exit(124));timer.daemon=True;timer.start()
    from app.api.schemas.research_models import MLJobRequest
    from app.services.research_prediction_service import run_experiment
    request=MLJobRequest.model_validate_json((directory/'request.json').read_text(encoding='utf-8'))
    def progress(stage,percent):
        if (directory/'cancel').exists():raise InterruptedError('Cancelled')
        atomic(directory/'progress.json',dict(stage=stage,percent=percent))
    result=run_experiment(request,progress,lambda selection:atomic(directory/'selection.json',selection))
    verify_code()
    result['code_sha256']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    result['code_manifest']=manifest
    encoded=json.dumps(result,allow_nan=False,separators=(',',':')).encode('utf-8')
    if len(encoded)>5000000:raise ValueError('Artifact size quota exceeded')
    atomic(directory/'result.json',result)
    atomic(directory/'manifest.json',dict(result_sha256=hashlib.sha256(encoded).hexdigest(),request_sha256=hashlib.sha256((directory/'request.json').read_bytes()).hexdigest(),code_sha256=result['code_sha256'],data_sha256=result['data_sha256'],protocol_sha256=result['selection']['protocol_sha256']))
    timer.cancel()


if __name__=='__main__':main(sys.argv[1])
