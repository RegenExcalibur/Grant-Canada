# SPDX-License-Identifier: Apache-2.0
import unittest
from civitas.demo_web import Demo
from html.parser import HTMLParser
class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__();self.current=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href","").startswith("https://"):self.current=[a["href"],""]
    def handle_data(self,data):
        if self.current is not None:self.current[1]+=data
    def handle_endtag(self,tag):
        if tag=="a" and self.current is not None:self.links.append(self.current);self.current=None
class JourneyRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=Demo();cls.addClassCleanup(cls.app.close)
    def get(self,q=""):
        r=[]
        b=b"".join(self.app({"REQUEST_METHOD":"GET","PATH_INFO":"/","QUERY_STRING":q},lambda s,h:r.append(s))).decode()
        return r[0],b
    def test_known_link_metadata(self):
        s,b=self.get("utm_source=chatgpt.com");self.assertEqual(s,"200 OK");self.assertIn("No verified current programmes",b);self.assertNotIn("chatgpt.com",b)
    def test_metadata_not_wildcard(self):
        for q in ("utm_source=other","utm_source=chatgpt.com&utm_source=chatgpt.com","utm_source=chatgpt.com&passport=synthetic_probe"):
            s,b=self.get(q);self.assertEqual(s,"400 Bad Request");self.assertNotIn("synthetic_probe",b)
    def test_recovery(self):
        s,b=self.get("passport=synthetic_probe");self.assertEqual(s,"400 Bad Request");self.assertIn('href="/"',b);self.assertIn('href="/?lang=fr"',b)
    def test_language_state(self):
        s,b=self.get("jurisdiction=alberta");self.assertIn("lang=fr&amp;category=all&amp;q=all&amp;jurisdiction=alberta",b)
    def test_assessment_state(self):
        s,b=self.get("category=education&programme=study&scenario=yes");self.assertIn('name="category" value="education"',b);self.assertIn('<option value="yes" selected>',b);self.assertIn("Potentially eligible (fictional)",b)
    def test_distinct_link_names(self):
        p=LinkParser();p.feed(self.get()[1]);self.assertEqual(len(p.links),6);self.assertEqual(len({l[1] for l in p.links}),6)
