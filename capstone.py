"""Reproducible synthetic capstone; no external billing, identity, or cluster."""
import json
from dataclasses import asdict
from pathlib import Path
from allocation import allocate_minor
from forecast import forecast
from kube_project import evaluate as capacity_candidates
from governance import Policy,Change,ExceptionGrant,evaluate
from telemetry import Reading,snapshot,select
from savings import bridge
from kube_cost import whole

def load_case(path=None):
    return json.loads(Path(path or Path(__file__).with_name("data")/"meridian_capstone.json").read_text())

def assess(case,*,cutoff):
    if case["currency"]!="USD" or not isinstance(case["observed_quality_ok"],bool) or not isinstance(case["scope_ok"],bool):
        raise ValueError("synthetic USD and boolean evidence flags required")
    for k in ("overhead_minor","transition_minor","expected_control_minor","prior_units","old_fixed_minor","old_rate_minor"):
        whole(case[k])
    history=case["history_recurring_minor"]
    for x in history: whole(x)
    forecast_minor=forecast(history,method="mean",window=3)[0]
    candidates=capacity_candidates(tuple(case["demand"]))
    feasible=[name for name,val in candidates.items() if val[3]]
    packet={"case":case["case_id"],"currency":"USD","cutoff":cutoff,"forecast_recurring_minor":str(forecast_minor),
            "candidates":candidates}
    if not feasible:
        return packet|{"status":"NO_FEASIBLE_CANDIDATE"}
    candidate=min(feasible,key=lambda name:(candidates[name][0],name))
    predicted=candidates[candidate][0]+case["overhead_minor"]
    plan=allocate_minor(predicted,case["owner_weights"])
    keys=tuple(sorted(plan))
    cfg=case["policy"]
    policy=Policy(cfg["version"],cfg["max_minor"],tuple(cfg["owners"]),tuple(cfg["approvers"]))
    decision=evaluate(policy,Change(case["case_id"],"platform","trial",predicted+case["transition_minor"],True),
                      [ExceptionGrant(**case["grant"])],now=case["decision_time"])
    c=[Reading(**r) for r in case["cost_readings"]]
    o=[Reading(**r) for r in case["outcome_readings"]]
    report=snapshot(c,o,keys,cutoff=cutoff)
    packet.update(candidate=candidate,predicted_recurring_minor=predicted,planned_allocation=plan,
                  decision=asdict(decision),cost_minor=report.cost_minor,outcomes=report.outcomes,
                  unit_cost_minor=str(report.cost_per_outcome) if report.cost_per_outcome is not None else None,
                  missing_cost=report.missing_cost,missing_outcomes=report.missing_outcomes)
    if decision.status=="DENY":
        return packet|{"status":"DENIED"}
    if report.cost_minor is None or report.outcomes is None:
        return packet|{"status":"OPEN_INCOMPLETE"}
    selected=select(c,cutoff)
    if report.cost_minor!=case["expected_control_minor"] or any(selected[k].value!=plan[k] for k in keys):
        return packet|{"status":"OPEN_RECONCILIATION"}
    expected_served=sum(case["demand"])-candidates[candidate][1]
    if report.outcomes!=expected_served or report.outcomes<=0:
        return packet|{"status":"OPEN_OUTCOMES"}
    reconciled=bridge(prior_units=case["prior_units"],post_units=report.outcomes,
        old_rate=case["old_rate_minor"],old_fixed=case["old_fixed_minor"],
        actual_recurring=report.cost_minor,transition=case["transition_minor"],
        complete=True,quality_ok=case["observed_quality_ok"],scope_ok=case["scope_ok"])
    packet.update(variance_minor=str(report.cost_minor-forecast_minor),benefit=asdict(reconciled))
    return packet|{"status":"MODEL_ELIGIBLE" if reconciled.eligible_difference is not None else "OPEN_COMPARABILITY"}

if __name__=="__main__":
    case=load_case()
    for cutoff in (2,3,4):
        print(json.dumps(assess(case,cutoff=cutoff),sort_keys=True))
