"""Mounted exclusively under the existing backstage admin router."""
import os
import sqlite3
import subprocess
import sys
import time
from threading import Lock
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.services.motion_lab import ROOT, PLAYERS, SIZES, folder, load, save, worker_lock
from app.services.motion_lab_review import summary

router = APIRouter(prefix='/motion-lab')
commands = Lock()


def directory(pid):
    if pid not in PLAYERS:
        raise HTTPException(404, 'Unknown pilot pitcher')
    return folder(pid)


def busy(pid):
    try:
        with worker_lock(pid):
            return False
    except sqlite3.OperationalError as exc:
        if 'locked' not in str(exc):
            raise
        return True


def status(pid, detail):
    base = directory(pid)
    state = load(base/'state.json', {})
    selection = load(base/'selection.json', {})
    running = busy(pid)
    phase = state.get('status', 'idle')
    if running and (base/'pause').exists():
        phase = 'pausing'
    elif not running and phase not in ('review','failed','paused','idle'):
        phase = 'interrupted'
    info = dict(id=pid, name=PLAYERS[pid], status=phase, running=running,
                target=state.get('target',10), done=len(state.get('results',{})),
                available=sum(selection.get('counts',{}).values()),
                budget=len(selection.get('rows',[])), error=state.get('error'))
    if detail:
        versions = [path.stem for path in sorted((base/'versions').glob('*.json'),
                    key=lambda p:p.stat().st_mtime,reverse=True)
                    if load(path).get('method')=='mound-arm-v2']
        info.update(report=summary(pid,state), items=list(state.get('results',{}).values()),
                    errors=state.get('errors',[]), current=state.get('current'),
                    versions=versions, active=load(base/'active.json',{}).get('version'))
    return info


@router.get('')
def index():
    return [status(pid, False) for pid in PLAYERS]


@router.get('/{pid}')
def details(pid: int):
    return status(pid, True)


class Command(BaseModel):
    action: Literal['start','pause','resume','retry']
    size: int = 10


@router.post('/{pid}')
def control(pid: int, command: Command):
    base = directory(pid)
    if command.size not in SIZES:
        raise HTTPException(422,'Invalid sample size')
    with commands:
        running = busy(pid)
        if command.action == 'pause':
            if running:
                (base/'pause').touch()
            return {'status':'pausing' if running else 'stopped'}
        if running:
            raise HTTPException(409,'Already running')
        state = load(base/'state.json',{})
        size = command.size if command.action=='start' else state.get('target',10)
        args = [sys.executable, '-u', str(ROOT/'backend/scripts/run_motion_lab.py'), str(pid), '--size', str(size)]
        if command.action=='retry':
            args.append('--retry')
        (base/'pause').unlink(missing_ok=True)
        with (base/'worker.log').open('ab') as logs:
            subprocess.Popen(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=logs, stderr=logs,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                             start_new_session=os.name!='nt')
        return {'status':'queued'}


@router.get('/{pid}/clip/{key}/{kind}')
def evidence(pid:int, key:UUID, kind:Literal['video','points']):
    base = directory(pid)
    state = load(base/'state.json',{})
    item = next((v for v in state.get('results',{}).values() if v['pitch']['id']==str(key)),None)
    if not item or item.get('method')!='mound-arm-v2':
        raise HTTPException(404,'Evidence unavailable')
    if kind=='video':
        path = base/'clips'/f'{key}.mp4'
    else:
        path = base/'points'/item['method']/f'{key}.json'
    if not path.is_file():
        raise HTTPException(404,'Missing evidence')
    return FileResponse(path, media_type='video/mp4' if kind=='video' else 'application/json')


def revision(pid, version):
    data = load(directory(pid)/'versions'/(version.hex+'.json'))
    if not data or data.get('method')!='mound-arm-v2' or data.get('player')!=pid:
        raise HTTPException(404,'Unknown version')
    return summary(pid,data)


@router.get('/{pid}/versions/{version}')
def history(pid:int,version:UUID):
    return revision(pid,version)


class Approval(BaseModel):
    reviewed: bool
    previous: UUID | None = None


@router.post('/{pid}/versions/{version}')
def approve(pid:int,version:UUID,approval:Approval):
    # A manually approved numeric report only. No automatic replay override.
    with commands:
        report = revision(pid,version)
        active = directory(pid)/'active.json'
        if load(active,{}).get('version') != (approval.previous.hex if approval.previous else None):
            raise HTTPException(409,'Active version changed')
        if not approval.reviewed or not report['stable'] or busy(pid):
            raise HTTPException(409,'Review or sample requirements unmet')
        save(active,dict(version=version.hex, reviewed=time.time(), report=report))
        return {'version':version.hex}
