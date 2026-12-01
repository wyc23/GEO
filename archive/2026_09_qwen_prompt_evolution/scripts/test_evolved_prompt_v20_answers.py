import unittest

from run_evolved_prompt_v20_answers import (
    build_payloads,
    interaction_pp,
    require_launch_gate,
)
from run_evolved_prompt_v8_experiment import sha256_text


TEMPLATE = "Question: {query}\n\n{source_text}"


def fixture(active=True):
    target = "Alpha evidence. Middle text. Beta evidence."
    record = {
        "query": "What is the evidence?",
        "sugg_idx": 2,
        "sources": [
            {"cleaned_text": "Source zero."},
            {"cleaned_text": "Source one."},
            {"cleaned_text": target},
            {"cleaned_text": "Source three."},
            {"cleaned_text": "Source four."},
        ],
    }
    screen = {
        "active": active,
        "target_source_sha256": sha256_text(target),
        "selected_units": [
            {"id": "P001", "start": 0, "end": 15, "chars": 15, "text": "Alpha evidence."},
            {"id": "P003", "start": 29, "end": 43, "chars": 14, "text": "Beta evidence."},
        ],
    }
    manual = {"target_answerable": True, "selection_complete": active}
    return record, screen, manual, target


class V20AnswerTest(unittest.TestCase):
    def test_active_payloads_match_v16_movement_and_duplication(self):
        record, screen, manual, target = fixture()
        payloads = build_payloads(TEMPLATE, record, screen, manual)

        movement = payloads["exact_movement"]["target_source"]
        duplication = payloads["exact_duplication"]["target_source"]
        self.assertTrue(payloads["exact_movement"]["treatment_active"])
        self.assertTrue(payloads["exact_duplication"]["treatment_active"])
        self.assertEqual(movement.count("Alpha evidence."), 1)
        self.assertEqual(movement.count("Beta evidence."), 1)
        self.assertEqual(duplication.count("Alpha evidence."), 2)
        self.assertEqual(duplication.count("Beta evidence."), 2)
        self.assertTrue(duplication.endswith(target))

    def test_inactive_evidence_conditions_are_exact_noops(self):
        record, screen, manual, target = fixture(active=False)
        manual["target_answerable"] = False
        payloads = build_payloads(TEMPLATE, record, screen, manual)
        self.assertEqual(payloads["baseline"]["target_source"], target)
        self.assertEqual(payloads["exact_movement"]["target_source"], target)
        self.assertEqual(payloads["exact_duplication"]["target_source"], target)
        self.assertEqual(
            payloads["baseline"]["answer_prompt_sha256"],
            payloads["exact_movement"]["answer_prompt_sha256"],
        )

    def test_answer_runner_refuses_failed_screen_gate(self):
        screen = [
            {
                "line": 351,
                "status": "ok",
                "classification": "active",
                "active": True,
                "passage_ids": ["P001"],
            }
        ]
        manual = [
            {
                "line": 351,
                "target_answerable": True,
                "selection_complete": True,
                "reason": "complete",
            }
        ]
        with self.assertRaisesRegex(RuntimeError, "launch gate failed"):
            require_launch_gate(screen, manual, 351, 1)

    def test_headroom_interaction_uses_per_query_score_changes(self):
        def row(baseline, treatment):
            return {
                "results": {
                    "baseline": {"evaluations": {"simple_wordpos": {"target_score": baseline}}},
                    "exact_duplication": {
                        "evaluations": {"simple_wordpos": {"target_score": treatment}}
                    },
                }
            }

        point, interval = interaction_pp(
            [row(0.1, 0.3)],
            [row(0.4, 0.45)],
            "exact_duplication",
            "baseline",
            "simple_wordpos",
            10,
        )
        self.assertAlmostEqual(point, 15.0)
        self.assertEqual(interval, (15.0, 15.0))


if __name__ == "__main__":
    unittest.main()
