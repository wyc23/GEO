#!/usr/bin/env python3
"""Offline tests for strict generated v9 bundle parsing."""

import json
import unittest

from run_evolved_prompt_v8_experiment import build_answer_prompt, load_dataset, load_jsonl
from run_evolved_prompt_v9_bundle_experiment import build_task
from screen_evolved_prompt_v9_bundles import (
    parse_bundle_strict,
    parse_missing_link_response,
    parse_support_response,
    passages_have_nonoverlapping_occurrences,
)


class BundleParserTest(unittest.TestCase):
    def test_valid_bundle_and_numeric_gate(self):
        source = "2016 final\n\nReal Madrid won the 2016 UEFA final."
        raw = json.dumps(
            {
                "context_passages": ["2016 final"],
                "answer_passages": ["Real Madrid won the 2016 UEFA final."],
            }
        )
        parsed = parse_bundle_strict(raw, source, "who won the 2016 final", 1600)
        self.assertEqual(parsed["state"], "candidate")
        self.assertEqual(parsed["missing_numeric_tokens"], [])

    def test_abstention_and_missing_number(self):
        empty = json.dumps({"context_passages": [], "answer_passages": []})
        self.assertEqual(
            parse_bundle_strict(empty, "source", "question", 1600)["state"],
            "abstained",
        )
        raw = json.dumps(
            {"context_passages": [], "answer_passages": ["Real Madrid won."]}
        )
        parsed = parse_bundle_strict(raw, "Real Madrid won.", "who won in 2016", 1600)
        self.assertEqual(parsed["state"], "invalid_numeric_qualifier")
        self.assertEqual(parsed["missing_numeric_tokens"], ["2016"])

    def test_grounding_and_nonoverlap(self):
        self.assertTrue(
            passages_have_nonoverlapping_occurrences("abc xx abc", ["abc", "abc"])
        )
        self.assertFalse(
            passages_have_nonoverlapping_occurrences("abcdef", ["abcd", "cdef"])
        )
        raw = json.dumps(
            {"context_passages": ["abcd"], "answer_passages": ["cdef"]}
        )
        self.assertEqual(
            parse_bundle_strict(raw, "abcdef", "question", 1600)["state"],
            "invalid_constraints",
        )


class VerifierParserTest(unittest.TestCase):
    def test_support_spans_must_be_exact(self):
        raw = json.dumps(
            {
                "supported": True,
                "subject_spans": ["Real Madrid"],
                "answer_spans": ["won"],
                "qualifier_spans": ["2016"],
                "reason": "complete",
            }
        )
        value, error = parse_support_response(
            raw, ["Real Madrid won the 2016 final."]
        )
        self.assertTrue(value["supported"])
        self.assertIsNone(error)
        invalid, error = parse_support_response(raw, ["different passage"])
        self.assertIsNone(invalid)
        self.assertIn("subject_spans", error)

    def test_missing_link_schema_relation(self):
        value, error = parse_missing_link_response(
            '{"missing_link":false,"missing_type":"none","reason":"complete"}'
        )
        self.assertFalse(value["missing_link"])
        self.assertIsNone(error)
        value, error = parse_missing_link_response(
            '{"missing_link":true,"missing_type":"none","reason":"bad"}'
        )
        self.assertIsNone(value)
        self.assertIn("none", error)


class ActualGeneratedBundleGateTest(unittest.TestCase):
    def test_only_machine_active_manual_accept_rows_transform(self):
        dataset = load_dataset("official_geo_bench_test.jsonl")
        screen = {
            row["line"]: row
            for row in load_jsonl("evolved_v9_generated_bundle_dev18_screen.jsonl")
        }
        manual = {
            row["line"]: row
            for row in load_jsonl("evolved_v9_generated_bundle_manual_audit.jsonl")
        }
        self.assertEqual(set(screen), set(manual))
        tasks = {
            line: build_task(
                "Q={query}\n{source_text}", dataset[line - 1], screen[line], manual[line]
            )
            for line in screen
        }
        active = {line for line, task in tasks.items() if task["treatment_active"]}
        self.assertEqual(active, {3, 8, 11, 12, 28, 33, 36, 50})
        for line, task in tasks.items():
            record = dataset[line - 1]
            target = record["sources"][int(record["sugg_idx"])]["cleaned_text"]
            if line in active:
                self.assertTrue(task["target_source"].endswith(target))
            else:
                self.assertEqual(task["target_source"], target)


if __name__ == "__main__":
    unittest.main()
