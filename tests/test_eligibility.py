# SPDX-License-Identifier: Apache-2.0
import unittest
from itertools import product
from civitas.eligibility import evaluate

class EligibilityTest(unittest.TestCase):
    def test_truth_table(self):
        for a,b,c in product((True,False,None), repeat=3):
            vals=(a,b,c)
            expected=("criterion_unmet" if False in vals else
                      "more_information_required" if None in vals else "potentially_eligible")
            result=evaluate(["a","b","c"],dict(zip(["a","b","c"],vals)))
            self.assertEqual(expected,result["status"])
            self.assertFalse(result["official_decision"])
            self.assertEqual(3,len(result["met"])+len(result["unmet"])+len(result["unknown"]))
    def test_missing(self):
        self.assertEqual(["b"],evaluate(["a","b"],{"a":True})["unknown"])
    def test_empty(self):
        with self.assertRaises(ValueError): evaluate([], {})
    def test_duplicates(self):
        with self.assertRaises(ValueError): evaluate(["a","a"], {})
    def test_coercion(self):
        for v in (0,1,"yes",[],{}):
            with self.subTest(v=v), self.assertRaises(ValueError): evaluate(["a"],{"a":v})
    def test_extra(self):
        with self.assertRaises(ValueError): evaluate(["a"],{"a":True,"b":True})
    def test_invalid_identifier(self):
        for k in ("", " ", 1, []):
            with self.subTest(k=k), self.assertRaises(ValueError): evaluate([k],{})
    def test_invalid_mapping(self):
        with self.assertRaises(ValueError): evaluate(["a"],None)

if __name__ == "__main__":
    unittest.main()
