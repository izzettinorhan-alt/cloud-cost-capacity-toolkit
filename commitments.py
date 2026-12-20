"""Scenario comparison for disjoint quantity commitment pools; not provider pricing."""
from dataclasses import dataclass
from decimal import Decimal
from forecast import number
from pricing import evaluate_commitment

@dataclass(frozen=True)
class PortfolioScenario:
    scenario: str
    flexible_cost: Decimal
    portfolio_cost: Decimal
    savings: Decimal

@dataclass(frozen=True)
class Portfolio:
    name: str
    scenarios: tuple[PortfolioScenario,...]
    worst_savings: Decimal
    best_savings: Decimal

def compare_portfolios(portfolios, scenarios, rates):
    """Each rate pair is (committed rate, flexible rate); no cross-pool sharing."""
    if not portfolios or not scenarios or not rates:
        raise ValueError("nonempty portfolios, scenarios and pools required")
    pools=set(rates)
    for name,commitments in portfolios.items():
        if set(commitments)!=pools:
            raise ValueError("each portfolio must specify every pool")
    prepared={}
    for scenario,usage in scenarios.items():
        if set(usage)!=pools:
            raise ValueError("each scenario must specify every pool")
        traces={k:tuple(map(number,v)) for k,v in usage.items()}
        lengths={len(v) for v in traces.values()}
        if len(lengths)!=1 or not next(iter(lengths)):
            raise ValueError("aligned nonempty pool intervals required")
        prepared[scenario]=traces
    lengths={len(next(iter(v.values()))) for v in prepared.values()}
    if len(lengths)!=1:
        raise ValueError("equal comparison horizons required")
    out=[]
    for name,commitments in portfolios.items():
        rows=[]
        for scenario,usage in prepared.items():
            base=total=Decimal(0)
            for pool in sorted(pools):
                c,f=map(number,rates[pool])
                r=evaluate_commitment(usage[pool],number(commitments[pool]),c,f)
                base+=r.flexible_cost
                total+=r.commitment_cost
            rows.append(PortfolioScenario(scenario,base,total,base-total))
        out.append(Portfolio(name,tuple(rows),min(r.savings for r in rows),max(r.savings for r in rows)))
    return tuple(out)
