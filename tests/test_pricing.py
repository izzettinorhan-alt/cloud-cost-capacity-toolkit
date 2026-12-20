import unittest
from decimal import Decimal as D
from pricing import graduated_cost, evaluate_commitment


class PricingTests(unittest.TestCase):
    def setUp(self):
        self.tiers = [(D(10000), D(".04")), (None, D(".025"))]

    def test_graduated_example(self):
        self.assertEqual(graduated_cost(D(15000), self.tiers), D(525))

    def test_monthly_reset(self):
        self.assertEqual(2*graduated_cost(D(7500), self.tiers), D(600))

    def test_boundary(self):
        self.assertEqual(graduated_cost(D(10000), self.tiers), D(400))

    def test_three_tier_calculation(self):
        self.assertEqual(graduated_cost(D(25), [(D(10), D(3)),
                          (D(20), D(2)), (None, D(1))]), D(55))

    def test_zero_and_fixed(self):
        self.assertEqual(graduated_cost(D(0), self.tiers, D(12)), D(12))

    def test_minimum_total(self):
        self.assertEqual(graduated_cost(D(10), self.tiers, D(2), D(3)), D(3))

    def test_missing_unbounded_tier(self):
        with self.assertRaises(ValueError):
            graduated_cost(D(100), [(D(10), D(1))])

    def test_unbounded_middle(self):
        with self.assertRaises(ValueError):
            graduated_cost(D(100), [(None, D(1)), (None, D(2))])

    def test_invalid_bound_even_when_unused(self):
        with self.assertRaises(ValueError):
            graduated_cost(D(0), [(D(10), D(1)), (D(5), D(2)), (None, D(0))])

    def test_negative_rate(self):
        with self.assertRaises(ValueError):
            graduated_cost(D(1), [(None, D(-1))])

    def test_nonfinite_demand(self):
        with self.assertRaises(ValueError):
            graduated_cost(D("NaN"), self.tiers)


class CommitmentTests(unittest.TestCase):
    def evaluate(self, seq, k=D(100), c=D(".07"), r=D(".10")):
        return evaluate_commitment(list(map(D,seq)),k,c,r)

    def test_three_day(self):
        v=self.evaluate([60,100,140])
        self.assertEqual((v.flexible_cost,v.commitment_cost,v.savings),
                         (D(30),D(25),D(5)))
        self.assertEqual((v.covered,v.unused,v.overage),(D(260),D(40),D(40)))

    def test_steady(self):
        v=self.evaluate([100]*4)
        self.assertEqual((v.commitment_cost,v.savings,v.utilization,v.coverage),
                         (D(28),D(12),D(1),D(1)))

    def test_volatile(self):
        v=self.evaluate([0,200,0,200])
        self.assertEqual((v.commitment_cost,v.savings,v.utilization,v.coverage),
                         (D(48),D(-8),D(".5"),D(".5")))

    def test_idle(self):
        v=self.evaluate([0]*4)
        self.assertEqual((v.commitment_cost,v.coverage,v.utilization),
                         (D(28),None,D(0)))

    def test_zero_entitlement(self):
        v=self.evaluate([10,100],D(0))
        self.assertEqual((v.savings,v.coverage,v.utilization),(D(0),D(0),None))

    def test_break_even(self):
        self.assertEqual(self.evaluate([70]).savings,D(0))

    def test_utilization_not_coverage(self):
        v=self.evaluate([200])
        self.assertEqual((v.utilization,v.coverage),(D(1),D(".5")))

    def test_empty_sequence(self):
        with self.assertRaises(ValueError): self.evaluate([])

    def test_negative_demand(self):
        with self.assertRaises(ValueError): self.evaluate([0,-1])

    def test_conservation(self):
        for seq in ([1,2,3],[0,200],[100,110,90]):
            v=self.evaluate(seq)
            self.assertEqual(v.covered+v.overage,v.eligible_demand)
            self.assertEqual(v.covered+v.unused,v.entitlement)

    def test_exercise_3(self):
        v=self.evaluate([30,80,110], D(80), D(".06"),D(".10"))
        self.assertEqual((v.commitment_cost,v.flexible_cost,v.savings),
                         (D("17.4"),D(22),D("4.6")))
