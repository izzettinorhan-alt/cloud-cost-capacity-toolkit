"""Synthetic pricing functions; not a provider invoice or purchasing engine."""
from dataclasses import dataclass
from decimal import Decimal
from collections.abc import Sequence
from fincost import require_decimal

D = Decimal
ZERO = D(0)
Tier = tuple[Decimal | None, Decimal]


def graduated_cost(quantity: Decimal, tiers: Sequence[Tier],
                   fixed_fee: Decimal = ZERO,
                   minimum_total: Decimal = ZERO) -> Decimal:
    """Cumulative upper bounds; final bound None. Minimum applies to total."""
    require_decimal(quantity, "quantity", nonnegative=True)
    require_decimal(fixed_fee, "fixed_fee", nonnegative=True)
    require_decimal(minimum_total, "minimum_total", nonnegative=True)
    if not tiers or tiers[-1][0] is not None:
        raise ValueError("unbounded final tier required")
    lower = ZERO
    for i, (upper, rate) in enumerate(tiers):
        require_decimal(rate, "rate", nonnegative=True)
        if upper is None:
            if i != len(tiers)-1:
                raise ValueError("unbounded tier must be last")
        else:
            require_decimal(upper, "upper bound", nonnegative=True)
            if upper <= lower:
                raise ValueError("bounds must strictly increase")
            lower = upper
    total = fixed_fee
    lower = ZERO
    for upper, rate in tiers:
        if quantity <= lower:
            break
        consumed = quantity - lower if upper is None else min(quantity, upper) - lower
        total += consumed * rate
        if upper is None:
            break
        lower = upper
    return max(total, minimum_total)


@dataclass(frozen=True)
class CommitmentResult:
    interval_count: int
    eligible_demand: Decimal
    entitlement: Decimal
    covered: Decimal
    unused: Decimal
    overage: Decimal
    flexible_cost: Decimal
    commitment_cost: Decimal
    savings: Decimal
    utilization: Decimal | None
    coverage: Decimal | None


def evaluate_commitment(demand: Sequence[Decimal], commitment: Decimal,
                        committed_rate: Decimal,
                        flexible_rate: Decimal) -> CommitmentResult:
    """Fixed quantity per interval; no carryover, identical interval lengths."""
    if not demand:
        raise ValueError("at least one demand interval required")
    for label, value in (("commitment", commitment),
                         ("committed_rate", committed_rate),
                         ("flexible_rate", flexible_rate)):
        require_decimal(value, label, nonnegative=True)
    total = covered = unused = overage = flexible = cost = ZERO
    for q in demand:
        require_decimal(q, "eligible demand", nonnegative=True)
        paid_usage = min(q, commitment)
        total += q
        covered += paid_usage
        unused += commitment - paid_usage
        overage += max(q - commitment, ZERO)
        flexible += q * flexible_rate
        cost += commitment * committed_rate + max(q - commitment, ZERO) * flexible_rate
    entitlement = commitment * len(demand)
    return CommitmentResult(len(demand), total, entitlement, covered,
                            unused, overage, flexible, cost, flexible - cost,
                            covered/entitlement if entitlement else None,
                            covered/total if total else None)
