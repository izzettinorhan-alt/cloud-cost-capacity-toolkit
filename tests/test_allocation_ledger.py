import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import contextlib
import io
import json
from allocation_project import load_case, build_policy, run
from allocation_ledger import Source, Rule, build_entries, reconcile, target_totals, compare_targets


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.data,self.sources,self.controls=load_case("data/allocation_case.json")
        self.rules=build_policy(self.data,"transfer")
        self.entries=build_entries(self.sources,self.rules)
        self.key=("meridian-month","USD")

    def test_original_totals(self):
        self.assertEqual(target_totals(self.entries),{
            (*self.key,"central"):4000,(*self.key,"extract"):19600,
            (*self.key,"search"):29400,(*self.key,"unresolved"):2000})

    def test_reconciliation_passes(self):
        r=reconcile(self.sources,self.entries,self.controls)
        self.assertTrue(r.passed)
        self.assertEqual(r.source_totals,{self.key:55000})

    def test_policy_difference(self):
        other=build_entries(self.sources,build_policy(self.data,"equal"))
        self.assertTrue(reconcile(self.sources,other,self.controls).passed)
        self.assertEqual(compare_targets(self.entries,other),{
            (*self.key,"central"):0,(*self.key,"extract"):900,
            (*self.key,"search"):-900,(*self.key,"unresolved"):0})

    def test_credit_sign(self):
        vals={e.target:e.amount for e in self.entries if e.charge_id=="s6"}
        self.assertEqual(vals,{"extract":-400,"search":-600})

    def test_missing_rule(self):
        rules=dict(self.rules)
        rules.pop(self.sources[0].key)
        with self.assertRaises(ValueError): build_entries(self.sources,rules)

    def test_unknown_rule(self):
        rules=dict(self.rules)
        rules[(*self.key,"unknown")]=next(iter(rules.values()))
        with self.assertRaises(ValueError): build_entries(self.sources,rules)

    def test_duplicate_source(self):
        with self.assertRaises(ValueError):
            build_entries(self.sources+[self.sources[0]],self.rules)

    def test_incomplete_driver(self):
        with self.assertRaises(ValueError):
            Rule("shared","p","e",weights=(("a",1),),driver="usage")

    def test_duplicate_weights(self):
        with self.assertRaises(ValueError):
            Rule("shared","p","e",weights=(("a",1),("a",2)),
                 driver="usage",driver_complete=True)

    def test_extra_driver_on_direct(self):
        with self.assertRaises(ValueError): Rule("direct","p","e",target="a",driver="usage")

    def test_origin_offsetting_error(self):
        result=list(self.entries)
        result[0]=replace(result[0],amount=result[0].amount+200)
        result[1]=replace(result[1],amount=result[1].amount-200)
        r=reconcile(self.sources,result,self.controls)
        self.assertFalse(r.passed)
        self.assertEqual(r.source_totals,r.allocated_totals)
        self.assertEqual(sum("origin mismatch" in x for x in r.issues),2)

    def test_missing_entries(self):
        r=reconcile(self.sources,self.entries[1:],self.controls)
        self.assertFalse(r.passed)
        self.assertTrue(any("missing entries" in x for x in r.issues))

    def test_wrong_currency(self):
        modified=[replace(self.entries[0],currency="EUR"),*self.entries[1:]]
        r=reconcile(self.sources,modified,self.controls)
        self.assertFalse(r.passed)
        self.assertTrue(any("unknown origin" in x for x in r.issues))

    def test_duplicate_entry_even_zero(self):
        duplicate=replace(self.entries[0],amount=0)
        r=reconcile(self.sources,self.entries+[duplicate],self.controls)
        self.assertFalse(r.passed)
        self.assertTrue(any("duplicate origin-target" in x for x in r.issues))

    def test_independent_control_missing(self):
        r=reconcile(self.sources,self.entries,{})
        self.assertFalse(r.passed)
        self.assertTrue(any("missing independent control" in x for x in r.issues))

    def test_independent_control_difference(self):
        r=reconcile(self.sources,self.entries,{self.key:54999})
        self.assertFalse(r.passed)
        self.assertEqual(r.source_totals,r.allocated_totals)

    def test_credit_only_control(self):
        s=[Source("x","USD","refund",-1)]
        entries=build_entries(s,{s[0].key:Rule("direct","p","e",target="a")})
        self.assertTrue(reconcile(s,entries,{("x","USD"):-1}).passed)

    def test_missing_zero_origin_detected(self):
        s=[Source("x","USD","zero",0)]
        self.assertFalse(reconcile(s,[],{("x","USD"):0}).passed)

    def test_empty_scope_rejected(self):
        with self.assertRaises(ValueError): reconcile([],[],{})

    def test_project_pass(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run("data/allocation_case.json"),0)

    def test_project_negative_control(self):
        data=json.loads(Path("data/allocation_case.json").read_text())
        data["controls"][0]["amount"]-=1
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"
            p.write_text(json.dumps(data))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(run(p),1)
            self.assertIn("source-control mismatch",out.getvalue())

    def test_policy_comparison_scope_mismatch(self):
        with self.assertRaises(ValueError):
            compare_targets(self.entries,[replace(e,scope="different") for e in self.entries])

    def test_provenance_on_shared(self):
        for e in self.entries:
            if e.method=="shared":
                self.assertTrue(e.driver and e.evidence_ref and e.policy_ref)
                self.assertEqual(e.total_weight,1000)

    def test_multi_currency_scope(self):
        sources=[Source("a","USD","x",10),Source("a","EUR","x",15)]
        rules={s.key:Rule("direct","p","e",target="one") for s in sources}
        self.assertTrue(reconcile(sources,build_entries(sources,rules),
                         {("a","USD"):10,("a","EUR"):15}).passed)
