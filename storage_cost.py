"""Synthetic cohort storage, separate operation and directed-transfer meters."""
from dataclasses import dataclass
from decimal import Decimal
from forecast import number

def nonnegative(*values):
    vals=tuple(map(number,values))
    if min(vals)<0:
        raise ValueError("nonnegative quantities and rates required")
    return vals

@dataclass(frozen=True)
class Segment:
    name: str
    gb: Decimal
    days: Decimal
    minimum_days: Decimal
    gb_day_rate: Decimal
    retrieval_gb: Decimal=Decimal(0)
    retrieval_rate: Decimal=Decimal(0)
    operations: Decimal=Decimal(0)
    operation_rate: Decimal=Decimal(0)

    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name.strip():
            raise ValueError("segment name required")
        fields=("gb","days","minimum_days","gb_day_rate","retrieval_gb","retrieval_rate","operations","operation_rate")
        for f,v in zip(fields,nonnegative(*(getattr(self,f) for f in fields))):
            object.__setattr__(self,f,v)
        if self.days<=0 or self.gb<=0:
            raise ValueError("positive stored size and residence required")

@dataclass(frozen=True)
class Transfer:
    source: str
    destination: str
    gb: Decimal
    rate: Decimal
    def __post_init__(self):
        if (not isinstance(self.source,str) or not self.source.strip() or
            not isinstance(self.destination,str) or not self.destination.strip()):
            raise ValueError("transfer boundary names required")
        for f,v in zip(("gb","rate"),nonnegative(self.gb,self.rate)):
            object.__setattr__(self,f,v)

@dataclass(frozen=True)
class StorageResult:
    residence_cost: Decimal
    minimum_duration_extra: Decimal
    retrieval_cost: Decimal
    operation_cost: Decimal
    transfer_cost: Decimal
    total: Decimal

def storage_cost(segments, transfers=()):
    """Each segment independent, including any minimum-residence term."""
    ss=tuple(segments); ts=tuple(transfers)
    if not ss:
        raise ValueError("at least one segment required")
    residence=sum((s.gb*s.days*s.gb_day_rate for s in ss),Decimal(0))
    extra=sum((s.gb*max(Decimal(0),s.minimum_days-s.days)*s.gb_day_rate for s in ss),Decimal(0))
    retrieval=sum((s.retrieval_gb*s.retrieval_rate for s in ss),Decimal(0))
    ops=sum((s.operations*s.operation_rate for s in ss),Decimal(0))
    transfer=sum((t.gb*t.rate for t in ts),Decimal(0))
    return StorageResult(residence,extra,retrieval,ops,transfer,residence+extra+retrieval+ops+transfer)
