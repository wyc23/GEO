import unittest

from analyze_evolved_v17_contract_audit import calculate, validate_inputs


def screen_row(line, classification="abstained", active=False, attempts=None):
    return {
        "line": line,
        "status": "ok",
        "query": f"query {line}",
        "classification": classification,
        "active": active,
        "passage_ids": ["P001"] if classification != "abstained" else [],
        "contract_attempts": attempts or [],
    }


class ContractAuditTest(unittest.TestCase):
    def test_metrics_and_execution_gate(self):
        screen = {
            1: screen_row(1, "active", True),
            2: screen_row(2, "active", True),
            3: screen_row(3, "invalid_selector_constraints"),
            4: screen_row(4),
        }
        manual = {
            1: {"target_answerable": True, "selection_complete": True},
            2: {"target_answerable": False, "selection_complete": False},
            3: {"target_answerable": True, "selection_complete": True},
            4: {"target_answerable": False, "selection_complete": False},
        }
        result = calculate(screen, manual)
        self.assertEqual(result["true_positive"], {1})
        self.assertEqual(result["active_failure"], {2})
        self.assertEqual(result["answerable_miss"], {3})
        self.assertEqual(result["precision"], 0.5)
        self.assertEqual(result["recall"], 0.5)
        self.assertEqual(result["constraint_failures"], 1)
        self.assertFalse(result["launch"])

    def test_length_finish_fails_execution(self):
        screen = {
            1: screen_row(
                1,
                "active",
                True,
                [{"finish_reasons": ["length"], "status_code": 200}],
            )
        }
        manual = {
            1: {"target_answerable": True, "selection_complete": True}
        }
        result = calculate(screen, manual)
        self.assertEqual(result["length_finishes"], 1)
        self.assertFalse(result["gates"]["execution"])

    def test_validation_requires_complete_selection_ids(self):
        screen = [screen_row(1)]
        manual = [
            {
                "line": 1,
                "target_answerable": True,
                "selection_complete": True,
                "reason": "complete",
            }
        ]
        with self.assertRaisesRegex(ValueError, "no IDs"):
            validate_inputs(screen, manual, 1, 1)


if __name__ == "__main__":
    unittest.main()
