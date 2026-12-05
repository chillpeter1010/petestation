"""18.2–18.5: past-only evidence and an uncalibrated, fixed-scale v1 kernel."""
from __future__ import annotations
from dataclasses import dataclass
import math

RULES = {
    'capacity_prior': {'SP': 110., 'RP': 35.},
    'capacity_bounds': {'SP': [90., 150.], 'RP': [30., 90.]},
    'long_start': {'pitches': 60, 'outs': 12, 'bf': 15, 'repeat': 5},
    'bulk': {'pitches': 30, 'outs': 6},
    'role_window': 10, 'capacity_history_days': 730., 'history_half_life_days': 365.,
    'capacity_shrink_n': 5., 'SP_to_RP_fraction': .60, 'bulk_reserve_factor': 1.25, 'SP_reserve_factor': 1.20,
    'fast_half_life_hours': {'SP': 24., 'RP': 18.},
    'dose_recovery_penalty': .50, 'dose_reference_fraction': .50, 'max_dose_penalty': 2.,
    'slow_half_life_days': 45., 'slow_fraction_per_pitch': .00006, 'slow_fraction_max': .25,
    'age_reference': 28., 'age_rate_per_year': .012, 'age_factor_bounds': [.8, 1.1],
    'unit_cost_per_recorded_pitch': 1., 'warmup_days': 28., 'warmup_closed_appearances': 3,
}


def finite(value):
    return value is not None and math.isfinite(float(value))


def long_start(row):
    p = RULES['long_start']
    return row['role'] == 'SP' and all(finite(row.get(k)) for k in ['pitches', 'outs', 'bf']) and row['pitches'] >= p['pitches'] and row['outs'] >= p['outs'] and row['bf'] >= p['bf']


def exposure_at(row):
    value = row.get('occurred_at')
    if not finite(value):
        return row['available_at']
    if value > row['available_at']:
        raise ValueError('Exposure cannot occur after complete-load availability')
    return value


def weighted_quantile(values, weights, q):
    pairs = sorted(zip(values, weights))
    total = sum(w for _, w in pairs)
    if not total:
        return None
    cumulative = 0.
    for value, weight in pairs:
        cumulative += weight
        if cumulative >= q * total:
            return float(value)
    return float(pairs[-1][0])


def profile_at(history: list[dict], at: float, role: str) -> dict:
    """Evidence uses ONLY completed prior appearances, never this outing's usage."""
    if role not in ['SP', 'RP']:
        raise ValueError('Unknown role')
    prior = sorted((h for h in history if h['available_at'] < at), key=lambda h: (exposure_at(h), h['available_at'], h['appearance_id']))
    rp = [h for h in prior if h['role'] == 'RP'][-RULES['role_window']:]
    sp = [h for h in prior if h['role'] == 'SP'][-RULES['role_window']:]
    strong_all = [h for h in prior if long_start(h)]
    short_starts = [h for h in sp if finite(h.get('outs')) and finite(h.get('pitches')) and h['outs'] <= 6 and h['pitches'] <= 40]
    opener_share = len(short_starts) / len(sp) if sp else None
    opener = len(sp) >= 5 and opener_share >= .6 and sum(long_start(h) for h in sp) < 3 and len(strong_all) < 5
    bulk_share = sum(finite(h.get('outs')) and h['outs'] >= 6 or finite(h.get('pitches')) and h['pitches'] >= 35 for h in rp) / len(rp) if rp else None
    inning_known = [h for h in rp if finite(h.get('entry_inning'))]
    late9 = sum(h['entry_inning'] >= 9 for h in inning_known) / len(inning_known) if inning_known else None
    setup = sum(7 <= h['entry_inning'] <= 8 for h in inning_known) / len(inning_known) if inning_known else None
    if len(rp) < 5:
        usage = 'insufficient_RP_history'
    elif bulk_share >= .3:
        usage = 'long_bulk_proxy'
    elif len(inning_known) >= 10 and late9 >= .5:
        usage = 'late_ninth_proxy'
    elif len(inning_known) >= 10 and setup >= .6:
        usage = 'setup_proxy'
    else:
        usage = 'short_middle_proxy'
    recent = [h for h in prior if exposure_at(h) >= at - RULES['capacity_history_days'] * 86400]
    strong = [h for h in recent if long_start(h)]
    bulk = [h for h in recent if h['role'] == 'RP' and finite(h.get('outs')) and finite(h.get('pitches')) and h['outs'] >= 6 and h['pitches'] >= 30]

    def witness(rows, factor):
        weights = [2 ** (-(at - exposure_at(h)) / (86400 * RULES['history_half_life_days'])) for h in rows]
        n_eff = sum(weights)
        quantile = weighted_quantile([h['pitches'] for h in rows], weights, .8)
        return n_eff, quantile * factor if quantile is not None else None

    sp_n, sp_witness = witness(strong, RULES['SP_reserve_factor'] if role == 'SP' else RULES['SP_to_RP_fraction'])
    bulk_n, bulk_witness = witness(bulk, RULES['bulk_reserve_factor'])
    # Opener-like use does not qualify for an SP endurance bonus. This is a visible role prior, not an endurance diagnosis.
    base_role = 'RP' if role == 'SP' and opener else role
    base = RULES['capacity_prior'][base_role]
    cap, source, support = base, 'opener_role_prior' if opener and role == 'SP' else 'role_prior', 0.
    for label, count, value, eligible in [('sustained_SP_evidence', sp_n, sp_witness, len(strong) >= RULES['long_start']['repeat']),
                                           ('multi_inning_RP_evidence', bulk_n, bulk_witness, len(bulk) >= 3)]:
        if eligible and value is not None:
            shrink = count / (count + RULES['capacity_shrink_n'])
            candidate = base + shrink * max(0., value - base)
            if candidate > cap:
                cap, source, support = candidate, label, shrink
    lo, hi = RULES['capacity_bounds'][base_role]
    cap = max(lo, min(hi, cap))
    latest = max((h['available_at'] for h in prior), default=None)
    last_long = max((exposure_at(h) for h in strong_all), default=None)
    return {
        'capacity_units': round(cap, 5), 'capacity_source': source, 'capacity_support': round(support, 5),
        'capacity_prior_units': base, 'role_prior_only': source in ['role_prior', 'opener_role_prior'],
        'usage_proxy': usage, 'prior_RP_n': len(rp), 'prior_RP_inning_known_n': len(inning_known), 'prior_SP_n': len(sp), 'bulk_usage_share': bulk_share,
        'late_ninth_share': late9, 'setup_share': setup, 'short_opening_share': opener_share,
        'opener_like': opener, 'sustained_SP_observed': len(strong_all) >= 5,
        'long_SP_n_observed': len(strong_all), 'long_SP_n_recent': len(strong),
        'long_SP_recency_weight': round(sp_n, 5), 'bulk_RP_n_recent': len(bulk),
        'last_long_SP_days': (at - last_long) / 86400 if last_long is not None else None,
        'history_latest_available_at': latest,
        'career_evidence_status': 'observed_support' if len(strong_all) >= 5 else 'not_established_not_never',
        'capacity_status': 'assumed_rule_scale_not_measured_maximum',
    }


def age_factor(age: float | None):
    if age is None:
        return 1.
    if not finite(age) or not 10 <= age <= 80:
        raise ValueError('Invalid historical age')
    lo, hi = RULES['age_factor_bounds']
    return max(lo, min(hi, 1 - RULES['age_rate_per_year'] * (age - RULES['age_reference'])))


@dataclass
class RecoveryState:
    fast_units: float = 0.
    chronic_units: float = 0.
    at: float | None = None
    last_role: str = 'RP'
    last_appearance: str | None = None
    last_capacity: float = 35.
    last_dose: int = 0
    fast_time_scale: float = 1.

    def fast_half_life(self, age: float | None):
        if not finite(self.fast_time_scale) or self.fast_time_scale <= 0:
            raise ValueError('Invalid recovery sensitivity scale')
        excess = max(0., self.last_dose / self.last_capacity - RULES['dose_reference_fraction'])
        penalty = min(RULES['max_dose_penalty'], RULES['dose_recovery_penalty'] * excess)
        return RULES['fast_half_life_hours'][self.last_role] * (1 + penalty) * self.fast_time_scale / age_factor(age)

    def advance(self, at: float, age: float | None = None):
        if not finite(at) or self.at is not None and at < self.at:
            raise ValueError('Clock must be finite and monotonic')
        hours = 0. if self.at is None else (at - self.at) / 3600
        before = self.fast_units, self.chronic_units
        self.fast_units *= 2 ** (-hours / self.fast_half_life(age))
        self.chronic_units *= 2 ** (-hours * age_factor(age) / (24 * RULES['slow_half_life_days']))
        self.at = at
        return before[0] - self.fast_units, before[1] - self.chronic_units

    def consume(self, role: str, pitches: int, capacity: float, appearance: str):
        if role not in ['SP', 'RP'] or pitches < 0 or not finite(capacity) or capacity <= 0:
            raise ValueError('Invalid dose/capacity')
        if not pitches:
            return
        if appearance != self.last_appearance:
            self.last_dose = 0
        self.fast_units += pitches * RULES['unit_cost_per_recorded_pitch']
        self.chronic_units += pitches
        self.last_role, self.last_capacity, self.last_appearance = role, capacity, appearance
        self.last_dose += pitches

    def snapshot(self, capacity: float, known: bool = True):
        if not finite(capacity) or capacity <= 0:
            raise ValueError('Invalid capacity')
        if not known:
            return dict(battery=None, ceiling=None, readiness_fraction=None, fast_units=None, chronic_units=None)
        slow_fraction = min(RULES['slow_fraction_max'], RULES['slow_fraction_per_pitch'] * self.chronic_units)
        ceiling = 100 * (1 - slow_fraction)
        ready = max(0., 1 - self.fast_units / capacity)
        return dict(battery=ceiling * ready, ceiling=ceiling, readiness_fraction=ready,
                    fast_units=self.fast_units, chronic_units=self.chronic_units)
