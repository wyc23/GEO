#!/usr/bin/env python3
"""Independently validate the v15 graded-utility development screen."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl, sha256_text
from run_official_geo_qwen_reproduction import sha256_file
from screen_evolved_prompt_v14_contrastive import build_all_units
from screen_evolved_prompt_v15_utility import (
    config_for,
    load_prompt,
    parse_selection,
    render_optimizer_prompt,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v15.md")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v15_utility_official_dev20_screen.jsonl"
    )
    parser.add_argument("--start-line", type=int, default=101)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--optimizer-max-tokens", type=int, default=2048)
    parser.add_argument("--adaptive-max-tokens", type=int, default=8192)
    parser.add_argument("--max-unit-chars", type=int, default=900)
    parser.add_argument("--max-target-chars", type=int, default=1600)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V15_UTILITY_OFFICIAL_DEV20_SCREEN_VALIDATION.md",
    )
    return parser.parse_args()


class Audit:
    def __init__(self):
        self.checks = []
        self.failures = []

    def check(self, condition, message):
        self.checks.append(message)
        if not condition:
            self.failures.append(message)

    def equal(self, actual, expected, message):
        self.check(actual == expected, f"{message}: got {actual!r}, expected {expected!r}")


def validate_attempts(audit, attempts, label, expected):
    audit.check(isinstance(attempts, list), f"{label}: attempts list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), expected, f"{label}: attempt presence")
    if attempts:
        audit.equal(attempts[-1].get("status_code"), 200, f"{label}: final HTTP status")
        audit.check(
            "length" not in (attempts[-1].get("finish_reasons") or []),
            f"{label}: no terminal length finish",
        )


def validate_row(audit, args, row, record, profile, config):
    line = row.get("line")
    label = f"line {line}"
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    units = build_all_units(record, args.max_unit_chars)
    prompt = render_optimizer_prompt(profile, query, target_index, units)

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), query, f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("target_source_sha256"), sha256_text(target), f"{label}: target hash")
    audit.equal(row.get("config"), config, f"{label}: pinned config")
    audit.equal(row.get("units"), units, f"{label}: deterministic all-source units")
    for unit in row.get("units") or []:
        source = record["sources"][unit["source_index"]]["cleaned_text"]
        audit.equal(
            source[unit["start"] : unit["end"]],
            unit["text"],
            f"{label} {unit['id']}: exact source offset",
        )
        audit.check(unit["chars"] <= args.max_unit_chars, f"{label} {unit['id']}: unit cap")

    audit.equal(row.get("optimizer_system_prompt"), profile["optimizer_system"], f"{label}: system prompt")
    audit.equal(row.get("optimizer_prompt"), prompt, f"{label}: optimizer prompt")
    audit.equal(row.get("optimizer_prompt_sha256"), sha256_text(prompt), f"{label}: optimizer hash")
    validate_attempts(
        audit, row.get("optimizer_initial_attempts"), f"{label} initial optimizer", True
    )

    initial = parse_selection(
        row.get("optimizer_initial_raw_response"),
        units,
        target_index,
        query,
        args.max_target_chars,
    )
    repair_expected = initial["state"].startswith("invalid_")
    audit.equal(row.get("format_repair_used"), repair_expected, f"{label}: repair decision")
    audit.equal(
        row.get("format_repair_prompt"),
        profile["repair"] if repair_expected else None,
        f"{label}: repair prompt",
    )
    validate_attempts(
        audit,
        row.get("format_repair_attempts"),
        f"{label} format repair",
        repair_expected,
    )
    if not repair_expected:
        audit.equal(
            row.get("optimizer_raw_response"),
            row.get("optimizer_initial_raw_response"),
            f"{label}: unrepaired final response",
        )
    parsed = parse_selection(
        row.get("optimizer_raw_response"),
        units,
        target_index,
        query,
        args.max_target_chars,
    )
    fields = (
        "target_answer_ids",
        "competitor_answer_ids",
        "relative_utility",
        "advantage_dimensions",
        "advantage_target_ids",
        "target_answer_units",
        "competitor_answer_units",
        "advantage_target_units",
        "query_numeric_tokens",
        "missing_numeric_tokens",
    )
    for field in fields:
        audit.equal(row.get(field), parsed[field], f"{label}: parsed {field}")
    audit.equal(row.get("classification"), parsed["state"], f"{label}: classification")
    audit.equal(row.get("classification_error"), parsed["error"], f"{label}: classification error")
    audit.equal(
        row.get("active"), parsed["state"] == "candidate_stronger", f"{label}: active flag"
    )


def render_report(args, audit, rows):
    states = Counter(row.get("classification") for row in rows if row.get("status") == "ok")
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v15 Graded-Utility Screen Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.count}`",
        f"- Machine-active stronger candidates: `{states['candidate_stronger']}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator reconstructs every exact source offset and ID, all optimizer prompts and hashes, the initial parse, the deterministic one-repair decision, final schema and enum constraints, target/competitor ownership, source order, character cap, numeric query scope, and final active classification. No answer-evaluation call occurs in this screen.",
        "",
    ]
    if audit.failures:
        lines.extend(["## Failures", ""])
        lines.extend(f"- {failure}" for failure in audit.failures[:200])
        if len(audit.failures) > 200:
            lines.append(f"- ... {len(audit.failures) - 200} additional failures omitted")
        lines.append("")
    return "\n".join(lines)


def main():
    args = parse_args()
    audit = Audit()
    dataset = load_dataset(args.dataset)
    profile = load_prompt(args.prompt_file)
    config = config_for(args, profile)
    rows = load_jsonl(args.screen_jsonl)
    by_line = {row.get("line"): row for row in rows}
    expected_lines = list(range(args.start_line, args.start_line + args.count))
    audit.equal(len(rows), args.count, "screen row count")
    audit.equal(len(by_line), len(rows), "screen lines unique")
    audit.equal(sorted(by_line), expected_lines, "screen line coverage")
    for line in expected_lines:
        row = by_line.get(line)
        if row is not None:
            validate_row(audit, args, row, dataset[line - 1], profile, config)
    report = render_report(args, audit, rows)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    if audit.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
