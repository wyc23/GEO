import json
import unittest

from screen_evolved_prompt_v20_resilient_ids import (
    constraint_feedback,
    parse_audit,
    parse_contract,
    parse_selection,
    required_step_ids,
    request_signal,
)


class RequirementContractTest(unittest.TestCase):
    def test_request_signal_catches_questions_discussion_and_imperatives(self):
        self.assertEqual(request_signal("How many people should there be?"), "explicit_request")
        self.assertEqual(request_signal("'A quotation.' Discuss."), "explicit_request")
        self.assertEqual(request_signal("Write the history of a colour."), "explicit_request")
        self.assertEqual(request_signal("Summarize the strongest objection."), "explicit_request")
        self.assertEqual(request_signal("Ukraine/Poland in WW2"), "no_explicit_request")

    def test_or_alternatives_remain_one_required_group(self):
        query = "Propose an image or an event that defines the twentieth century."
        raw = json.dumps(
            {
                "request_kind": "question",
                "required_groups": [
                    [
                        "Propose a defining image",
                        "Propose a defining event",
                    ]
                ],
                "anchors": ["image or an event", "twentieth century"],
            }
        )
        contract, state, error = parse_contract(raw, query, request_signal(query))
        self.assertIsNone(state)
        self.assertIsNone(error)
        self.assertEqual(len(contract["groups"]), 1)
        self.assertEqual(
            [item["id"] for item in contract["groups"][0]["alternatives"]],
            ["G1A1", "G1A2"],
        )

    def test_explicit_request_cannot_be_topic_only(self):
        raw = json.dumps(
            {"request_kind": "topic_only", "required_groups": [], "anchors": []}
        )
        contract, state, _ = parse_contract(
            raw, "How many people should there be?", "explicit_request"
        )
        self.assertIsNone(contract)
        self.assertEqual(state, "invalid_contract_kind")

    def test_selection_maps_one_alternative_per_group(self):
        contract = {
            "request_kind": "question",
            "groups": [
                {
                    "id": "G1",
                    "alternatives": [
                        {"id": "G1A1", "text": "an image"},
                        {"id": "G1A2", "text": "an event"},
                    ],
                }
            ],
            "anchors": ["image or event"],
        }
        units = [
            {"id": "P001", "start": 0, "end": 10, "chars": 10, "text": "World War II"}
        ]
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {
                        "group_id": "G1",
                        "alternative_id": "G1A2",
                        "passage_ids": ["P001"],
                    }
                ],
                "passage_ids": ["P001"],
            }
        )
        result = parse_selection(raw, contract, units, "query", 6, 2400, "selector")
        self.assertEqual(result["state"], "candidate")
        self.assertEqual(result["passage_ids"], ["P001"])

    def test_oversized_selection_retains_units_for_compaction_diagnosis(self):
        contract = {
            "request_kind": "question",
            "groups": [
                {
                    "id": "G1",
                    "alternatives": [{"id": "G1A1", "text": "reasons"}],
                }
            ],
            "anchors": ["reasons"],
        }
        units = [
            {"id": f"P{index:03d}", "start": index, "end": index + 1, "chars": 1, "text": str(index)}
            for index in range(1, 8)
        ]
        ids = [unit["id"] for unit in units]
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {
                        "group_id": "G1",
                        "alternative_id": "G1A1",
                        "passage_ids": ids,
                    }
                ],
                "passage_ids": ids,
            }
        )
        result = parse_selection(raw, contract, units, "query", 6, 2400, "selector")
        self.assertEqual(result["state"], "invalid_selector_constraints")
        self.assertEqual(len(result["selected_units"]), 7)

    def test_twenty_four_ids_and_five_thousand_chars_are_valid(self):
        contract = {
            "request_kind": "question",
            "groups": [
                {
                    "id": "G1",
                    "alternatives": [{"id": "G1A1", "text": "all process stages"}],
                }
            ],
            "anchors": ["process"],
        }
        units = [
            {
                "id": f"P{index:03d}",
                "start": (index - 1) * 200,
                "end": index * 200,
                "chars": 200,
                "text": "x" * 200,
            }
            for index in range(1, 25)
        ]
        ids = [unit["id"] for unit in units]
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {
                        "group_id": "G1",
                        "alternative_id": "G1A1",
                        "passage_ids": ids,
                    }
                ],
                "passage_ids": ids,
            }
        )
        result = parse_selection(raw, contract, units, "process", 24, 5000, "selector")
        self.assertEqual(result["state"], "candidate")
        self.assertEqual(len(result["passage_ids"]), 24)

    def test_constraint_feedback_reports_exact_limits_and_unit_sizes(self):
        selection = {
            "state": "invalid_compactor_constraints",
            "error": "selected text exceeds character cap",
            "passage_ids": ["P001", "P002"],
            "selected_units": [
                {"id": "P001", "chars": 2800},
                {"id": "P002", "chars": 2401},
            ],
        }
        feedback = json.loads(constraint_feedback(selection, 24, 5000))
        self.assertEqual(feedback["selected_chars"], 5201)
        self.assertEqual(feedback["max_bundle_chars"], 5000)
        self.assertEqual(feedback["excess_chars"], 201)
        self.assertEqual(feedback["selected_id_chars"][1], {"id": "P002", "chars": 2401})

    def test_labeled_process_steps_are_deterministic_constraints(self):
        query = "How is chocolate made?"
        units = [
            {"id": "P001", "start": 0, "end": 20, "chars": 20, "text": "Step 1: clean beans"},
            {"id": "P002", "start": 20, "end": 40, "chars": 20, "text": "Step 2: roast beans"},
            {"id": "P003", "start": 40, "end": 60, "chars": 20, "text": "Step 3: grind beans"},
        ]
        self.assertEqual(required_step_ids(query, units, 5000), ["P001", "P002", "P003"])
        contract = {
            "request_kind": "question",
            "groups": [{"id": "G1", "alternatives": [{"id": "G1A1", "text": "process"}]}],
            "anchors": ["made"],
        }
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [{"group_id": "G1", "alternative_id": "G1A1", "passage_ids": ["P001", "P003"]}],
                "passage_ids": ["P001", "P003"],
            }
        )
        result = parse_selection(raw, contract, units, query, 24, 5000, "selector")
        self.assertEqual(result["state"], "invalid_selector_constraints")
        self.assertEqual(result["missing_step_ids"], ["P002"])

    def test_dangling_unit_requires_contiguous_continuation(self):
        contract = {
            "request_kind": "question",
            "groups": [{"id": "G1", "alternatives": [{"id": "G1A1", "text": "factors"}]}],
            "anchors": ["factors"],
        }
        units = [
            {"id": "P001", "start": 0, "end": 20, "chars": 20, "text": "The causes included;"},
            {"id": "P002", "start": 20, "end": 40, "chars": 20, "text": "slavery and union."},
            {"id": "P003", "start": 40, "end": 60, "chars": 20, "text": "Differences over power to"},
        ]
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [{"group_id": "G1", "alternative_id": "G1A1", "passage_ids": ["P001", "P002", "P003"]}],
                "passage_ids": ["P001", "P002", "P003"],
            }
        )
        result = parse_selection(raw, contract, units, "What factors?", 24, 5000, "selector")
        self.assertEqual(result["state"], "invalid_selector_constraints")
        self.assertEqual(result["dangling_unit_ids"], ["P003"])

        complete = json.loads(raw)
        complete["coverage"][0]["passage_ids"] = ["P001", "P002"]
        complete["passage_ids"] = ["P001", "P002"]
        result = parse_selection(json.dumps(complete), contract, units, "What factors?", 24, 5000, "selector")
        self.assertEqual(result["state"], "candidate")

    def test_audit_requires_boolean_array_consistency(self):
        raw = json.dumps(
            {
                "contract_valid": True,
                "all_groups_supported": True,
                "failed_group_ids": [],
                "mismatch_types": [],
                "reason": "supported",
            }
        )
        result, error = parse_audit(raw, {"G1"})
        self.assertIsNone(error)
        self.assertTrue(result["all_groups_supported"])


if __name__ == "__main__":
    unittest.main()
