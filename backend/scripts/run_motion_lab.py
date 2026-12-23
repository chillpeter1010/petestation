"""Run a single resumable pilot. Each result is committed at a clip boundary."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys
import time
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.motion_lab import PLAYERS, SIZES, folder, inventory, load, plan, save, worker_lock
from app.services.motion_lab_review import snapshot
from motion_lab_source import download


def attempt(pid, row, stage):
    from motion_lab_pose import measure, MODEL_HASH, VERSION
    path = folder(pid)/'points'/VERSION/(row['id']+'.json')
    stage('download', row)
    video, source = download(pid, row)
    record = load(path)
    if not record or record['source'] != source or record['pose']['model'] != MODEL_HASH:
        stage('landmarks', row)
        pose = measure(video, row['hand'])
        record = dict(pitch=row, source=source, pose=pose)
        save(path, record)
    pose = record['pose']
    return dict(pitch=row, reason=pose['reason'], measures=pose['measures'],
                frames=len(pose['frames']), armFrames=sum(bool(a['arm']) for a in pose['arms']),
                scanned=len(pose['arms']), event=pose['events'][0] if len(pose['events']) == 1 else None,
                armFrame=pose.get('armFrame'), method=VERSION, hash=source['sha256'])


def run(pid, size, retry=False):
    base = folder(pid)
    state_file = base/'state.json'
    with worker_lock(pid):
        state = load(state_file, dict(results={}, errors=[]))
        try:
            from motion_lab_pose import VERSION
            rows = plan(pid)['rows']
        except Exception as exc:
            state.update(status='failed',error=str(exc)[:200],current=None)
            save(state_file,state)
            raise
        target = min(size or len(rows),len(rows))
        if state.get('method') != VERSION:
            state = dict(results={}, errors=state['errors'], method=VERSION,
                         picks={k:v['pitch'] for k,v in state['results'].items() if v['reason']!='failed'})
        state.update(target=max(state.get('target',0),target), worker=os.getpid(),
                     job=uuid4().hex, started=time.time(), error=None, version=None)
        def stage(name, row=None):
            state.update(status=name, updated=time.time(), current=row)
            save(state_file, state)
        stage('starting')
        try:
            extras = None
            results = state['results']
            used = {r['id'] for r in rows} | {v['pitch']['id'] for v in results.values()}
            used.update(v['id'] for v in state.get('picks',{}).values())
            used.update(e['id'] for e in state['errors'])
            for i,row in enumerate(rows[:state['target']]):
                if (base/'pause').exists():
                    stage('paused')
                    return
                key = str(i)
                if key in results and (not retry or results[key]['reason'] != 'failed'):
                    continue
                pick = state.get('picks',{}).get(key, row)
                for n in range(3):
                    try:
                        item = attempt(pid,pick,stage)
                        if any(k!=key and r.get('hash') == item['hash'] for k,r in results.items()):
                            raise ValueError('Duplicate footage')
                        results[key] = item
                        break
                    except (ImportError, ModuleNotFoundError):
                        raise
                    except Exception as exc:
                        state['errors'].append(dict(id=pick['id'], reason=str(exc)[:180]))
                        results[key] = dict(pitch=pick, reason='failed', measures={})
                        if n == 2 or (base/'pause').exists():
                            break
                        if extras is None:
                            extras = sorted(inventory(pid), key=lambda r:r['id'])
                        candidates = [r for r in extras if r['kind']==row['kind'] and r['id'] not in used
                                      and (r['date'] >= '2026-09-01') == (row['split']=='check')]
                        if not candidates:
                            break
                        pick = dict(candidates[0],split=row['split'])
                        used.add(pick['id'])
                stage('checkpoint')
                print(pid, i+1, results[key]['reason'], flush=True)
            state['version'] = state['job']
            save(base/'versions'/(state['version']+'.json'),
                 dict(player=pid, version=state['version'], results=results, method=VERSION, created=time.time()))
            snapshot(pid,state)
            stage('review')
        except Exception as exc:
            state['error'] = str(exc)[:200]
            stage('failed')
            raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('player',type=int,choices=PLAYERS)
    parser.add_argument('--size',type=int,choices=SIZES,default=10)
    parser.add_argument('--retry',action='store_true')
    args = parser.parse_args()
    try:
        run(args.player,args.size,args.retry)
    except sqlite3.OperationalError as exc:
        if 'locked' not in str(exc):
            raise
        print('Worker already running',flush=True)
