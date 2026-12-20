"""Synthetic invocation and stepped provisioned-fleet economics."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from forecast import number

@dataclass(frozen=True)
class InvocationResult:
    attempts: Decimal
    billed_seconds_per_attempt: Decimal
    gb_seconds: Decimal
    requests_cost: Decimal
    duration_cost: Decimal
    fixed_cost: Decimal
    total: Decimal

def invocation_cost(*, outcomes, attempts_per_outcome, duration_seconds,
                    quantum_seconds, memory_gb, per_request, per_gb_second,
                    fixed=0):
    n,a,d,q,m,r,g,f=map(number,(outcomes,attempts_per_outcome,duration_seconds,
                                quantum_seconds,memory_gb,per_request,per_gb_second,fixed))
    if min(n,r,g,f)<0 or a<1 or min(d,q,m)<=0:
        raise ValueError("invalid invocation inputs")
    billed=(d/q).to_integral_value(rounding=ROUND_CEILING)*q
    attempts=n*a
    gb_seconds=attempts*billed*m
    requests=attempts*r
    duration=gb_seconds*g
    return InvocationResult(attempts,billed,gb_seconds,requests,duration,f,requests+duration+f)

@dataclass(frozen=True)
class FleetResult:
    blocks: int
    fixed_cost: Decimal
    variable_cost: Decimal
    total: Decimal

def fleet_cost(*, outcomes, block_capacity, block_cost, per_outcome, minimum_blocks=0):
    n,k,f,v=map(number,(outcomes,block_capacity,block_cost,per_outcome))
    if min(n,f,v)<0 or k<=0 or type(minimum_blocks) is not int or minimum_blocks<0:
        raise ValueError("invalid fleet inputs")
    blocks=max(minimum_blocks,int((n/k).to_integral_value(rounding=ROUND_CEILING)))
    fixed=blocks*f
    variable=n*v
    return FleetResult(blocks,fixed,variable,fixed+variable)

def linear_crossover(fixed_a,variable_a,fixed_b,variable_b):
    """Equality point of two affine models, None if parallel or negative."""
    fa,va,fb,vb=map(number,(fixed_a,variable_a,fixed_b,variable_b))
    if min(fa,va,fb,vb)<0:
        raise ValueError("nonnegative costs required")
    if va==vb:
        return None
    n=(fb-fa)/(va-vb)
    return n if n>=0 else None
