import unittest
from decimal import Decimal as D
from ingestion import normalize_record, load_jsonl, utc_timestamp
from ownership import audit_ownership, example_registry, OwnerWindow
from test_ingestion import row


class OwnershipTests(unittest.TestCase):
    def audit(self, records=None, owners=None):
        if records is None: records=load_jsonl("data/ownership.jsonl")
        if owners is None: owners=example_registry()
        return audit_ownership(records,owners)

    def test_fixture_counts(self):
        x=self.audit()["USD"]
        self.assertEqual((x.records,x.complete,x.valid,x.missing,x.unknown_owner,x.inactive_owner),
                         (5,4,3,1,0,1))

    def test_fixture_signed_cost(self):
        x=self.audit()["USD"]
        self.assertEqual((x.net,x.valid_net,x.unresolved_net),(D(90),D(75),D(15)))

    def test_fixture_coverage(self):
        x=self.audit()["USD"]
        self.assertEqual((x.positive,x.valid_positive,x.positive_coverage),
                         (D(95),D(80),D(80)/D(95)))

    def test_unknown_owner_does_not_erase_cost(self):
        rs=[normalize_record(row(tags={"owner":"new","service":"index"}))]
        x=self.audit(rs)["USD"]
        self.assertEqual((x.net,x.unresolved_net,x.unknown_owner),(D(10),D(10),1))

    def test_blank_key(self):
        x=self.audit([normalize_record(row(tags={"owner":" ","service":"index"}))])["USD"]
        self.assertEqual((x.missing,x.complete),(1,0))

    def test_missing_other_required_key(self):
        x=self.audit([normalize_record(row(tags={"owner":"team-search"}))])["USD"]
        self.assertEqual(x.missing,1)

    def test_credit_only_coverage_undefined(self):
        x=self.audit([normalize_record(row(cost="-10"))])["USD"]
        self.assertIsNone(x.positive_coverage)
        self.assertEqual(x.valid_net,D(-10))

    def test_currency_separation(self):
        rs=[normalize_record(row()),normalize_record(row(charge_id="e",currency="EUR"))]
        self.assertEqual(set(self.audit(rs)),{"USD","EUR"})

    def test_start_inclusive(self):
        owner=OwnerWindow("team-search",utc_timestamp("2026-12-01T00:00:00Z"),None)
        self.assertEqual(self.audit([normalize_record(row())],[owner])["USD"].valid,1)

    def test_end_exclusive(self):
        owner=OwnerWindow("team-search",utc_timestamp("2026-01-01T00:00:00Z"),
                          utc_timestamp("2026-12-01T00:00:00Z"))
        self.assertEqual(self.audit([normalize_record(row())],[owner])["USD"].inactive_owner,1)

    def test_duplicate_owner_rejected(self):
        owner=example_registry()[0]
        with self.assertRaises(ValueError): self.audit(owners=[owner,owner])

    def test_duplicate_charge_rejected(self):
        a=normalize_record(row())
        with self.assertRaises(ValueError): self.audit([a,a])

    def test_require_owner_key(self):
        with self.assertRaises(ValueError): audit_ownership([],[],("service",))

    def test_empty_scope(self):
        self.assertEqual(self.audit([]),{})

    def test_conservation(self):
        for x in self.audit().values():
            self.assertEqual(x.valid_net+x.unresolved_net,x.net)
            self.assertEqual(x.valid+x.missing+x.unknown_owner+x.inactive_owner,x.records)
