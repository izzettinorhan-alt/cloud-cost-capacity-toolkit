import unittest
from decimal import Decimal as D
from planning import historical_errors, empirical_radius, error_band, evaluate_bands, budget_view, alert_keys

class UncertaintyTests(unittest.TestCase):
    def test_errors(self):
        self.assertEqual(historical_errors([90,94,98,102,104,106,110,114,116,120],start=4),(2,2,4,4,2,4))
    def test_horizon(self):
        self.assertEqual(historical_errors([1,2,3,4],start=1,horizon=2),(2,2))
    def test_no_origin(self):
        with self.assertRaises(ValueError): historical_errors([1,2],start=2)
    def test_radius(self):
        self.assertEqual(empirical_radius([-8,-4,0,3,5,7,9,12],".75"),8)
    def test_radius_full(self):
        self.assertEqual(empirical_radius([-8,2],1),8)
    def test_empty(self):
        with self.assertRaises(ValueError): empirical_radius([],".8")
    def test_bad_level(self):
        for q in ("0","1.1","NaN"):
            with self.subTest(q=q),self.assertRaises(ValueError): empirical_radius([1],q)
    def test_negative_point(self):
        self.assertEqual(error_band(-3,5),(-8,2))
    def test_bad_radius(self):
        with self.assertRaises(ValueError): error_band(3,-1)
    def test_coverage(self):
        s=evaluate_bands([111,120,130,108],[(104,120),(108,124),(112,128),(109,125)])
        self.assertEqual((s.count,s.covered,s.coverage,s.mean_width),(4,2,D(".5"),16))
    def test_closed_bounds(self):
        self.assertEqual(evaluate_bands([1,3],[(1,3),(1,3)]).covered,2)
    def test_mismatch(self):
        with self.assertRaises(ValueError): evaluate_bands([1],[])
    def test_reverse(self):
        with self.assertRaises(ValueError): evaluate_bands([1],[(2,1)])

class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.plan=[10]*5+[20]*5
    def test_view(self):
        r=budget_view(daily_plan=self.plan,elapsed=4,actual=48,remaining_forecast=120)
        self.assertEqual((r.budget,r.planned_to_date,r.forecast_total,r.remaining_authority,r.variance_to_date,r.projected_variance),(150,40,168,102,8,18))
    def test_unavailable(self):
        r=budget_view(daily_plan=self.plan,elapsed=4,actual=48)
        self.assertIsNone(r.forecast_total)
        self.assertIsNone(r.projected_variance)
    def test_completed(self):
        r=budget_view(daily_plan=self.plan,elapsed=10,actual=142)
        self.assertEqual((r.forecast_total,r.projected_variance),(142,-8))
    def test_completed_remaining(self):
        with self.assertRaises(ValueError): budget_view(daily_plan=self.plan,elapsed=10,actual=142,remaining_forecast=1)
    def test_signed_credit(self):
        r=budget_view(daily_plan=self.plan,elapsed=1,actual=-4,remaining_forecast=20)
        self.assertEqual(r.remaining_authority,154)
    def test_before_start(self):
        with self.assertRaises(ValueError): budget_view(daily_plan=self.plan,elapsed=0,actual=1)
    def test_invalid_elapsed(self):
        with self.assertRaises(ValueError): budget_view(daily_plan=self.plan,elapsed=11,actual=0)
    def test_empty_plan(self):
        with self.assertRaises(ValueError): budget_view(daily_plan=[],elapsed=0,actual=0)
    def test_negative_plan(self):
        with self.assertRaises(ValueError): budget_view(daily_plan=[-1],elapsed=0,actual=0)
    def test_forecast_alert(self):
        r=budget_view(daily_plan=self.plan,elapsed=4,actual=48,remaining_forecast=120)
        self.assertEqual(alert_keys(r,threshold=1,ready=True),("forecast",))
    def test_two_and_dedup(self):
        r=budget_view(daily_plan=self.plan,elapsed=9,actual=150,remaining_forecast=20)
        self.assertEqual(alert_keys(r,threshold=1,ready=True),("actual","forecast"))
        self.assertEqual(alert_keys(r,threshold=1,ready=True,previously_sent=("forecast",)),("actual",))
    def test_not_ready(self):
        r=budget_view(daily_plan=self.plan,elapsed=9,actual=150)
        self.assertEqual(alert_keys(r,threshold=1,ready=False),())
    def test_zero_budget(self):
        r=budget_view(daily_plan=[0],elapsed=1,actual=0)
        with self.assertRaises(ValueError): alert_keys(r,threshold=1,ready=True)
    def test_missing_forecast_alert(self):
        r=budget_view(daily_plan=self.plan,elapsed=9,actual=150)
        self.assertEqual(alert_keys(r,threshold=1,ready=True),("actual",))
    def test_threshold(self):
        r=budget_view(daily_plan=self.plan,elapsed=9,actual=150)
        with self.assertRaises(ValueError): alert_keys(r,threshold=0,ready=True)
