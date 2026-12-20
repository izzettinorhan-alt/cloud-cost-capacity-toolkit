"""Synthetic failure-domain capacity and simplified matching reservation charge."""
from dataclasses import dataclass
from decimal import Decimal
from forecast import number,positive_int

@dataclass(frozen=True)
class Domain:
    name: str
    running: int
    reserved: int
    safe_rate: Decimal
    hourly_price: Decimal
    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip():
            raise ValueError("name required")
        for count in (self.running,self.reserved):
            if type(count) is not int or count<0:
                raise ValueError("nonnegative integer counts required")
        for field in ("safe_rate","hourly_price"):
            object.__setattr__(self,field,number(getattr(self,field)))
        if self.safe_rate<=0 or self.hourly_price<0:
            raise ValueError("invalid safe rate or price")
    @property
    def hourly_cost(self):
        return max(self.running,self.reserved)*self.hourly_price

@dataclass(frozen=True)
class FailureResult:
    unavailable: tuple[str,...]
    surviving_capacity: Decimal
    remaining_demand: Decimal
    shortfall: Decimal
    feasible_in_model: bool

def failure(domains, demand, unavailable=()):
    ds=tuple(domains)
    names={d.name for d in ds}
    if not ds or len(names)!=len(ds):
        raise ValueError("unique nonempty domains required")
    failures=tuple(unavailable)
    if len(set(failures))!=len(failures) or not set(failures)<=names:
        raise ValueError("invalid failed domains")
    work=number(demand)
    if work<0:
        raise ValueError("nonnegative demand required")
    capacity=sum((d.running*d.safe_rate for d in ds if d.name not in failures),Decimal(0))
    return FailureResult(tuple(sorted(failures)),capacity,work,max(Decimal(0),work-capacity),capacity>=work)

def single_domain_cases(domains,demand):
    ds=tuple(domains)
    return (failure(ds,demand),)+tuple(failure(ds,demand,(d.name,)) for d in ds)

def scoped_cost(domains,hours):
    ds=tuple(domains)
    if not ds or len({d.name for d in ds})!=len(ds):
        raise ValueError("unique nonempty domains required")
    h=number(hours)
    if h<0:
        raise ValueError("nonnegative horizon required")
    return sum(d.hourly_cost for d in ds)*h
