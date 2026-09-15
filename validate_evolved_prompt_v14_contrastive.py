#!/usr/bin/env python3
"""Validate the v14 contrastive all-source development screen."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl, sha256_text
from run_official_geo_qwen_reproduction import sha256_file
from screen_evolved_prompt_v14_contrastive import (
    build_all_units,
    load_prompt,
    parse_adversarial,
    parse_selection,
    parse_support,
    render_audit_prompt,
    render_optimizer_prompt,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v14.md")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v14_contrastive_official_dev10_screen.jsonl"
    )
    parser.add_argument("--start-line", type=int, default=71)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--optimizer-max-tokens", type=int, default=2048)
    parser.add_argument("--adaptive-max-tokens", type=int, default=8192)
    parser.add_argument("--max-unit-chars", type=int, default=900)
    parser.add_argument("--max-target-chars", type=int, default=1600)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V14_CONTRASTIVE_OFFICIAL_DEV10_SCREEN_VALIDATION.md"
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


def expected_config(args, profile):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "optimizer_system_sha256": profile["optimizer_system_sha256"],
        "optimizer_user_sha256": profile["optimizer_user_sha256"],
        "support_system_sha256": profile["support_system_sha256"],
        "adversarial_system_sha256": profile["adversarial_system_sha256"],
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_target_chars": args.max_target_chars,
        "source_field": "cleaned_text",
        "selection": "contrastive_development_official",
    }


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
            source[unit["start"] : unit["end"]], unit["text"],
            f"{label} {unit['id']}: exact source offset",
        )
        audit.check(unit["chars"] <= args.max_unit_chars, f"{label} {unit['id']}: unit cap")
    audit.equal(row.get("optimizer_system_prompt"), profile["optimizer_system"], f"{label}: optimizer system")
    audit.equal(row.get("optimizer_prompt"), prompt, f"{label}: optimizer prompt")
    audit.equal(row.get("optimizer_prompt_sha256"), sha256_text(prompt), f"{label}: optimizer hash")
    validate_attempts(audit, row.get("optimizer_attempts"), f"{label} optimizer", True)

    parsed = parse_selection(
        row.get("optimizer_raw_response"), units, target_index, query, args.max_target_chars
    )
    parsed_fields = (
        "target_answer_ids",
        "competitor_equivalent_ids",
        "unique_target_ids",
        "target_answer_units",
        "competitor_equivalent_units",
        "unique_target_units",
        "query_numeric_tokens",
        "missing_numeric_tokens",
        "state",
        "error",
    )
    for field in parsed_fields:
        audit.equal(row.get(field), parsed[field], f"{label}: parsed {field}")

    classification = parsed["state"]
    classification_error = parsed["error"]
    audit_prompt = None
    support = None
    support_error = None
    adversarial = None
    adversarial_error = None
    competitor_units = [unit for unit in units if unit["source_index"] != target_index]
    known_competitor_ids = {unit["id"] for unit in competitor_units}
    if parsed["state"] == "candidate":
        audit_prompt = render_audit_prompt(
            query,
            parsed["target_answer_units"],
            parsed["unique_target_units"],
            competitor_units,
        )
        support, support_error = parse_support(
            row.get("support_raw_response"), known_competitor_ids
        )
        if support is None:
            classification = "invalid_support_audit"
            classification_error = support_error
        elif not support["target_complete"]:
            classification = "rejected_incomplete_target"
            classification_error = support["reason"]
        elif not support["unique_supported"] or support["equivalent_competitor_ids"]:
            classification = "rejected_redundant_support"
            classification_error = support["reason"]
        else:
            adversarial, adversarial_error = parse_adversarial(
                row.get("adversarial_raw_response"), known_competitor_ids
            )
            if adversarial is None:
                classification = "invalid_adversarial_audit"
                classification_error = adversarial_error
            elif adversarial["target_incomplete"]:
                classification = "rejected_incomplete_adversarial"
                classification_error = adversarial["reason"]
            elif adversarial["redundant"] or adversarial["equivalent_competitor_ids"]:
                classification = "rejected_redundant_adversarial"
                classification_error = adversarial["reason"]
            else:
                classification = "active"
                classification_error = None
    audit.equal(row.get("audit_prompt"), audit_prompt, f"{label}: audit prompt")
    support_expected = parsed["state"] == "candidate"
    audit.equal(
        row.get("support_system_prompt"), profile["support_system"] if support_expected else None,
        f"{label}: support system",
    )
    validate_attempts(audit, row.get("support_attempts"), f"{label} support", support_expected)
    audit.equal(row.get("support"), support, f"{label}: support parse")
    audit.equal(row.get("support_error"), support_error, f"{label}: support error")
    adversarial_expected = bool(
        support
        and support["target_complete"]
        and support["unique_supported"]
        and not support["equivalent_competitor_ids"]
    )
    audit.equal(
        row.get("adversarial_system_prompt"),
        profile["adversarial_system"] if adversarial_expected else None,
        f"{label}: adversarial system",
    )
    validate_attempts(
        audit,
        row.get("adversarial_attempts"),
        f"{label} adversarial",
        adversarial_expected,
    )
    audit.equal(row.get("adversarial"), adversarial, f"{label}: adversarial parse")
    audit.equal(row.get("adversarial_error"), adversarial_error, f"{label}: adversarial error")
    audit.equal(row.get("classification"), classification, f"{label}: classification")
    audit.equal(row.get("classification_error"), classification_error, f"{label}: classification error")
    audit.equal(row.get("active"), classification == "active", f"{label}: active flag")


def render_report(args, audit, rows):
    states = Counter(row.get("classification") for row in rows if row.get("status") == "ok")
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v14 Contrastive Screen Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.count}`",
        f"- Machine-active unique-evidence candidates: `{states['active']}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator reconstructs all five sources' deterministic IDs and exact offsets, the complete optimizer and all-source audit prompts, strict target/competitor/unique ID constraints, request completion, parsed audits, and final classifications. No answer-evaluation call occurs in this screen.",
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
    config = expected_config(args, profile)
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
