# SPDX-License-Identifier: Apache-2.0
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch
from civitas.programme_probe import bounded, main
class ProbeBudgetTests(unittest.TestCase):
    def test_retry_timeout_only(self):
        results=iter([{"status":"FAILED","error_type":"TimeoutError"},{"status":"ACQUIRED_BYTES_ONLY"}])
        calls=[]
        def run(*a,**kw):
            calls.append(kw["timeout"]);return SimpleNamespace(stdout=json.dumps(next(results)))
        self.assertEqual(bounded(run,lambda:0)["status"],"ACQUIRED_BYTES_ONLY")
        self.assertEqual(calls,[23,23])
    def test_no_retry_http(self):
        calls=[]
        def run(*a,**kw):
            calls.append(1);return SimpleNamespace(stdout=json.dumps({"status":"FAILED","error_type":"HTTPError","http_status":429}))
        self.assertEqual(bounded(run,lambda:0)["status"],"FAILED")
        self.assertEqual(len(calls),1)
    def test_child_deadline(self):
        def run(*a,**kw):raise subprocess.TimeoutExpired("probe",23)
        self.assertEqual(len(bounded(run,lambda:0)["attempts"]),2)
    def test_budget(self):
        ticks=iter([0,51])
        self.assertEqual(bounded(None,lambda:next(ticks))["attempts"],[])
    def test_unavailable_receipt_can_be_nonfatal_when_requested(self):
        receipt={"attempts":[{"status":"FAILED","error_type":"TimeoutError"}],"status":"FAILED","publication":"HOLD"}
        output=StringIO()
        with patch("civitas.programme_probe.bounded",return_value=receipt),redirect_stdout(output):
            self.assertEqual(main(["--allow-unavailable"]),0)
        self.assertEqual(json.loads(output.getvalue()),receipt)
    def test_unavailable_receipt_is_fatal_by_default(self):
        receipt={"attempts":[{"status":"FAILED","error_type":"TimeoutError"}],"status":"FAILED","publication":"HOLD"}
        output=StringIO()
        with patch("civitas.programme_probe.bounded",return_value=receipt),redirect_stdout(output):
            self.assertEqual(main([]),1)
        self.assertEqual(json.loads(output.getvalue()),receipt)
