# SPDX-License-Identifier: Apache-2.0
import unittest
import tempfile
import subprocess
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from copy import deepcopy
from civitas.custody import Custody,ZERO,identity_message
from civitas.signed_package import key_id,message,fingerprint
from civitas.rules import compile_rule
from test_rules_identity import rule,leaf,fixture
DAY="2026-06-01"
class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.p=Path(self.t.name);self.path=self.p/"db"
        subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(self.p/"key")],check=True,capture_output=True,timeout=5)
        self.pub=subprocess.run(["openssl","pkey","-in",str(self.p/"key"),"-pubout","-outform","DER"],check=True,capture_output=True,timeout=5).stdout
        self.k=key_id(self.pub); self.c=Custody(self.path,b"x"*32)
        self.a=self.c.enroll((0,ZERO),"synthetic_reviewer",self.pub,"synthetic_package_reviewer")
        self.pkt={"rule":rule(leaf()),"requirements":[{"id":"req1","path":"root","kind":"mandatory","source_locator":"fixture-1","documents":["synthetic_enrolment"],"alternatives":[]}],"application_steps":["Synthetic step"],"official_url":None}
        self.r={"mode":"synthetic_only","decision":"LAB_APPROVE_PACKAGE","reviewer":"synthetic_reviewer","key_id":self.k,"package_sha256":fingerprint(self.pkt),"rule_sha256":compile_rule(self.pkt["rule"])["fingerprint"],"source_sha256":"a"*64,"issued":"2026-01-01","expires":"2026-08-01","checkpoint":self.a[0]}
    def sign(self,data):
        (self.p/"msg").write_bytes(data)
        return subprocess.run(["openssl","pkeyutl","-sign","-inkey",str(self.p/"key"),"-rawin","-in",str(self.p/"msg")],check=True,capture_output=True,timeout=5).stdout
    def register(self):
        return self.c.register(self.a,self.pkt,self.r,self.sign(message(self.r)),DAY)
    def test_persistent(self):
        a=self.register();c=Custody(self.path,b"x"*32)
        self.assertEqual(c.assess(a,self.pkt,{},DAY)["items"][0]["missing_attribute"],"full_time")
    def test_forged(self):
        with self.assertRaises(ValueError):self.c.register(self.a,self.pkt,self.r,b"x"*64,DAY)
    def test_conflict(self):
        a=self.register();self.r["checkpoint"]=a[0]
        with self.assertRaises(ValueError):self.c.register(a,self.pkt,self.r,self.sign(message(self.r)),DAY)
    def test_concurrent(self):
        sig=self.sign(message(self.r))
        def attempt(_):
            try:self.c.register(self.a,self.pkt,self.r,sig,DAY);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as ex:self.assertEqual(sum(ex.map(attempt,range(2))),1)
    def test_rollback_anchor(self):
        a=self.register()
        with sqlite3.connect(self.path) as c:c.execute("DELETE FROM events WHERE seq=2")
        with self.assertRaises(ValueError):self.c.assess(a,self.pkt,{},DAY)
    def test_tamper_chain(self):
        a=self.register()
        with sqlite3.connect(self.path) as c:c.execute("UPDATE events SET mac=? WHERE seq=1",("a"*64,))
        with self.assertRaises(ValueError):self.c.assess(a,self.pkt,{},DAY)
    def test_interrupted_transaction(self):
        def abort(c,s,a):
            self.c.append(c,s,a,"revoke",{"key_id":self.k})
            raise RuntimeError("simulated interruption")
        with self.assertRaises(RuntimeError):self.c.transaction(self.a,abort)
        self.assertEqual(self.register()[0],2)
    def test_revoked_review(self):
        a=self.register();a=self.c.revoke(a,self.k)
        self.assertEqual(self.c.assess(a,self.pkt,{},DAY)["status"],"HUMAN_REVIEW_REQUIRED")
    def test_changed_package(self):
        a=self.register();self.pkt["application_steps"]=["Other"]
        self.assertEqual(self.c.assess(a,self.pkt,{},DAY)["steps"],[])
    def test_source_substitution(self):
        sig=self.sign(message(self.r));self.r["source_sha256"]="b"*64
        with self.assertRaises(ValueError):self.c.register(self.a,self.pkt,self.r,sig,DAY)
    def identity(self):
        self.c=Custody(self.p/"identity-db",b"z"*32)
        a=self.c.enroll((0,ZERO),"synthetic_issuer",self.pub,"synthetic_identity_issuer")
        att,req,grant=fixture()
        rec={"mode":"synthetic_only","key_id":self.k,"issuer":"synthetic_issuer","attestation_id":"synthetic_att1","subject":"synthetic_subject","audience":"synthetic_app","programme":"synthetic_programme","attestation":att}
        return a,rec,req,grant,self.sign(identity_message(rec))
    def consume(self,a,r,q,g,s,subject="synthetic_subject",audience="synthetic_app",day=DAY):
        return self.c.consume(a,r,s,q,g,subject,audience,day)
    def test_identity_single_use(self):
        a,r,q,g,s=self.identity();out=self.consume(a,r,q,g,s)
        self.assertEqual(out["result"]["attributes"],{"identity":"synthetic:identity"})
        with self.assertRaises(ValueError):self.consume(out["anchor"],r,q,g,s)
    def test_identity_audience(self):
        a,r,q,g,s=self.identity()
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s,audience="synthetic_other")
    def test_identity_subject(self):
        a,r,q,g,s=self.identity()
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s,subject="synthetic_other")
    def test_identity_cross_programme(self):
        a,r,q,g,s=self.identity();q["programme"]="synthetic_other"
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s)
    def test_identity_altered(self):
        a,r,q,g,s=self.identity();r["attestation"]["consent"]=False
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s)
    def test_identity_revoked(self):
        a,r,q,g,s=self.identity();a=self.c.revoke_attestation(a,self.k,r["attestation_id"])
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s)
    def test_identity_expired(self):
        a,r,q,g,s=self.identity()
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s,day="2027-01-01")
    def test_identity_issuer_revoked(self):
        a,r,q,g,s=self.identity();a=self.c.revoke(a,self.k)
        with self.assertRaises(ValueError):self.consume(a,r,q,g,s)
    def test_identity_domain_separation(self):
        a,r,q,g,s=self.identity()
        with self.assertRaises(ValueError):self.consume(a,r,q,g,self.sign(message(r)))
    def test_identity_concurrent(self):
        a,r,q,g,s=self.identity()
        def attempt(_):
            try:self.consume(a,r,q,g,s);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as ex:self.assertEqual(sum(ex.map(attempt,range(2))),1)
