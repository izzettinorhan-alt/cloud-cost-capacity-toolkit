import unittest
from decimal import Decimal as D
from elasticity import scale
from resilience import Domain,failure,single_domain_cases,scoped_cost

class ElasticTests(unittest.TestCase):
    def params(self):
        return dict(initial=1,minimum=1,maximum=5,work_per_replica=10,target_fraction=1,lag=1,startup=2,down_hold=2,price_per_slot=".02")
    def run_trace(self,a,**kw):
        return scale(a,**(self.params()|kw))
    def test_conservation(self):
        r=self.run_trace([10,10,40,40,40,10,10,10,10,10])
        self.assertEqual(r.total_arrivals,r.total_served+r.ending_backlog)
        self.assertEqual(r.peak_backlog,90)
    def test_pending_cost_and_lag(self):
        r=self.run_trace([10,40,40,40,40])
        self.assertEqual((r.slots[1].ready,r.slots[1].starting),(1,0))
        self.assertEqual((r.slots[2].ready,r.slots[2].starting,r.slots[2].cost),(1,3,D(".08")))
        self.assertEqual(r.slots[4].ready,4)
    def test_pending_not_duplicate(self):
        r=self.run_trace([40]*6)
        self.assertEqual(r.starts,3)
    def test_fixed(self):
        r=self.run_trace([10,40],initial=4,minimum=4,maximum=4)
        self.assertEqual((r.peak_backlog,r.cost),(0,D(".16")))
    def test_maximum_bound(self):
        r=self.run_trace([100]*6,maximum=2)
        self.assertTrue(all(x.ready+x.starting<=2 for x in r.slots))
    def test_lower_target(self):
        r=self.run_trace([10,10],target_fraction=".5",lag=0)
        self.assertEqual(r.slots[0].starting,1)
    def test_scale_down_hold(self):
        r=self.run_trace([0,0,0],initial=3,lag=0)
        self.assertEqual([x.ready for x in r.slots],[3,1,1])
    def test_backlog_blocks_scale_down(self):
        r=self.run_trace([100,0,0,0],initial=2,minimum=1,maximum=2,lag=0,down_hold=1)
        self.assertEqual([x.ready for x in r.slots],[2,2,2,2])
    def test_negative(self):
        with self.assertRaises(ValueError): self.run_trace([-1])
    def test_bad_bounds(self):
        with self.assertRaises(ValueError): self.run_trace([1],initial=6)
    def test_bad_target(self):
        with self.assertRaises(ValueError): self.run_trace([1],target_fraction=0)
    def test_empty(self):
        with self.assertRaises(ValueError): self.run_trace([])
    def test_bad_lag(self):
        with self.assertRaises(ValueError): self.run_trace([1],lag=-1)
    def test_startup(self):
        with self.assertRaises(ValueError): self.run_trace([1],startup=0)

class ResilienceTests(unittest.TestCase):
    def setUp(self):
        self.ds=(Domain("A",2,2,25,".12"),Domain("B",2,2,25,".12"),Domain("C",0,2,25,".12"))
    def test_normal(self):
        self.assertEqual(failure(self.ds,75).surviving_capacity,100)
    def test_failure(self):
        r=failure(self.ds,75,("A",))
        self.assertEqual((r.surviving_capacity,r.shortfall,r.feasible_in_model),(50,25,False))
    def test_reservation_not_ready(self):
        self.assertEqual(failure(self.ds,75,("A","B")).surviving_capacity,0)
    def test_spread(self):
        ds=self.ds[:2]+(Domain("C",2,2,25,".12"),)
        self.assertTrue(all(r.feasible_in_model for r in single_domain_cases(ds,75)))
        self.assertEqual(scoped_cost(ds,720),scoped_cost(self.ds,720))
    def test_cost(self):
        self.assertEqual(scoped_cost(self.ds,720),D("518.40"))
    def test_reserve_overlap(self):
        self.assertEqual(Domain("A",3,2,25,".12").hourly_cost,D(".36"))
    def test_unknown(self):
        with self.assertRaises(ValueError): failure(self.ds,75,("D",))
    def test_duplicate_failure(self):
        with self.assertRaises(ValueError): failure(self.ds,75,("A","A"))
    def test_duplicate_domain(self):
        with self.assertRaises(ValueError): failure([self.ds[0]]*2,75)
    def test_negative_demand(self):
        with self.assertRaises(ValueError): failure(self.ds,-1)
    def test_negative_count(self):
        with self.assertRaises(ValueError): Domain("A",-1,0,25,".12")
    def test_negative_hours(self):
        with self.assertRaises(ValueError): scoped_cost(self.ds,-1)
    def test_zero_demand(self):
        self.assertTrue(failure(self.ds,0,("A","B","C")).feasible_in_model)
