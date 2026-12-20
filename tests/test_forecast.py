import unittest
from decimal import Decimal as D
from datetime import date
from forecast import daily_series, forecast, score, rolling_score, workload_cost, cost_bridge

class ForecastTests(unittest.TestCase):
    def test_last(self):
        self.assertEqual(forecast([1, 3], 2), (3, 3))
    def test_mean(self):
        self.assertEqual(forecast([1, 3, 5], 2, method="mean", window=2), (4, 4))
    def test_seasonal(self):
        self.assertEqual(forecast([1, 2, 3, 4], 5, method="seasonal", window=2), (3,4,3,4,3))
    def test_bad_method(self):
        with self.assertRaises(ValueError): forecast([1], method="other")
    def test_empty(self):
        with self.assertRaises(ValueError): forecast([])
    def test_invalid_horizon(self):
        with self.assertRaises(ValueError): forecast([1], 0)
    def test_short_window(self):
        with self.assertRaises(ValueError): forecast([1], method="mean")
    def test_nonfinite(self):
        with self.assertRaises(ValueError): forecast(["NaN"])
    def test_float(self):
        with self.assertRaises(ValueError): forecast([1.2])
    def test_calendar(self):
        self.assertEqual(daily_series([(date(2026, 1, 1), 2), (date(2026, 1, 2), 3)]), (2,3))
    def test_gap(self):
        with self.assertRaises(ValueError): daily_series([(date(2026,1,1), 2), (date(2026,1,3), 3)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): daily_series([(date(2026,1,1), 2)]*2)
    def test_empty_calendar(self):
        with self.assertRaises(ValueError): daily_series([])
    def test_score(self):
        s = score([10, 20], [8, 24])
        self.assertEqual((s.count, s.mae, s.bias, s.wape), (2, 3, -1, D(".2")))
    def test_zero_scale(self):
        self.assertIsNone(score([0], [1]).wape)
    def test_negative_actual_scale(self):
        self.assertEqual(score([-10, 10], [0, 0]).wape, 1)
    def test_alignment(self):
        with self.assertRaises(ValueError): score([1], [1,2])
    def test_rolling(self):
        self.assertEqual(rolling_score([10,20,30,40], start=2).mae, 10)
    def test_two_step(self):
        self.assertEqual(rolling_score([10,20,30,40], start=1, horizon=2).mae, 20)
    def test_no_origin(self):
        with self.assertRaises(ValueError): rolling_score([1,2], start=2)

class DriverTests(unittest.TestCase):
    def setUp(self):
        self.old = dict(outcomes=100000, attempts_per_outcome="1.08",
            cpu_seconds_per_attempt=18, hourly_rate=".10", gb_per_outcome=".004",
            gb_rate=".08", fixed=180)
    def test_cost(self):
        r = workload_cost(**self.old)
        self.assertEqual((r.attempts, r.compute_hours, r.compute, r.transfer, r.total),
                         (108000,540,54,32,266))
    def test_no_work(self):
        self.assertEqual(workload_cost(**(self.old | {"outcomes":0})).total,180)
    def test_bad_ratio(self):
        with self.assertRaises(ValueError):
            workload_cost(**(self.old | {"attempts_per_outcome":".8"}))
    def test_bad_rate(self):
        with self.assertRaises(ValueError):
            workload_cost(**(self.old | {"hourly_rate":"-.1"}))
    def test_bridge(self):
        new = self.old | {"outcomes":150000,"attempts_per_outcome":"1.04","cpu_seconds_per_attempt":15}
        delta = dict(cost_bridge(self.old,new))
        self.assertEqual(delta["outcomes"],43)
        self.assertEqual(delta["attempts_per_outcome"],-3)
        self.assertEqual(delta["cpu_seconds_per_attempt"],-13)
        self.assertEqual(sum(delta.values()),workload_cost(**new).total-workload_cost(**self.old).total)
    def test_bridge_identity(self):
        self.assertEqual(sum(v for k,v in cost_bridge(self.old,self.old)),0)
    def test_bridge_missing(self):
        with self.assertRaises(ValueError): cost_bridge(self.old,{})
