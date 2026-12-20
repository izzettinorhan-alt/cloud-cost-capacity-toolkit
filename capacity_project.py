"""Cumulative project 3: compare capacity alternatives under explicit losses."""
import json
from pathlib import Path
from capacity_plan import assess_plan

def analyze(case):
    names=[p["name"] for p in case["plans"]]
    if not names or len(set(names))!=len(names):
        raise ValueError("unique nonempty plan list required")
    keys=("initial","scenarios","safe_rate","hourly_price","slot_hours","lead_slots","budget")
    results=[assess_plan(**{k:case[k] for k in keys},**p) for p in case["plans"]]
    return tuple(sorted(results,key=lambda x:(not x.feasible_in_model,x.cost,x.name)))

def main():
    case=json.loads(Path(__file__).with_name("data").joinpath("capacity_case.json").read_text())
    for r in analyze(case):
        print(r)

if __name__=="__main__":
    main()
