#!/usr/bin/env python3
"""Offline tests for v12 exact-evidence extraction."""

import unittest

from run_evolved_prompt_v12_extract_replay import build_extract_payload
from run_evolved_prompt_v8_experiment import sha256_text, shared_prefix


TEMPLATE = "Question: {query}\n\n{source_text}"


def fixture(active=True, manual_state="accept"):
    target = "Heading\n\nThe exact answer is 42.\n\nTail."
    record = {
        "query": "what is the exact answer",
        "sugg_idx": 2,
        "sources": [{"cleaned_text": f"source {index}"} for index in range(5)],
    }
    record["sources"][2]["cleaned_text"] = target
    text = "The exact answer is 42."
    start = target.index(text)
    unit = {
        "id": "P002",
        "start": start,
        "end": start + len(text),
        "chars": len(text),
        "text": text,
    }
    screen = {
        "active": active,
        "target_source_sha256": sha256_text(target),
        "selected_units": [unit],
    }
    manual = {"state": manual_state, "reason": "fixture"}
    return record, screen, manual, target, unit


class ExtractPayloadTest(unittest.TestCase):
    def test_active_replaces_full_source_with_exact_evidence(self):
        record, screen, manual, target, unit = fixture()
        payload = build_extract_payload(TEMPLATE, record, screen, manual)
        expected = shared_prefix(record["query"], [unit["text"]])
        self.assertTrue(payload["treatment_active"])
        self.assertEqual(payload["target_source"], expected)
        self.assertNotIn("Heading", payload["target_source"])
        self.assertNotIn("Tail", payload["target_source"])
        self.assertNotEqual(payload["target_source"], target)
        self.assertEqual(payload["evidence_units"], [unit])

    def test_inactive_or_manual_rejected_is_exact_noop(self):
        for active, state in ((False, "accept"), (True, "reject_strict")):
            with self.subTest(active=active, state=state):
                record, screen, manual, target, _ = fixture(active, state)
                payload = build_extract_payload(TEMPLATE, record, screen, manual)
                self.assertFalse(payload["treatment_active"])
                self.assertEqual(payload["target_source"], target)
                self.assertEqual(payload["evidence_units"], [])

    def test_offset_mismatch_is_rejected(self):
        record, screen, manual, _, _ = fixture()
        screen["selected_units"][0]["end"] -= 1
        with self.assertRaisesRegex(ValueError, "offset"):
            build_extract_payload(TEMPLATE, record, screen, manual)


if __name__ == "__main__":
    unittest.main()
