import unittest
from fractions import Fraction
from kube_scale import simulate
from kube_project import evaluate,TRACE
from telemetry import Reading,select,snapshot
from telemetry_lab import cost,work

def run(trace=TRACE,**overrides):
    kw=dict(minimum_nodes=1,maximum_nodes=3,slots_per_node=2,work_per_pod=40,
            node_delay=2,pod_delay=1,hold=2,node_price=10)
    kw.update(overrides)
    return simulate(trace,**kw)

class Scaling(unittest.TestCase):
    def test_project(self):
        self.assertEqual(evaluate(),{"fixed":(300,0,0,True),"lean":(200,480,160,False),"warm":(250,240,80,False)})
    def test_node_delay(self):
        r=run(); self.assertEqual([x.ready_nodes for x in r[2:5]],[1,1,3])
    def test_pod_delay(self):
        r=run(); self.assertEqual([x.ready_pods for x in r[4:6]],[2,6])
    def test_pending(self): self.assertEqual(run()[2].pending_pods,4)
    def test_cost_starting(self): self.assertEqual(run()[2].cost_minor,30)
    def test_hold(self): self.assertEqual([x.ready_nodes for x in run()[6:8]],[3,1])
    def test_short_peak(self): self.assertEqual(run((240,))[0].unmet,160)
    def test_limit(self): self.assertTrue(all(x.ready_nodes+x.starting_nodes<=2 for x in run(maximum_nodes=2)))
    def test_capacity(self): self.assertTrue(all(x.ready_pods<=2*x.ready_nodes for x in run()))
    def test_zero(self): self.assertEqual(run((0,))[0].unmet,0)
    def test_invalid(self):
        for kw in (dict(minimum_nodes=4),dict(node_delay=0),dict(node_price=-1),dict(work_per_pod=0)):
            with self.subTest(kw=kw),self.assertRaises(ValueError): run(**kw)
    def test_invalid_trace(self):
        for trace in ((),(-1,), (1.5,)):
            with self.subTest(trace=trace),self.assertRaises(ValueError): run(trace)
    def test_fixed(self): self.assertTrue(all(x.unmet==0 for x in run(minimum_nodes=3)))
    def test_one_tick_faster(self): self.assertEqual(sum(x.unmet for x in run(node_delay=1)),320)

class Telemetry(unittest.TestCase):
    def test_early(self): self.assertIsNone(snapshot(cost,work,("a","b"),cutoff=2).cost_per_outcome)
    def test_mid(self): self.assertEqual(snapshot(cost,work,("a","b"),cutoff=3).outcomes,300)
    def test_late(self): self.assertEqual(snapshot(cost,work,("a","b"),cutoff=4).cost_per_outcome,Fraction(7))
    def test_missing_cost(self): self.assertEqual(snapshot(cost,work,("a","b"),cutoff=2).missing_cost,("b",))
    def test_missing_outcome(self): self.assertEqual(snapshot(cost,work,("a","b"),cutoff=2).missing_outcomes,("b",))
    def test_order_independent(self): self.assertEqual(select(cost,4),select(reversed(cost),4))
    def test_dedup(self): self.assertEqual(select(cost+cost,4),select(cost,4))
    def test_conflict(self):
        with self.assertRaises(ValueError): select(cost+[Reading("a",1,2,100,True)],4)
    def test_future_conflict_not_visible(self):
        self.assertEqual(select(cost+[Reading("a",1,5,100,True)],4),select(cost,4))
    def test_empty(self):
        with self.assertRaises(ValueError): snapshot(cost,work,(),cutoff=4)
    def test_duplicate_key(self):
        with self.assertRaises(ValueError): snapshot(cost,work,("a","a"),cutoff=4)
    def test_zero_denominator(self):
        self.assertIsNone(snapshot(cost,[Reading("a",1,1,0,True)],("a",),cutoff=4).cost_per_outcome)
    def test_negative_outcomes(self):
        with self.assertRaises(ValueError): snapshot(cost,[Reading("a",1,1,-1,True)],("a",),cutoff=4)
    def test_negative_cost(self):
        self.assertEqual(snapshot([Reading("a",1,1,-50,True)],work,("a",),cutoff=4).cost_per_outcome,Fraction(-1,2))
    def test_correction_invalidates(self):
        self.assertIsNone(snapshot(cost+[Reading("b",3,5,950,False)],work,("a","b"),cutoff=5).cost_per_outcome)
    def test_bad_revision(self):
        with self.assertRaises(ValueError): Reading("a",-1,2,5,True)
