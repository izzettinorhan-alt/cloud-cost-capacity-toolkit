import copy,json,unittest
from decimal import Decimal as D
from pathlib import Path
from anomaly import deviations
from capacity import Stage,worksheet
from planning_project import analyze

class AnomalyTests(unittest.TestCase):
    def setUp(self):
        self.e={"a":10,"b":0}
        self.a={"a":15,"b":5}
    def run_case(self,e=None,a=None,**kwargs):
        options=dict(actual_control=20,ready=True,absolute_floor=5,relative_floor=".2")|kwargs
        return deviations(self.e if e is None else e,self.a if a is None else a,**options)
    def test_flags(self):
        a,b=self.run_case()
        self.assertTrue(a.flagged and b.flagged)
        self.assertEqual(a.relative,D(".5"))
        self.assertIsNone(b.relative)
    def test_floor(self):
        self.assertFalse(self.run_case(absolute_floor=6)[0].flagged)
    def test_relative(self):
        self.assertFalse(self.run_case(relative_floor=".6")[0].flagged)
    def test_negative(self):
        r=self.run_case(e={"a":-10},a={"a":-20},actual_control=-20)[0]
        self.assertEqual(r.relative,-1)
        self.assertTrue(r.flagged)
    def test_control(self):
        with self.assertRaises(ValueError): self.run_case(actual_control=19)
    def test_missing(self):
        with self.assertRaises(ValueError): self.run_case(a={"a":20})
    def test_not_ready(self):
        with self.assertRaises(ValueError): self.run_case(ready=False)
    def test_bad_threshold(self):
        with self.assertRaises(ValueError): self.run_case(absolute_floor=0)
    def test_offsetting(self):
        a,b=self.run_case(e={"a":10,"b":10},a={"a":20,"b":0})
        self.assertEqual(a.delta+b.delta,0)
        self.assertTrue(a.flagged and b.flagged)

class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.s=(Stage("extract","1.2",24,4,".12"),Stage("index",1,35,2,".15"))
    def test_limit(self):
        w=worksheet(self.s,75)
        self.assertEqual((w.capacity,w.bottlenecks,w.feasible_in_model,w.hourly_cost),(70,("index",),False,D(".78")))
    def test_required(self):
        self.assertEqual(worksheet(self.s,75).required,(("extract",4),("index",3)))
    def test_expansion(self):
        w=worksheet((self.s[0],Stage("index",1,35,3,".15")),75)
        self.assertEqual((w.capacity,w.bottlenecks,w.headroom,w.hourly_cost),(80,("extract",),D(".0625"),D(".93")))
    def test_zero(self):
        self.assertEqual(worksheet(self.s,0).required,(("extract",0),("index",0)))
    def test_ties(self):
        self.assertEqual(worksheet((Stage("a",1,10,1,1),Stage("b",2,20,1,2)),10).bottlenecks,("a","b"))
    def test_negative(self):
        with self.assertRaises(ValueError): worksheet(self.s,-1)
    def test_empty(self):
        with self.assertRaises(ValueError): worksheet([],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): worksheet([self.s[0]]*2,1)
    def test_zero_rate(self):
        with self.assertRaises(ValueError): Stage("a",1,0,1,1)
    def test_invalid_replicas(self):
        with self.assertRaises(ValueError): Stage("a",1,1,0,1)
    def test_negative_price(self):
        with self.assertRaises(ValueError): Stage("a",1,1,1,-1)
    def test_zero_visits(self):
        with self.assertRaises(ValueError): Stage("a",0,1,1,1)

class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.case=json.loads(Path(__file__).resolve().parents[1].joinpath("data/planning_case.json").read_text())
    def test_result(self):
        s,b,r=analyze(self.case)
        self.assertEqual((s.mae,b),(D("2.5"),(48,52)))
        self.assertEqual(r[0]["status"],"INCOMPLETE")
        self.assertEqual((r[1]["actual"],r[2]["actual"],r[2]["delta"]),(66,64,14))
        self.assertEqual(r[2]["budget"].forecast_total,439)
        self.assertEqual(r[2]["candidate_alerts"],("forecast",))
    def test_control_fail(self):
        self.case["actual_revisions"][1]["control"]="65"
        with self.assertRaises(ValueError): analyze(self.case)
    def test_revision_fail(self):
        self.case["actual_revisions"][2]["revision"]=2
        with self.assertRaises(ValueError): analyze(self.case)
    def test_scope_fail(self):
        self.case["currency"]="EUR"
        with self.assertRaises(ValueError): analyze(self.case)
