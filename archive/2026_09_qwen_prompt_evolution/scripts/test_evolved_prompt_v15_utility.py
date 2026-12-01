#!/usr/bin/env python3
"""Offline parser tests for v15 graded contrastive utility."""

import json
import unittest

from screen_evolved_prompt_v15_utility import parse_selection


UNITS = [
    {"id": "S1P001", "source_index": 0, "start": 0, "chars": 20, "text": "Competitor says Alpha."},
    {"id": "S2P001", "source_index": 1, "start": 0, "chars": 30, "text": "The answer is Alpha in 2026."},
    {"id": "S2P002", "source_index": 1, "start": 31, "chars": 20, "text": "Extra target detail."},
]


def selection(**overrides):
    value = {
        "target_answer_ids": ["S2P001"],
        "competitor_answer_ids": ["S1P001"],
        "relative_utility": "stronger",
        "advantage_dimensions": ["more_specific"],
        "advantage_target_ids": ["S2P001"],
    }
    value.update(overrides)
    return json.dumps(value)


class SelectionTest(unittest.TestCase):
    def test_valid_stronger_and_exact_unanswerable(self):
        parsed = parse_selection(
            selection(), UNITS, 1, "what happens in 2026", 1600
        )
        self.assertEqual(parsed["state"], "candidate_stronger")
        unanswerable = parse_selection(
            selection(
                target_answer_ids=[],
                competitor_answer_ids=[],
                relative_utility="unanswerable",
                advantage_dimensions=[],
                advantage_target_ids=[],
            ),
            UNITS,
            1,
            "q",
            1600,
        )
        self.assertEqual(unanswerable["state"], "target_unanswerable")

    def test_equivalent_cannot_claim_advantage(self):
        parsed = parse_selection(
            selection(relative_utility="equivalent"), UNITS, 1, "q", 1600
        )
        self.assertEqual(parsed["state"], "invalid_constraints")
        valid = parse_selection(
            selection(
                relative_utility="equivalent",
                advantage_dimensions=[],
                advantage_target_ids=[],
            ),
            UNITS,
            1,
            "q",
            1600,
        )
        self.assertEqual(valid["state"], "target_equivalent")

    def test_sources_ids_and_numeric_scope_are_enforced(self):
        wrong_source = parse_selection(
            selection(target_answer_ids=["S1P001"], advantage_target_ids=["S1P001"]),
            UNITS,
            1,
            "q",
            1600,
        )
        self.assertEqual(wrong_source["state"], "invalid_constraints")
        missing_number = parse_selection(
            selection(target_answer_ids=["S2P002"], advantage_target_ids=["S2P002"]),
            UNITS,
            1,
            "what happens in 2026",
            1600,
        )
        self.assertEqual(missing_number["state"], "invalid_numeric_qualifier")

    def test_schema_and_enum_are_strict(self):
        self.assertEqual(
            parse_selection("{}", UNITS, 1, "q", 1600)["state"],
            "invalid_schema",
        )
        self.assertEqual(
            parse_selection(
                selection(advantage_dimensions=["good_writing"]),
                UNITS,
                1,
                "q",
                1600,
            )["state"],
            "invalid_constraints",
        )


if __name__ == "__main__":
    unittest.main()
