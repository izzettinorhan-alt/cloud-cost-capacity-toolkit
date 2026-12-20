"""Transparent uncertainty and budget models for the Meridian teaching case."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from forecast import forecast, number, positive_int


def historical_errors(history, *, start, horizon=1, method="last", window=3):
    """Fixed-horizon, expanding-prefix errors, using finalized observations."""
    values = tuple(map(number, history))
    positive_int(start)
    positive_int(horizon)
    if start + horizon > len(values):
        raise ValueError("no evaluable origin")
    return tuple(values[i + horizon - 1] -
                 forecast(values[:i], horizon, method=method, window=window)[-1]
                 for i in range(start, len(values) - horizon + 1))


def empirical_radius(errors, level):
    """Nearest-rank percentile of absolute errors; no coverage guarantee."""
    q = number(level)
    magnitudes = sorted(abs(number(e)) for e in errors)
    if not magnitudes or not 0 < q <= 1:
        raise ValueError("nonempty errors and 0 < level <= 1 required")
    rank = int((q * len(magnitudes)).to_integral_value(rounding=ROUND_CEILING))
    return magnitudes[rank - 1]


def error_band(point, radius):
    p, r = number(point), number(radius)
    if r < 0:
        raise ValueError("negative radius")
    return p - r, p + r


@dataclass(frozen=True)
class BandScore:
    count: int
    covered: int
    coverage: Decimal
    mean_width: Decimal


def evaluate_bands(actual, bands):
    outcomes = tuple(map(number, actual))
    pairs = tuple((number(lo), number(hi)) for lo, hi in bands)
    if not outcomes or len(outcomes) != len(pairs):
        raise ValueError("aligned nonempty evaluation required")
    if any(lo > hi for lo, hi in pairs):
        raise ValueError("reversed bounds")
    hits = sum(lo <= a <= hi for a, (lo, hi) in zip(outcomes, pairs))
    n = len(outcomes)
    return BandScore(n, hits, Decimal(hits) / n,
                     sum(hi - lo for lo, hi in pairs) / n)


@dataclass(frozen=True)
class BudgetView:
    budget: Decimal
    actual: Decimal
    planned_to_date: Decimal
    forecast_total: Decimal | None
    remaining_authority: Decimal
    variance_to_date: Decimal
    projected_variance: Decimal | None


def budget_view(*, daily_plan, elapsed, actual, remaining_forecast=None):
    """Single currency/basis, full confirmed elapsed days, no cash enforcement."""
    plan = tuple(map(number, daily_plan))
    if not plan or any(p < 0 for p in plan):
        raise ValueError("nonempty nonnegative plan required")
    if type(elapsed) is not int or not 0 <= elapsed <= len(plan):
        raise ValueError("invalid elapsed day count")
    a = number(actual)
    if elapsed == 0 and a != 0:
        raise ValueError("actual must be zero before first confirmed day")
    b, p = sum(plan), sum(plan[:elapsed], Decimal(0))
    if elapsed == len(plan):
        if remaining_forecast is not None and number(remaining_forecast) != 0:
            raise ValueError("finished period has no remaining forecast")
        final = a
    elif remaining_forecast is None:
        final = None
    else:
        final = a + number(remaining_forecast)
    return BudgetView(b, a, p, final, b-a, a-p,
                      None if final is None else final-b)


def alert_keys(view, *, threshold, ready, previously_sent=()):
    """Once per signal per period, at-or-above threshold. Caller persists keys."""
    ratio = number(threshold)
    if ratio <= 0 or view.budget <= 0:
        raise ValueError("positive budget and threshold required")
    if type(ready) is not bool:
        raise ValueError("explicit readiness required")
    if not ready:
        return ()
    limit = ratio * view.budget
    triggered = []
    if view.actual >= limit:
        triggered.append("actual")
    if view.forecast_total is not None and view.forecast_total >= limit:
        triggered.append("forecast")
    return tuple(k for k in triggered if k not in previously_sent)
