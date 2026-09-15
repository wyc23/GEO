import unittest

from analyze_evolved_v17_contract_audit import calculate
from analyze_evolved_v18_grouped_audit import ATTEMPT_FIELDS


class GroupedAuditTest(unittest.TestCase):
    def test_compactor_length_finish_is_part_of_execution_gate(self):
        screen = {
            251: {
                "line": 251,
                "status": "ok",
                "classification": "active",
                "active": True,
                "compactor_attempts": [{"finish_reasons": ["length"]}],
            }
        }
        manual = {
            251: {"target_answerable": True, "selection_complete": True}
        }
        result = calculate(screen, manual, ATTEMPT_FIELDS)
        self.assertEqual(result["length_finishes"], 1)
        self.assertFalse(result["gates"]["execution"])


if __name__ == "__main__":
    unittest.main()
