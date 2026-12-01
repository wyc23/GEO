import json
import unittest

from screen_evolved_prompt_v23_action_ids import (
    RESPONSE_FORMATS,
    constraint_feedback,
    load_prompt,
    parse_audit,
    parse_contract,
    parse_selection,
    post_coverage_system_key,
    required_step_ids,
    requires_direction_audit,
    request_signal,
)


class RequirementContractTest(unittest.TestCase):
    def test_strict_response_schemas_require_every_declared_key(self):
        self.assertEqual(set(RESPONSE_FORMATS), {"contract", "selection", "audit"})
        for name, response_format in RESPONSE_FORMATS.items():
            with self.subTest(name=name):
                self.assertEqual(response_format["type"], "json_schema")
                definition = response_format["json_schema"]
                self.assertTrue(definition["strict"])
                schema = definition["schema"]
                self.assertFalse(schema["additionalProperties"])
                self.assertEqual(set(schema["required"]), set(schema["properties"]))

    def test_post_coverage_auditor_is_specialized_by_request_kind(self):
        self.assertTrue(
            requires_direction_audit({"request_kind": "action"}, True)
        )
        self.assertTrue(
            requires_direction_audit({"request_kind": "question"}, True)
        )
        self.assertFalse(
            requires_direction_audit({"request_kind": "question"}, False)
        )
        self.assertEqual(
            post_coverage_system_key({"request_kind": "action"}),
            "action_scope_system",
        )
        self.assertEqual(
            post_coverage_system_key({"request_kind": "question"}),
            "direction_system",
        )

    def test_request_signal_separates_questions_actions_and_topics(self):
        self.assertEqual(request_signal("How many people should there be?"), "explicit_question_request")
        self.assertEqual(request_signal("'A quotation.' Discuss."), "explicit_question_request")
        self.assertEqual(request_signal("Write the history of a colour."), "explicit_question_request")
        self.assertEqual(request_signal("Summarize the strongest objection."), "explicit_question_request")
        self.assertEqual(
            request_signal("Ukraine/Poland in WW2"),
            "implicit_information_request",
        )
        self.assertEqual(
            request_signal("veregen medication"),
            "implicit_information_request",
        )
        self.assertEqual(
            request_signal("headache with focal neurological symptoms"),
            "implicit_information_request",
        )

        actions = (
            "Apply for a home loan",
            "Book a hotel",
            "Buy a ticket",
            "Create an account",
            "Download Windows 10",
            "Enroll in a course",
            "Find a store",
            "Get tickets",
            "Hire a cleaner",
            "Make a payment",
            "Open a deposit account",
            "Order a cake",
            "Pay a bill",
            "Pre-order a book",
            "Purchase a subscription",
            "Register for a gym",
            "Request a pickup",
            "Rent a car",
            "Reserve a table",
            "Schedule an appointment",
            "Set up a router",
            "Sign up for Netflix",
            "Subscribe to a magazine",
            "Transfer money",
            "Upgrade my phone plan",
        )
        for query in actions:
            with self.subTest(query=query):
                self.assertEqual(request_signal(query), "explicit_action_request")

        for query in (
            "Where can I buy the latest iPhone?",
            "Where can I get tickets for the next NBA game?",
            "Where can I order a birthday cake online?",
            "How can I book an airport pickup?",
        ):
            with self.subTest(query=query):
                self.assertEqual(request_signal(query), "explicit_action_request")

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
                "transaction_parameters": [],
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

    def test_explicit_question_cannot_be_topic_only(self):
        raw = json.dumps(
            {
                "request_kind": "topic_only",
                "required_groups": [],
                "transaction_parameters": [],
                "anchors": [],
            }
        )
        contract, state, _ = parse_contract(
            raw, "How many people should there be?", "explicit_question_request"
        )
        self.assertIsNone(contract)
        self.assertEqual(state, "invalid_contract_kind")

    def test_implicit_information_request_cannot_be_topic_only(self):
        raw = json.dumps(
            {
                "request_kind": "topic_only",
                "required_groups": [],
                "transaction_parameters": [],
                "anchors": [],
            }
        )
        contract, state, _ = parse_contract(
            raw,
            "veregen medication",
            "implicit_information_request",
        )
        self.assertIsNone(contract)
        self.assertEqual(state, "invalid_contract_kind")

    def test_anchor_matching_ignores_case_and_repeated_whitespace(self):
        query = "what is zanaflex  used for"
        raw = json.dumps(
            {
                "request_kind": "question",
                "required_groups": [["State what Zanaflex is used for"]],
                "transaction_parameters": [],
                "anchors": ["Zanaflex used for"],
            }
        )
        contract, state, error = parse_contract(
            raw, query, "explicit_question_request"
        )
        self.assertIsNone(state)
        self.assertIsNone(error)
        self.assertEqual(contract["anchors"], ["Zanaflex used for"])

    def test_one_malformed_anchor_is_dropped_when_an_exact_anchor_remains(self):
        query = "how long does sliced american cheese last after buying"
        raw = json.dumps(
            {
                "request_kind": "question",
                "required_groups": [["State the shelf life after buying"]],
                "transaction_parameters": [],
                "anchors": [
                    "sliced american cheese",
                    "how long does ... last after buying",
                ],
            }
        )
        contract, state, error = parse_contract(
            raw, query, "explicit_question_request"
        )
        self.assertIsNone(state)
        self.assertIsNone(error)
        self.assertEqual(contract["anchors"], ["sliced american cheese"])

    def test_all_semantically_changed_anchors_still_fail(self):
        query = "what was canada's most popular province"
        raw = json.dumps(
            {
                "request_kind": "question",
                "required_groups": [["Identify the most populous province"]],
                "transaction_parameters": [],
                "anchors": ["most populous province"],
            }
        )
        contract, state, _ = parse_contract(
            raw, query, "explicit_question_request"
        )
        self.assertIsNone(contract)
        self.assertEqual(state, "invalid_contract_anchor")

    def test_action_contract_preserves_exact_transaction_parameters(self):
        query = "Book a hotel in Tokyo for two weeks starting July 1st"
        raw = json.dumps(
            {
                "request_kind": "action",
                "required_groups": [
                    ["A Tokyo accommodation provider offers a booking path"]
                ],
                "transaction_parameters": ["two weeks", "July 1st"],
                "anchors": ["Book", "hotel", "Tokyo"],
            }
        )
        contract, state, error = parse_contract(
            raw, query, "explicit_action_request"
        )
        self.assertIsNone(state)
        self.assertIsNone(error)
        self.assertEqual(contract["request_kind"], "action")
        self.assertEqual(contract["transaction_parameters"], ["two weeks", "July 1st"])

    def test_transaction_parameter_digits_are_not_evidence_requirements(self):
        query = "Book a hotel in Tokyo starting July 1st"
        contract = {
            "request_kind": "action",
            "groups": [
                {
                    "id": "G1",
                    "alternatives": [
                        {"id": "G1A1", "text": "Tokyo hotel booking path"}
                    ],
                }
            ],
            "transaction_parameters": ["July 1st"],
            "anchors": ["hotel", "Tokyo"],
        }
        units = [
            {
                "id": "P001",
                "start": 0,
                "end": 33,
                "chars": 33,
                "text": "Book your Tokyo accommodation now.",
            }
        ]
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {
                        "group_id": "G1",
                        "alternative_id": "G1A1",
                        "passage_ids": ["P001"],
                    }
                ],
                "passage_ids": ["P001"],
            }
        )
        result = parse_selection(raw, contract, units, query, 24, 5000, "selector")
        self.assertEqual(result["state"], "candidate")
        self.assertEqual(result["numeric_tokens"], [])

    def test_missing_static_numeric_scope_is_an_audit_signal(self):
        query = "Download the latest update for Windows 10"
        contract = {
            "request_kind": "action",
            "groups": [
                {
                    "id": "G1",
                    "alternatives": [
                        {"id": "G1A1", "text": "Windows 10 update download path"}
                    ],
                }
            ],
            "transaction_parameters": [],
            "anchors": ["Windows 10"],
        }
        units = [
            {
                "id": "P001",
                "start": 0,
                "end": 30,
                "chars": 30,
                "text": "Download the latest Windows update.",
            }
        ]
        raw = json.dumps(
            {
                "status": "answerable",
                "coverage": [
                    {
                        "group_id": "G1",
                        "alternative_id": "G1A1",
                        "passage_ids": ["P001"],
                    }
                ],
                "passage_ids": ["P001"],
            }
        )
        result = parse_selection(raw, contract, units, query, 24, 5000, "selector")
        self.assertEqual(result["state"], "candidate")
        self.assertEqual(result["missing_numeric_tokens"], ["10"])

    def test_prompt_contains_v23_semantic_calibrations(self):
        profile = load_prompt("evolved_prompt_v23.md")
        self.assertIn("Usage examples alone do not establish a definition", profile["selector_system"])
        self.assertIn("explicit no-fixed-value answer", profile["selector_system"])
        self.assertIn("food-delivery receiving", profile["coverage_system"])
        self.assertIn("A bare categorical assertion does not resolve", profile["direction_system"])
        self.assertIn("An explicit no-fixed-value answer is not a population mismatch", profile["direction_system"])
        self.assertIn("without assuming document order", profile["direction_system"])
        self.assertIn("ordinary prices and cost estimates", profile["direction_system"])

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
            "transaction_parameters": [],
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
            "transaction_parameters": [],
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
            "transaction_parameters": [],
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
            "transaction_parameters": [],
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
            "transaction_parameters": [],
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
