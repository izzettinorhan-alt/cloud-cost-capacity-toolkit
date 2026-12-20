"""Discrete-slot work-conserving fluid queue and delayed horizontal scaler."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from forecast import number,positive_int

@dataclass(frozen=True)
class Slot:
    tick: int
    arrivals: Decimal
    observed: Decimal
    ready: int
    starting: int
    served: Decimal
    backlog: Decimal
    cost: Decimal

@dataclass(frozen=True)
class ScalingRun:
    slots: tuple[Slot,...]
    total_arrivals: Decimal
    total_served: Decimal
    ending_backlog: Decimal
    peak_backlog: Decimal
    cost: Decimal
    starts: int
    stops: int

def scale(demand, *, initial, minimum, maximum, work_per_replica,
          target_fraction, lag, startup, down_hold, price_per_slot):
    """Observe arrivals, reconcile desired count, serve fluid workload per slot.

    Pending replicas cost from request, become ready at tick+startup;
    only scale down when no pending or prior backlog, after down_hold low ticks.
    No end-of-slot cancellation, drop, failure or provider billing semantics.
    """
    for v in (initial,minimum,maximum,startup,down_hold):
        positive_int(v)
    if not minimum<=initial<=maximum or type(lag) is not int or lag<0:
        raise ValueError("invalid replica bounds or observation lag")
    a=tuple(map(number,demand))
    rate,target,price=map(number,(work_per_replica,target_fraction,price_per_slot))
    if not a or min(a)<0 or rate<=0 or not 0<target<=1 or price<0:
        raise ValueError("invalid demand or model settings")
    ready=initial
    pending=[]
    backlog=Decimal(0)
    low=starts=stops=0
    rows=[]
    for i,arrivals in enumerate(a):
        due=[(t,n) for t,n in pending if t<=i]
        ready+=sum(n for t,n in due)
        pending=[(t,n) for t,n in pending if t>i]
        observed=a[i-lag] if i>=lag else Decimal(0)
        desired=max(minimum,min(maximum,int((observed/(rate*target)).to_integral_value(rounding=ROUND_CEILING))))
        committed=ready+sum(n for t,n in pending)
        if desired>committed:
            count=desired-committed
            pending.append((i+startup,count))
            starts+=count
            low=0
        elif desired<ready and not pending and backlog==0:
            low+=1
            if low>=down_hold:
                stops+=ready-desired
                ready=desired
                low=0
        else:
            low=0
        starting=sum(n for t,n in pending)
        served=min(backlog+arrivals,ready*rate)
        backlog=backlog+arrivals-served
        rows.append(Slot(i,arrivals,observed,ready,starting,served,backlog,(ready+starting)*price))
    return ScalingRun(tuple(rows),sum(a),sum(r.served for r in rows),
                      backlog,max(r.backlog for r in rows),
                      sum(r.cost for r in rows),starts,stops)
