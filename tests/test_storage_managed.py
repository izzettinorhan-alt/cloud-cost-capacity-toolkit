import unittest
from decimal import Decimal as D
from storage_cost import Segment,Transfer,storage_cost
from managed_cost import invocation_cost,fleet_cost,linear_crossover

class StorageTests(unittest.TestCase):
    def test_hot(self):
        s=Segment("hot",1000,30,0,".001",operations=40000,operation_rate=".00001")
        r=storage_cost([s],[Transfer("store","consumer",200,".03")])
        self.assertEqual((r.residence_cost,r.operation_cost,r.transfer_cost,r.total),(30,D(".4"),6,D("36.4")))
    def test_tier(self):
        s=Segment("hot",1000,10,0,".001",operations=40000,operation_rate=".00001")
        t=Segment("cold",1000,20,30,".0004",400,".012",100000,".00001")
        r=storage_cost([s,t],[Transfer("store","consumer",200,".03")])
        self.assertEqual((r.residence_cost,r.minimum_duration_extra,r.retrieval_cost,r.operation_cost,r.total),(18,4,D("4.8"),D("1.4"),D("34.2")))
    def test_long_residence(self):
        self.assertEqual(storage_cost([Segment("x",10,30,10,1)]).minimum_duration_extra,0)
    def test_multiple_edges(self):
        r=storage_cost([Segment("x",1,1,0,0)],[Transfer("a","b",10,".1"),Transfer("b","c",5,".2")])
        self.assertEqual(r.transfer_cost,2)
    def test_negative(self):
        with self.assertRaises(ValueError): Segment("x",1,1,0,-1)
    def test_zero_size(self):
        with self.assertRaises(ValueError): Segment("x",0,1,0,1)
    def test_zero_residence(self):
        with self.assertRaises(ValueError): Segment("x",1,0,0,1)
    def test_empty(self):
        with self.assertRaises(ValueError): storage_cost([])
    def test_transfer_negative(self):
        with self.assertRaises(ValueError): Transfer("a","b",-1,1)
    def test_transfer_boundary(self):
        with self.assertRaises(ValueError): Transfer("a","",1,1)
    def test_retrieval_repeat(self):
        self.assertEqual(storage_cost([Segment("x",1,1,0,0,10,".2")]).retrieval_cost,2)

class ManagedTests(unittest.TestCase):
    def invoke(self,**kw):
        return invocation_cost(**(dict(outcomes=1000000,attempts_per_outcome="1.25",duration_seconds=".4",
                                       quantum_seconds=".1",memory_gb=1,per_request=".000002",per_gb_second=".00002")|kw))
    def fleet(self,n,**kw):
        return fleet_cost(**(dict(outcomes=n,block_capacity=3000000,block_cost=20,per_outcome=".0000025",minimum_blocks=1)|kw))
    def test_cost(self):
        r=self.invoke()
        self.assertEqual((r.attempts,r.gb_seconds,r.requests_cost,r.duration_cost,r.total),(1250000,500000,D("2.5"),10,D("12.5")))
    def test_round_up(self):
        self.assertEqual(self.invoke(duration_seconds=".41").billed_seconds_per_attempt,D(".5"))
    def test_zero(self):
        self.assertEqual(self.invoke(outcomes=0,fixed=4).total,4)
    def test_bad_ratio(self):
        with self.assertRaises(ValueError): self.invoke(attempts_per_outcome=".5")
    def test_bad_quantum(self):
        with self.assertRaises(ValueError): self.invoke(quantum_seconds=0)
    def test_bad_price(self):
        with self.assertRaises(ValueError): self.invoke(per_request=-1)
    def test_bad_memory(self):
        with self.assertRaises(ValueError): self.invoke(memory_gb=0)
    def test_fleet_step(self):
        self.assertEqual((self.fleet(3000000).total,self.fleet(4000000).total),(D("27.5"),50))
    def test_fleet_zero(self):
        self.assertEqual(self.fleet(0).total,20)
        self.assertEqual(self.fleet(0,minimum_blocks=0).total,0)
    def test_bad_capacity(self):
        with self.assertRaises(ValueError): self.fleet(1,block_capacity=0)
    def test_bad_minimum(self):
        with self.assertRaises(ValueError): self.fleet(1,minimum_blocks=-1)
    def test_crossover(self):
        self.assertEqual(linear_crossover(0,".0000125",20,".0000025"),2000000)
    def test_parallel(self):
        self.assertIsNone(linear_crossover(1,2,2,2))
    def test_negative_crossover(self):
        self.assertIsNone(linear_crossover(2,2,1,1))
    def test_negative_cost(self):
        with self.assertRaises(ValueError): linear_crossover(-1,1,2,2)
