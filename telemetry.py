"""Reproducible as-of snapshots over synthetic complete-window records."""
from dataclasses import dataclass
from fractions import Fraction
from kube_cost import whole

@dataclass(frozen=True)
class Reading:
    key: str
    revision: int
    observed_at: int
    value: int
    complete: bool
    def __post_init__(self):
        if not isinstance(self.key,str) or not self.key: raise ValueError("key")
        whole(self.revision); whole(self.observed_at)
        if type(self.value) is not int or type(self.complete) is not bool:
            raise ValueError("invalid reading")

def select(records, cutoff):
    whole(cutoff)
    seen={}
    selected={}
    for r in records:
        if r.observed_at>cutoff: continue
        k=(r.key,r.revision)
        if k in seen and seen[k]!=r: raise ValueError("conflicting revision")
        seen[k]=r
        if r.key not in selected or r.revision>selected[r.key].revision:
            selected[r.key]=r
    return selected

@dataclass(frozen=True)
class Snapshot:
    cost_minor: int|None
    outcomes: int|None
    cost_per_outcome: Fraction|None
    missing_cost: tuple[str,...]
    missing_outcomes: tuple[str,...]

def snapshot(cost, outcomes, expected, *, cutoff):
    keys=tuple(expected)
    if not keys or len(set(keys))!=len(keys) or any(not isinstance(k,str) or not k for k in keys):
        raise ValueError("unique nonempty expected keys")
    c,o=select(cost,cutoff),select(outcomes,cutoff)
    def missing(rows):
        return tuple(k for k in keys if k not in rows or not rows[k].complete)
    mc,mo=missing(c),missing(o)
    if any(o[k].value<0 for k in keys if k in o):
        raise ValueError("negative outcomes")
    total_c=None if mc else sum(c[k].value for k in keys)
    total_o=None if mo else sum(o[k].value for k in keys)
    ratio=None if total_c is None or not total_o else Fraction(total_c,total_o)
    return Snapshot(total_c,total_o,ratio,mc,mo)
