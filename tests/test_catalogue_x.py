# SPDX-License-Identifier: Apache-2.0
import unittest
from civitas.catalogue import Record,search
from civitas.demo_web import INDEX,Demo
class CatalogueTests(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(len(INDEX),8)
        self.assertEqual(sum(r.kind=="research" for r in INDEX),5)
        self.assertFalse(any(r.kind=="current_verified" or r.availability!="unknown" for r in INDEX))
    def test_filters(self):
        self.assertEqual([r.id for r in search(INDEX,"en",jurisdiction="alberta")],["alberta-aid","alberta-scholarships"])
        self.assertEqual(search(INDEX,"fr",category="business",jurisdiction="alberta"),())
    def test_current_rejected(self):
        with self.assertRaises(ValueError):Record("x","education","current_verified","federal","x","x",None,None)
    def test_bad_locator(self):
        with self.assertRaises(ValueError):Record("x","education","research","federal","x","x","https://www.canada.ca.evil.test/", "2026-12-12")
    def test_quarantine_not_visible(self):
        r=Record("q","business","quarantined","unknown","x","x",None,None)
        self.assertEqual(search([r],"en"),())
    def test_browser_only_input(self):
        app=Demo()
        try:
            result=[]
            body=b"".join(app({"REQUEST_METHOD":"GET","PATH_INFO":"/","QUERY_STRING":"jurisdiction=alberta"},lambda s,h:result.append((s,dict(h))))).decode()
            self.assertEqual(result[0][0],"200 OK")
            self.assertIn("Alberta scholarships and awards",body)
            self.assertIn('id="local-search" type="search"',body)
            self.assertNotIn('name="local-search"',body)
            self.assertIn("script-src 'self'",result[0][1]["Content-Security-Policy"])
            self.assertNotIn("Example study award",body)
        finally:app.close()
