"""Read-only diagnosis of v0 RP floors; no parameter change or model fitting."""
import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'data/research/pitcher_battery_role_diagnostic_v1'
SAMPLE = ROOT / 'data/sample/petehub_pitcher_battery_role_diagnostic_v1.json'


def update_plan():
    """Refine planned18 without executing it or rewriting frozen17 publication code."""
    import re
    from scripts.export_decision_model_patch import load_project, change_field
    path, text, begin, end, project, decoder = load_project()
    segment = text[begin:end]
    match = re.search(r'"id"\s*:\s*"18"\s*,', segment)
    start = segment.rfind('{', 0, match.start())
    item, finish = decoder.raw_decode(segment, start)
    assert item['status'] == 'planned'
    item['deliverable'] = '辨識嚴格過去的後援用法與重複長先發證據，分開個人負荷容量與當日恢復比例；補跨角色容量傳遞、連投／長出賽恢復及累積債務的固定規則對照，再以過去資料研究GAM／階層校準。'
    item['acceptance'] = '不以一局慣常用球等同最大耐力，不因曾先發永久加成；區分假先發、長中繼與晚局角色代理，保留資料時效。先修每兩日正常出賽仍機械性累債的配置，再檢查角色／月份／轉任穩定性；不能拿v0的0或退場當耗盡真值，2025封存。'
    block = json.dumps(item, ensure_ascii=False, indent=2).replace('\n', '\n      ')
    segment = segment[:start] + block + segment[finish:]
    segment = change_field(segment, 'next_step', '本輪只完成17後援觸底唯讀診斷，79/92不變；17畫面仍由使用者驗收。18 planned優先分開負荷容量／當日恢復、承接重複長先發與多局RP證據、校準連投與累積債務；不以一局用量當耐力，未自動開跑18、未改v0或開封2025。', decoder)
    result = text[:begin] + segment + text[end:]
    before, after = json.loads(text), json.loads(result)
    assert [x for x in before['projects'] if x['id'] != project['id']] == [x for x in after['projects'] if x['id'] != project['id']]
    with path.open('w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    manifest = OUT / 'source_manifest.json'
    if manifest.exists():
        value = json.loads(manifest.read_text('utf-8'))
        value[Path(__file__).relative_to(ROOT).as_posix()] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        save(manifest, value)
    print('Planned18 scope updated in UTF-8;79/92 unchanged, no model execution.')


def summarize(frame, by):
    rows = []
    for key, group in frame.groupby(by, sort=True, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(by, key)), 'n': len(group), 'zero_exit': int(group.exit.eq(0).sum()),
                     'zero_exit_rate': float(group.exit.eq(0).mean()), 'zero_opening': int(group.opening.eq(0).sum()),
                     'opening_median': float(group.opening.median()), 'pitches_median': float(group.pitches.median()),
                     'budget_median': float(group.budget.median())})
    return rows


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + '\n', 'utf-8')


def main():
    c = duckdb.connect(config={'threads': 2, 'memory_limit': '1GB'})
    f = pd.read_parquet(ROOT / 'data/research/pitcher_battery_prototype_v1/appearances_2024.parquet')
    f = f[f.role.eq('RP') & f.game_type.eq('R') & f.exit.notna()].copy()
    history = c.execute('''SELECT pitcher_id,appearance_id,role,available_at,entry_at,entry_inning,
        actual_pitches,bf,outs FROM read_parquet(?) WHERE year BETWEEN2021 AND2024
        AND available_at IS NOT NULL AND actual_pitches IS NOT NULL AND coalesce(bad_timing,0)=0
        ORDER BY pitcher_id,available_at,appearance_id'''.replace('BETWEEN2021', 'BETWEEN 2021').replace('AND2024', 'AND 2024'),
        [str(ROOT / 'data/research/decision_role_observation_v2/appearance_history.parquet')]).fetchdf()
    groups = {pid: g for pid, g in history.groupby('pitcher_id', sort=False)}
    profiles = []
    for row in f.itertuples():
        past = groups[row.pitcher_id]
        past = past[past.available_at.lt(row.entry_at)]
        assert past.available_at.lt(row.entry_at).all()
        rp = past[past.role.eq('RP')].tail(10)
        n = len(rp)
        long_share = float((rp.actual_pitches.ge(35) | rp.outs.ge(6)).mean()) if n else 0.
        median_bf = float(rp.bf.median()) if n else 0.
        late9 = float(rp.entry_inning.ge(9).mean()) if n else 0.
        setup = float(rp.entry_inning.between(7, 8).mean()) if n else 0.
        if n < 5:
            usage = 'insufficient_prior_RP'
        elif long_share >= .3 or median_bf >= 7:
            usage = 'long_bulk_usage_proxy'
        elif n >= 10 and late9 >= .5 and median_bf <= 6:
            usage = 'closer_usage_proxy'
        elif n >= 10 and setup >= .6 and median_bf <= 6:
            usage = 'setup_usage_proxy'
        else:
            usage = 'other_short_middle_usage'
        starts = past[past.role.eq('SP')]
        substantial = starts[starts.actual_pitches.ge(60) & starts.outs.ge(12) & starts.bf.ge(15)]
        recent = substantial[substantial.available_at.ge(row.entry_at - 365 * 86400)]
        profiles.append({'appearance_id': row.appearance_id, 'usage_proxy': usage,
                         'prior_RP_n': n, 'prior_long_share': long_share,
                         'prior_substantial_SP_n': len(substantial), 'prior_recent_substantial_SP_n': len(recent),
                         'last_substantial_SP_days': float((row.entry_at - substantial.available_at.max()) / 86400) if len(substantial) else None,
                         'prior_SP_evidence': 'at_least5_substantial_starts' if len(substantial) >= 5 else 'not_established_in_observed_window'})
    frame = f.merge(pd.DataFrame(profiles), on='appearance_id', validate='one_to_one')
    frame['month'] = frame.date.str[:7]
    frame['pitch_band'] = pd.cut(frame.pitches, [-1, 15, 25, 40, float('inf')], labels=['0–15', '16–25', '26–40', '41+']).astype(str)
    frame['rest_band'] = pd.cut(frame.rest_hours, [-1, 30, 54, 78, float('inf')], right=False, labels=['<30h', '30–54h', '54–78h', '78h+']).astype(str)
    frame['opening_band'] = pd.cut(frame.opening, [-1, 0, 25, 50, 75, 100], labels=['already0', '0–25', '25–50', '50–75', '75–100']).astype(str)
    report = {'version': OUT.name, 'date': '2026-11-23', 'scope': '2024 valid RP regular-season v0 rows, no2025/26 test data or outcomes read',
              'n': len(frame), 'zero_exit': int(frame.exit.eq(0).sum()), 'already_zero_at_entry': int(frame.opening.eq(0).sum()),
              'monthly': summarize(frame, ['month']), 'usage': summarize(frame, ['usage_proxy']),
              'starter_evidence': summarize(frame, ['prior_SP_evidence']), 'usage_by_starter_evidence': summarize(frame, ['usage_proxy', 'prior_SP_evidence']),
              'pitch_band': summarize(frame, ['pitch_band']), 'rest_band': summarize(frame, ['rest_band']),
              'streak': summarize(frame, ['prior_consecutive_days']), 'opening_band': summarize(frame, ['opening_band']),
              'protocol': {'role_window': 'last10 strictly prior closed RP appearances, minimum5; closer/setup proxies require10',
                 'long_bulk': '>=30% prior outings with>=35 pitches or>=6 outs, OR medianBF>=7',
                 'closer_proxy': '>=50% prior entries in inning9+, medianBF<=6, after long/bulk exclusion',
                 'setup_proxy': '>=60% prior entries in innings7–8, medianBF<=6, after long/bulk/closer exclusion',
                 'substantial_SP': '>=60 pitches AND>=12 outs AND>=15BF; repeat>=5 before current entry to mark sustained evidence',
                 'scope_warning': 'Role thresholds exploratory usage descriptions, not certified role or endurance labels.2021–24 observed history is NOT full career; unestablished does not mean never a starter. Fixed v0 floors are not true fatigue outcomes.'},
              'parameter_diagnosis': 'RP normal outing60-point cost / last10 median pitches, recovery24/day. A usual outing every2 days creates+12 fast debt at age28 before intragame credit; low typical pitch count does not establish low physical endurance. Prior SP capacity is not transferred into RP budget.',
              'parameter_changes': 0, 'model_fits': 0, 'test2025_outcomes_examined': False,
              'interpretation': 'Descriptive decomposition of the fixed v0 formula, not measured fatigue, causal role effects or independent validation. Usage labels and v0 budget both depend on past use, so subgroup differences are partly mechanical. No stage18 execution or parameter tuning.',
              'external_2026_case': 'Senzatela official news checked separately as user-specified context, not included in this data audit/model tuning.'}
    assert len(frame) == 15201 and int(frame.exit.eq(0).sum()) == 9030
    assert sum(x['n'] for x in report['monthly']) == len(frame)
    assert sum(x['zero_exit'] for x in report['usage']) == report['zero_exit']
    OUT.mkdir(parents=True, exist_ok=True)
    frame[['appearance_id', 'usage_proxy', 'prior_RP_n', 'prior_substantial_SP_n', 'prior_recent_substantial_SP_n', 'last_substantial_SP_days']].to_parquet(OUT / 'past_usage_profiles_2024.parquet', index=False)
    save(SAMPLE, report)
    save(OUT / 'report.json', report)
    source_paths = [ROOT / 'data/research/pitcher_battery_prototype_v1/appearances_2024.parquet',
                    ROOT / 'data/research/decision_role_observation_v2/appearance_history.parquet', Path(__file__)]
    save(OUT / 'source_manifest.json', {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths})
    print('MONTH', report['monthly'], flush=True)
    print('USAGE', report['usage'], flush=True)
    print('STARTER', report['starter_evidence'], flush=True)
    print('CROSS', report['usage_by_starter_evidence'], flush=True)


if __name__ == '__main__':
    main()
