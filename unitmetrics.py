"""Educational unit-cost aggregation and ordered mix decomposition."""
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from fincost import require_decimal

D = Decimal
ZERO = D(0)


@dataclass(frozen=True)
class Cohort:
    name: str
    cost: Decimal
    outcomes: int

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("cohort must have a nonempty name")
        require_decimal(self.cost, "cost")
        if type(self.outcomes) is not int or self.outcomes < 0:
            raise ValueError("outcomes must be a nonnegative integer")


@dataclass(frozen=True)
class UnitSummary:
    total_cost: Decimal
    total_outcomes: int
    unit_cost: Decimal | None


def index_by_name(cohorts: Sequence[Cohort]) -> dict[str, Cohort]:
    if not cohorts:
        raise ValueError("at least one cohort required")
    out = {}
    for cohort in cohorts:
        if cohort.name in out:
            raise ValueError("duplicate cohort name")
        out[cohort.name] = cohort
    return out


def unit_summary(cohorts: Sequence[Cohort]) -> UnitSummary:
    indexed = index_by_name(cohorts)
    cost = sum((c.cost for c in indexed.values()), ZERO)
    units = sum(c.outcomes for c in indexed.values())
    return UnitSummary(cost, units, cost/units if units else None)


@dataclass(frozen=True)
class MixComparison:
    old_unit_cost: Decimal
    new_unit_cost: Decimal
    within_cohort_effect: Decimal
    mix_effect: Decimal
    change: Decimal
    rounding_residual: Decimal


def compare_mix(old: Sequence[Cohort], new: Sequence[Cohort]) -> MixComparison:
    """Within effects at old weights; mix effects at new unit costs."""
    a, b = index_by_name(old), index_by_name(new)
    if a.keys() != b.keys():
        raise ValueError("aligned cohort names required")
    if any(c.outcomes == 0 for c in (*a.values(), *b.values())):
        raise ValueError("positive outcomes required in every cohort")
    x, y = unit_summary(old), unit_summary(new)
    within = mix = ZERO
    for key in sorted(a):
        previous, current = a[key], b[key]
        w0 = D(previous.outcomes)/x.total_outcomes
        w1 = D(current.outcomes)/y.total_outcomes
        u0 = previous.cost/previous.outcomes
        u1 = current.cost/current.outcomes
        within += w0*(u1-u0)
        mix += (w1-w0)*u1
    assert x.unit_cost is not None and y.unit_cost is not None
    change = y.unit_cost - x.unit_cost
    return MixComparison(x.unit_cost, y.unit_cost, within, mix, change,
                         change-(within+mix))
