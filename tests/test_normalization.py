# SPDX-License-Identifier: Apache-2.0
import unittest
from civitas.normalization import normalize, HEADERS, SHEET, safe_locator

D="a"*64
def rows(values):
    return [(1,{i:("s",v) for i,v in enumerate(HEADERS)})]+[(j,{i:("s",v) for i,v in enumerate(row)}) for j,row in enumerate(values,2)]
V=["Example","Exemple","short","court","long","longue","Org","Org","https://example.org",""]

class NormalizationTests(unittest.TestCase):
    def test_unknown_fields_and_determinism(self):
        a,report=normalize(SHEET,rows([V]),D)
        self.assertEqual((a,report),normalize(SHEET,rows([V]),D))
        self.assertIsNone(a[0]["programme_id"])
        self.assertIsNone(a[0]["official_application_url"])
        self.assertIsNone(a[0]["jurisdiction"])
        self.assertEqual(a[0]["publication"],"HOLD")
        self.assertEqual(report["current_verified_programmes"],0)
        self.assertEqual(report["missing_organization_url_fr"],1)
    def test_duplicates(self):
        _,r=normalize(SHEET,rows([V,V]),D)
        self.assertEqual(r["unique_candidates"],1)
        self.assertEqual(r["duplicate_normalized_rows"],1)
    def test_header_drift(self):
        r=rows([V]); r[0][1][0]=("s","different")
        with self.assertRaises(ValueError): normalize(SHEET,r,D)
    def test_quarantine(self):
        v=V.copy();v[8]="javascript:example";v[0]=""
        records,r=normalize(SHEET,rows([v]),D)
        self.assertEqual(r["quarantined_candidates"],1)
        self.assertEqual(records[0]["review"],"QUARANTINED")
    def test_url_rejection(self):
        for v in ("ftp://example.org","https://user@example.org","https://example.org/a b","javascript:example"):
            self.assertIsNone(safe_locator(v))
    def test_candidate_identity_not_programme_identity(self):
        a,_=normalize(SHEET,rows([V]),D)
        b,_=normalize(SHEET,rows([V]),"b"*64)
        self.assertEqual(a[0]["candidate_id"],b[0]["candidate_id"])
        self.assertNotEqual(a[0]["source"]["sha256"],b[0]["source"]["sha256"])
