import unittest
from decimal import Decimal as D
from queue_model import simulate,nearest_rank
from rightsizing import Candidate,evaluate

class QueueTests(unittest.TestCase):
    def test_steady(self):
        r=simulate(range(8),[1]*8,workers=1,deadline=2)
        self.assertEqual((r.mean_wait,r.p95_latency,r.deadline_misses),(0,1,0))
    def test_burst_one(self):
        r=simulate([0]*4+[4]*4,[1]*8,workers=1,deadline=2)
        self.assertEqual((r.mean_wait,r.p95_latency,r.deadline_misses,r.drain_time),(D("1.5"),4,4,4))
    def test_burst_two(self):
        r=simulate([0]*4+[4]*4,[1]*8,workers=2,deadline=2)
        self.assertEqual((r.mean_wait,r.p95_latency,r.deadline_misses,r.drain_time),(D(".5"),2,0,2))
    def test_variable(self):
        r=simulate([0,0,1],[3,1,1],workers=2,deadline=2)
        self.assertEqual(r.finishes,(3,1,2))
        self.assertEqual(r.deadline_misses,1)
    def test_tie_order(self):
        self.assertEqual(simulate([0,0],[3,1],workers=1,deadline=3).finishes,(3,4))
    def test_quantile(self):
        self.assertEqual(nearest_rank(range(1,101),".95"),95)
    def test_quantile_boundary(self):
        self.assertEqual(nearest_rank([1,2,3],1),3)
    def test_quantile_empty(self):
        with self.assertRaises(ValueError): nearest_rank([],".95")
    def test_bad_quantile(self):
        with self.assertRaises(ValueError): nearest_rank([1],0)
    def test_empty(self):
        with self.assertRaises(ValueError): simulate([],[],workers=1,deadline=1)
    def test_mismatch(self):
        with self.assertRaises(ValueError): simulate([0],[1,2],workers=1,deadline=1)
    def test_unsorted(self):
        with self.assertRaises(ValueError): simulate([1,0],[1,2],workers=1,deadline=1)
    def test_negative_arrival(self):
        with self.assertRaises(ValueError): simulate([-1],[1],workers=1,deadline=1)
    def test_zero_service(self):
        with self.assertRaises(ValueError): simulate([0],[0],workers=1,deadline=1)
    def test_zero_deadline(self):
        with self.assertRaises(ValueError): simulate([0],[1],workers=1,deadline=0)
    def test_no_workers(self):
        with self.assertRaises(ValueError): simulate([0],[1],workers=0,deadline=1)

class RightTests(unittest.TestCase):
    def setUp(self):
        self.cs=[Candidate("a",1,".1",4),Candidate("b",2,".12",4),Candidate("c",2,".01",2)]
        self.sc={"burst":([0,0],{"a":[2,2],"b":[2,2],"c":[1,1]})}
    def run_case(self,cs=None,sc=None,**kwargs):
        return evaluate(self.cs if cs is None else cs,self.sc if sc is None else sc,
                        **(dict(hours=100,p95_limit=2,deadline=2,miss_limit=0,required_memory_gb=4)|kwargs))
    def test_ranking(self):
        r=self.run_case()
        self.assertEqual(r[0].name,"b")
        self.assertEqual(r[0].total_cost,24)
        self.assertTrue(r[0].feasible_in_model)
    def test_failure_reasons(self):
        rows={r.name:r for r in self.run_case()}
        self.assertEqual(rows["a"].failures,("burst:p95","burst:miss"))
        self.assertEqual(rows["c"].failures,("memory",))
    def test_missing_trace(self):
        with self.assertRaises(ValueError): self.run_case(sc={"x":([0],{"a":[1]})})
    def test_no_scenario(self):
        with self.assertRaises(ValueError): self.run_case(sc={})
    def test_invalid_hours(self):
        with self.assertRaises(ValueError): self.run_case(hours=0)
    def test_invalid_fraction(self):
        with self.assertRaises(ValueError): self.run_case(miss_limit=2)
    def test_duplicate_candidate(self):
        with self.assertRaises(ValueError): self.run_case(cs=[self.cs[0]]*2)
    def test_price(self):
        with self.assertRaises(ValueError): Candidate("x",1,-1,8)
    def test_memory(self):
        with self.assertRaises(ValueError): Candidate("x",1,1,0)
    def test_all_fail(self):
        self.assertTrue(all(not r.feasible_in_model for r in self.run_case(required_memory_gb=10)))
