"""Deterministic minor-unit apportionment; no currency conversion."""
from collections.abc import Mapping


def allocate_minor(amount: int, weights: Mapping[str, int]) -> dict[str, int]:
    if type(amount) is not int:
        raise ValueError("amount must be integer minor units")
    if not weights or any(not isinstance(k, str) or not k.strip() or
                          type(v) is not int or v < 0 for k, v in weights.items()):
        raise ValueError("nonblank target IDs with nonnegative integer weights required")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("positive total weight required")
    sign = -1 if amount < 0 else 1
    magnitude = abs(amount)
    divisions = {k: divmod(magnitude*w, total) for k,w in weights.items()}
    assigned = {k:q for k,(q,r) in divisions.items()}
    residual = magnitude - sum(assigned.values())
    ordered = sorted(divisions, key=lambda k: (-divisions[k][1], k))
    for k in ordered[:residual]:
        assigned[k] += 1
    return {k: sign*assigned[k] for k in sorted(assigned)}
