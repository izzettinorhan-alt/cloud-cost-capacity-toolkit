"""Compare synthetic candidate-specific service traces under common constraints."""
from dataclasses import dataclass
from decimal import Decimal
from forecast import number, positive_int
from queue_model import simulate

@dataclass(frozen=True)
class Candidate:
    name: str
    workers: int
    hourly_price: Decimal
    memory_per_worker_gb: Decimal

    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip():
            raise ValueError("name required")
        positive_int(self.workers)
        for field in ("hourly_price","memory_per_worker_gb"):
            object.__setattr__(self,field,number(getattr(self,field)))
        if self.hourly_price<0 or self.memory_per_worker_gb<=0:
            raise ValueError("invalid price or memory")

@dataclass(frozen=True)
class Evaluation:
    name: str
    total_cost: Decimal
    feasible_in_model: bool
    failures: tuple[str,...]

def evaluate(candidates, scenarios, *, hours, p95_limit, deadline,
             miss_limit, required_memory_gb):
    """scenarios maps name -> (arrivals, {candidate name: service times})."""
    cs=tuple(candidates)
    if not cs or len({c.name for c in cs})!=len(cs) or not scenarios:
        raise ValueError("unique candidates and scenarios required")
    h,p,d,m,mem=map(number,(hours,p95_limit,deadline,miss_limit,required_memory_gb))
    if h<=0 or p<=0 or d<=0 or not 0<=m<=1 or mem<=0:
        raise ValueError("invalid constraints")
    names={c.name for c in cs}
    prepared={}
    for scenario,(arrivals,times) in scenarios.items():
        if set(times)!=names:
            raise ValueError("every scenario must have every candidate trace")
        prepared[scenario]=(tuple(arrivals),{k:tuple(v) for k,v in times.items()})
    results=[]
    for c in cs:
        failures=[]
        if c.memory_per_worker_gb<mem:
            failures.append("memory")
        for scenario,(arrivals,times) in prepared.items():
            r=simulate(arrivals,times[c.name],workers=c.workers,deadline=d)
            if r.p95_latency>p:
                failures.append(scenario+":p95")
            if r.deadline_miss_fraction>m:
                failures.append(scenario+":miss")
        results.append(Evaluation(c.name,c.workers*c.hourly_price*h,not failures,tuple(failures)))
    return tuple(sorted(results,key=lambda x:(not x.feasible_in_model,x.total_cost,x.name)))
