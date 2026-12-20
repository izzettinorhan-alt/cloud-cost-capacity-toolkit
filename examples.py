from decimal import Decimal as D
from pathlib import Path
from fincost import decompose_cost, cost_per_unit, read_charges, reconcile

print("Laboratory 1")
print(decompose_cost(D("2000"), D("0.12"), D("2600"), D("0.10")))
print(cost_per_unit(D("240"), D("400000")) * 1000)
print(cost_per_unit(D("260"), D("600000")) * 1000)
print("Alternative scenario")
print(decompose_cost(D("2000"), D("0.12"), D("2600"), D("0.14")))
print(cost_per_unit(D("364"), D("600000")) * 1000)
print("Laboratory 2")
charges = read_charges(Path(__file__).parent / "data" / "invoice.csv")
result = reconcile(charges, "MER-001", "USD", D("1000.00"))
print(result)
print("Matches:", result.matches)

from pricing import graduated_cost, evaluate_commitment
from unitmetrics import Cohort, unit_summary, compare_mix

print("Laboratory 3")
print("Graduated tariff:", graduated_cost(D("15000"), [
    (D("10000"), D("0.04")), (None, D("0.025")),
]))
for label, seq in [
        ("Three-day", ["60", "100", "140"]),
        ("Steady", ["100"] * 4),
        ("Volatile", ["0", "200", "0", "200"]),
        ("Idle", ["0"] * 4)]:
    print(label, evaluate_commitment([D(x) for x in seq],
                                     D("100"), D(".07"), D(".10")))
print("Laboratory 4")
old = [Cohort("small", D("80"), 8000), Cohort("large", D("60"), 2000)]
new = [Cohort("small", D("24"), 3000), Cohort("large", D("168"), 7000)]
print(unit_summary(old))
print(unit_summary(new))
print(compare_mix(old, new))
print("Failed work retained:", unit_summary(old + [Cohort("failed", D("10"), 0)]))

from ingestion import load_jsonl, current_view, currency_totals
from ownership import audit_ownership, example_registry

print("Laboratory 5")
records = load_jsonl("data/revisions.jsonl")
view = current_view(records)
print("Delivered records:", len(records), "Current selected charges:", len(view))
print(currency_totals(view))
print("Laboratory 6")
owners = audit_ownership(current_view(load_jsonl("data/ownership.jsonl")), example_registry())
for currency, coverage in owners.items():
    print(currency, coverage)
    print("Positive-cost coverage:", coverage.positive_coverage)

from allocation import allocate_minor
print("Laboratory 7")
print(allocate_minor(1000, {"search":1,"extract":1,"audit":1}))
print(allocate_minor(-1000, {"search":1,"extract":1,"audit":1}))
print(allocate_minor(30000, {"search":600,"extract":400}))
