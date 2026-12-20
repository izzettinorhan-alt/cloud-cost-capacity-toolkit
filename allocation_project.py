"""End-to-end educational scenario; returns failure on reconciliation error."""
from pathlib import Path
import json
import argparse
from allocation_ledger import Source, Rule, build_entries, reconcile, target_totals, compare_targets


def load_case(path):
    data=json.loads(Path(path).read_text())
    sources=[Source(**r) for r in data["sources"]]
    controls={}
    for c in data["controls"]:
        key=c["scope"],c["currency"]
        if key in controls:
            raise ValueError("duplicate control")
        controls[key]=c["amount"]
    return data,sources,controls


def build_policy(data, name):
    rules={}
    for item in data["policies"][name]:
        key=tuple(item["origin"])
        if key in rules:
            raise ValueError("duplicate policy origin")
        opts={k:v for k,v in item.items() if k!="origin"}
        if "weights" in opts:
            opts["weights"]=tuple(tuple(pair) for pair in opts["weights"])
        rules[key]=Rule(**opts)
    return rules


def run(path):
    data,sources,controls=load_case(path)
    outputs={}
    for name in ("transfer","equal"):
        entries=build_entries(sources,build_policy(data,name))
        result=reconcile(sources,entries,controls)
        print(name, "passed:",result.passed, "source totals:",result.source_totals)
        print("Target totals, minor units:",target_totals(entries))
        if not result.passed:
            for issue in result.issues: print("ISSUE:",issue)
            return 1
        outputs[name]=entries
    print("Policy delta, minor units:",compare_targets(outputs["transfer"],outputs["equal"]))
    print("No financial posting; unresolved amounts remain visible.")
    return 0


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("fixture",nargs="?",default=Path(__file__).parent/"data/allocation_case.json")
    raise SystemExit(run(parser.parse_args().fixture))
