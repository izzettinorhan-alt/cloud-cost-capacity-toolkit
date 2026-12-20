"""Small, provider-neutral educational cost models. No provider billing API."""
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import csv
import re

D = Decimal
ZERO = D("0")


def require_decimal(value: Decimal, label: str,
                    nonnegative: bool = False) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"{label}: finite Decimal required")
    if nonnegative and value < ZERO:
        raise ValueError(f"{label}: negative value")
    return value


def decompose_cost(old_qty: Decimal, old_rate: Decimal,
                   new_qty: Decimal, new_rate: Decimal) -> dict[str, Decimal]:
    for label, value in (("old_qty", old_qty), ("old_rate", old_rate),
                         ("new_qty", new_qty), ("new_rate", new_rate)):
        require_decimal(value, label, nonnegative=True)
    quantity = old_rate * (new_qty - old_qty)
    rate = new_qty * (new_rate - old_rate)
    return {"quantity_effect": quantity, "rate_effect": rate,
            "net_change": quantity + rate}


def cost_per_unit(cost: Decimal, units: Decimal) -> Decimal:
    require_decimal(cost, "cost")
    require_decimal(units, "units", nonnegative=True)
    if units == ZERO:
        raise ValueError("units must be greater than zero")
    return cost / units


@dataclass(frozen=True)
class Charge:
    record_id: str
    invoice_id: str
    currency: str
    owner: str
    billed_cost: Decimal


def read_charges(path: str | Path) -> list[Charge]:
    required = {"record_id", "invoice_id", "currency",
                "owner", "billed_cost"}
    charges: list[Charge] = []
    seen: set[str] = set()
    with open(path, newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        if not required.issubset(fields) or len(fields) != len(set(fields)):
            raise ValueError("invalid or missing columns")
        for row in reader:
            if None in row or any(row[key] is None for key in required):
                raise ValueError("invalid row shape")
            rid, iid, currency = (row[key].strip() for key in
                                  ("record_id", "invoice_id", "currency"))
            if not rid or not iid or not re.fullmatch(r"[A-Z]{3}", currency):
                raise ValueError("invalid identity or currency syntax")
            if rid in seen:
                raise ValueError(f"duplicate record_id: {rid}")
            seen.add(rid)
            try:
                cost = D(row["billed_cost"].strip())
            except ArithmeticError as exc:
                raise ValueError(f"invalid billed_cost: {rid}") from exc
            require_decimal(cost, "billed_cost")
            charges.append(Charge(rid, iid, currency,
                                  row["owner"].strip(), cost))
    return charges


@dataclass(frozen=True)
class Reconciliation:
    observed: Decimal
    expected: Decimal
    difference: Decimal
    record_count: int

    @property
    def matches(self) -> bool:
        return self.record_count > 0 and self.difference == ZERO


def reconcile(charges: list[Charge], invoice_id: str, currency: str,
              expected: Decimal) -> Reconciliation:
    require_decimal(expected, "expected")
    selected = [r for r in charges if r.invoice_id == invoice_id
                and r.currency == currency]
    observed = sum((r.billed_cost for r in selected), ZERO)
    return Reconciliation(observed, expected, observed - expected,
                          len(selected))
