"""Synthetic per-node snapshot apportionment; not OpenCost implementation."""
from dataclasses import dataclass
from allocation import allocate_minor

def whole(value, *, positive=False):
    if type(value) is not int or value < int(positive):
        raise ValueError("invalid integral resource quantity")
    return value

@dataclass(frozen=True)
class NodeCost:
    cpu_m: int
    memory_mib: int
    cpu_minor: int
    memory_minor: int
    overhead_minor: int
    def __post_init__(self):
        for v in (self.cpu_m,self.memory_mib):
            whole(v,positive=True)
        for v in (self.cpu_minor,self.memory_minor,self.overhead_minor):
            whole(v)

@dataclass(frozen=True)
class Workload:
    key: str
    owner: str
    cpu_request: int
    cpu_use: int
    memory_request: int
    memory_use: int
    def __post_init__(self):
        for v in (self.key,self.owner):
            if not isinstance(v,str) or not v.strip() or v=="__idle__":
                raise ValueError("valid nonreserved identity required")
        for v in (self.cpu_request,self.cpu_use,self.memory_request,self.memory_use):
            whole(v)

@dataclass(frozen=True)
class Allocation:
    workload_minor: dict[str,int]
    owner_minor: dict[str,int]
    idle_cpu_minor: int
    idle_memory_minor: int
    overhead_minor: int
    source_minor: int

def allocate_node(node,workloads,*,basis="max"):
    """Aligned node interval; cost pools supplied, not independently verified."""
    rows=tuple(workloads)
    if len({w.key for w in rows})!=len(rows) or basis not in ("max","request"):
        raise ValueError("unique workloads and known allocation basis required")
    if basis=="max":
        cpu={w.key:max(w.cpu_request,w.cpu_use) for w in rows}
        mem={w.key:max(w.memory_request,w.memory_use) for w in rows}
    else:
        cpu={w.key:w.cpu_request for w in rows}
        mem={w.key:w.memory_request for w in rows}
    if sum(cpu.values())>node.cpu_m or sum(mem.values())>node.memory_mib:
        raise ValueError("allocation basis exceeds modeled capacity")
    cpu["__idle__"]=node.cpu_m-sum(cpu.values())
    mem["__idle__"]=node.memory_mib-sum(mem.values())
    c=allocate_minor(node.cpu_minor,cpu)
    m=allocate_minor(node.memory_minor,mem)
    workloads={w.key:c[w.key]+m[w.key] for w in rows}
    owners={}
    for w in rows:
        owners[w.owner]=owners.get(w.owner,0)+workloads[w.key]
    total=node.cpu_minor+node.memory_minor+node.overhead_minor
    assert sum(workloads.values())+c["__idle__"]+m["__idle__"]+node.overhead_minor==total
    return Allocation(workloads,owners,c["__idle__"],m["__idle__"],node.overhead_minor,total)
