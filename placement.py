"""Two-resource, static finite first-fit worksheet. Not kube-scheduler."""
from dataclasses import dataclass
from fractions import Fraction
from kube_cost import whole

def name(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("nonempty name required")

@dataclass(frozen=True)
class Node:
    key: str
    zone: str
    cpu_m: int
    memory_mib: int
    period_minor: int
    def __post_init__(self):
        name(self.key); name(self.zone)
        whole(self.cpu_m,positive=True); whole(self.memory_mib,positive=True)
        whole(self.period_minor)

@dataclass(frozen=True)
class Pod:
    key: str
    cpu_m: int
    memory_mib: int
    allowed_zones: tuple[str,...]=()
    def __post_init__(self):
        name(self.key); whole(self.cpu_m); whole(self.memory_mib)
        if not self.cpu_m and not self.memory_mib:
            raise ValueError("at least one positive request required")
        if not isinstance(self.allowed_zones,tuple):
            raise ValueError("tuple of zones required")
        for v in self.allowed_zones:
            name(v)

@dataclass(frozen=True)
class Placement:
    assignments: dict[str,str]
    pending: tuple[str,...]
    remaining: dict[str,tuple[int,int]]
    occupied: tuple[str,...]
    occupied_cost_minor: int
    supplied_cost_minor: int

def place(nodes,pods,*,order="input"):
    ns=tuple(nodes); ps=tuple(pods)
    if not ns or len({n.key for n in ns})!=len(ns) or len({p.key for p in ps})!=len(ps):
        raise ValueError("unique nodes, pods and nonempty nodes required")
    if order=="dominant":
        c=max(n.cpu_m for n in ns); m=max(n.memory_mib for n in ns)
        ps=tuple(sorted(ps,key=lambda p:(-max(Fraction(p.cpu_m,c),Fraction(p.memory_mib,m)),p.key)))
    elif order!="input":
        raise ValueError("unknown ordering")
    free={n.key:(n.cpu_m,n.memory_mib) for n in ns}
    assigned={}; pending=[]
    for p in ps:
        for n in ns:
            c,m=free[n.key]
            if (not p.allowed_zones or n.zone in p.allowed_zones) and p.cpu_m<=c and p.memory_mib<=m:
                assigned[p.key]=n.key
                free[n.key]=(c-p.cpu_m,m-p.memory_mib)
                break
        else:
            pending.append(p.key)
    occupied=tuple(n.key for n in ns if n.key in assigned.values())
    return Placement(assigned,tuple(pending),free,occupied,
                     sum(n.period_minor for n in ns if n.key in occupied),
                     sum(n.period_minor for n in ns))
