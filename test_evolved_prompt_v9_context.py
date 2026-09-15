#!/usr/bin/env python3
"""Offline regression tests for deterministic v9 paragraph construction."""

import unittest
from types import SimpleNamespace

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl
from run_evolved_prompt_v9_context_replay import (
    build_task,
    enclosing_paragraphs,
    source_paragraphs,
)


class ParagraphHelpersTest(unittest.TestCase):
    def test_paragraph_split_and_deduplication(self):
        source = "Heading\nline one\n\n  second paragraph  \n\r\nthird"
        self.assertEqual(
            source_paragraphs(source),
            ["Heading\nline one", "second paragraph", "third"],
        )
        paragraphs, error = enclosing_paragraphs(
            source, ["line one", "Heading"], 100, 100
        )
        self.assertEqual(paragraphs, ["Heading\nline one"])
        self.assertIsNone(error)

    def test_caps_and_absent_passage(self):
        source = "short answer\n\n" + "x" * 20
        self.assertEqual(
            enclosing_paragraphs(source, ["x" * 10], 10, 100),
            ([], "enclosing paragraph exceeds per-paragraph cap"),
        )
        with self.assertRaisesRegex(ValueError, "absent"):
            enclosing_paragraphs(source, ["missing"], 100, 100)


class ActualDevelopmentSetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = load_dataset("official_geo_bench_test.jsonl")
        cls.v8 = {
            row["line"]: row
            for row in load_jsonl("evolved_prompt_v8_qwen36_official_first50.jsonl")
            if row.get("status") == "ok" and row.get("screen", {}).get("active")
        }
        cls.manual = {
            row["line"]: row
            for row in load_jsonl("evolved_v9_context_manual_audit.jsonl")
        }
        cls.args = SimpleNamespace(max_paragraph_chars=1200, max_context_chars=1600)

    def test_manual_states_match_deterministic_availability(self):
        self.assertEqual(len(self.v8), 18)
        self.assertEqual(set(self.v8), set(self.manual))
        counts = {"accept": 0, "reject_strict": 0, "unavailable": 0}
        unavailable = []
        for line in sorted(self.v8):
            task = build_task(
                self.args,
                "Q={query}\n{source_text}",
                self.dataset[line - 1],
                self.v8[line],
                self.manual[line],
            )
            state = self.manual[line]["state"]
            counts[state] += 1
            target = self.dataset[line - 1]["sources"][
                int(self.dataset[line - 1]["sugg_idx"])
            ]["cleaned_text"]
            if state == "accept":
                self.assertTrue(task["treatment_active"])
                self.assertTrue(task["target_source"].endswith(target))
                self.assertTrue(all(passage in target for passage in task["paragraphs"]))
            else:
                self.assertFalse(task["treatment_active"])
                self.assertEqual(task["target_source"], target)
            if task["construction_error"]:
                unavailable.append(line)
        self.assertEqual(
            counts, {"accept": 11, "reject_strict": 5, "unavailable": 2}
        )
        self.assertEqual(unavailable, [42, 44])


if __name__ == "__main__":
    unittest.main()
