import json
from app.services import batter_standard_service as standard


def row(**values):
    return {**dict.fromkeys(standard.COUNTS,0),**values}


def test_total_rates_use_counts_and_baseball_rounding_not_average_rates():
    total=standard.sum_rows([row(AB=100,H=10,TB=10,BB=0,HBP=0,SF=0),row(AB=10,H=10,TB=40,BB=10,HBP=0,SF=0)])
    assert total['AVG']=='0.182'
    assert total['OBP']=='0.250'
    assert total['SLG']=='0.455'
    assert total['OPS']=='0.705'
    assert standard.sum_rows([row(AB=256,H=44,TB=80,BB=28,HBP=8,SF=2)])['SLG']=='0.313'
    missing=row(AB=10,H=2,TB=None)
    assert standard.sum_rows([missing])['SLG'] is None


def test_transfer_overall_row_is_not_counted_again():
    splits=[{'season':'2022','team':{'name':'A'},'stat':{'plateAppearances':436}},
            {'season':'2022','team':{'name':'B'},'stat':{'plateAppearances':228}},
            {'season':'2022','numTeams':2,'stat':{'plateAppearances':664}}]
    person=standard.normalize_person({'id':1,'stats':[{'type':{'displayName':'yearByYear'},'group':{'displayName':'hitting'},'splits':splits}]})
    assert len(person['rows'])==1
    assert person['rows'][0]['PA']==664


def test_selected_year_excludes_future_seasons_and_cached_data_is_immutable(tmp_path,monkeypatch):
    monkeypatch.setattr(standard.settings,'data_dir',tmp_path)
    root=tmp_path/'Batter/standard';root.mkdir(parents=True)
    person={'rows':[dict(year=2025,teams='A',**row(AB=100,H=20,TB=30)),dict(year=2026,teams='A',**row(AB=10,H=5,TB=10))],
            'career':{'PA':999,'AVG':'.227'}}
    (root/'person.json').write_text(json.dumps(person))
    (root/'index.json').write_text(json.dumps({'players':{'1':{'path':'person.json','sha256':'content1','source':{'url':'https://statsapi.mlb.com'}}}}))
    (root/'current.json').write_text(json.dumps({'snapshot_path':'index.json'}))
    earlier=standard.get_batter_standard(1,2025)
    assert len(earlier['rows'])==1
    assert earlier['total']['AVG']=='0.200'
    assert earlier['total_method']=='sum_count_fields_through_selected_year'
    current=standard.get_batter_standard(1,2026)
    assert current['total']['PA']==999
    current['total']['PA']=0;current['rows'].clear()
    assert standard.get_batter_standard(1,2026)['total']['PA']==999
    assert len(standard.get_batter_standard(1,2026)['rows'])==2
    assert standard.get_batter_standard(2,2026)['state']=='unavailable'
