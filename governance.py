"""Local teaching policy evaluator; no identity or enforcement integration."""
from dataclasses import dataclass
from kube_cost import whole

def label(x):
    if not isinstance(x,str) or not x.strip(): raise ValueError("nonempty label required")

@dataclass(frozen=True)
class Policy:
    version: str
    max_minor: int
    owners: tuple[str,...]
    approvers: tuple[str,...]
    def __post_init__(self):
        label(self.version); whole(self.max_minor)
        for names in (self.owners,self.approvers):
            if not isinstance(names,tuple) or not names or len(set(names))!=len(names):
                raise ValueError("unique nonempty identity roster required")
            for n in names: label(n)

@dataclass(frozen=True)
class Change:
    key: str
    owner: str
    scope: str
    projected_minor: int
    evidence_ok: bool
    def __post_init__(self):
        for x in (self.key,self.owner,self.scope): label(x)
        whole(self.projected_minor)
        if type(self.evidence_ok) is not bool: raise ValueError("evidence flag")

@dataclass(frozen=True)
class ExceptionGrant:
    key: str
    change_key: str
    scope: str
    policy_version: str
    approver: str
    start: int
    end: int
    ceiling_minor: int
    def __post_init__(self):
        for x in (self.key,self.change_key,self.scope,self.policy_version,self.approver): label(x)
        for x in (self.start,self.end,self.ceiling_minor): whole(x)
        if self.end<=self.start: raise ValueError("invalid interval")

@dataclass(frozen=True)
class Decision:
    status: str
    reasons: tuple[str,...]
    exception_key: str|None
    policy_version: str

def evaluate(policy,change,grants=(),*,now):
    whole(now)
    grants=tuple(grants)
    if len({g.key for g in grants})!=len(grants): raise ValueError("duplicate grant identity")
    denied=[]
    if change.owner not in policy.owners: denied.append("unknown-owner")
    if not change.evidence_ok: denied.append("service-evidence-missing")
    if denied: return Decision("DENY",tuple(denied),None,policy.version)
    if change.projected_minor<=policy.max_minor:
        return Decision("ALLOW",(),None,policy.version)
    active=[g for g in grants if g.change_key==change.key and g.scope==change.scope
            and g.policy_version==policy.version and g.approver in policy.approvers
            and g.approver!=change.owner and g.start<=now<g.end
            and change.projected_minor<=g.ceiling_minor]
    if len(active)==1:
        return Decision("ALLOW_EXCEPTION",("cost-cap",),active[0].key,policy.version)
    return Decision("DENY",("cost-cap","ambiguous-exception") if active else ("cost-cap",),None,policy.version)
