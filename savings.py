"""Conditional counterfactual cost bridge, using integer minor currency units."""
from dataclasses import dataclass
from kube_cost import whole

@dataclass(frozen=True)
class Savings:
    prior_cost: int
    modeled_baseline: int
    actual_recurring: int
    transition: int
    volume_effect: int
    observed_change: int
    gross_difference: int
    net_difference: int
    eligible_difference: int|None

def bridge(*,prior_units,post_units,old_rate,old_fixed,actual_recurring,transition,
           complete,quality_ok,scope_ok):
    for v in (prior_units,post_units,old_rate,old_fixed,actual_recurring,transition): whole(v)
    for b in (complete,quality_ok,scope_ok):
        if type(b) is not bool: raise ValueError("boolean evidence flags required")
    prior=old_fixed+prior_units*old_rate
    baseline=old_fixed+post_units*old_rate
    volume=baseline-prior
    gross=baseline-actual_recurring
    net=gross-transition
    observed=actual_recurring+transition-prior
    assert observed==volume-net
    return Savings(prior,baseline,actual_recurring,transition,volume,observed,gross,net,
                   net if complete and quality_ok and scope_ok else None)

@dataclass(frozen=True)
class Claim:
    key: str
    pool: str
    start: int
    end: int
    amount_minor: int
    def __post_init__(self):
        for s in (self.key,self.pool):
            if not isinstance(s,str) or not s.strip(): raise ValueError("identity")
        whole(self.start); whole(self.end)
        if self.end<=self.start or type(self.amount_minor) is not int: raise ValueError("interval or amount")

def total_disjoint(claims):
    rows=tuple(claims)
    if len({r.key for r in rows})!=len(rows): raise ValueError("duplicate claim")
    end={}
    for r in sorted(rows,key=lambda r:(r.pool,r.start,r.end,r.key)):
        if r.pool in end and r.start<end[r.pool]: raise ValueError("overlapping pool-window")
        end[r.pool]=r.end
    return sum(r.amount_minor for r in rows)
