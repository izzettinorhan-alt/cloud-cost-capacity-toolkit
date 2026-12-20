import unittest
from dataclasses import replace
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
from ingestion import normalize_record, load_jsonl, current_view, currency_totals, utc_timestamp


def row(**changes):
    base = dict(provider="synthetic",account="A",charge_id="r-1",revision=0,
                start="2026-12-01T00:00:00Z",end="2026-12-02T00:00:00Z",
                currency="USD",cost="10.00",tags={"owner":"team-search","service":"index"},
                source_ref="day1")
    base.update(changes)
    return base


class IngestionTests(unittest.TestCase):
    def test_fixture(self):
        rs=load_jsonl("data/revisions.jsonl")
        self.assertEqual((len(rs),len(current_view(rs))),(5,3))
        self.assertEqual(currency_totals(current_view(rs)),{"USD":D("105")})

    def test_replay_order_invariant(self):
        rs=load_jsonl("data/revisions.jsonl")
        self.assertEqual(current_view(rs),current_view(reversed(rs)))

    def test_conflicting_old_revision(self):
        rs=load_jsonl("data/revisions.jsonl")
        bad=replace(rs[0],cost=D(81),source_ref="another")
        with self.assertRaises(ValueError): current_view(rs+[bad])

    def test_conflicting_metadata(self):
        a=normalize_record(row())
        b=normalize_record(row(tags={"owner":"different"}))
        with self.assertRaises(ValueError): current_view([a,b])

    def test_identical_payload_different_reference(self):
        a=normalize_record(row(source_ref="z"))
        b=normalize_record(row(source_ref="a"))
        self.assertEqual(current_view([a,b]),[b])

    def test_latest_replacement(self):
        a=normalize_record(row())
        b=normalize_record(row(revision=1,cost="18"))
        self.assertEqual(current_view([b,a]),[b])

    def test_currency_separation_and_credit(self):
        records=[normalize_record(row(charge_id="x",cost="90")),
                 normalize_record(row(charge_id="y",cost="-15")),
                 normalize_record(row(charge_id="z",cost="60",currency="EUR"))]
        self.assertEqual(currency_totals(records),{"EUR":D(60),"USD":D(75)})

    def test_duplicate_id_rejected_at_aggregation(self):
        a=normalize_record(row())
        with self.assertRaises(ValueError): currency_totals([a,a])

    def test_account_namespaces(self):
        self.assertEqual(len(current_view([normalize_record(row()),
                           normalize_record(row(account="other"))])),2)

    def test_provider_namespaces(self):
        self.assertEqual(len(current_view([normalize_record(row()),
                           normalize_record(row(provider="other"))])),2)

    def test_utc_normalization(self):
        self.assertEqual(utc_timestamp("2026-12-01T04:00:00+04:00"),
                         utc_timestamp("2026-12-01T00:00:00Z"))

    def test_missing_timezone(self):
        with self.assertRaises(ValueError): normalize_record(row(start="2026-12-01T00:00:00"))

    def test_empty_interval(self):
        with self.assertRaises(ValueError): normalize_record(row(end="2026-12-01T00:00:00Z"))

    def test_reverse_interval(self):
        with self.assertRaises(ValueError): normalize_record(row(end="2026-11-30T00:00:00Z"))

    def test_float_cost_rejected(self):
        with self.assertRaises(ValueError): normalize_record(row(cost=10.2))

    def test_nonfinite_cost_rejected(self):
        with self.assertRaises(ValueError): normalize_record(row(cost="NaN"))

    def test_negative_revision(self):
        with self.assertRaises(ValueError): normalize_record(row(revision=-1))

    def test_boolean_revision(self):
        with self.assertRaises(ValueError): normalize_record(row(revision=True))

    def test_invalid_currency(self):
        with self.assertRaises(ValueError): normalize_record(row(currency="usd"))

    def test_extra_schema_field(self):
        with self.assertRaises(ValueError): normalize_record(row(unknown="x"))

    def test_invalid_tag_value(self):
        with self.assertRaises(ValueError): normalize_record(row(tags={"owner":None}))

    def test_duplicate_json_keys(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad.jsonl"
            p.write_text('{"cost":"10","cost":"20"}\n')
            with self.assertRaisesRegex(ValueError,"duplicate JSON key"): load_jsonl(p)
