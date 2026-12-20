"""Coverage audit for preselected metadata-required charge records."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from ingestion import ChargeRevision, utc_timestamp

D = Decimal
ZERO = D(0)


@dataclass(frozen=True)
class OwnerWindow:
    owner: str
    start: datetime
    end: datetime | None

    def __post_init__(self):
        if not self.owner.strip() or self.start.tzinfo is None or self.start.utcoffset() is None:
            raise ValueError("owner and timezone-aware start required")
        if self.end is not None:
            if self.end.tzinfo is None or self.end.utcoffset() is None or self.end <= self.start:
                raise ValueError("invalid owner interval")

    def contains(self, instant):
        return self.start <= instant and (self.end is None or instant < self.end)


@dataclass(frozen=True)
class Coverage:
    records: int
    complete: int
    valid: int
    missing: int
    unknown_owner: int
    inactive_owner: int
    net: Decimal
    valid_net: Decimal
    unresolved_net: Decimal
    positive: Decimal
    valid_positive: Decimal

    @property
    def positive_coverage(self):
        return self.valid_positive / self.positive if self.positive else None


def audit_ownership(records: list[ChargeRevision], owners: list[OwnerWindow],
                    required_keys=("owner", "service")) -> dict[str, Coverage]:
    if ("owner" not in required_keys or len(set(required_keys)) != len(required_keys)
            or any(not isinstance(k, str) or not k.strip() for k in required_keys)):
        raise ValueError("unique nonblank required keys including owner expected")
    registry = {}
    for item in owners:
        if item.owner in registry:
            raise ValueError("duplicate owner interval; one window per owner supported")
        registry[item.owner] = item
    bins = {}
    seen = set()
    for record in records:
        if record.identity in seen:
            raise ValueError("duplicate charge identity; select current view first")
        seen.add(record.identity)
        tags = dict(record.tags)
        b = bins.setdefault(record.currency, [0, 0, 0, 0, 0, 0, ZERO, ZERO, ZERO, ZERO, ZERO])
        b[0] += 1
        b[6] += record.cost
        b[9] += max(record.cost, ZERO)
        valid = False
        if not all(tags.get(key, "").strip() for key in required_keys):
            b[3] += 1
        else:
            b[1] += 1
            owner = registry.get(tags["owner"])
            if owner is None:
                b[4] += 1
            elif not owner.contains(record.start):
                b[5] += 1
            else:
                valid = True
        if valid:
            b[2] += 1
            b[7] += record.cost
            b[10] += max(record.cost, ZERO)
        else:
            b[8] += record.cost
    return {currency: Coverage(*b) for currency, b in sorted(bins.items())}


def example_registry():
    return [
        OwnerWindow("team-search", utc_timestamp("2026-01-01T00:00:00Z"), None),
        OwnerWindow("team-retired", utc_timestamp("2025-01-01T00:00:00Z"),
                    utc_timestamp("2026-01-01T00:00:00Z")),
    ]
