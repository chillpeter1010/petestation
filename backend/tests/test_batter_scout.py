import json

import pytest

from app.services.batter_scout_service import (
    VERSION, VOCABULARY, digest, enrich_cells, paragraphs, read_scout, select_tags,
)


def cell(metric, pr, value=50., n=100, context='All_all', reference_n=100):
    return dict(context=context,metric=metric,value=value,pr=pr,n=n,denominator_n=n,
                reference_n=reference_n,reference_member=n>=20,status='reference' if n>=20 else 'small_sample_observation',
                source='local_pitch',coverage=1.)


def test_compact_vocabulary_merges_correlated_and_complementary_observations():
    rows=enrich_cells([cell('avg_bat_speed',95),cell('ev90',98),
                       cell('contact_pct',92),cell('whiff_pct',92),cell('k_pct',60)],'2026-09-27')
    tags=select_tags(rows,'All_all')
    assert len(VOCABULARY)==28 and len({r['id'] for r in VOCABULARY})==28
    assert len({r['facet'] for r in VOCABULARY})==6
    assert sum(t['facet']=='power' for t in tags)==1
    contact=next(t for t in tags if t['metric']=='contact_pct')
    assert contact['evidence_ids']==['All_all:contact_pct','All_all:whiff_pct','All_all:k_pct']


def test_unrounded_threshold_and_sparse_observations_do_not_displace_supported_tags():
    rows=enrich_cells([cell('avg_bat_speed',79.999999),cell('pull_pct',85),
                       cell('lined_up_pct',100,n=2),cell('ops',100,n=0)],'2026-09-27')
    tags=select_tags(rows,'All_all')
    assert [t['metric'] for t in tags]==['pull_pct']
    assert not tags[0]['provisional']
    small=select_tags([rows[2]],'All_all')
    assert small[0]['provisional'] and len(small)==1


def test_narratives_preserve_evidence_context_missingness_and_source_clocks():
    rows=[cell('avg_bat_speed',82,value=74.2),cell('sweet_spot_pct',15,value=29.4),
          cell('ops',8,value=.425,context='L_all'),cell('ops',40,value=.658,context='R_all')]
    rows[0]['source']='official_competitive_summary'
    rows=enrich_cells(rows,'2026-09-27')
    assert rows[0]['source_through'] is None and rows[1]['source_through']=='2026-09-27'
    parts=paragraphs(rows,'All_all')
    assert len(parts)==3 and parts[1]['empty_reason']
    assert len(parts[0]['sentences'][0]['evidence_ids'])==2 # contrasting supported evidence
    ids={c['id'] for c in rows}
    assert all(set(s['evidence_ids'])<=ids for p in parts for s in p['sentences'])
    assert all('上壘加長打率' in s['text'] for s in parts[2]['sentences'])
    assert not select_tags(rows,'All_offspeed')


def test_snapshot_reader_identity_integrity_and_missing_year(tmp_path):
    run='a'*64
    root=tmp_path/'research'/VERSION/'2026'
    out=root/'runs'/run
    out.mkdir(parents=True)
    player=dict(player_id=7,run_id=run)
    index=dict(version=VERSION,year=2026,run_id=run,player_hashes={'7':digest(player)})
    (out/'7.json').write_text(json.dumps(player),encoding='utf-8')
    (out/'index.json').write_text(json.dumps(index),encoding='utf-8')
    (root/'current.json').write_text(json.dumps(dict(run_id=run,index_sha256=digest(index))),encoding='utf-8')
    assert read_scout(2026,7,tmp_path)['player_id']==7
    assert 'player_hashes' not in read_scout(2026,root=tmp_path)
    with pytest.raises(KeyError):read_scout(2026,8,tmp_path)
    with pytest.raises(FileNotFoundError):read_scout(2025,root=tmp_path)
    (out/'7.json').write_text(json.dumps(dict(player_id=8,run_id=run,changed=True)),encoding='utf-8')
    with pytest.raises(ValueError,match='完整性'):read_scout(2026,7,tmp_path)
