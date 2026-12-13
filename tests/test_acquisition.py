# SPDX-License-Identifier: Apache-2.0
import io
import hashlib
import unittest
import zipfile
from civitas.acquisition import inspect_workbook, RejectRedirect, URL

def archive(names):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        for name in names: z.writestr(name,"synthetic")
    return out.getvalue()

class AcquisitionTests(unittest.TestCase):
    def test_valid_container_digest(self):
        raw=archive(["[Content_Types].xml","xl/workbook.xml"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), inspect_workbook(raw))
    def test_wrong_container(self):
        with self.assertRaises(ValueError): inspect_workbook(archive(["readme.txt"]))
    def test_traversal(self):
        with self.assertRaises(ValueError): inspect_workbook(archive(["[Content_Types].xml","xl/workbook.xml","../bad"]))
    def test_empty(self):
        with self.assertRaises(ValueError): inspect_workbook(b"")
    def test_redirect_rejected(self):
        with self.assertRaises(ValueError): RejectRedirect().redirect_request(None,None,302,"",{},URL)
    def test_nonzip(self):
        with self.assertRaises(zipfile.BadZipFile): inspect_workbook(b"not xlsx")
