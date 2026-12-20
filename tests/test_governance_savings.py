import unittest
from dataclasses import replace
from governance import Policy,Change,ExceptionGrant,evaluate
from savings import bridge,Claim,total_disjoint
from governance_lab import policy,change,grant,case

class Governance(unittest.TestCase):
    def check(self,*,p=policy,c=change,g=(grant,),now=3):
        return evaluate(p,c,g,now=now)
    def test_ordinary(self): self.assertEqual(self.check(c=replace(change,projected_minor=10000)).status,"ALLOW")
    def test_cap(self): self.assertEqual(self.check(g=()).status,"DENY")
    def test_before(self): self.assertEqual(self.check(now=1).status,"DENY")
    def test_start(self): self.assertEqual(self.check(now=2).status,"ALLOW_EXCEPTION")
    def test_end(self): self.assertEqual(self.check(now=5).status,"DENY")
    def test_scope(self): self.assertEqual(self.check(c=replace(change,scope="test")).status,"DENY")
    def test_version(self): self.assertEqual(self.check(p=replace(policy,version="p2")).status,"DENY")
    def test_key(self): self.assertEqual(self.check(c=replace(change,key="c8")).status,"DENY")
    def test_ceiling(self): self.assertEqual(self.check(c=replace(change,projected_minor=15001)).status,"DENY")
    def test_approver(self): self.assertEqual(self.check(g=(replace(grant,approver="else"),)).status,"DENY")
    def test_self_approval(self): self.assertEqual(self.check(p=replace(policy,approvers=("search",)),g=(replace(grant,approver="search"),)).status,"DENY")
    def test_owner(self): self.assertEqual(self.check(c=replace(change,owner="unknown")).reasons,("unknown-owner",))
    def test_evidence(self): self.assertEqual(self.check(c=replace(change,evidence_ok=False)).status,"DENY")
    def test_ambiguous(self): self.assertEqual(self.check(g=(grant,replace(grant,key="e2"))).reasons,("cost-cap","ambiguous-exception"))
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.check(g=(grant,grant))
    def test_bad_interval(self):
        with self.assertRaises(ValueError): replace(grant,end=2)
    def test_bad_cost(self):
        with self.assertRaises(ValueError): replace(change,projected_minor=-1)

class SavingsTests(unittest.TestCase):
    def test_bridge(self):
        r=bridge(**case)
        self.assertEqual((r.prior_cost,r.modeled_baseline,r.actual_recurring,r.transition,r.volume_effect,r.observed_change,r.gross_difference,r.net_difference,r.eligible_difference),(10000,14000,11000,1000,4000,2000,3000,2000,2000))
    def test_identity(self):
        r=bridge(**case); self.assertEqual(r.observed_change,r.volume_effect-r.net_difference)
    def test_gate(self):
        for k in ("complete","quality_ok","scope_ok"):
            with self.subTest(k=k): self.assertIsNone(bridge(**(case|{k:False})).eligible_difference)
    def test_negative(self): self.assertEqual(bridge(**(case|{"transition":4000})).eligible_difference,-1000)
    def test_zero(self): self.assertEqual(bridge(**(case|{"transition":3000})).eligible_difference,0)
    def test_no_volume_change(self): self.assertEqual(bridge(**(case|{"post_units":1000})).volume_effect,0)
    def test_invalid(self):
        with self.assertRaises(ValueError): bridge(**(case|{"old_rate":-1}))
    def test_invalid_flag(self):
        with self.assertRaises(ValueError): bridge(**(case|{"complete":1}))
    def test_adjacent(self): self.assertEqual(total_disjoint([Claim("a","p",0,1,2000),Claim("b","p",1,2,-300)]),1700)
    def test_overlap(self):
        with self.assertRaises(ValueError): total_disjoint([Claim("a","p",0,2,2),Claim("b","p",1,3,3)])
    def test_duplicate(self):
        with self.assertRaises(ValueError): total_disjoint([Claim("a","p",0,1,2),Claim("a","q",0,1,3)])
    def test_separate_pool(self): self.assertEqual(total_disjoint([Claim("a","p",0,1,2),Claim("b","q",0,1,3)]),5)
    def test_order(self): self.assertEqual(total_disjoint([Claim("b","p",1,2,-5),Claim("a","p",0,1,20)]),15)
