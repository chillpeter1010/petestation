"""Deterministic workload/recovery scale. No fitted or physiologic percentages."""
from __future__ import annotations

from dataclasses import dataclass
import math

PARAMETERS = {
    'SP': {'default_budget': 90., 'budget_min': 60., 'budget_max': 110., 'normal_outing_cost': 80., 'recovery_per_day': 20., 'slow_per_pitch': .006},
    'RP': {'default_budget': 20., 'budget_min': 12., 'budget_max': 40., 'normal_outing_cost': 60., 'recovery_per_day': 24., 'slow_per_pitch': .012},
    'slow_half_life_days': 45., 'appearance_slow_cost': .10,
    'age_reference': 28., 'age_recovery_per_year': .012, 'age_recovery_min': .8, 'age_recovery_max': 1.1,
    'personal_budget_min_appearances': 5, 'personal_budget_window': 10,
    'warmup_days': 28., 'warmup_closed_appearances': 3,
}


def recovery_factor(age: float | None) -> float:
    """Missing DOB uses an explicit neutral scenario, never invented age."""
    if age is None:
        return 1.
    if not math.isfinite(age) or not 10 <= age <= 80:
        raise ValueError('Invalid historical age')
    return min(PARAMETERS['age_recovery_max'], max(PARAMETERS['age_recovery_min'],
               1 - PARAMETERS['age_recovery_per_year'] * (age - PARAMETERS['age_reference'])))


def pitch_budget(role: str, prior_closed_counts: list[float]) -> tuple[float, str]:
    p = PARAMETERS[role]
    counts = sorted(float(x) for x in prior_closed_counts[-PARAMETERS['personal_budget_window']:]
                    if math.isfinite(float(x)) and x > 0)
    if len(counts) < PARAMETERS['personal_budget_min_appearances']:
        return p['default_budget'], 'role_prior'
    middle = len(counts) // 2
    median = counts[middle] if len(counts) % 2 else (counts[middle - 1] + counts[middle]) / 2
    return min(p['budget_max'], max(p['budget_min'], median)), 'past_same_role_median'


@dataclass
class BatteryState:
    fast: float = 0.
    slow: float = 0.
    at: float | None = None
    role: str = 'SP'

    def advance(self, at: float, age: float | None) -> tuple[float, float]:
        if not math.isfinite(at) or (self.at is not None and at < self.at):
            raise ValueError('Clock must be finite and monotonic')
        old_fast, old_slow = self.fast, self.slow
        days = 0. if self.at is None else (at - self.at) / 86400
        factor = recovery_factor(age)
        self.fast = max(0., self.fast - PARAMETERS[self.role]['recovery_per_day'] * factor * days)
        self.slow *= math.exp(-math.log(2) * days * factor / PARAMETERS['slow_half_life_days'])
        self.at = at
        return old_fast - self.fast, old_slow - self.slow

    def consume(self, role: str, pitches: int, budget: float, first_pitch: bool = False) -> None:
        if pitches < 0 or not math.isfinite(budget) or budget <= 0:
            raise ValueError('Invalid pitch dose')
        p = PARAMETERS[role]
        self.fast += pitches * p['normal_outing_cost'] / budget
        self.slow += pitches * p['slow_per_pitch'] + (PARAMETERS['appearance_slow_cost'] if first_pitch and pitches else 0.)
        self.role = role

    def snapshot(self) -> dict[str, float]:
        cap = max(0., 100 - self.slow)
        return {'battery': max(0., cap - self.fast), 'ceiling': cap,
                'fast_debt': self.fast, 'slow_debt': self.slow}
