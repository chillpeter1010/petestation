"""Explicit inherited/in-game debt accounting, preserving19 prefix clocks."""
from .pitcher_battery_foundation import RecoveryState

DECOMP=['opening_level','opening_ceiling','opening_fast_fraction','opening_chronic_units',
        'inherited_fast_fraction','ingame_fast_fraction','inherited_chronic_units','ingame_chronic_units',
        'net_level_change','elapsed_appearance_hours']


def decompose_probes(apps,pitches,probes):
    lookup={a['appearance_id']:a for a in apps}
    events=[(a['entry_at'],0,a['appearance_id'],None) for a in apps]
    events += [(a['exit_at'],3,a['appearance_id'],None) for a in apps if a['exit_at'] is not None]
    events += [(max(p['available_at'],lookup[p['appearance_id']]['entry_at']),2,p['appearance_id'],p) for p in pitches if p['appearance_id'] in lookup]
    events += [(p['anchor_at'],1,p['appearance_id'],p) for p in probes if p['appearance_id'] in lookup]
    events.sort(key=lambda e:(e[0],e[1],e[2],str(e[3].get('decision_id','')) if e[3] else ''))
    s=RecoveryState();current=None;carry_f=carry_h=game_f=game_h=0.;opening={};answer=[];overlap=False
    for at,kind,aid,item in events:
        a=lookup[aid]
        hours=0. if s.at is None else (at-s.at)/3600
        if hours<0:raise ValueError('Nonmonotonic clock')
        before_f,before_h=s.fast_units,s.chronic_units
        s.advance(at,a['age'])
        rf=s.fast_units/before_f if before_f else 1.
        rh=s.chronic_units/before_h if before_h else 1.
        carry_f*=rf;game_f*=rf;carry_h*=rh;game_h*=rh
        if kind==0:
            current=aid;carry_f=s.fast_units;carry_h=s.chronic_units;game_f=game_h=0.;overlap=False
            opening=s.snapshot(a['capacity_units'],True)
        elif kind==2:
            if current!=aid:overlap=True
            s.consume(a['role'],1,a['capacity_units'],aid)
            game_f+=1;game_h+=1
        elif kind==1:
            if current!=aid or overlap:raise ValueError('Overlapping actor appearance attribution')
            if abs(carry_f+game_f-s.fast_units)>1e-8 or abs(carry_h+game_h-s.chronic_units)>1e-8:
                raise ValueError('Inherited/current dose decomposition lost mass')
            known=bool(item['battery_known'])
            now=s.snapshot(a['capacity_units'],known)
            if known and abs(now['battery']-item['battery_level'])>1e-8:raise ValueError('Frozen19 prefix mismatch')
            values=dict(opening_level=opening['battery'],opening_ceiling=opening['ceiling'],
                opening_fast_fraction=opening['fast_units']/a['capacity_units'],opening_chronic_units=opening['chronic_units'],
                inherited_fast_fraction=carry_f/a['capacity_units'],ingame_fast_fraction=game_f/a['capacity_units'],
                inherited_chronic_units=carry_h,ingame_chronic_units=game_h,
                net_level_change=now['battery']-opening['battery'] if known else None,
                elapsed_appearance_hours=(at-a['entry_at'])/3600)
            if not known:values={k:None for k in DECOMP}
            answer.append(dict(decision_id=item['decision_id'],**values,decomposition_known=int(known)))
    return answer


def select_monitors(frame):
    """At least10 past pitches; successive monitored anchors >=10 pitches apart."""
    selected=[];current=None;last=None
    ordered=frame[['decision_id','appearance_id','anchor_at','load_prefix_pitches']].sort_values(['appearance_id','anchor_at','decision_id'])
    for row in ordered.itertuples(index=False):
        if row.appearance_id!=current:current=row.appearance_id;last=None
        n=row.load_prefix_pitches
        if n>=10 and (last is None or n-last>=10):
            selected.append(row.decision_id);last=n
    return frame.decision_id.isin(selected)
