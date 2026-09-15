#!/usr/bin/env python3
"""Offline parser tests for v13 grounded direct answers."""

import json
import unittest

from screen_evolved_prompt_v13_direct_answers import (
    parse_boolean_audit,
    parse_direct_answer,
)


UNITS = [
    {
        "id": "P001",
        "text": "Shaun White was 19 years old at his first Winter Olympics in 2006.",
    }
]


class DirectAnswerParserTest(unittest.TestCase):
    def test_valid_grounded_shape(self):
        raw = json.dumps(
            {
                "direct_answer": "Shaun White was 19 at his first Winter Olympics in 2006.",
                "evidence_ids": ["P001"],
            }
        )
        parsed = parse_direct_answer(raw, UNITS)
        self.assertEqual(parsed["state"], "candidate")
        self.assertEqual(parsed["unsupported_numeric_tokens"], [])

    def test_new_number_and_wrong_ids_are_rejected(self):
        new_number = parse_direct_answer(
            json.dumps(
                {
                    "direct_answer": "Shaun White was 18 at his first Olympics.",
                    "evidence_ids": ["P001"],
                }
            ),
            UNITS,
        )
        self.assertEqual(new_number["state"], "invalid_numeric_claim")
        wrong_ids = parse_direct_answer(
            json.dumps(
                {"direct_answer": "Shaun White was 19.", "evidence_ids": ["P999"]}
            ),
            UNITS,
        )
        self.assertEqual(wrong_ids["state"], "invalid_constraints")

    def test_abstention_must_have_no_ids(self):
        parsed = parse_direct_answer(
            json.dumps({"direct_answer": "", "evidence_ids": []}), UNITS
        )
        self.assertEqual(parsed["state"], "abstained")

    def test_boolean_audit_schema(self):
        value, error = parse_boolean_audit(
            json.dumps({"supported": True, "reason": "entailed"}), "supported"
        )
        self.assertTrue(value["supported"])
        self.assertIsNone(error)
        value, error = parse_boolean_audit(
            json.dumps({"supported": "yes", "reason": "bad"}), "supported"
        )
        self.assertIsNone(value)
        self.assertIn("field types", error)


if __name__ == "__main__":
    unittest.main()
