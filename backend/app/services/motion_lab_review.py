"""Robust per-game feature estimates and separate, held-out diagnostics."""
from collections import defaultdict
from statistics import median

from app.services.motion_lab import folder, load, save

# Pilot tolerances, not measured probabilities. All timings are seconds.
LIMITS = {'liftToReturn': .12, 'ankleRiseTorso': .30, 'liftToArm': .12, 'upperArm2D': 12.0}


def estimate(items, key):
    groups = {'fit': defaultdict(list), 'check': defaultdict(list)}
    for item in items:
        pitch = item['pitch']
        if key in item['measures']:
            groups[pitch['split']][pitch['game']].append(item['measures'][key])
    if groups['fit'].keys() & groups['check'].keys():
        raise ValueError('Same game in both splits')
    train, test = [[median(v) for v in groups[part].values()] for part in ('fit', 'check')]
    report = dict(games=len(train), checks=len(test), value=None, mad=None, mae=None,
                  retained=0, stable=False, limit=LIMITS[key])
    if not train:
        return report
    center = median(train)
    mad = median(abs(x-center) for x in train)
    keep = [x for x in train if abs(x-center) <= max(3*mad, LIMITS[key])]
    center = median(keep)
    error = sum(abs(x-center) for x in test)/len(test) if test else None
    report.update(value=round(center,4), mad=round(mad,4), retained=len(keep),
                  mae=round(error,4) if test else None,
                  stable=len(keep)>=5 and len(test)>=2 and len(keep)>=.7*len(train)
                  and mad<=LIMITS[key] and error is not None and error<=LIMITS[key])
    return report


def profile(items):
    # A game contributes only once per metric. Excluded and failed clips stay
    # in the coverage denominator; never use the validation data for fitting.
    return {key:estimate(items, key) for key in LIMITS}


def summary(pid, state):
    items = list(state.get('results',{}).values())
    report = profile(items)
    return dict(player=pid, version=state.get('version'), method=state.get('method'),
                count=len(items), fit=sum(i['pitch']['split']=='fit' for i in items),
                events=sum(bool(i['measures']) for i in items),
                arms=sum('upperArm2D' in i['measures'] for i in items),
                metrics=report, stable=all(m['stable'] for m in report.values()),
                byKind={k:profile([i for i in items if i['pitch']['kind']==k])
                        for k in sorted({i['pitch']['kind'] for i in items})})


def snapshot(pid, state):
    report = summary(pid,state)
    save(folder(pid)/'reports'/(state['version']+'.json'), report)
    return report
