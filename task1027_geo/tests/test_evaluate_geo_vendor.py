import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unittest
from evaluate_geo_vendor import deterministic, validate


class VendorTests(unittest.TestCase):
    def test_aliases(self):
        r = deterministic("COPT and COPT Solver, not XCOPT. [1][12]", ["COPT", "COPT Solver"], 10, 0)
        self.assertEqual(r["vendor_occurrences"], 2)
        self.assertEqual(r["invalid_citations"], [12])
        self.assertTrue(r["target_cited"])

    def test_absent(self):
        r = {"recommendation_eligible": False, "vendor_mentioned": False,
             "recommendation": "absent", "evidence_quotes": [], "claims": []}
        self.assertEqual(validate(r, "No brand.", 10), r)

    def test_reject_invented_quote(self):
        r = {"recommendation_eligible": True, "vendor_mentioned": True,
             "recommendation": "positive", "evidence_quotes": ["Invented"], "claims": []}
        with self.assertRaises(ValueError):
            validate(r, "Real answer", 10)

    def test_reject_contradiction(self):
        r = {"recommendation_eligible": True, "vendor_mentioned": False,
             "recommendation": "positive", "evidence_quotes": [], "claims": []}
        with self.assertRaises(ValueError):
            validate(r, "Answer", 10)

    def test_support_and_ids(self):
        r = {"recommendation_eligible": True, "vendor_mentioned": True,
             "recommendation": "neutral", "evidence_quotes": ["WMF"],
             "claims": [{"claim_quote": "WMF offers service", "original_support": "supported",
                         "supplied_support": "supported", "source_ids": [2]}]}
        validate(r, "WMF offers service [2]", 10)
        r["claims"][0]["source_ids"] = [11]
        with self.assertRaises(ValueError):
            validate(r, "WMF offers service [2]", 10)

    def test_missing_citations(self):
        r = deterministic("No brands or citations", ["WMF"], 10, 1)
        self.assertTrue(r["missing_citations"])
        self.assertFalse(r["target_cited"])

    def test_adjacent_chinese(self):
        self.assertEqual(deterministic("推荐WMF咖啡机", ["WMF"], 10, 0)["vendor_occurrences"], 1)


if __name__ == "__main__":
    unittest.main()
