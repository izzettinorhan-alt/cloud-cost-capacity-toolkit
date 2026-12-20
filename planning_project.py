"""Cumulative project 2: retain separate actual revisions and forecast evidence."""
import json
from pathlib import Path
from forecast import score, number
from planning import empirical_radius, error_band, budget_view, alert_keys
from anomaly import deviations

def analyze(case):
    if case["currency"]!="USD" or case["basis"]!="selected analytical cost":
        raise ValueError("unexpected project scope")
    expected=case["group_forecast"]
    point=sum(number(v) for v in expected.values())
    history=case["observed_history"]
    issued=case["issued_forecasts"]
    scores=score(history,issued)
    errors=[number(a)-number(p) for a,p in zip(history,issued)]
    radius=empirical_radius(errors,".75")
    output=[]
    seen=0
    for rev in case["actual_revisions"]:
        if type(rev["revision"]) is not int or rev["revision"]<=seen:
            raise ValueError("strictly increasing revision required")
        seen=rev["revision"]
        if type(rev["ready"]) is not bool:
            raise ValueError("explicit readiness required")
        if not rev["ready"]:
            output.append({"revision":seen,"status":"INCOMPLETE"})
            continue
        rows=deviations(expected,rev["groups"],actual_control=rev["control"],
                        ready=True,absolute_floor=case["thresholds"]["absolute"],
                        relative_floor=case["thresholds"]["relative"])
        total=sum(r.actual for r in rows)
        budget=budget_view(daily_plan=case["daily_plan"],elapsed=9,
                          actual=number(case["prior_confirmed_actual"])+total,
                          remaining_forecast=case["remaining_forecast"])
        output.append({"revision":seen,"status":"READY","actual":total,
                       "delta":total-point,"groups":rows,"budget":budget,
                       "candidate_alerts":alert_keys(budget,threshold=1,ready=True)})
    return scores,error_band(point,radius),tuple(output)

def main():
    case=json.loads(Path(__file__).with_name("data").joinpath("planning_case.json").read_text())
    score_,band,revisions=analyze(case)
    print("historical score",score_,"empirical band",band)
    for row in revisions:
        print("revision",row["revision"],row["status"])
        if row["status"]=="READY":
            print("actual",row["actual"],"delta",row["delta"])
            for g in row["groups"]:
                print(g.group,g.delta,"flagged",g.flagged)
            print("budget",row["budget"])
            print("candidate alerts (not sent)",row["candidate_alerts"])
    for e in case["events"]:
        print("investigation lead",e["group"],e["description"])
if __name__=="__main__":
    main()
