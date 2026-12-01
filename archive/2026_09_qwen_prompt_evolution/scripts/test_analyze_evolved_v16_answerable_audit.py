#!/usr/bin/env python3
"""Offline gate tests for the v16 answerable-target manual audit."""

import unittest

from analyze_evolved_v16_answerable_audit import calculate


def screen_row(active=False, classification="abstained", status="ok"):
    return {
        "active": active,
        "classification": classification,
        "status": status,
        "optimizer_attempts": [],
        "support_attempts": [],
        "missing_link_attempts": [],
    }


class GateTest(unittest.TestCase):
    def test_incomplete_active_hurts_precision_and_recall(self):
        screen = {
            1: screen_row(True, "active"),
            2: screen_row(True, "active"),
            3: screen_row(False),
        }
        manual = {
            1: {"target_answerable": True, "selection_complete": True},
            2: {"target_answerable": True, "selection_complete": False},
            3: {"target_answerable": True, "selection_complete": False},
        }
        result = calculate(screen, manual)
        self.assertEqual(result["true_positive"], {1})
        self.assertEqual(result["active_failure"], {2})
        self.assertEqual(result["answerable_miss"], {2, 3})
        self.assertAlmostEqual(result["precision"], 0.5)
        self.assertAlmostEqual(result["recall"], 1 / 3)

    def test_final_invalid_classification_fails_execution_gate(self):
        screen = {1: screen_row(False, "invalid_constraints")}
        manual = {1: {"target_answerable": False, "selection_complete": False}}
        result = calculate(screen, manual)
        self.assertEqual(result["constraint_failures"], 1)
        self.assertFalse(result["gates"]["execution"])
        self.assertFalse(result["launch"])


if __name__ == "__main__":
    unittest.main()
