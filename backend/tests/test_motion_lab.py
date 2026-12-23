"""Numerical / file contract tests. No UI, network or production job writes."""
from collections import Counter
from types import SimpleNamespace
import sys
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.api.routes import motion_lab as api
from app.services import motion_lab as lab
from app.services.motion_lab_review import estimate, summary, LIMITS

PID = 805299


def pitch(i, split='fit'):
    return dict(id=str(UUID(int=i)), kind='SI' if i%2 else 'ST', venue=i%4,
                date='2026-09-01' if split=='check' else '2026-08-01',
                occupied=i%3==0, game=i, split=split, hand='L')


def test_sample_is_nested_and_game_safe():
    rows = [pitch(i, 'fit' if i<80 else 'check') for i in range(100)]
    chosen = lab.sample(rows)
    assert len(chosen)==16
    assert chosen==lab.sample(list(reversed(rows)))
    assert Counter(r['kind'] for r in chosen)=={'SI':8,'ST':8}
    assert sum(r['split']=='check' for r in chosen[:10])==2
    assert len({r['id'] for r in chosen})==16


def sample_items():
    return [dict(pitch=pitch(i,'fit' if i<6 else 'check'),
                 measures={k:1.0 for k in LIMITS}) for i in range(8)]


def test_holdout_and_outlier():
    items=sample_items()
    items[0]['measures']['liftToArm']=10
    metric=estimate(items,'liftToArm')
    assert metric['retained']==5 and metric['stable']
    items[-1]['measures']['liftToArm']=20
    updated=estimate(items,'liftToArm')
    assert updated['value']==metric['value'] and not updated['stable']
    items[-1]['pitch']['game']=0
    with pytest.raises(ValueError):
        estimate(items,'liftToArm')
    assert not summary(PID, {})['stable']


def test_publication_and_rollback(tmp_path,monkeypatch):
    monkeypatch.setattr(lab,'STORE',tmp_path)
    versions = [uuid4(),uuid4()]
    for v in versions:
        lab.save(lab.folder(PID)/'versions'/(v.hex+'.json'),
                 dict(method='mound-arm-v2', version=v.hex,player=PID,results=dict(enumerate(sample_items()))))
    with pytest.raises(HTTPException):
        api.approve(PID,versions[0],api.Approval(reviewed=False))
    old = None
    for v in [*versions,versions[0]]:
        api.approve(PID,v,api.Approval(reviewed=True,previous=old))
        assert lab.load(lab.folder(PID)/'active.json')['version']==v.hex
        old=v
    with pytest.raises(HTTPException):
        api.approve(PID,versions[1],api.Approval(reviewed=True))
    with pytest.raises(HTTPException):
        api.evidence(PID,uuid4(),'video')


def test_resumable_job(tmp_path,monkeypatch):
    monkeypatch.setattr(lab,'STORE',tmp_path)
    monkeypatch.syspath_prepend(str(lab.ROOT/'backend/scripts'))
    monkeypatch.setitem(sys.modules,'motion_lab_pose',SimpleNamespace(VERSION='mound-arm-v2'))
    import run_motion_lab as worker
    base=lab.folder(PID)
    lab.save(base/'selection.json',dict(rows=[pitch(i) for i in range(10)]))
    seen=[]
    def process(pid,row,stage):
        seen.append(row['id'])
        if len(seen)==1:
            api.control(pid,api.Command(action='pause'))
        return dict(pitch=row,measures={},reason='partial',hash=row['id'])
    monkeypatch.setattr(worker,'attempt',process)
    with lab.worker_lock(PID):
        assert api.busy(PID)
    worker.run(PID,10)
    assert api.details(PID)['status']=='paused' and len(seen)==1
    (base/'pause').unlink()
    worker.run(PID,10)
    assert api.details(PID)['status']=='review'
    assert len(seen)==len(set(seen))==10
    assert len(list((base/'reports').glob('*.json')))==1
