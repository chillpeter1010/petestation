import json
from pathlib import Path
from types import SimpleNamespace

import duckdb
import numpy as np
import pytest

from app.api.schemas.research_models import ModelFitRequest,MLJobRequest
from app.api.schemas.research_workbench import ResearchDataset
from app.services.research_model_service import fit_model
from app.services.research_prediction_service import build_temporal_cases,run_experiment
from app.services.research_job_service import ResearchJobs
from app.services.research_season_features import aggregate_local


def fixture_dataset(n=120):
    rng=np.random.default_rng(12);x=rng.normal(size=(n,2));y=2+3*x[:,0]-1.2*x[:,1]+rng.normal(0,.05,n)
    scope=dict(role='pitcher',grain='player_season',season=2026,start_date=None,end_date=None,filters={})
    definitions=[]
    for key in ['x1','x2','y','so','pa','ops','obp','slg']:
        definitions.append(dict(key=key,aliases=[],label=key,description=key,category='test',role='pitcher',unit='native',scale='native',kind='count' if key in {'so','pa'} else 'rate',numerator=None,denominator='PA',formula=key,formula_version='test',grains=['player_season'],aggregation='season',supported_filters=[],support_unit='players',minimum_support=1,source_id='raw',favorable_direction=None,lineage=[key],research_only=True))
    rows=[]
    for i in range(n):
        p=1/(1+np.exp(-(.2+.5*x[i,0]-.3*x[i,1])))
        vals=dict(x1=x[i,0],x2=x[i,1],y=y[i],so=int(rng.binomial(100,p)),pa=100,ops=.7+x[i,0]*.01,obp=.3+x[i,1]*.01,slg=.4+x[i,0]*.01-x[i,1]*.01)
        rows.append(dict(observation_id=f'pitcher:2026:{i+1}',player_id=i+1,name=f'Player {i+1}',teams=['PIT'],pitch_type=None,values={k:dict(value=float(v),status='available',supported_n=100,reason=None) for k,v in vals.items()}))
    return ResearchDataset.model_validate(dict(contract_version='research_workbench_v1',purpose='contract_fixture',dataset_version='test',scope_id='test',scope=scope,sources={'raw':dict(kind='contract_fixture',locator='test',version='test',input_fingerprint='test',source_through=None,fetched_at=None,scope=scope)},metrics=definitions,rows=rows,warnings=[]))


def request(dataset,**kwargs):
    return ModelFitRequest(role='pitcher',year=2026,dataset_version='test',observation_ids=[r.observation_id for r in dataset.rows],feature_keys=['x1','x2'],target_key='y',**kwargs)


def test_ols_numeric_coefficients_hc3_and_all_cases():
    d=fixture_dataset();out=fit_model(request(d),d)
    assert out['diagnostics']['n']==120
    assert out['coefficients'][0]['estimate']==pytest.approx(2,abs=.03)
    assert out['coefficients'][1]['estimate']==pytest.approx(3,abs=.03)
    assert out['coefficients'][2]['estimate']==pytest.approx(-1.2,abs=.03)
    assert out['diagnostics']['r_squared']>.99
    assert 'HC3' in out['diagnostics']['uncertainty']
    assert all(c['ci_low']<=c['estimate']<=c['ci_high'] for c in out['coefficients'])


@pytest.mark.parametrize('method',['ridge','elastic_net','spline','binomial','poisson','negative_binomial'])
def test_methods_finite_and_appropriate_uncertainty(method):
    d=fixture_dataset();r=request(d,method=method)
    if method in {'binomial','poisson','negative_binomial'}:r=r.model_copy(update={'target_key':'so','trials_key':'pa'})
    out=fit_model(r,d)
    assert all(np.isfinite(o['predicted']) for o in out['observations'])
    if method in {'ridge','elastic_net','spline'}:assert all(c['p_value'] is None for c in out['coefficients'])
    if method=='binomial':assert all(0<=o['probability']<=1 for o in out['observations'])
    if method in {'poisson','negative_binomial'}:assert out['diagnostics']['exposure_key']=='pa'


def test_scope_version_identity_metadata_and_glm_guards():
    d=fixture_dataset();r=request(d)
    with pytest.raises(RuntimeError):fit_model(r.model_copy(update={'dataset_version':'wrong'}),d)
    with pytest.raises(ValueError):fit_model(r.model_copy(update={'observation_ids':['unknown']}),d)
    with pytest.raises(ValueError):fit_model(r.model_copy(update={'role':'batter'}),d)
    with pytest.raises(ValueError):fit_model(r.model_copy(update={'method':'binomial','target_key':'y','trials_key':'pa'}),d)
    with pytest.raises(ValueError):fit_model(r.model_copy(update={'feature_keys':['obp','slg'],'target_key':'ops'}),d)
    with pytest.raises(ValueError):ModelFitRequest.model_validate({**r.model_dump(),'feature_keys':['x1']*9})


def test_complete_cases_small_sample_zero_variance_rank():
    d=fixture_dataset();r=request(d)
    for row in d.rows[:10]:row.values['x1']=row.values['x1'].model_copy(update={'value':None,'status':'missing','reason':'missing'})
    assert fit_model(r,d)['diagnostics']['n']==110
    with pytest.raises(ValueError):fit_model(r.model_copy(update={'observation_ids':[row.observation_id for row in d.rows[:30]]}),d)
    for row in d.rows:row.values['x2'].value=row.values['x1'].value
    with pytest.raises(ValueError,match='Rank-deficient'):fit_model(r,d)
    for row in d.rows:row.values['x2'].value=1
    with pytest.raises(ValueError,match='Constant'):fit_model(r,d)


def temporal_loader(test_shift=0):
    def load(year,role):
        assert year in range(2021,2025)
        return dict(dataset_version=f'{role}-{year}',source_through=f'{year}-09-30',signature=[],rows=[dict(player_id=i,name=f'P{i}',pa=150,avg_ev=80+i*.2+(year-2021)*5,k_pct=10+i*.1,woba=.25+i*.001+(year-2021)*.01+(test_shift if year==2024 else 0)) for i in range(50)])
    return load


def test_temporal_roles_cutoffs_attrition_and_unavailable_features():
    loader=temporal_loader();s,c,m=build_temporal_cases('batter',['avg_ev','k_pct'],loader)
    assert s['train'][0]['feature_year']==2021 and s['train'][0]['label_year']==2022
    assert s['test'][0]['label_year']==2024
    assert c['train']['included']==50
    assert set(m)=={'2021','2022','2023','2024'}
    with pytest.raises(ValueError):build_temporal_cases('batter',['future_target'],loader)
    def missing(year,role):
        data=loader(year,role)
        if year==2022:data['rows']=data['rows'][2:];data['rows'][0]['woba']=None
        return data
    _,coverage,_=build_temporal_cases('batter',['avg_ev'],missing)
    assert coverage['train']['missing_or_low_next_season']==2
    assert coverage['train']['missing_target']==1


def test_selection_before_test_scaler_train_only_and_common_cases():
    events=[];request=MLJobRequest(role='batter',feature_keys=['avg_ev','k_pct'])
    a=run_experiment(request,lambda stage,p:events.append(stage),lambda s:events.append('selection-saved'),temporal_loader())
    b=run_experiment(request,loader=temporal_loader(3))
    assert events.index('selection-saved')<events.index('historical test diagnostics')
    assert a['selection']['selected']==b['selection']['selected']
    assert a['selection']['development']==b['selection']['development']
    assert a['comparison'][0]['test']['mae']!=b['comparison'][0]['test']['mae']
    assert next(d for d in a['selection']['development'] if d['model']=='ridge_alpha_0.1')['preprocessing']['training_mean'][0]==pytest.approx(84.9)
    assert len({r['player_id'] for r in a['predictions']})==50
    assert len(a['predictions'])==50*10
    assert all(r['label_year']==2024 for r in a['predictions'])


def test_job_ownership_cancel_quotas_and_restart(tmp_path):
    jobs=ResearchJobs(tmp_path,dispatch=False);r=MLJobRequest(role='batter',feature_keys=['avg_ev'])
    a=jobs.submit('alice',r)
    with pytest.raises(KeyError):jobs.get('bob',a['id'])
    with pytest.raises(KeyError):jobs.cancel('bob',a['id'])
    with pytest.raises(KeyError):jobs.artifact('bob',a['id'])
    assert jobs.cancel('alice',a['id'])['status']=='cancelled'
    b=jobs.submit('alice',r);jobs.submit('alice',r)
    with pytest.raises(ValueError,match='two live'):jobs.submit('alice',r)
    jobs.submit('bob',r)
    with pytest.raises(ValueError,match='queue is full'):jobs.submit('charlie',r)
    with jobs.connection() as c:c.execute("UPDATE jobs SET status='running',updated=0 WHERE id=?",(b['id'],))
    assert jobs.get('alice',b['id'])['status']=='interrupted'
    with pytest.raises(KeyError):jobs.get('alice','../request.json')


def test_local_event_aggregate_both_roles_missingness_and_terminal(tmp_path):
    path=tmp_path/'MLB2026/mlb_2026.duckdb';path.parent.mkdir()
    with duckdb.connect(str(path)) as c:
        c.execute('CREATE TABLE pitches(game_type VARCHAR,game_pk INT,game_date DATE,at_bat_number INT,pitch_number INT,batter INT,pitcher INT,description VARCHAR,events VARCHAR,bb_type VARCHAR,pitcher_team VARCHAR,batter_team VARCHAR,launch_speed DOUBLE,launch_angle DOUBLE,launch_speed_angle DOUBLE,woba_value DOUBLE,woba_denom DOUBLE)')
        c.executemany("INSERT INTO pitches VALUES ('R',1,'2026-04-01',?,1,10,20,?,?,?,'PIT','NYY',?,?,?,?,?)",[
            (1,'hit_into_play','double','line_drive',100.,15.,5.,1.2,1.),
            (2,'ball','walk',None,None,None,None,.7,1.),
            (3,'swinging_strike','strikeout',None,None,None,None,0.,1.),
            (4,'hit_into_play','sac_bunt','ground_ball',None,None,None,None,None)])
        c.execute("INSERT INTO pitches VALUES ('R',99,'2027-04-01',1,1,10,20,'hit_into_play','home_run','fly_ball','PIT','NYY',110,20,6,2,1)")
    for role in ['pitcher','batter']:
        row=aggregate_local(2026,role,tmp_path)['rows'][0]
        assert row['pa']==4 and row['ab']==2 and row['hits']==1
        assert row['avg']==.5 and row['slg']==1
        assert row['obp']==pytest.approx(2/3)
        assert row['woba']==pytest.approx(1.9/3)
        assert row['hard_hit_pct']==50 # includes BBE without EV in denominator
        assert row['pull_pct'] is None and row['xba_local'] is None
        assert row['chase_pct'] is None


def test_pitcher_adapter_numeric_ip_and_source_gap(tmp_path,monkeypatch):
    import app.services.pitcher_regression_service as service
    local={'source_through':'2026-09-30','direction_state':'stale','rows':[{'player_id':1,'name':'P1','teams':['PIT'],'pitches':100,'pa':30,'ab':20,'bbe':15,'swings':40,'woba':.3,'direction_n':1,'pull_pct':50}]}
    monkeypatch.setattr(service,'get_local_features',lambda *args:local)
    monkeypatch.setattr(service,'get_pitcher_metric_explorer',lambda *args:{'rows':[{'player_id':1,'name':'P1','metrics':{'ip':6.1,'games':3,'starts':2}}],'source_status':{'basic':'current'},'warnings':[]})
    d=service.compute_dataset(2026,tmp_path,'test')
    assert d.rows[0].values['ip'].value==pytest.approx(19/3)
    assert d.rows[0].values['woba'].value==.3
    assert d.rows[0].values['ev50_allowed'].status=='not_collected'
    assert d.rows[0].values['pull_pct'].status=='stale'
    assert len({m.key for m in d.metrics})==len(d.metrics)


def test_worker_rejects_changed_code_before_training(tmp_path,monkeypatch):
    from app.services import research_model_worker as worker
    job_id='a'*32;directory=tmp_path/'research/workbench_eg_v1/jobs'/job_id;directory.mkdir(parents=True)
    (directory/'code_manifest.json').write_text(json.dumps({'backend/app/services/research_prediction_service.py':'wrong-hash'}),encoding='utf-8')
    monkeypatch.setattr(worker.settings,'data_dir',tmp_path)
    with pytest.raises(RuntimeError,match='changed after submission'):worker.main(job_id)


def test_supervisor_cancels_a_running_process(tmp_path,monkeypatch):
    import app.services.research_job_service as service
    jobs=ResearchJobs(tmp_path,dispatch=False);job=jobs.submit('owner',MLJobRequest(role='batter',feature_keys=['avg_ev']))
    class Process:
        returncode=None
        def __init__(self,*args,**kwargs):jobs.cancel('owner',job['id'])
        def poll(self):return self.returncode
        def terminate(self):self.returncode=-1
        def wait(self,timeout=None):return self.returncode
        def kill(self):self.returncode=-1
    monkeypatch.setattr(service.subprocess,'Popen',Process)
    jobs.supervise(job['id'])
    assert jobs.get('owner',job['id'])['status']=='cancelled'


def test_atomic_retry_windows_reader_lock_preserves_previous(tmp_path,monkeypatch):
    from app.services.research_model_worker import atomic
    path=tmp_path/'progress.json';atomic(path,{'percent':1});replace=Path.replace;calls=[]
    def locked(self,target):
        calls.append(1)
        if len(calls)<3:
            assert json.loads(path.read_text())=={'percent':1}
            raise PermissionError('Windows reader holds destination')
        return replace(self,target)
    monkeypatch.setattr(Path,'replace',locked)
    atomic(path,{'percent':2})
    assert json.loads(path.read_text())=={'percent':2}
    assert len(calls)==3
    assert not list(tmp_path.glob('*.tmp'))
