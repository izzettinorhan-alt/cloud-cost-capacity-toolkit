"""Reconciled, synthetic point-forecast deviations. No cause inference."""
from dataclasses import dataclass
from decimal import Decimal
from forecast import number

@dataclass(frozen=True)
class Deviation:
    group: str
    expected: Decimal
    actual: Decimal
    delta: Decimal
    relative: Decimal | None
    flagged: bool

def deviations(expected, actual, *, actual_control, ready, absolute_floor,
               relative_floor):
    """Compare complete, aligned groups; AND thresholds except zero baseline."""
    if ready is not True:
        raise ValueError("complete source required")
    if not expected or set(expected) != set(actual):
        raise ValueError("aligned nonempty group sets required")
    if any(not isinstance(k,str) or not k.strip() for k in expected):
        raise ValueError("nonempty group names required")
    absolute, relative = number(absolute_floor), number(relative_floor)
    if absolute <= 0 or relative < 0:
        raise ValueError("invalid thresholds")
    a = {k:number(v) for k,v in actual.items()}
    e = {k:number(v) for k,v in expected.items()}
    if sum(a.values()) != number(actual_control):
        raise ValueError("independent actual control mismatch")
    rows = []
    for k in sorted(e):
        delta = a[k] - e[k]
        ratio = delta / abs(e[k]) if e[k] else None
        flag = abs(delta) >= absolute and (ratio is None or abs(ratio) >= relative)
        rows.append(Deviation(k,e[k],a[k],delta,ratio,flag))
    return tuple(rows)
