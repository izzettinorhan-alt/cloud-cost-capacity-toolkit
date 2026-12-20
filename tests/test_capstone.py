import unittest
from capstone import load_case,assess

class Capstone(unittest.TestCase):
    def setUp(self): self.case=load_case()
    def run_case(self,cutoff=4): return assess(self.case,cutoff=cutoff)
    def test_early(self): self.assertEqual(self.run_case(2)["status"],"OPEN_INCOMPLETE")
    def test_mid(self): self.assertEqual(self.run_case(3)["outcomes"],1380)
    def test_mid_no_benefit(self): self.assertNotIn("benefit",self.run_case(3))
    def test_complete(self): self.assertEqual(self.run_case()["status"],"MODEL_ELIGIBLE")
    def test_candidate(self): self.assertEqual(self.run_case()["candidate"],"fixed")
    def test_candidates(self): self.assertFalse(self.run_case()["candidates"]["lean"][3])
    def test_forecast(self): self.assertEqual(self.run_case()["forecast_recurring_minor"],"350")
    def test_variance(self): self.assertEqual(self.run_case()["variance_minor"],"10")
    def test_allocation(self): self.assertEqual(self.run_case()["planned_allocation"],{"search":270,"extract":90})
    def test_unit(self): self.assertEqual(self.run_case()["unit_cost_minor"],"6/23")
    def test_exception(self): self.assertEqual(self.run_case()["decision"]["status"],"ALLOW_EXCEPTION")
    def test_benefit(self): self.assertEqual(self.run_case()["benefit"]["eligible_difference"],40)
    def test_expired(self):
        self.case["decision_time"]=4
        self.assertEqual(self.run_case()["status"],"DENIED")
    def test_control(self):
        self.case["expected_control_minor"]=361
        self.assertEqual(self.run_case()["status"],"OPEN_RECONCILIATION")
    def test_allocation_mismatch(self):
        self.case["cost_readings"][0]["value"]=271
        self.case["cost_readings"][2]["value"]=89
        self.assertEqual(self.run_case()["status"],"OPEN_RECONCILIATION")
    def test_outcome_mismatch(self):
        self.case["outcome_readings"][0]["value"]=1034
        self.assertEqual(self.run_case()["status"],"OPEN_OUTCOMES")
    def test_quality(self):
        self.case["observed_quality_ok"]=False
        self.assertEqual(self.run_case()["status"],"OPEN_COMPARABILITY")
        self.assertIsNone(self.run_case()["benefit"]["eligible_difference"])
    def test_scope(self):
        self.case["scope_ok"]=False
        self.assertEqual(self.run_case()["status"],"OPEN_COMPARABILITY")
    def test_no_feasible(self):
        self.case["demand"]=[9999]*10
        self.assertEqual(self.run_case()["status"],"NO_FEASIBLE_CANDIDATE")
    def test_currency(self):
        self.case["currency"]="EUR"
        with self.assertRaises(ValueError): self.run_case()
    def test_negative_fee(self):
        self.case["overhead_minor"]=-1
        with self.assertRaises(ValueError): self.run_case()
    def test_reproducible(self): self.assertEqual(self.run_case(3),self.run_case(3))
