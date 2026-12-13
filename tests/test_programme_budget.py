# SPDX-License-Identifier: Apache-2.0
import json
import subprocess
import unittest
from types import SimpleNamespace
from civitas.programme_probe import bounded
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
