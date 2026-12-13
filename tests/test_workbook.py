# SPDX-License-Identifier: Apache-2.0
import io
import unittest
import zipfile
from civitas.workbook import inspect_structure, inspect, NS, REL, PKG, col, profile

def fixture(sheet=None, extra=None):
    ns=NS[1:-1]; rel=REL[1:-1]; pkg=PKG[1:-1]
    default=f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Amount</t></is></c></row><row r="2"><c r="A2" t="s"><v>1</v></c><c r="B2"><v>10</v></c></row><row r="3"><c r="A3" t="s"><v>1</v></c><c r="B3"><v>10</v></c></row><row r="4"><c r="A4" t="s"><v>1</v></c><c r="B4"><f>1+1</f><v>2</v></c></row></sheetData></worksheet>'
    entries={"[Content_Types].xml":"<Types/>","xl/workbook.xml":f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Synthetic" r:id="rId1"/></sheets></workbook>',
    "xl/_rels/workbook.xml.rels":f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
    "xl/sharedStrings.xml":f'<sst xmlns="{ns}"><si><t>Title</t></si><si><t>Example</t></si></sst>',
    "xl/worksheets/sheet1.xml":sheet or default}
    entries.update(extra or {})
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        for name,body in entries.items(): z.writestr(name,body)
    return out.getvalue()

class WorkbookTests(unittest.TestCase):
    def test_profile(self):
        p=inspect_structure(fixture())
        self.assertEqual(p["shared_string_count"],2)
        s=p["sheets"][0]
        self.assertEqual(s["headers"],["Title","Amount"])
        self.assertEqual(s["record_rows"],3)
        self.assertEqual(s["duplicate_typed_rows"],1)
        self.assertEqual(s["missing_by_column"],[0,1])
        self.assertEqual(s["cell_types"]["formula"],1)
        self.assertFalse(p["formula_execution"])
    def test_version_pin(self):
        with self.assertRaisesRegex(ValueError,"version changed"): inspect(fixture())
    def test_dtd(self):
        with self.assertRaisesRegex(ValueError,"DTD"): inspect_structure(fixture('<!DOCTYPE x [<!ENTITY a "b">]><x/>'))
    def test_macro(self):
        with self.assertRaisesRegex(ValueError,"active"): inspect_structure(fixture(extra={"xl/vbaProject.bin":b"mock"}))
    def test_external(self):
        with self.assertRaisesRegex(ValueError,"external"): inspect_structure(fixture(extra={"xl/_rels/evil.rels":'<Relationships><Relationship TargetMode="External" Type="other"/></Relationships>'}))
    def test_coordinates(self):
        self.assertEqual(col("AA4"),(26,4))
        for ref in ("A0","A-1","ZZZ1","a1"):
            with self.assertRaises(ValueError): col(ref)
    def test_missing_shared_string(self):
        with self.assertRaisesRegex(ValueError,"shared string"): inspect_structure(fixture(f'<worksheet xmlns="{NS[1:-1]}"><sheetData><row r="1"><c r="A1" t="s"><v>99</v></c></row></sheetData></worksheet>'))
    def test_empty_profile(self):
        self.assertEqual(profile([])["record_rows"],0)
