#!/usr/bin/env python3
"""Offline target-transformation tests for v13 answer replay."""

import unittest

from run_evolved_prompt_v13_answer_replay import build_direct_payload, direct_prefix
from run_evolved_prompt_v8_experiment import sha256_text


TEMPLATE = "Question: {query}\n\n{source_text}"


def fixture(active=True, manual_state="accept"):
    target = "Heading\n\nThe answer is 42.\n\nTail."
    query = "what is the answer"
    record = {
        "query": query,
        "sugg_idx": 1,
        "sources": [{"cleaned_text": f"source {index}"} for index in range(5)],
    }
    record["sources"][1]["cleaned_text"] = target
    text = "The answer is 42."
    start = target.index(text)
    unit = {"id": "P001", "start": start, "end": start + len(text), "chars": len(text), "text": text}
    screen = {
        "active": active,
        "target_source_sha256": sha256_text(target),
        "selected_units": [unit],
        "direct_answer": "The answer is 42." if active else "",
    }
    manual = {"state": manual_state, "reason": "fixture"}
    return record, screen, manual, target, unit


class DirectAnswerPayloadTest(unittest.TestCase):
    def test_active_prefix_retains_full_source(self):
        record, screen, manual, target, unit = fixture()
        payload = build_direct_payload(TEMPLATE, record, screen, manual)
        expected_prefix = direct_prefix(record["query"], screen["direct_answer"], [unit])
        self.assertTrue(payload["treatment_active"])
        self.assertEqual(payload["prefix"], expected_prefix)
        self.assertEqual(
            payload["target_source"], f"{expected_prefix}\n\n# Full Source\n\n{target}"
        )
        self.assertTrue(payload["target_source"].endswith(target))

    def test_inactive_or_manual_rejected_is_exact_baseline(self):
        for active, state in ((False, "inherited_noop"), (True, "reject")):
            with self.subTest(active=active, state=state):
                record, screen, manual, target, _ = fixture(active, state)
                payload = build_direct_payload(TEMPLATE, record, screen, manual)
                self.assertFalse(payload["treatment_active"])
                self.assertEqual(payload["target_source"], target)
                self.assertEqual(payload["prefix"], "")


if __name__ == "__main__":
    unittest.main()
