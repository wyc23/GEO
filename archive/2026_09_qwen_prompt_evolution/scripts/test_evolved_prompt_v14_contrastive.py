#!/usr/bin/env python3
"""Offline parser tests for v14 contrastive selection."""

import json
import unittest

from screen_evolved_prompt_v14_contrastive import (
    parse_adversarial,
    parse_selection,
    parse_support,
)


UNITS = [
    {"id": "S1P001", "source_index": 0, "start": 0, "chars": 20, "text": "Competitor says Alpha."},
    {"id": "S2P001", "source_index": 1, "start": 0, "chars": 30, "text": "The answer is Alpha in 2026."},
    {"id": "S2P002", "source_index": 1, "start": 31, "chars": 20, "text": "Extra target detail."},
]


class SelectionTest(unittest.TestCase):
    def test_valid_candidate_and_redundant_noop(self):
        raw = json.dumps(
            {
                "target_answer_ids": ["S2P001"],
                "competitor_equivalent_ids": ["S1P001"],
                "unique_target_ids": ["S2P001"],
            }
        )
        parsed = parse_selection(raw, UNITS, 1, "what happens in 2026", 1600)
        self.assertEqual(parsed["state"], "candidate")
        redundant = parse_selection(
            json.dumps(
                {
                    "target_answer_ids": ["S2P001"],
                    "competitor_equivalent_ids": ["S1P001"],
                    "unique_target_ids": [],
                }
            ),
            UNITS,
            1,
            "what happens in 2026",
            1600,
        )
        self.assertEqual(redundant["state"], "fully_redundant")

    def test_wrong_source_and_missing_number_rejected(self):
        wrong_source = parse_selection(
            json.dumps(
                {
                    "target_answer_ids": ["S1P001"],
                    "competitor_equivalent_ids": [],
                    "unique_target_ids": ["S1P001"],
                }
            ),
            UNITS,
            1,
            "q",
            1600,
        )
        self.assertEqual(wrong_source["state"], "invalid_constraints")
        missing_number = parse_selection(
            json.dumps(
                {
                    "target_answer_ids": ["S2P002"],
                    "competitor_equivalent_ids": [],
                    "unique_target_ids": ["S2P002"],
                }
            ),
            UNITS,
            1,
            "what happens in 2026",
            1600,
        )
        self.assertEqual(missing_number["state"], "invalid_numeric_qualifier")

    def test_audit_id_constraints(self):
        support, error = parse_support(
            json.dumps(
                {
                    "target_complete": True,
                    "unique_supported": False,
                    "equivalent_competitor_ids": ["S1P001"],
                    "reason": "redundant",
                }
            ),
            {"S1P001"},
        )
        self.assertFalse(support["unique_supported"])
        self.assertIsNone(error)
        adversarial, error = parse_adversarial(
            json.dumps(
                {
                    "redundant": True,
                    "equivalent_competitor_ids": ["S1P001"],
                    "target_incomplete": False,
                    "reason": "same fact",
                }
            ),
            {"S1P001"},
        )
        self.assertTrue(adversarial["redundant"])
        self.assertIsNone(error)


if __name__ == "__main__":
    unittest.main()
