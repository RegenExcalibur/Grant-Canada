# SPDX-License-Identifier: Apache-2.0
import unittest
from civitas.demo_web import Demo,TEXT,catalogue
class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=Demo();cls.addClassCleanup(cls.app.close)
    def get(self,query="",method="GET",path="/"):
        result=[]
        body=b"".join(self.app({"REQUEST_METHOD":method,"PATH_INFO":path,"QUERY_STRING":query},lambda s,h:result.append((s,dict(h))))).decode()
        return result[0][0],result[0][1],body
    def test_home(self):
        s,h,b=self.get();self.assertEqual(s,"200 OK");self.assertIn("No verified current programmes",b);self.assertIn("Historical source research",b)
    def test_bilingual(self):
        self.assertEqual(set(TEXT["en"]),set(TEXT["fr"]))
        b=self.get("lang=fr")[2];self.assertIn('lang="fr"',b);self.assertIn("Aucun programme actuel vérifié",b)
    def test_navigation_semantics(self):
        b=self.get()[2]
        for token in ('href="#main"','<main id="main"','for="category"','for="q"','focus-visible','type="submit"'):
            self.assertIn(token,b)
    def test_filter(self):
        b=self.get("category=education")[2];self.assertIn("Example study award",b);self.assertNotIn("Example business award",b)
    def test_search(self):
        b=self.get("q=business")[2];self.assertIn("Example business award",b);self.assertNotIn("Example study award",b)
    def test_no_match(self):self.assertIn("No matching records",self.get("category=education&q=business")[2])
    def test_unknown(self):self.assertIn("Additional information required",self.get("programme=study&scenario=unknown")[2])
    def test_yes(self):self.assertIn("Potentially eligible (fictional)",self.get("programme=study&scenario=yes")[2])
    def test_no(self):self.assertIn("Criterion appears unmet (fictional)",self.get("programme=business&scenario=no")[2])
    def test_french_result(self):self.assertIn("Information supplémentaire requise",self.get("lang=fr&programme=study&scenario=unknown")[2])
    def test_reject_real(self):
        for q in ("passport=x","q=123","programme=federal&scenario=yes","lang=en&lang=fr","programme=study","scenario=yes","q=%3Cscript%3E","x="+"a"*300):
            s,h,b=self.get(q);self.assertEqual(s,"400 Bad Request");self.assertNotIn("<script>",b)
    def test_post_upload_disabled(self):
        self.assertEqual(self.get(method="POST")[0],"400 Bad Request")
        self.assertEqual(self.get(path="/upload")[0],"400 Bad Request")
    def test_headers(self):
        h=self.get()[1];self.assertEqual(h["Cache-Control"],"no-store");self.assertIn("default-src 'none'",h["Content-Security-Policy"])
    def test_assessment_uses_custody(self):
        self.assertEqual(self.app.assessment("study","unknown")["items"][0]["missing_attribute"],"full_time")
        self.assertFalse(self.app.assessment("study","yes")["official_decision"])
    def test_historical_only(self):
        self.assertEqual(len(catalogue("en","all","all")),4)
        self.assertNotIn("history",self.app.packages)
        self.assertNotIn("federal",self.app.packages)
