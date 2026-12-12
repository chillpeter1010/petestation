"""D1-D3 precise source/mathematical contracts; no account or browser fixtures."""
from copy import deepcopy
import json
import math
from pathlib import Path
import duckdb
import pytest
from app.services import batter_similarity_service as service,batter_similarity_data as data
from app.services.batter_similarity_contract import VERSION,MODES,GROUPS,SCALARS,fields
from app.repositories.pitch_repository import get_season_duckdb_path

def row(pid):
    values={}
    raw=dict(swing_pct=40+pid,chase_pct=20+2*pid,whiff_pct=15+pid,bb_pct=7+pid,avg_ev=85+pid,barrel_pct=5+pid,
        avg_la=8+pid,avg_bat_speed=65+pid,swing_length=6+pid*.2,woba=.25+pid*.02,avg=.22+pid*.01,iso=.1+pid*.02,k_pct=15+pid)
    for key,value in raw.items():values[key]=data.cell(value,600,'local','fixture denominator')
    for group,spec in GROUPS.items():
        rates=[40-pid,30+pid,20,10,0] if group=='trajectory' else [40+pid,35-pid,25,0] if group=='direction' else [20-pid,60+2*pid,20-pid,0]
        for key,value in zip(spec['keys'],rates):values[key]=data.cell(value,600,'local','all source events')
    return dict(player_id=pid,name=f'Batter {pid}',teams=['X','Y'] if pid==1 else ['X'],bat_side='L' if pid%2 else 'R',pa=500+pid*20,pitches=2000,bbe=600,source_through='2026-09-27',values=values)

@pytest.fixture
def inventory(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'signature',lambda year,root:dict(frozen=True,year=year))
    body=dict(version=VERSION,year=2026,source=dict(frozen=True,year=2026),sources={'local':dict(kind='local_derived',definition='fixture',source_through='2026-09-27',fetched_at=None,input_version='fixture')},
        rows=[row(i) for i in range(1,6)],registry_count=117,admitted_fields=sorted({f['key'] for m in MODES for f in fields(m)}),coverage={},identity_audit={})
    path=data.directory(tmp_path)/'2026.json';path.parent.mkdir(parents=True)
    def save():
        body['dataset_version']=data.digest({k:v for k,v in body.items() if k!='dataset_version'});path.write_text(json.dumps(body),encoding='utf-8')
    save();return tmp_path,path,body,save

def test_scalar_independent_family_formula_and_symmetric_fixed_reference(inventory):
    root,_,_,_=inventory;ranked=service.search(2026,1,'discipline',root=root)
    detail=service.comparison(2026,1,2,'discipline',root=root);ref=ranked['reference'];a=row(1);b=row(2)
    sq=lambda key:((b['values'][key]['value']-a['values'][key]['value'])/ref['scales'][key]['scale'])**2
    expected=math.sqrt(((sq('swing_pct')+sq('chase_pct'))/2+sq('whiff_pct')+sq('bb_pct'))/3)
    assert detail['candidate']['distance']==pytest.approx(expected)
    reverse=service.comparison(2026,2,1,'discipline',root=root)
    assert reverse['candidate']['distance']==pytest.approx(expected)
    assert sum(f['distance_squared_contribution'] for f in detail['features'])==pytest.approx(expected**2)
    assert 1 not in [r['player_id'] for r in ranked['candidates']]
    assert ranked['query_player']['teams']==['X','Y']

def test_composition_independent_hellinger_unknown_mass_and_zero(inventory):
    root,_,body,save=inventory
    body['rows'][0]['values']['gb_pct']['value']=29.;body['rows'][0]['values']['type_unknown_pct']['value']=10.
    for key in GROUPS['trajectory']['keys']:body['rows'][0]['values'][key]['coverage']=.9
    save()
    a=body['rows'][0];b=body['rows'][1];keys=GROUPS['trajectory']['keys']
    expected=math.sqrt(sum((math.sqrt(a['values'][k]['value']/100)-math.sqrt(b['values'][k]['value']/100))**2 for k in keys)/2)
    detail=service.comparison(2026,1,2,'trajectory',root=root)
    assert detail['candidate']['distance']==pytest.approx(expected)
    assert sum(f['distance_squared_contribution'] for f in detail['features'])==pytest.approx(expected**2)
    assert next(f for f in detail['features'] if f['key']=='type_unknown_pct')['query']==10
    assert service.eligibility(row(1),'trajectory',100) is None # Zero unknown bucket is a real zero.
    broken=row(1);broken['values']['gb_pct']['value']=100
    assert '分布分母' in service.eligibility(broken,'trajectory',100)

@pytest.mark.parametrize('change',[
    lambda r:r['values']['chase_pct'].update(value=None),
    lambda r:r['values']['chase_pct'].update(supported_n=74),
    lambda r:r['values']['chase_pct'].update(coverage=.79),
    lambda r:r['values']['chase_pct'].update(value=float('nan'))])
def test_incomplete_candidate_is_excluded_without_dimension_discount(inventory,change):
    root,_,body,save=inventory;change(body['rows'][1])
    if math.isnan(body['rows'][1]['values']['chase_pct']['value'] or 0):assert service.eligibility(body['rows'][1],'discipline',100);return
    save();ranked=service.search(2026,1,root=root)
    assert 2 not in [r['player_id'] for r in ranked['candidates']]
    unavailable=service.search(2026,2,root=root);assert unavailable['state']=='unavailable' and not unavailable['candidates']

def test_population_scope_identity_and_version_guards(inventory):
    root,_,_,_=inventory
    options=service.options(2026,root=root);assert all(m['available'] for m in options['modes'])
    a=service.search(2026,1,root=root);repeat=service.search(2026,1,root=root);assert a==repeat
    higher=service.search(2026,1,minimum_pa=570,root=root)
    assert higher['reference']['reference_id']!=a['reference']['reference_id'] and higher['reference']['reference_n']==2
    with pytest.raises(service.SnapshotUnavailable):service.comparison(2026,1,2,expected_version='stale',root=root)
    with pytest.raises(ValueError):service.comparison(2026,1,1,root=root)
    with pytest.raises(KeyError):service.search(2026,999,root=root)
    with pytest.raises(ValueError):service.search(2026,1,mode='pitch_shape',root=root)
    assert all(m['kind']=='scalar' for m in options['modes'] if m['key'] in ['discipline','contact','bat_tracking','performance'])
    assert 'air_pct' not in GROUPS['trajectory']['keys'] and 'ops' not in MODES['performance']['keys']

def test_stale_tampered_or_ambiguous_snapshot_never_rebuilds(inventory,monkeypatch):
    root,path,body,save=inventory
    monkeypatch.setattr(data,'get_local_features',lambda *a:(_ for _ in ()).throw(AssertionError('GET cannot build')))
    before=path.read_bytes();service.options(2026,root=root);assert path.read_bytes()==before
    body['rows'].append(deepcopy(body['rows'][0]));save()
    with pytest.raises(service.SnapshotUnavailable):service.options(2026,root=root)
    body['rows'].pop();save()
    monkeypatch.setattr(service,'signature',lambda year,root:dict(changed=True,year=year))
    with pytest.raises(service.SnapshotUnavailable):service.options(2026,root=root)
    path.unlink()
    with pytest.raises(service.SnapshotUnavailable):service.search(2026,1,root=root)
    assert not path.exists()

def test_identity_audit_ignores_identical_duplicates_but_refuses_conflicts(tmp_path):
    path=get_season_duckdb_path(2026,tmp_path);path.parent.mkdir(parents=True)
    with duckdb.connect(str(path)) as c:
        c.execute('CREATE TABLE pitches(game_type VARCHAR,game_date DATE,game_pk INT,at_bat_number INT,pitch_number INT,batter INT,description VARCHAR,stand VARCHAR)')
        c.execute("INSERT INTO pitches VALUES ('R','2026-04-01',1,1,1,1,'ball','L'),('R','2026-04-01',1,1,1,1,'ball','L')")
    audit,sides=data.identity_audit(2026,tmp_path);assert audit['identical_duplicates']==1 and sides[1]=='L'
    with duckdb.connect(str(path)) as c:c.execute("INSERT INTO pitches VALUES ('R','2026-04-01',1,1,1,1,'foul','L')")
    with pytest.raises(ValueError,match='conflicting'):data.identity_audit(2026,tmp_path)

def test_modes_have_same_feature_set_for_every_candidate_and_no_zero_imputation(inventory):
    root,_,body,save=inventory
    for r in body['rows']:
        for key in GROUPS['direction']['keys']:r['values'].pop(key)
    save();options=service.options(2026,root=root)
    direction=next(m for m in options['modes'] if m['key']=='direction')
    assert not direction['available'] and direction['eligible_count']==0
    assert service.search(2026,1,'direction',root=root)['state']=='unavailable'
    assert service.search(2026,1,'discipline',root=root)['state']=='available'

def test_offline_refresh_repairs_changed_source_once_and_never_creates_unpublished_year(inventory,monkeypatch):
    root,path,body,save=inventory;calls=[]
    assert service.refresh_existing_snapshot(2025,root)['status']=='skipped'
    assert service.refresh_existing_snapshot(2026,root)['rebuilt'] is False
    current=dict(changed=True,year=2026)
    monkeypatch.setattr(service,'signature',lambda year,root:current)
    def rebuild(year,root):
        calls.append(year);body['source']=current;save();return body
    monkeypatch.setattr(data,'build',rebuild)
    assert service.refresh_existing_snapshot(2026,root)['rebuilt'] is True
    assert service.options(2026,root=root)['modes'][0]['available']
    assert service.refresh_existing_snapshot(2026,root)['rebuilt'] is False
    assert calls==[2026]

def test_failed_fetch_keeps_verified_supplement_but_rejects_tampered_snapshot(tmp_path,monkeypatch):
    import hashlib
    from app.services import batter_supplement_source_service as supplements
    rates={k:0 for k in supplements.BATTED_RATES}
    # A valid all-ground-ball, all-pull source with explicit support.
    rates.update(gb_rate=1,pull_rate=1,pull_gb_rate=1)
    header=['id','name','year','bbe',*rates]
    content=(','.join(header)+'\n'+','.join(map(str,[1,'Test',2026,100,*rates.values()]))+'\n').encode()
    rows,metrics=supplements.parse_source(content,'batted_ball',2026)
    folder=supplements.source_directory('batted_ball',2026,tmp_path);folder.mkdir(parents=True)
    raw=folder/'raw.csv';raw.write_bytes(content);snapshot_id=hashlib.sha256(content).hexdigest()
    source=dict(kind='batted_ball',year=2026,game_type='R',scope_filters={},grain='player_season',snapshot_id=snapshot_id,
        raw_path=str(raw),rows=deepcopy(rows),fields=metrics,collection_state={'status':'stale'})
    (folder/'current.json').write_text(json.dumps(dict(snapshot_id=snapshot_id,status='available')),encoding='utf-8')
    monkeypatch.setattr(data,'read_supplement_source',lambda *a:deepcopy(source))
    verified=data.verified_supplement('batted_ball',2026,tmp_path)
    assert verified['rows']==rows and verified['collection_state']['status']=='stale'
    source['rows'][0]['values']['bbe']=999
    with pytest.raises(ValueError,match='parsed content'):data.verified_supplement('batted_ball',2026,tmp_path)
    source['rows']=rows;raw.write_bytes(content+b'\n')
    with pytest.raises(ValueError,match='raw hash'):data.verified_supplement('batted_ball',2026,tmp_path)
