import unittest
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
from fincost import Charge, decompose_cost, cost_per_unit, read_charges, reconcile

FIXTURE = Path(__file__).resolve().parents[1] / "data" / "invoice.csv"
HEADER = "record_id,invoice_id,currency,owner,billed_cost\n"


class CostTests(unittest.TestCase):
    def test_meridian_decomposition(self):
        self.assertEqual(decompose_cost(D(2000), D(".12"), D(2600), D(".10")),
                         {"quantity_effect": D(72), "rate_effect": D(-52),
                          "net_change": D(20)})

    def test_net_conservation(self):
        for q0, r0, q1, r1 in [(1, ".2", 10, ".17"), (0, "0", 1, ".30"),
                                (10, ".9", 0, ".1"), (50, "2", 50, "3")]:
            q0, r0, q1, r1 = map(D, (q0, r0, q1, r1))
            self.assertEqual(decompose_cost(q0, r0, q1, r1)["net_change"],
                             q1*r1-q0*r0)

    def test_alternative_rate(self):
        self.assertEqual(decompose_cost(D(2000), D(".12"), D(2600), D(".14"))
                         ["net_change"], D(124))

    def test_invalid_negative_rate(self):
        with self.assertRaises(ValueError):
            decompose_cost(D(1), D(-1), D(2), D(1))

    def test_unit_cost(self):
        self.assertEqual(cost_per_unit(D(240), D(400000))*1000, D(".60"))

    def test_empty_outcome(self):
        with self.assertRaises(ValueError):
            cost_per_unit(D(10), D(0))

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            cost_per_unit(D("NaN"), D(1))


class LedgerTests(unittest.TestCase):
    def read_text(self, content):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.csv"
            path.write_text(content, encoding="utf-8")
            return read_charges(path)

    def test_fixture_balance(self):
        records = read_charges(FIXTURE)
        result = reconcile(records, "MER-001", "USD", D(1000))
        self.assertTrue(result.matches)
        self.assertEqual(result.record_count, 5)

    def test_credit_preserved(self):
        self.assertEqual(read_charges(FIXTURE)[3].billed_cost, D(-30))

    def test_unknown_owner_preserved(self):
        unknown = read_charges(FIXTURE)[4]
        self.assertEqual(unknown.owner, "")
        self.assertEqual(unknown.billed_cost, D(50))

    def test_currency_and_invoice_boundary(self):
        records = [Charge("1", "X", "USD", "", D(50)),
                   Charge("2", "X", "EUR", "", D(200)),
                   Charge("3", "Y", "USD", "", D(100))]
        self.assertTrue(reconcile(records, "X", "USD", D(50)).matches)

    def test_empty_selection_not_pass(self):
        self.assertFalse(reconcile([], "X", "USD", D(0)).matches)

    def test_difference_sign(self):
        records = read_charges(FIXTURE)
        self.assertEqual(reconcile(records, "MER-001", "USD", D(995))
                         .difference, D(5))

    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.read_text(HEADER + "A,X,USD,,1\nA,X,USD,,1\n")

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            self.read_text(HEADER + "A,X,USD,,NaN\n")

    def test_invalid_decimal_rejected(self):
        with self.assertRaises(ValueError):
            self.read_text(HEADER + "A,X,USD,,bad\n")

    def test_missing_column(self):
        with self.assertRaises(ValueError):
            self.read_text("record_id,invoice_id,currency,billed_cost\nA,X,USD,1\n")

    def test_invalid_currency_shape(self):
        with self.assertRaises(ValueError):
            self.read_text(HEADER + "A,X,US,,1\n")

    def test_short_row(self):
        with self.assertRaises(ValueError):
            self.read_text(HEADER + "A,X,USD,\n")


if __name__ == "__main__":
    unittest.main()
