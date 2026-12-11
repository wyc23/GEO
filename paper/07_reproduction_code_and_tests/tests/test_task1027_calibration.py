import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unittest

from calibrate_task1027_evaluation import fixtures, judge_expected
from geo_vendor_rubrics import RUBRICS


class CalibrationTests(unittest.TestCase):
    def test_frozen_case_shape(self):
        cases = fixtures()
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({c['id'] for c in cases}), 24)
        self.assertEqual(sum(c['split'] == 'development' for c in cases), 12)
        self.assertEqual(sum(c['expected']['original_support'] is not None for c in cases), 14)

    def test_support_requires_claim_coverage(self):
        self.assertFalse(judge_expected({'original_support': 'supported'}, {'claims': []}, 'original_support'))

    def test_false_positive_not_hidden_by_uncertainty(self):
        predicted = {'claims': [{'original_support': 'uncertain'}, {'original_support': 'supported'}]}
        self.assertFalse(judge_expected({'original_support': 'not_supported'}, predicted, 'original_support'))

    def test_rubric_versions_remain_distinct(self):
        self.assertNotEqual(RUBRICS['vendor-v1.2'], RUBRICS['vendor-v1.3'])
        self.assertIn('Never use absent just because', RUBRICS['vendor-v1.3'])


if __name__ == '__main__':
    unittest.main()
