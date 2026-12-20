"""Finite deterministic FCFS trace, identical workers, unlimited waiting room."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from heapq import heapify, heappop, heappush
from forecast import number, positive_int

@dataclass(frozen=True)
class QueueResult:
    arrivals: int
    waits: tuple[Decimal,...]
    latencies: tuple[Decimal,...]
    finishes: tuple[Decimal,...]
    mean_wait: Decimal
    p95_latency: Decimal
    deadline_misses: int
    deadline_miss_fraction: Decimal
    drain_time: Decimal

def nearest_rank(values,quantile):
    v=sorted(map(number,values))
    q=number(quantile)
    if not v or not 0<q<=1:
        raise ValueError("nonempty values and 0 < quantile <= 1 required")
    return v[int((q*len(v)).to_integral_value(rounding=ROUND_CEILING))-1]

def simulate(arrivals, service, *, workers, deadline):
    """Times in seconds; deadline is latency, not cancellation. Drain all jobs."""
    n=positive_int(workers)
    a=tuple(map(number,arrivals))
    s=tuple(map(number,service))
    d=number(deadline)
    if not a or len(a)!=len(s) or min(a)<0 or min(s)<=0 or d<=0:
        raise ValueError("aligned nonempty traces, nonnegative arrivals, positive service/deadline required")
    if any(x>y for x,y in zip(a,a[1:])):
        raise ValueError("arrivals must be chronological")
    available=[(Decimal(0),i) for i in range(n)]
    heapify(available)
    waits=[]; latencies=[]; finishes=[]
    for arrival,duration in zip(a,s):
        free,worker=heappop(available)
        start=max(arrival,free)
        finish=start+duration
        waits.append(start-arrival)
        latencies.append(finish-arrival)
        finishes.append(finish)
        heappush(available,(finish,worker))
    misses=sum(x>d for x in latencies)
    count=len(a)
    return QueueResult(count,tuple(waits),tuple(latencies),tuple(finishes),
                       sum(waits)/count,nearest_rank(latencies,".95"),misses,
                       Decimal(misses)/count,max(finishes)-a[-1])
