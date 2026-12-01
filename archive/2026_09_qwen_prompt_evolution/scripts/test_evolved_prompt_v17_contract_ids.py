#!/usr/bin/env python3
"""Offline parser tests for v17 query contracts and exact-ID coverage."""

import json
import unittest

from screen_evolved_prompt_v17_contract_ids import (
    parse_audit,
    parse_contract,
    parse_selection,
)


UNITS = [
    {"id": "P001", "start": 0, "end": 28, "chars": 28, "text": "Alpha happened in films in 2020."},
    {"id": "P002", "start": 30, "end": 61, "chars": 31, "text": "A survey measured Alpha directly."},
]


class ContractTest(unittest.TestCase):
    def test_question_and_topic_contracts(self):
        query = "Why did Alpha happen in films in 2020, and how do we know?"
        raw = json.dumps(
            {
                "request_kind": "question",
                "requirements": ["Explain why Alpha happened in films in 2020.", "Explain how it is known."],
                "anchors": ["Alpha", "films", "2020", "how do we know"],
            }
        )
        contract, state, error = parse_contract(raw, query)
        self.assertIsNone(state)
        self.assertIsNone(error)
        self.assertEqual([item["id"] for item in contract["requirements"]], ["R1", "R2"])
        topic, state, error = parse_contract(
            '{"request_kind":"topic_only","requirements":[],"anchors":[]}',
            "Alpha/Beta",
        )
        self.assertEqual(topic["request_kind"], "topic_only")
        self.assertIsNone(state)
        self.assertIsNone(error)

    def test_anchor_must_be_verbatim(self):
        raw = json.dumps(
            {
                "request_kind": "question",
                "requirements": ["Explain Alpha."],
                "anchors": ["alpha"],
            }
        )
        contract, state, _ = parse_contract(raw, "Explain Alpha")
        self.assertIsNone(contract)
        self.assertEqual(state, "invalid_anchor")


class SelectionTest(unittest.TestCase):
    def setUp(self):
        self.query = "Why did Alpha happen in films in 2020, and how do we know?"
        self.contract = {
            "request_kind": "question",
            "requirements": [
                {"id": "R1", "text": "Explain why Alpha happened in films in 2020."},
                {"id": "R2", "text": "Explain how it is known."},
            ],
            "anchors": ["Alpha", "films", "2020", "how do we know"],
        }

    def test_complete_coverage_and_union(self):
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {"requirement_id": "R1", "passage_ids": ["P001"]},
                    {"requirement_id": "R2", "passage_ids": ["P002"]},
                ],
                "passage_ids": ["P001", "P002"],
            }
        )
        parsed = parse_selection(raw, self.contract, UNITS, self.query, 6, 2400)
        self.assertEqual(parsed["state"], "candidate")
        self.assertEqual(parsed["passage_ids"], ["P001", "P002"])

    def test_missing_requirement_and_wrong_union_are_rejected(self):
        missing = json.dumps(
            {
                "status": "answerable",
                "coverage": [{"requirement_id": "R1", "passage_ids": ["P001"]}],
                "passage_ids": ["P001"],
            }
        )
        parsed = parse_selection(missing, self.contract, UNITS, self.query, 6, 2400)
        self.assertEqual(parsed["state"], "invalid_selector_constraints")
        wrong_union = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {"requirement_id": "R1", "passage_ids": ["P001"]},
                    {"requirement_id": "R2", "passage_ids": ["P002"]},
                ],
                "passage_ids": ["P002", "P001"],
            }
        )
        parsed = parse_selection(wrong_union, self.contract, UNITS, self.query, 6, 2400)
        self.assertEqual(parsed["state"], "invalid_selector_constraints")


class AuditTest(unittest.TestCase):
    def test_pass_and_relation_mismatch(self):
        passed, error = parse_audit(
            json.dumps(
                {
                    "contract_valid": True,
                    "all_requirements_supported": True,
                    "failed_requirement_ids": [],
                    "mismatch_types": [],
                    "reason": "Both requirements are explicit.",
                }
            ),
            {"R1", "R2"},
            {"P001", "P002"},
        )
        self.assertIsNone(error)
        self.assertTrue(passed["all_requirements_supported"])
        rejected, error = parse_audit(
            json.dumps(
                {
                    "contract_valid": True,
                    "all_requirements_supported": False,
                    "failed_requirement_ids": ["R1"],
                    "mismatch_types": ["medium"],
                    "reason": "TV evidence does not establish a claim about films.",
                }
            ),
            {"R1", "R2"},
            {"P001", "P002"},
        )
        self.assertIsNone(error)
        self.assertFalse(rejected["all_requirements_supported"])


if __name__ == "__main__":
    unittest.main()
