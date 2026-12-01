import json
import unittest

from screen_evolved_prompt_v19_requirement_ids import (
    parse_audit,
    parse_contract,
    parse_selection,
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
