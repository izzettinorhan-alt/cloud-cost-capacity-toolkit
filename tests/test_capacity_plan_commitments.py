import json,unittest
from pathlib import Path
from decimal import Decimal as D
from capacity_plan import assess_plan
from capacity_project import analyze
from commitments import compare_portfolios

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.case=json.loads(Path(__file__).resolve().parents[1].joinpath("data/capacity_case.json").read_text())
        self.keys=("initial","scenarios","safe_rate","hourly_price","slot_hours","lead_slots","budget")
    def call(self,**kwargs):
        return assess_plan(**({k:self.case[k] for k in self.keys}|dict(name="x",additions=[])|kwargs))
    def test_ranking(self):
        rows=analyze(self.case)
        self.assertEqual(rows[0].name,"early-spread")
        self.assertTrue(rows[0].feasible_in_model)
        self.assertEqual(rows[0].cost,D("92.16"))
    def test_late(self):
        r=self.call(additions=[(1,"C",2)])
        self.assertIn("loss_A:2",r.failures)
        self.assertEqual(r.peak_shortfall,25)
    def test_concentrated(self):
        r=self.call(additions=[(0,"A",2)])
        self.assertIn("loss_A:3",r.failures)
        self.assertEqual(r.peak_shortfall,50)
    def test_budget(self):
        r=self.call(additions=[(0,"C",4)])
        self.assertEqual(r.failures,("budget",))
    def test_no_change(self):
        self.assertEqual(self.call().cost,D("69.12"))
    def test_bad_domain(self):
        with self.assertRaises(ValueError): self.call(additions=[(0,"D",2)])
    def test_bad_timing(self):
        with self.assertRaises(ValueError): self.call(additions=[(5,"C",2)])
    def test_bad_horizon(self):
        with self.assertRaises(ValueError): self.call(scenarios={"x":[(1,[])],"y":[]})
    def test_empty(self):
        with self.assertRaises(ValueError): self.call(initial={})
    def test_zero_lead(self):
        with self.assertRaises(ValueError): self.call(lead_slots=0)
    def test_negative_price(self):
        with self.assertRaises(ValueError): self.call(hourly_price=-1)
    def test_duplicate_plan(self):
        self.case["plans"].append(self.case["plans"][0])
        with self.assertRaises(ValueError): analyze(self.case)

class CommitmentTests(unittest.TestCase):
    def setUp(self):
        self.portfolios={"flex":{"a":0,"b":0},"commit":{"a":10,"b":5}}
        self.scenarios={"low":{"a":[5,5],"b":[0,0]},"high":{"a":[10,20],"b":[5,10]}}
        self.rates={"a":(".07",".10"),"b":(".15",".20")}
    def call(self,**kwargs):
        return compare_portfolios(**(dict(portfolios=self.portfolios,scenarios=self.scenarios,rates=self.rates)|kwargs))
    def test_values(self):
        flex,c=self.call()
        self.assertEqual((flex.worst_savings,flex.best_savings),(0,0))
        self.assertEqual((c.worst_savings,c.best_savings),(D("-1.90"),D("1.10")))
    def test_pool_isolation(self):
        r=self.call(scenarios={"x":{"a":[20],"b":[0]}})[1]
        self.assertEqual(r.scenarios[0].portfolio_cost,D("2.45"))
    def test_missing_pool(self):
        with self.assertRaises(ValueError): self.call(scenarios={"x":{"a":[5]}})
    def test_missing_commitment(self):
        with self.assertRaises(ValueError): self.call(portfolios={"x":{"a":5}})
    def test_alignment(self):
        with self.assertRaises(ValueError): self.call(scenarios={"x":{"a":[1,2],"b":[1]}})
    def test_horizon(self):
        with self.assertRaises(ValueError): self.call(scenarios={"x":{"a":[1],"b":[1]},"y":{"a":[1,2],"b":[1,2]}})
    def test_negative_demand(self):
        with self.assertRaises(ValueError): self.call(scenarios={"x":{"a":[-1],"b":[1]}})
    def test_negative_commitment(self):
        with self.assertRaises(ValueError): self.call(portfolios={"x":{"a":-1,"b":0}})
    def test_negative_rate(self):
        with self.assertRaises(ValueError): self.call(rates={"a":(-1,1),"b":(1,1)})
    def test_empty(self):
        with self.assertRaises(ValueError): self.call(portfolios={})
