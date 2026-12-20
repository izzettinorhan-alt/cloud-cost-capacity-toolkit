import unittest
from kube_cost import NodeCost,Workload,allocate_node
from placement import Node,Pod,place

class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.n=NodeCost(4000,8192,80,40,10)
        self.w=[Workload("search","search",1000,1500,2048,1024),
                Workload("extract","extract",1000,500,2048,3072),
                Workload("system","shared",500,250,1024,512)]
    def test_max(self):
        r=allocate_node(self.n,self.w)
        self.assertEqual(r.workload_minor,{"search":40,"extract":35,"system":15})
        self.assertEqual((r.idle_cpu_minor,r.idle_memory_minor,r.overhead_minor,r.source_minor),(20,10,10,130))
    def test_request(self):
        r=allocate_node(self.n,self.w,basis="request")
        self.assertEqual(r.workload_minor,{"search":30,"extract":30,"system":15})
        self.assertEqual((r.idle_cpu_minor,r.idle_memory_minor),(30,15))
    def test_empty(self):
        r=allocate_node(self.n,[])
        self.assertEqual((r.idle_cpu_minor,r.idle_memory_minor),(80,40))
    def test_aggregate(self):
        r=allocate_node(self.n,[Workload(w.key,"same",w.cpu_request,w.cpu_use,w.memory_request,w.memory_use) for w in self.w])
        self.assertEqual(r.owner_minor,{"same":90})
    def test_reject_over(self):
        with self.assertRaises(ValueError): allocate_node(self.n,self.w+[Workload("x","x",1500,0,0,0)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): allocate_node(self.n,[self.w[0]]*2)
    def test_negative(self):
        with self.assertRaises(ValueError): Workload("a","b",-1,0,0,0)
    def test_reserved(self):
        with self.assertRaises(ValueError): Workload("__idle__","b",0,0,0,0)
    def test_invalid_basis(self):
        with self.assertRaises(ValueError): allocate_node(self.n,self.w,basis="other")
    def test_minor_rounding(self):
        r=allocate_node(NodeCost(3,3,1,1,1),[Workload("a","a",1,1,1,1),Workload("b","b",1,1,1,1)])
        self.assertEqual(sum(r.workload_minor.values())+r.idle_cpu_minor+r.idle_memory_minor+r.overhead_minor,3)
    def test_bad_capacity(self):
        with self.assertRaises(ValueError): NodeCost(0,1,1,1,1)
    def test_negative_pool(self):
        with self.assertRaises(ValueError): NodeCost(1,1,-1,1,1)

class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.ns=[Node("n1","A",4000,8192,100),Node("n2","B",4000,8192,100),Node("n3","C",4000,8192,100)]
        self.ps=[Pod("a",2000,2048),Pod("b",2000,2048),Pod("c",2000,6144),Pod("d",2000,6144)]
    def test_first_fit(self):
        r=place(self.ns,self.ps)
        self.assertEqual((len(r.occupied),r.pending,r.occupied_cost_minor,r.supplied_cost_minor),(3,(),300,300))
    def test_dominant(self):
        r=place(self.ns,self.ps,order="dominant")
        self.assertEqual((len(r.occupied),r.pending,r.occupied_cost_minor,r.supplied_cost_minor),(2,(),200,300))
    def test_fragmentation(self):
        r=place(self.ns[:2],self.ps)
        self.assertEqual(r.pending,("d",))
    def test_zone(self):
        r=place(self.ns,[Pod("x",1,1,("B",))])
        self.assertEqual(r.assignments,{"x":"n2"})
    def test_no_zone_match(self):
        self.assertEqual(place(self.ns,[Pod("x",1,1,("D",))]).pending,("x",))
    def test_memory_constraint(self):
        self.assertEqual(place(self.ns,[Pod("x",1,8193)]).pending,("x",))
    def test_cpu_constraint(self):
        self.assertEqual(place(self.ns,[Pod("x",4001,1)]).pending,("x",))
    def test_no_pods(self):
        self.assertEqual(place(self.ns,[]).occupied_cost_minor,0)
    def test_node_duplicate(self):
        with self.assertRaises(ValueError): place([self.ns[0]]*2,self.ps)
    def test_pod_duplicate(self):
        with self.assertRaises(ValueError): place(self.ns,[self.ps[0]]*2)
    def test_bad_order(self):
        with self.assertRaises(ValueError): place(self.ns,self.ps,order="unknown")
    def test_bad_pod(self):
        with self.assertRaises(ValueError): Pod("a",0,0)
    def test_negative_request(self):
        with self.assertRaises(ValueError): Pod("a",-1,0)
    def test_bad_capacity(self):
        with self.assertRaises(ValueError): Node("a","A",1,0,1)
