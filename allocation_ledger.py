"""Synthetic allocation ledger. No accounting posting or authorization."""
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import re
from allocation import allocate_minor

GroupKey = tuple[str, str]
OriginKey = tuple[str, str, str]
TargetKey = tuple[str, str, str]


def text(value, label):
    if not isinstance(value,str) or not value.strip():
        raise ValueError(f"{label} required")


def integer(value):
    if type(value) is not int:
        raise ValueError("integer minor units required")


def currency_code(value):
    if not isinstance(value,str) or not re.fullmatch("[A-Z]{3}",value):
        raise ValueError("uppercase three-letter currency code required")


@dataclass(frozen=True)
class Source:
    scope: str
    currency: str
    charge_id: str
    amount: int

    def __post_init__(self):
        text(self.scope,"scope")
        text(self.charge_id,"charge ID")
        currency_code(self.currency)
        integer(self.amount)

    @property
    def key(self) -> OriginKey:
        return self.scope,self.currency,self.charge_id


@dataclass(frozen=True)
class Rule:
    method: str
    policy_ref: str
    evidence_ref: str
    target: str | None = None
    weights: tuple[tuple[str, int], ...] = ()
    driver: str | None = None
    driver_complete: bool = False

    def __post_init__(self):
        if self.method not in {"direct","shared","central","unresolved"}:
            raise ValueError("unknown allocation method")
        text(self.policy_ref,"policy reference")
        text(self.evidence_ref,"evidence reference")
        if self.method == "shared":
            text(self.driver,"driver")
            if self.driver_complete is not True or self.target is not None:
                raise ValueError("complete driver population required; no direct target")
            if len(dict(self.weights)) != len(self.weights):
                raise ValueError("duplicate weight target")
            allocate_minor(0,dict(self.weights))
        else:
            text(self.target,"target")
            if self.weights or self.driver is not None or self.driver_complete:
                raise ValueError("non-shared rule cannot carry driver settings")


@dataclass(frozen=True)
class Entry:
    scope: str
    currency: str
    charge_id: str
    target: str
    amount: int
    method: str
    policy_ref: str
    evidence_ref: str
    driver: str | None = None
    weight: int | None = None
    total_weight: int | None = None

    @property
    def key(self) -> OriginKey:
        return self.scope,self.currency,self.charge_id


def source_index(sources: Sequence[Source]) -> dict[OriginKey, Source]:
    result={}
    for s in sources:
        if s.key in result:
            raise ValueError(f"duplicate source: {s.key}")
        result[s.key]=s
    return result


def build_entries(sources: Sequence[Source],
                  rules: Mapping[OriginKey, Rule]) -> list[Entry]:
    indexed=source_index(sources)
    if set(indexed)!=set(rules):
        raise ValueError("exactly one rule per existing origin required")
    result=[]
    for key,s in sorted(indexed.items()):
        r=rules[key]
        if r.method=="shared":
            weights=dict(r.weights)
            for target,amount in allocate_minor(s.amount,weights).items():
                result.append(Entry(*key,target,amount,r.method,r.policy_ref,
                                    r.evidence_ref,r.driver,weights[target],sum(weights.values())))
        else:
            result.append(Entry(*key,r.target,s.amount,r.method,r.policy_ref,r.evidence_ref))
    return result


@dataclass(frozen=True)
class Reconciliation:
    source_totals: dict[GroupKey,int]
    allocated_totals: dict[GroupKey,int]
    issues: tuple[str,...]

    @property
    def passed(self):
        return not self.issues


def add(bucket, key, amount):
    bucket[key]=bucket.get(key,0)+amount


def reconcile(sources: Sequence[Source], entries: Sequence[Entry],
              controls: Mapping[GroupKey,int]) -> Reconciliation:
    indexed=source_index(sources)
    if not indexed:
        raise ValueError("nonempty source scope required")
    for (scope,currency),amount in controls.items():
        text(scope,"control scope")
        currency_code(currency)
        integer(amount)
    source_totals={}
    allocated_totals={}
    allocated_by_origin={}
    seen=set()
    issues=[]
    for s in indexed.values():
        add(source_totals,(s.scope,s.currency),s.amount)
    for e in entries:
        text(e.target,"entry target")
        text(e.scope,"entry scope")
        text(e.charge_id,"entry charge ID")
        currency_code(e.currency)
        integer(e.amount)
        if e.key not in indexed:
            issues.append(f"unknown origin: {e.key}")
        origin_target=(*e.key,e.target)
        if origin_target in seen:
            issues.append(f"duplicate origin-target: {origin_target}")
        seen.add(origin_target)
        add(allocated_by_origin,e.key,e.amount)
        add(allocated_totals,(e.scope,e.currency),e.amount)
    for key,s in sorted(indexed.items()):
        if key not in allocated_by_origin:
            issues.append(f"missing entries: {key}")
        elif allocated_by_origin[key]!=s.amount:
            issues.append(f"origin mismatch: {key}, difference {allocated_by_origin[key]-s.amount}")
    for key in sorted(set(source_totals)|set(controls)):
        if key not in controls:
            issues.append(f"missing independent control: {key}")
        elif key not in source_totals:
            issues.append(f"control without sources: {key}")
        elif source_totals[key]!=controls[key]:
            issues.append(f"source-control mismatch: {key}, difference {source_totals[key]-controls[key]}")
    for key in sorted(set(source_totals)|set(allocated_totals)):
        if source_totals.get(key,0)!=allocated_totals.get(key,0):
            issues.append(f"aggregate difference: {key}")
    return Reconciliation(dict(sorted(source_totals.items())),
                          dict(sorted(allocated_totals.items())),tuple(issues))


def target_totals(entries: Sequence[Entry]) -> dict[TargetKey,int]:
    totals={}
    for e in entries:
        integer(e.amount)
        add(totals,(e.scope,e.currency,e.target),e.amount)
    return dict(sorted(totals.items()))


def compare_targets(old: Sequence[Entry], new: Sequence[Entry]) -> dict[TargetKey,int]:
    a,b=target_totals(old),target_totals(new)
    if {(s,c) for s,c,t in a}!={(s,c) for s,c,t in b}:
        raise ValueError("matching scope and currency sets required")
    return {key:b.get(key,0)-a.get(key,0) for key in sorted(set(a)|set(b))}
