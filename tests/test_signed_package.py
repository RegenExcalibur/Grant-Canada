# SPDX-License-Identifier: Apache-2.0
import tempfile
import subprocess
import unittest
from pathlib import Path
from copy import deepcopy
from civitas.signed_package import assessed_checklist, fingerprint, key_id, message
from civitas.rules import compile_rule
from test_rules_identity import rule,leaf

class SignedPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.p=Path(cls.tmp.name)
        subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(cls.p/"key.pem")],check=True,capture_output=True,timeout=5)
        cls.pub=subprocess.run(["openssl","pkey","-in",str(cls.p/"key.pem"),"-pubout","-outform","DER"],check=True,capture_output=True,timeout=5).stdout
    def setUp(self):
        self.payload={"rule":rule(leaf()),"requirements":[{"id":"req1","path":"root","kind":"mandatory","source_locator":"fixture-1","documents":["synthetic_enrolment"],"alternatives":[]}],"application_steps":["Synthetic step only"],"official_url":None}
        self.k=key_id(self.pub)
        self.roots={self.k:{"public_der":self.pub,"reviewer":"synthetic_a","role":"synthetic_package_reviewer","revoked":False}}
        self.record={"mode":"synthetic_only","decision":"LAB_APPROVE_PACKAGE","reviewer":"synthetic_a","key_id":self.k,"package_sha256":fingerprint(self.payload),"rule_sha256":compile_rule(self.payload["rule"])["fingerprint"],"source_sha256":"a"*64,"issued":"2026-01-01","expires":"2026-08-01","checkpoint":1}
    def sign(self):
        (self.p/"message").write_bytes(message(self.record))
        return subprocess.run(["openssl","pkeyutl","-sign","-inkey",str(self.p/"key.pem"),"-rawin","-in",str(self.p/"message")],check=True,capture_output=True,timeout=5).stdout
    def assess(self,sig,day="2026-06-01",cp=1):
        return assessed_checklist(self.payload,self.record,sig,self.roots,{},day,cp)
    def denied(self,sig,**kw):
        v=self.assess(sig,**kw);self.assertEqual(v["status"],"HUMAN_REVIEW_REQUIRED");self.assertEqual(v["items"],[]);self.assertEqual(v["steps"],[])
    def test_signed_unknown(self):
        v=self.assess(self.sign());self.assertEqual(v["items"][0]["missing_attribute"],"full_time");self.assertEqual(v["publication"],"HOLD")
    def test_bad_signature(self):
        sig=self.sign();self.denied(bytes([sig[0]^1])+sig[1:])
    def test_step_tamper(self):
        sig=self.sign();self.payload["application_steps"]=["Changed step"];self.denied(sig)
    def test_document_tamper(self):
        sig=self.sign();self.payload["requirements"][0]["documents"]=["synthetic_income"];self.denied(sig)
    def test_path_invalid(self):
        self.payload["requirements"][0]["path"]="root.99"
        with self.assertRaises(ValueError):fingerprint(self.payload)
    def test_revoked(self):
        sig=self.sign();self.roots[self.k]["revoked"]=True;self.denied(sig)
    def test_checkpoint(self):
        self.denied(self.sign(),cp=2)
    def test_expired(self):
        self.denied(self.sign(),day="2026-09-01")
    def test_forged_role(self):
        sig=self.sign();self.roots[self.k]["role"]="other";self.denied(sig)
    def test_source_substitution(self):
        self.record["source_sha256"]="b"*64;self.denied(self.sign())
    def test_unknown_key(self):
        sig=self.sign();self.roots={};self.denied(sig)
    def test_key_type(self):
        with self.assertRaises(ValueError):key_id(b"x"*44)
