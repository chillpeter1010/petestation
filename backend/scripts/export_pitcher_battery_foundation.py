"""Publish partial18.1–18.5 completion without running later stages."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.export_decision_model_patch import load_project, change_field
from scripts import build_pitcher_battery_foundation as b


def update(stage):
    path, text, begin, end, project, decoder = load_project()
    archive = b.OUT / 'project_at_start.json'
    if not archive.exists():
        b.v0.save(archive, project)
    segment = text[begin:end]
    if stage == 'finish':
        report = b.v0.read(b.SAMPLE)
        assert report['completed_slices'] == [f'18.{i}' for i in range(1, 6)]
        assert b.v0.read(b.OUT / 'audit.json')['passed']
        assert not report['full_v1_battery_replay'] and not report['calibrated']
    for sid in ['18'] + [f'18.{i}' for i in range(1, 6)]:
        match = re.search(r'"id"\s*:\s*' + re.escape(json.dumps(sid)) + r'\s*,', segment)
        at = segment.rfind('{', 0, match.start())
        item, finish = decoder.raw_decode(segment, at)
        state = 'in_progress' if sid == '18' else 'done' if stage == 'finish' else 'in_progress' if sid == '18.1' else 'planned'
        block = change_field(segment[at:finish], 'status', state, decoder)
        verification = '2026-11-23：18.1–18.5資料契約／過去角色容量／固定恢復規則與合成情境完成；18.6–18.8未開始，無fit或完整v1重播，v0留版。' if stage == 'finish' else '2026-11-23：使用者授權18.1–18.5，依序執行；止於18.5。'
        if state != 'planned':
            block = change_field(block, 'verification', verification, decoder)
        segment = segment[:at] + block + segment[finish:]
    done = 84 if stage == 'finish' else 79
    summary = f'18.1–18.5{"已交付" if stage == "finish" else "開始執行"}，進度{done}/100，18主項in_progress。保留17固定原型，新增嚴格過去用法／長先發與跨角色容量，以及固定非線性恢復／慢性負荷候選；18.6校準、18.7完整回放、18.8畫面未開始，2025封存。'
    next_step = '下一項18.6：先依18.1可識別性與觀測目標契約，裁決哪些少量參數可校準，否則保留固定規則／敏感度；18.7再完整v0/v1回放、18.8畫面。本輪止於18.5，未自動開始18.6，17原畫面仍待使用者驗收。' if stage == 'finish' else '依18.1–18.5分段完成資料、角色／容量與恢復基礎；不提前開始18.6–18.8或19。'
    segment = change_field(segment, 'summary', summary, decoder)
    segment = change_field(segment, 'next_step', next_step, decoder)
    segment = change_field(segment, 'updated_at', b.DATE, decoder)
    result = change_field(text[:begin] + segment + text[end:], 'updated_at', b.DATE, decoder)
    current = next(p for p in json.loads(result)['projects'] if p['id'] == project['id'])
    assert len(current['slices']) == 100 and sum(s['status'] == 'done' for s in current['slices']) == done
    for sid in ['18.6', '18.7', '18.8', '19']:
        assert next(s for s in current['slices'] if s['id'] == sid)['status'] == 'planned'
    original = b.v0.read(archive)
    for old in original['slices']:
        if old['id'] not in ['18'] + [f'18.{i}' for i in range(1, 6)]:
            assert old == next(s for s in current['slices'] if s['id'] == old['id']), old['id']
    assert [p for p in json.loads(text)['projects'] if p['id'] != project['id']] == [p for p in json.loads(result)['projects'] if p['id'] != project['id']]
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    print(f'Tracker{done}/100;18 parent in_progress, stop18.5; later tasks planned', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['start', 'finish'])
    update(parser.parse_args().stage)
