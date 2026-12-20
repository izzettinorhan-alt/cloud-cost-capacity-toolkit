import unittest
from decimal import Decimal as D
from unitmetrics import Cohort, unit_summary, compare_mix


class UnitMetricTests(unittest.TestCase):
    def setUp(self):
        self.old=[Cohort("small",D(80),8000),Cohort("large",D(60),2000)]
        self.new=[Cohort("small",D(24),3000),Cohort("large",D(168),7000)]

    def test_pooled_ratio(self):
        self.assertEqual(unit_summary(self.old).unit_cost,D(".014"))

    def test_failed_work_retained(self):
        v=unit_summary(self.old+[Cohort("failed",D(10),0)])
        self.assertEqual((v.total_cost,v.total_outcomes,v.unit_cost),
                         (D(150),10000,D(".015")))

    def test_zero_outcomes(self):
        self.assertIsNone(unit_summary([Cohort("failed",D(10),0)]).unit_cost)

    def test_negative_outcomes(self):
        with self.assertRaises(ValueError): Cohort("bad",D(1),-1)

    def test_float_outcomes(self):
        with self.assertRaises(ValueError): Cohort("bad",D(1),1.0)

    def test_nonfinite_cost(self):
        with self.assertRaises(ValueError): Cohort("bad",D("NaN"),1)

    def test_empty_name(self):
        with self.assertRaises(ValueError): Cohort(" ",D(1),1)

    def test_duplicate_name(self):
        with self.assertRaises(ValueError): unit_summary(self.old+[self.old[0]])

    def test_empty_cohorts(self):
        with self.assertRaises(ValueError): unit_summary([])

    def test_mix_paradox(self):
        x=compare_mix(self.old,self.new)
        self.assertEqual((x.old_unit_cost,x.new_unit_cost), (D(".014"),D(".0192")))
        self.assertEqual((x.within_cohort_effect,x.mix_effect,x.change,x.rounding_residual),
                         (D("-.0028"),D(".0080"),D(".0052"),D(0)))

    def test_order_invariance(self):
        self.assertEqual(compare_mix(self.old,self.new),
                         compare_mix(self.old[::-1],self.new[::-1]))

    def test_mismatch_rejected(self):
        with self.assertRaises(ValueError): compare_mix(self.old,self.new[:1])

    def test_zero_outcome_rejected_for_decomposition(self):
        with self.assertRaises(ValueError):
            compare_mix(self.old,[Cohort("small",D(4),0),self.new[1]])

    def test_residual_reconciliation(self):
        a=[Cohort("a",D(1),3),Cohort("b",D(5),4)]
        b=[Cohort("a",D(2),7),Cohort("b",D(1),2)]
        x=compare_mix(a,b)
        self.assertEqual(x.rounding_residual,x.change-(x.within_cohort_effect+x.mix_effect))
        self.assertLess(abs(x.rounding_residual),D("1e-25"))

    def test_exercise_3(self):
        a=[Cohort("A",D(80),80),Cohort("B",D(60),20)]
        b=[Cohort("A",D(18),20),Cohort("B",D(216),80)]
        x=compare_mix(a,b)
        self.assertEqual((x.old_unit_cost,x.new_unit_cost,x.within_cohort_effect,
                          x.mix_effect,x.change),
                         (D("1.4"),D("2.34"),D("-.14"),D("1.08"),D(".94")))
