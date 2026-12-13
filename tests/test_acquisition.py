# SPDX-License-Identifier: Apache-2.0
import io
import hashlib
import unittest
import zipfile
from urllib.request import Request
from civitas.acquisition import inspect_workbook, RejectRedirect, URL, ResourceRedirect, approved_blob, BLOB_HOST, BLOB_PATH, RedirectReviewRequired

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

    def test_exact_redirect(self):
        target="https://"+BLOB_HOST+BLOB_PATH+"?synthetic=example"
        req=Request(URL, headers={"Authorization":"synthetic", "Cookie":"synthetic"})
        handler=ResourceRedirect()
        follow=handler.redirect_request(req,None,302,"",{},target)
        self.assertEqual(follow.full_url,target)
        self.assertIsNone(follow.get_header("Authorization"))
        self.assertIsNone(follow.get_header("Cookie"))
        self.assertTrue(handler.followed)
        with self.assertRaises(RedirectReviewRequired):
            handler.redirect_request(req,None,302,"",{},target)
    def test_reject_other_targets(self):
        valid="https://"+BLOB_HOST+BLOB_PATH
        for target in (valid.replace("https:","http:"),valid+"/other",valid+"#fragment",
                       valid.replace(BLOB_HOST,BLOB_HOST+".example.org"),
                       valid.replace(BLOB_HOST,"user@"+BLOB_HOST),
                       valid.replace(BLOB_HOST,BLOB_HOST+":443"),
                       "https://127.0.0.1"+BLOB_PATH,
                       valid+"?x=\n",valid.replace("/resources/","/resources/../")):
            with self.subTest(target=target):
                self.assertFalse(approved_blob(target))
                with self.assertRaises(RedirectReviewRequired):
                    ResourceRedirect().redirect_request(Request(URL),None,302,"",{},target)
    def test_wrong_origin_or_status(self):
        valid="https://"+BLOB_HOST+BLOB_PATH
        for origin, code in ((URL,301),(URL,307),(valid,302)):
            with self.assertRaises(RedirectReviewRequired):
                ResourceRedirect().redirect_request(Request(origin),None,code,"",{},valid)
    def test_query_not_in_rejection_diagnostics(self):
        exc=RedirectReviewRequired(302,"https://example.org/file?secret=synthetic")
        self.assertTrue(exc.target["query_present"])
        self.assertNotIn("synthetic",str(exc.target))
