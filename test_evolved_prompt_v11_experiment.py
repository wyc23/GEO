#!/usr/bin/env python3
"""Offline tests for the v11 answer-treatment construction."""

import unittest

from run_evolved_prompt_v11_experiment import build_payloads
from run_evolved_prompt_v8_experiment import sha256_text, shared_prefix


TEMPLATE = "Question: {query}\n\n{source_text}"


def fixture(active=True, manual_state="accept"):
    target = "Heading\n\nThe answer is forty-two.\n\nUnrelated tail."
    record = {
        "query": "what is the answer",
        "sugg_idx": 1,
        "sources": [{"cleaned_text": f"source {index}"} for index in range(5)],
    }
    record["sources"][1]["cleaned_text"] = target
    passage = "The answer is forty-two."
    start = target.index(passage)
    unit = {
        "id": "P002",
        "start": start,
        "end": start + len(passage),
        "chars": len(passage),
        "text": passage,
    }
    screen = {
        "active": active,
        "target_source_sha256": sha256_text(target),
        "selected_units": [unit],
    }
    manual = {"state": manual_state, "reason": "fixture"}
    return record, screen, manual, target, unit


class PayloadTest(unittest.TestCase):
    def test_active_id_evidence_is_exact_prefix_expansion(self):
        record, screen, manual, target, unit = fixture()
        payloads = build_payloads(TEMPLATE, record, screen, manual)
        expected = f"{shared_prefix(record['query'], [unit['text']])}\n\n{target}"
        self.assertEqual(payloads["id_evidence_expansion"]["target_source"], expected)
        self.assertTrue(payloads["id_evidence_expansion"]["treatment_active"])
        self.assertEqual(payloads["id_evidence_expansion"]["evidence_units"], [unit])
        self.assertTrue(payloads["query_header"]["treatment_active"])
        self.assertNotEqual(
            payloads["query_header"]["answer_prompt"],
            payloads["baseline"]["answer_prompt"],
        )

    def test_inactive_or_manual_rejected_evidence_is_exact_baseline(self):
        for active, manual_state in ((False, "accept"), (True, "reject_strict")):
            with self.subTest(active=active, manual_state=manual_state):
                record, screen, manual, _, _ = fixture(active, manual_state)
                payloads = build_payloads(TEMPLATE, record, screen, manual)
                self.assertFalse(
                    payloads["id_evidence_expansion"]["treatment_active"]
                )
                self.assertEqual(
                    payloads["id_evidence_expansion"]["answer_prompt"],
                    payloads["baseline"]["answer_prompt"],
                )

    def test_offset_or_target_hash_mismatch_is_rejected(self):
        record, screen, manual, _, _ = fixture()
        screen["selected_units"][0]["start"] += 1
        with self.assertRaisesRegex(ValueError, "offset"):
            build_payloads(TEMPLATE, record, screen, manual)
        record, screen, manual, _, _ = fixture()
        screen["target_source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "hash"):
            build_payloads(TEMPLATE, record, screen, manual)


if __name__ == "__main__":
    unittest.main()
