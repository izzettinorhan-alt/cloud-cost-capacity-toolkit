"""Steady homogeneous-stage worksheet; not a load test or queue simulator."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from forecast import number

@dataclass(frozen=True)
class Stage:
    name: str
    visits_per_outcome: Decimal
    safe_visits_per_replica_second: Decimal
    replicas: int
    hourly_cost_per_replica: Decimal

    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip():
            raise ValueError("stage name required")
        for key in ("visits_per_outcome","safe_visits_per_replica_second","hourly_cost_per_replica"):
            object.__setattr__(self,key,number(getattr(self,key)))
        if self.visits_per_outcome <= 0 or self.safe_visits_per_replica_second <= 0:
            raise ValueError("positive visits and safe rate required")
        if type(self.replicas) is not int or self.replicas < 1:
            raise ValueError("positive integer replicas required")
        if self.hourly_cost_per_replica < 0:
            raise ValueError("negative rate")

    @property
    def outcome_capacity(self):
        return self.safe_visits_per_replica_second*self.replicas/self.visits_per_outcome

    def needed(self,demand):
        d=number(demand)
        if d < 0:
            raise ValueError("negative demand")
        return int((d*self.visits_per_outcome/self.safe_visits_per_replica_second).to_integral_value(rounding=ROUND_CEILING))

@dataclass(frozen=True)
class Worksheet:
    demand: Decimal
    capacity: Decimal
    bottlenecks: tuple[str,...]
    feasible_in_model: bool
    headroom: Decimal | None
    hourly_cost: Decimal
    required: tuple[tuple[str,int],...]

def worksheet(stages,demand):
    rows=tuple(stages)
    if not rows or len({s.name for s in rows})!=len(rows):
        raise ValueError("nonempty unique stages required")
    d=number(demand)
    if d<0:
        raise ValueError("negative demand")
    limit=min(s.outcome_capacity for s in rows)
    return Worksheet(d,limit,tuple(s.name for s in rows if s.outcome_capacity==limit),
                     d<=limit,(limit-d)/limit,
                     sum(s.hourly_cost_per_replica*s.replicas for s in rows),
                     tuple((s.name,s.needed(d)) for s in rows))
