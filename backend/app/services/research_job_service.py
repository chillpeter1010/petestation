"""Bounded persistent user-owned jobs, supervised killable worker processes."""
from __future__ import annotations
import hashlib,json,os,re,sqlite3,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from uuid import uuid4

from app.core.config import settings
from app.services.research_model_worker import atomic
from app.services.research_prediction_service import protocol


class ResearchJobs:
    def __init__(self,root=None,dispatch=True):
        self.root=Path(root or settings.data_dir)/'research/workbench_eg_v1/jobs'
        self.root.mkdir(parents=True,exist_ok=True);self.database=self.root/'jobs.sqlite3'
        self.executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='research-supervisor') if dispatch else None
        with self.connection() as c:
            c.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,owner TEXT NOT NULL,status TEXT NOT NULL,created REAL NOT NULL,updated REAL NOT NULL,error TEXT,request TEXT NOT NULL)')

    @contextmanager
    def connection(self):
        c=sqlite3.connect(self.database,timeout=5);c.row_factory=sqlite3.Row
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback();raise
        finally:c.close()

    def recover(self,c):
        # Independent worker exits within55s even if supervisor was interrupted.
        c.execute("UPDATE jobs SET status='interrupted',error='Supervisor interrupted; submit a new job',updated=? WHERE status IN ('running','cancelling') AND updated<?",(time.time(),time.time()-75))
        c.execute("UPDATE jobs SET status='interrupted',error='Queued request expired after restart',updated=? WHERE status='queued' AND created<?",(time.time(),time.time()-180))

    def submit(self,owner,request):
        if not set(request.feature_keys)<=set(protocol()['prediction']['feature_whitelist']):raise ValueError('Unsupported ML feature')
        now=time.time();job_id=uuid4().hex
        with self.connection() as c:
            c.execute('BEGIN IMMEDIATE');self.recover(c)
            live="status IN ('queued','running','cancelling')"
            if c.execute(f'SELECT count(*) FROM jobs WHERE owner=? AND {live}',(str(owner),)).fetchone()[0]>=2:raise ValueError('Each user may have at most two live jobs')
            if c.execute(f'SELECT count(*) FROM jobs WHERE {live}').fetchone()[0]>=3:raise ValueError('Research queue is full; wait or cancel a job')
            if c.execute('SELECT count(*) FROM jobs WHERE owner=?',(str(owner),)).fetchone()[0]>=20:raise ValueError('20 saved jobs reached; export and remove old completed jobs before submitting')
            if sum(p.is_dir() for p in self.root.iterdir())>=200:raise ValueError('Global retained artifact quota reached (200 experiments); archive/export cleanup is required')
            directory=self.root/job_id;directory.mkdir();atomic(directory/'request.json',request.model_dump())
            source_root=Path(__file__).resolve().parents[3]
            names=['backend/app/services/research_prediction_service.py','backend/app/services/research_season_features.py','backend/app/services/research_model_worker.py','backend/app/services/batter_metric_contract.py','backend/app/services/discipline_service.py','data/research/research_workbench_eg_v1/protocol.json']
            snapshots={}
            for name in names:
                content=(source_root/name).read_bytes();target=directory/'code'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content);snapshots[name]=hashlib.sha256(content).hexdigest()
            atomic(directory/'code_manifest.json',snapshots)
            c.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?)',(job_id,str(owner),'queued',now,now,None,request.model_dump_json()))
        if self.executor:self.executor.submit(self.supervise,job_id)
        return self.get(owner,job_id)

    def _update(self,job_id,status,error=None):
        with self.connection() as c:c.execute('UPDATE jobs SET status=?,updated=?,error=? WHERE id=?',(status,time.time(),error,job_id))

    def _row(self,job_id):
        with self.connection() as c:return c.execute('SELECT * FROM jobs WHERE id=?',(job_id,)).fetchone()

    def get(self,owner,job_id):
        if not re.fullmatch('[0-9a-f]{32}',job_id):raise KeyError('Job not found')
        with self.connection() as c:
            self.recover(c);row=c.execute('SELECT * FROM jobs WHERE id=? AND owner=?',(job_id,str(owner))).fetchone()
        if not row:raise KeyError('Job not found')
        out=dict(row);out.pop('owner');out['request']=json.loads(out['request']);out['progress']=None
        try:out['progress']=json.loads((self.root/job_id/'progress.json').read_text(encoding='utf-8'))
        except (OSError,ValueError):pass
        if out['status']=='completed':
            out['progress']={'stage':'completed','percent':100}
            result=json.loads((self.root/job_id/'result.json').read_text(encoding='utf-8'))
            out['result']={k:v for k,v in result.items() if k not in {'predictions','splits'}}
        return out

    def list(self,owner):
        with self.connection() as c:
            self.recover(c);ids=[r[0] for r in c.execute('SELECT id FROM jobs WHERE owner=? ORDER BY created DESC LIMIT 20',(str(owner),))]
        return [self.get(owner,i) for i in ids]

    def cancel(self,owner,job_id):
        self.get(owner,job_id)
        with self.connection() as c:
            row=c.execute('SELECT status FROM jobs WHERE id=?',(job_id,)).fetchone()
            if row[0] in {'queued','running','cancelling'}:
                (self.root/job_id/'cancel').touch()
                c.execute("UPDATE jobs SET status=CASE WHEN status='queued' THEN 'cancelled' ELSE 'cancelling' END,updated=? WHERE id=?",(time.time(),job_id))
        return self.get(owner,job_id)

    def artifact(self,owner,job_id):
        row=self.get(owner,job_id)
        if row['status']!='completed':raise ValueError('Artifact is available only for completed jobs')
        return json.loads((self.root/job_id/'result.json').read_text(encoding='utf-8'))

    def remove(self,owner,job_id):
        row=self.get(owner,job_id)
        if row['status'] in {'queued','running','cancelling'}:raise ValueError('Cancel and wait before removing a live job')
        # Archive visibility only; preserve immutable evidence on disk.
        with self.connection() as c:c.execute('DELETE FROM jobs WHERE id=? AND owner=?',(job_id,str(owner)))

    def supervise(self,job_id):
        process=None
        try:
            wait_start=time.monotonic()
            while True:
                with self.connection() as c:
                    c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT status FROM jobs WHERE id=?',(job_id,)).fetchone()
                    if not row or row[0]!='queued':return
                    active=c.execute("SELECT count(*) FROM jobs WHERE status IN ('running','cancelling')").fetchone()[0]
                    if not active:
                        c.execute("UPDATE jobs SET status='running',updated=? WHERE id=?",(time.time(),job_id));break
                if time.monotonic()-wait_start>120:raise TimeoutError('Queue wait quota exceeded')
                time.sleep(.2)
            directory=self.root/job_id;env=dict(os.environ)
            for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:env[key]='1'
            with (directory/'worker.log').open('wb') as log:
                process=subprocess.Popen([sys.executable,'-m','app.services.research_model_worker',job_id],cwd=Path(__file__).resolve().parents[2],env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                started=time.monotonic()
                while process.poll() is None:
                    row=self._row(job_id)
                    if row['status']=='cancelling' or time.monotonic()-started>55:
                        cancelled=row['status']=='cancelling';process.terminate()
                        try:process.wait(timeout=2)
                        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=2)
                        self._update(job_id,'cancelled' if cancelled else 'timed_out',None if cancelled else '55 second worker deadline');return
                    with self.connection() as c:c.execute('UPDATE jobs SET updated=? WHERE id=?',(time.time(),job_id))
                    time.sleep(.15)
            row=self._row(job_id)
            if row['status']=='cancelling':self._update(job_id,'cancelled');return
            if process.returncode!=0:
                if process.returncode==124:self._update(job_id,'timed_out','55 second independent worker deadline');return
                reason=(directory/'worker.log').read_text(encoding='utf-8',errors='replace')[-1500:]
                raise RuntimeError(reason or f'Worker exited {process.returncode}')
            if not (directory/'result.json').exists():raise RuntimeError('Worker did not publish an artifact')
            self._update(job_id,'completed')
        except Exception as error:
            if process and process.poll() is None:process.kill();process.wait(timeout=2)
            self._update(job_id,'failed',str(error)[:1500])


_manager=None
_lock=Lock()
def manager():
    global _manager
    with _lock:
        if _manager is None:_manager=ResearchJobs()
    return _manager
