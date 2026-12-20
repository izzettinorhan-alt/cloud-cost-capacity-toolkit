"""Finite lead-time and failure-domain planning scenarios, not deployment."""
from dataclasses import dataclass
from decimal import Decimal
from forecast import number,positive_int
from resilience import Domain,failure,scoped_cost

@dataclass(frozen=True)
class PlanResult:
    name: str
    cost: Decimal
    feasible_in_model: bool
    failures: tuple[str,...]
    peak_shortfall: Decimal

def assess_plan(*,name, initial, additions, scenarios, safe_rate, hourly_price,
                slot_hours, lead_slots, budget):
    """Additions (request tick, domain, count); charges begin at ready tick.

    Fixed domain rate, no removals, all requests arrive after known lead time.
    Each scenario is an aligned sequence of (demand, failed domain names).
    """
    positive_int(lead_slots)
    if not name or not initial or not scenarios:
        raise ValueError("name, domains and scenarios required")
    if any(not isinstance(k,str) or not k.strip() or type(v) is not int or v<0 for k,v in initial.items()):
        raise ValueError("invalid domain counts")
    q,p,h,b=map(number,(safe_rate,hourly_price,slot_hours,budget))
    if q<=0 or p<0 or h<=0 or b<0:
        raise ValueError("invalid model rates")
    traces={k:tuple(v) for k,v in scenarios.items()}
    lengths={len(v) for v in traces.values()}
    if len(lengths)!=1 or not next(iter(lengths)):
        raise ValueError("aligned nonempty scenarios required")
    horizon=next(iter(lengths))
    requests=tuple(additions)
    for tick,domain,count in requests:
        if type(tick) is not int or not 0<=tick<horizon or domain not in initial:
            raise ValueError("invalid request")
        positive_int(count)
        if tick+lead_slots>=horizon:
            raise ValueError("activation outside modeled horizon")
    failures=[]; peak=Decimal(0); cost=Decimal(0)
    for t in range(horizon):
        ready=dict(initial)
        for tick,domain,count in requests:
            if tick+lead_slots<=t:
                ready[domain]+=count
        ds=tuple(Domain(k,v,0,q,p) for k,v in ready.items())
        cost+=scoped_cost(ds,h)
        for scenario,trace in traces.items():
            demand,loss=trace[t]
            r=failure(ds,demand,loss)
            if not r.feasible_in_model:
                failures.append(f"{scenario}:{t}")
                peak=max(peak,r.shortfall)
    if cost>b:
        failures.append("budget")
    return PlanResult(name,cost,not failures,tuple(failures),peak)
