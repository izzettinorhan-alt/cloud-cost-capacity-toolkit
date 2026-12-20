"""Synthetic revision-aware adapter. No real provider contract is implied."""
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
import json
import re

D = Decimal


def utc_timestamp(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp requires a timezone")
    return parsed.astimezone(timezone.utc)


def nonblank(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be nonblank text")
    return value


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


@dataclass(frozen=True)
class ChargeRevision:
    provider: str
    account: str
    charge_id: str
    revision: int
    start: datetime
    end: datetime
    currency: str
    cost: Decimal
    tags: tuple[tuple[str, str], ...]
    source_ref: str

    @property
    def identity(self):
        return self.provider, self.account, self.charge_id


def normalize_record(row: dict) -> ChargeRevision:
    fields = {"provider", "account", "charge_id", "revision", "start", "end",
              "currency", "cost", "tags", "source_ref"}
    if not isinstance(row, dict) or row.keys() != fields:
        raise ValueError("record must have exactly the teaching schema fields")
    if type(row["revision"]) is not int or row["revision"] < 0:
        raise ValueError("revision must be a nonnegative integer")
    start, end = utc_timestamp(row["start"]), utc_timestamp(row["end"])
    if start >= end:
        raise ValueError("charge interval must have positive duration")
    currency = row["currency"]
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("currency must be a three-letter uppercase code")
    value = row["cost"]
    if not isinstance(value, str):
        raise ValueError("cost must be encoded as decimal text")
    try:
        cost = D(value)
    except InvalidOperation as exc:
        raise ValueError("invalid decimal cost") from exc
    if not cost.is_finite():
        raise ValueError("cost must be finite")
    tags = row["tags"]
    if not isinstance(tags, dict) or any(
        not isinstance(k, str) or not k.strip() or not isinstance(v, str)
        for k, v in tags.items()
    ):
        raise ValueError("tags require nonblank text keys and text values")
    return ChargeRevision(
        nonblank(row["provider"], "provider"), nonblank(row["account"], "account"),
        nonblank(row["charge_id"], "charge_id"), row["revision"], start, end,
        currency, cost, tuple(sorted(tags.items())), nonblank(row["source_ref"], "source_ref")
    )


def load_jsonl(path: str | Path) -> list[ChargeRevision]:
    result = []
    with open(path, encoding="utf-8") as fp:
        for number, line in enumerate(fp, 1):
            if not line.strip():
                continue
            try:
                result.append(normalize_record(json.loads(line, object_pairs_hook=unique_object)))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"invalid record at line {number}: {exc}") from exc
    return result


def current_view(records) -> list[ChargeRevision]:
    """Detect conflicts in any revision; keep a deterministic reference for a replay."""
    revisions = {}
    latest = {}
    for record in records:
        key = (*record.identity, record.revision)
        if key in revisions:
            prior = revisions[key]
            if replace(prior, source_ref=record.source_ref) != record:
                raise ValueError(f"conflicting payload for revision {key}")
            if record.source_ref < prior.source_ref:
                revisions[key] = record
        else:
            revisions[key] = record
        if record.identity not in latest or record.revision > latest[record.identity]:
            latest[record.identity] = record.revision
    return [revisions[(*key, revision)] for key, revision in sorted(latest.items())]


def currency_totals(records) -> dict[str, Decimal]:
    """Group signed selected amounts; input scope and cost basis are caller-defined."""
    totals = {}
    identities = set()
    for record in records:
        if record.identity in identities:
            raise ValueError("duplicate charge identity; select current view first")
        identities.add(record.identity)
        totals[record.currency] = totals.get(record.currency, D(0)) + record.cost
    return dict(sorted(totals.items()))
