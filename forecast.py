"""Inspectable baseline and driver forecasts for synthetic cost data."""
from dataclasses import dataclass
from decimal import Decimal
from datetime import date, timedelta

def number(x):
    if isinstance(x, bool) or not isinstance(x, (Decimal, int, str)):
        raise ValueError("use Decimal, integer, or decimal string")
    try:
        d = Decimal(x)
    except ArithmeticError as exc:
        raise ValueError("invalid number") from exc
    if not d.is_finite():
        raise ValueError("finite number required")
    return d

def positive_int(x):
    if type(x) is not int or x < 1:
        raise ValueError("positive integer required")
    return x

def daily_series(rows):
    """Require ordered consecutive days; do not silently impute gaps."""
    result = []
    previous = None
    for day, amount in rows:
        if type(day) is not date:
            raise ValueError("date required")
        if previous is not None and day - previous != timedelta(days=1):
            raise ValueError("non-consecutive or unordered days")
        previous = day
        result.append(number(amount))
    if not result:
        raise ValueError("empty series")
    return tuple(result)

def forecast(history, horizon=1, *, method="last", window=3):
    h = positive_int(horizon)
    w = positive_int(window)
    y = tuple(map(number, history))
    if not y:
        raise ValueError("empty history")
    if method == "last":
        return (y[-1],) * h
    if method not in ("mean", "seasonal"):
        raise ValueError("unknown method")
    if len(y) < w:
        raise ValueError("insufficient history")
    if method == "mean":
        return (sum(y[-w:]) / w,) * h
    return tuple(y[-w + i % w] for i in range(h))

@dataclass(frozen=True)
class Score:
    count: int
    mae: Decimal
    bias: Decimal
    wape: Decimal | None

def score(actual, predicted):
    a, p = tuple(map(number, actual)), tuple(map(number, predicted))
    if len(a) != len(p) or not a:
        raise ValueError("aligned nonempty observations required")
    e = [x - y for x, y in zip(a, p)]
    absolute = sum(map(abs, e))
    scale = sum(map(abs, a))
    return Score(len(e), absolute / len(e), sum(e) / len(e),
                 absolute / scale if scale else None)

def rolling_score(history, *, start, horizon=1, method="last", window=3):
    y = tuple(map(number, history))
    positive_int(start)
    positive_int(horizon)
    if start + horizon > len(y):
        raise ValueError("no evaluable origin")
    actual, predicted = [], []
    for origin in range(start, len(y) - horizon + 1):
        predicted.append(forecast(y[:origin], horizon, method=method,
                                  window=window)[-1])
        actual.append(y[origin + horizon - 1])
    return score(actual, predicted)

@dataclass(frozen=True)
class WorkloadCost:
    outcomes: Decimal
    attempts: Decimal
    compute_hours: Decimal
    fixed: Decimal
    compute: Decimal
    transfer: Decimal
    total: Decimal

def workload_cost(*, outcomes, attempts_per_outcome, cpu_seconds_per_attempt,
                  hourly_rate, gb_per_outcome, gb_rate, fixed):
    values = list(map(number, (outcomes, attempts_per_outcome,
                  cpu_seconds_per_attempt, hourly_rate, gb_per_outcome,
                  gb_rate, fixed)))
    n, a, seconds, rate, gb, transfer_rate, base = values
    if min(values) < 0 or a < 1:
        raise ValueError("nonnegative inputs and attempts ratio >= 1 required")
    attempts = n * a
    hours = attempts * seconds / 3600
    compute = hours * rate
    transfer = n * gb * transfer_rate
    return WorkloadCost(n, attempts, hours, base, compute, transfer,
                        base + compute + transfer)

def cost_bridge(old, new):
    """Ordered driver substitution; interaction assigned by order."""
    if set(old) != set(new):
        raise ValueError("driver sets must match")
    current = dict(old)
    previous = workload_cost(**current).total
    result = []
    for key in current:
        current[key] = new[key]
        after = workload_cost(**current).total
        result.append((key, after - previous))
        previous = after
    return tuple(result)
