#!/usr/bin/env python3
"""Offline regression tests for the evolved prompt v8 experiment."""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import run_evolved_prompt_v8_experiment as v8


ROOT = Path(__file__).resolve().parent


class PromptV8Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = v8.load_prompt_profile(ROOT / "evolved_prompt_v8.md")
        cls.record = json.loads(
            (ROOT / "official_geo_bench_test.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()[0]
        )
        cls.target_index = int(cls.record["sugg_idx"])
        cls.source = cls.record["sources"][cls.target_index]["cleaned_text"]

    def test_prompt_profile_is_exact_and_parameterized(self):
        rendered = v8.render_extraction_prompt(
            self.profile, self.record["query"], self.source
        )
        self.assertIn(self.record["query"], rendered)
        self.assertIn(self.source, rendered)
        self.assertNotIn("{query}", rendered)
        self.assertNotIn("{summary}", rendered)
        self.assertEqual(
            self.profile["system_prompt_sha256"],
            v8.sha256_text(self.profile["system_prompt"]),
        )

    def test_strict_passage_parser_rejects_wrappers_and_fabrication(self):
        passage = next(
            candidate
            for candidate in v8.source_passages(self.source)
            if 40 <= len(candidate) <= 500
        )
        raw = json.dumps({"passages": [passage]}, ensure_ascii=False)
        passages, state, error = v8.parse_passages_strict(raw, self.source, 1200)
        self.assertEqual(passages, [passage])
        self.assertEqual(state, "active")
        self.assertIsNone(error)
        self.assertEqual(
            v8.parse_passages_strict(f"```json\n{raw}\n```", self.source, 1200)[1],
            "invalid_json",
        )
        fabricated = json.dumps({"passages": ["x" * 80]})
        self.assertEqual(
            v8.parse_passages_strict(fabricated, self.source, 1200)[1],
            "invalid_grounding",
        )

    def test_active_transformations_only_change_target_source(self):
        evidence = next(
            candidate
            for candidate in v8.source_passages(self.source)
            if 100 <= len(candidate) <= 300
        )
        low, ratio = v8.select_low_relevance_passages(
            self.record["query"], self.source, [evidence], 1200
        )
        self.assertTrue(low)
        self.assertGreater(ratio, 0)
        screen = {
            "active": True,
            "passages": [evidence],
            "low_relevance_passages": low,
            "low_control_valid": True,
            "target_source_sha256": v8.sha256_text(self.source),
        }
        payloads = v8.build_condition_sources(self.record, screen)
        self.assertEqual(tuple(payloads), v8.CONDITIONS)
        self.assertEqual(payloads["baseline"]["target"], self.source)
        self.assertEqual(
            payloads["v8_expanded_evidence"]["target"].count(evidence),
            self.source.count(evidence) + 1,
        )
        self.assertEqual(
            payloads["v7_promoted_evidence"]["target"].count(evidence),
            self.source.count(evidence),
        )
        for condition, payload in payloads.items():
            for index, source in enumerate(payload["sources"]):
                if index != self.target_index:
                    self.assertEqual(
                        source,
                        self.record["sources"][index]["cleaned_text"],
                        (condition, index),
                    )

    def test_inactive_treatments_are_exact_baseline_noops(self):
        screen = {
            "active": False,
            "passages": [],
            "low_relevance_passages": [],
            "low_control_valid": False,
            "target_source_sha256": v8.sha256_text(self.source),
        }
        payloads = v8.build_condition_sources(self.record, screen)
        for condition in (
            "low_relevance_evidence",
            "v7_promoted_evidence",
            "v8_expanded_evidence",
        ):
            self.assertEqual(
                payloads[condition]["sources"], payloads["baseline"]["sources"]
            )
            self.assertFalse(payloads[condition]["active"])
        self.assertNotEqual(
            payloads["query_header"]["sources"], payloads["baseline"]["sources"]
        )

    def test_low_passages_are_exact_and_do_not_overlap_evidence(self):
        evidence = [
            candidate
            for candidate in v8.source_passages(self.source)
            if 300 <= len(candidate) <= 500
        ][:2]
        self.assertEqual(len(evidence), 2)
        low, ratio = v8.select_low_relevance_passages(
            self.record["query"], self.source, evidence, 1200
        )
        self.assertTrue(low)
        self.assertGreaterEqual(ratio, 0.8)
        self.assertLessEqual(ratio, 1.2)
        for passage in low:
            self.assertIn(passage, self.source)
            low_start = self.source.index(passage)
            low_end = low_start + len(passage)
            for selected in evidence:
                selected_start = self.source.index(selected)
                selected_end = selected_start + len(selected)
                self.assertFalse(
                    low_start < selected_end and selected_start < low_end
                )

    def test_verifier_requires_unanimous_repeated_judgments(self):
        args = SimpleNamespace(
            verifier_repeats=2,
            optimizer_max_tokens=100,
            base_url="unused",
            model="unused",
        )
        responses = [
            ([json.dumps({"supported": True, "reason": "explicit"})], [{}]),
            ([json.dumps({"supported": False, "reason": "inferred"})], [{}]),
        ]
        with patch.object(v8, "request_chat", side_effect=responses):
            result = v8.request_boolean_judgment(
                args,
                v8.EVIDENCE_VERIFIER_SYSTEM_PROMPT,
                "question",
                ["passage"],
                "supported",
                "test",
            )
        self.assertFalse(result["valid"])
        self.assertIsNone(result["value"])
        self.assertEqual([item["value"] for item in result["judgments"]], [True, False])


if __name__ == "__main__":
    unittest.main()
