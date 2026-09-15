#!/usr/bin/env python3
"""Offline tests for deterministic v11 source-unit selection."""

import json
import unittest

from screen_evolved_prompt_v11_ids import (
    build_units,
    parse_id_support,
    parse_selection,
)


class UnitConstructionTest(unittest.TestCase):
    def test_units_are_exact_bounded_nonoverlapping_offsets(self):
        source = "Heading\n\n" + "First sentence. Second sentence. " * 20 + "\n\nTail"
        units = build_units(source, 120)
        self.assertGreater(len(units), 3)
        for index, unit in enumerate(units, 1):
            self.assertEqual(unit["id"], f"P{index:03d}")
            self.assertEqual(source[unit["start"] : unit["end"]], unit["text"])
            self.assertLessEqual(unit["chars"], 120)
        self.assertTrue(
            all(left["end"] <= right["start"] for left, right in zip(units, units[1:]))
        )


class SelectionParserTest(unittest.TestCase):
    def setUp(self):
        self.source = "Event in 2016.\n\nReal Madrid won."
        self.units = build_units(self.source, 900)

    def test_valid_ids_and_numeric_gate(self):
        raw = json.dumps({"passage_ids": ["P001", "P002"]})
        parsed = parse_selection(raw, self.units, "who won event in 2016", 1600)
        self.assertEqual(parsed["state"], "candidate")
        missing = parse_selection(
            json.dumps({"passage_ids": ["P002"]}),
            self.units,
            "who won event in 2016",
            1600,
        )
        self.assertEqual(missing["state"], "invalid_numeric_qualifier")

    def test_unknown_duplicate_and_order(self):
        for ids in (["P999"], ["P001", "P001"], ["P002", "P001"]):
            parsed = parse_selection(json.dumps({"passage_ids": ids}), self.units, "q", 1600)
            self.assertEqual(parsed["state"], "invalid_constraints")

    def test_support_ids_must_be_selected(self):
        raw = json.dumps(
            {
                "supported": True,
                "subject_ids": ["P001"],
                "answer_ids": ["P002"],
                "qualifier_ids": ["P001"],
                "reason": "complete",
            }
        )
        value, error = parse_id_support(raw, ["P001", "P002"])
        self.assertTrue(value["supported"])
        self.assertIsNone(error)
        value, error = parse_id_support(raw, ["P001"])
        self.assertIsNone(value)
        self.assertIn("answer_ids", error)


if __name__ == "__main__":
    unittest.main()
