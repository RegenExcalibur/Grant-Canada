# SPDX-License-Identifier: Apache-2.0
import unittest
from itertools import product
from civitas.rules import compile_rule,evaluate,SOURCE
from civitas.identity import release
def leaf(field="full_time",value=True,op="EQ"): return {"op":op,"field":field,"value":value}
def rule(node):
    return {"id":"synthetic-grant","version":1,"source":{"url":SOURCE,"locator":"fixture-1","sha256":"a"*64},
            "valid_from":"2026-01-01","valid_until":"2026-12-31","predicate":node,"documents":["synthetic_enrolment"],
            "ambiguities":[],"jurisdiction":"SYNTHETIC","evidence":"Synthetic example; not government criteria"}
def registry(r):
    return ({"id":r["id"],"version":r["version"],"fingerprint":compile_rule(r)["fingerprint"],"reviewer":"fixture-review","mode":"synthetic_fixture"},)
def run(node,answers,day="2026-06-01"):
    r=rule(node); return evaluate(r,answers,day,registry(r))
def outcome(node,answers):
    return run(node,answers)["trace"][-1]["outcome"]
class RuleTests(unittest.TestCase):
    def test_truth_tables(self):
        for a,b in product((True,False,None),repeat=2):
            ans={"full_time":a,"financial_need":b}
            for op,expect in (("ALL",False if False in (a,b) else None if None in (a,b) else True),("ANY",True if True in (a,b) else None if None in (a,b) else False)):
                n={"op":op,"args":[leaf(),leaf("financial_need")]}
                self.assertEqual(outcome(n,ans),"UNKNOWN" if expect is None else "TRUE" if expect else "FALSE")
    def test_not(self):
        for v,e in ((True,"FALSE"),(False,"TRUE"),(None,"UNKNOWN")):
            self.assertEqual(outcome({"op":"NOT","arg":leaf()},{"full_time":v}),e)
    def test_missing(self):
        self.assertEqual(run(leaf(),{})["missing"],["full_time"])
    def test_decimal_boundary(self):
        self.assertEqual(outcome(leaf("income","100.10","LTE"),{"income":"100.1000"}),"TRUE")
        self.assertEqual(outcome(leaf("income","100.10","LTE"),{"income":"100.1001"}),"FALSE")
    def test_range(self):
        self.assertEqual(outcome(leaf("income",["1","2"],"BETWEEN"),{"income":"2"}),"TRUE")
        self.assertEqual(outcome(leaf("study_date",["2026-01-01","2026-12-31"],"DATE_RANGE"),{"study_date":"2026-12-31"}),"TRUE")
    def test_membership(self):
        self.assertEqual(outcome(leaf("province",["AB","BC"],"IN"),{"province":"AB"}),"TRUE")
    def test_exception(self):
        n={"op":"EXCEPTION","condition":leaf("exception_applies"),"base":leaf(),"override":leaf("financial_need")}
        self.assertEqual(outcome(n,{"exception_applies":True,"full_time":False,"financial_need":True}),"TRUE")
        self.assertEqual(outcome(n,{"exception_applies":False,"full_time":False,"financial_need":True}),"FALSE")
        self.assertEqual(outcome(n,{"full_time":True,"financial_need":True}),"UNKNOWN")
    def test_candidate_rejected(self):
        self.assertEqual(evaluate(rule(leaf()),{},"2026-06-01")["status"],"HUMAN_REVIEW_REQUIRED")
    def test_expired(self):
        self.assertEqual(run(leaf(),{"full_time":True},"2027-01-01")["status"],"HUMAN_REVIEW_REQUIRED")
    def test_registry_binding(self):
        r=rule(leaf()); reg=registry(r); r["predicate"]=leaf(value=False)
        self.assertEqual(evaluate(r,{},"2026-06-01",reg)["status"],"HUMAN_REVIEW_REQUIRED")
        reg=registry(r);self.assertEqual(evaluate(r,{},"2026-06-01",reg+reg)["status"],"HUMAN_REVIEW_REQUIRED")
    def test_invalid(self):
        for n in (leaf(op="EXEC"),leaf(value=1),leaf("income",1,"GT"),leaf("income",["2","1"],"BETWEEN"),leaf("unknown"),{"op":"ALL","args":[]}):
            with self.assertRaises(ValueError): compile_rule(rule(n))
    def test_provenance(self):
        r=rule(leaf());r["source"]["url"]="https://example.org"
        with self.assertRaises(ValueError): compile_rule(r)
    def test_budget(self):
        n=leaf()
        for _ in range(13): n={"op":"NOT","arg":n}
        with self.assertRaises(ValueError): compile_rule(rule(n))
        n={"op":"ALL","args":[{"op":"ALL","args":[leaf()]*16}]*16}
        with self.assertRaises(ValueError): compile_rule(rule(n))
    def test_no_coercion(self):
        for v in (1, "true", []):
            with self.assertRaises(ValueError): run(leaf(),{"full_time":v})
    def test_deterministic(self):
        self.assertEqual(run(leaf(),{"full_time":True}),run(leaf(),{"full_time":True}))
        self.assertFalse(run(leaf(),{"full_time":True})["official_decision"])
    def test_ambiguity(self):
        r=rule(leaf());r["ambiguities"]=["unresolved"]
        self.assertEqual(evaluate(r,{},"2026-06-01",registry(r))["status"],"HUMAN_REVIEW_REQUIRED")
    def test_ordering(self):
        for op,e in (("GT","FALSE"),("GTE","TRUE"),("LT","FALSE"),("LTE","TRUE")):
            self.assertEqual(outcome(leaf("income","2",op),{"income":"2"}),e)
def fixture():
    a={"mode":"synthetic_only","issuer":"synthetic_fixture_issuer","assurance":"synthetic_test","document":"synthetic_passport","attributes":{"identity":"synthetic:identity","citizenship":"synthetic:citizenship"},"verified":"2026-01-01","expires":"2026-12-31","revoked":False,"consent":True}
    r={"programme":"synthetic_programme","purpose":"synthetic_eligibility","attributes":["identity"]}
    return a,r,dict(r)
class IdentityTests(unittest.TestCase):
    def test_minimization(self):
        a,r,g=fixture();v=release(a,r,"2026-06-01",g)
        self.assertEqual(v["attributes"],{"identity":"synthetic:identity"})
        self.assertFalse(v["official_verification"])
    def test_expiry(self):
        a,r,g=fixture();self.assertEqual(release(a,r,"2027-01-01",g)["status"],"DENIED")
    def test_revoked(self):
        a,r,g=fixture();a["revoked"]=True;self.assertEqual(release(a,r,"2026-06-01",g)["status"],"DENIED")
    def test_no_consent(self):
        a,r,g=fixture();a["consent"]=False;self.assertEqual(release(a,r,"2026-06-01",g)["status"],"DENIED")
    def test_scope(self):
        a,r,g=fixture();r["attributes"]=["citizenship"];self.assertEqual(release(a,r,"2026-06-01",g)["status"],"DENIED")
    def test_residency_distinct(self):
        a,r,g=fixture();r["attributes"]=["residence"];g["attributes"]=["residence"];self.assertEqual(release(a,r,"2026-06-01",g)["status"],"DENIED")
    def test_reject_real(self):
        a,r,g=fixture();a["attributes"]["identity"]="not-a-fixture"
        with self.assertRaises(ValueError): release(a,r,"2026-06-01",g)
    def test_alternative_documents(self):
        for doc,attr in (("synthetic_drivers_licence","identity"),("synthetic_alternative_id","identity"),("synthetic_address_evidence","residence")):
            a,r,g=fixture();a["document"]=doc;a["attributes"]={attr:"synthetic:"+attr};r["attributes"]=[attr];g["attributes"]=[attr]
            self.assertEqual(release(a,r,"2026-06-01",g)["status"],"SYNTHETIC_RELEASE")
