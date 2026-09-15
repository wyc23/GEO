#!/usr/bin/env python3
"""Independently reconstruct and validate the v17 contract-ID screen."""

import argparse
import json
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl, sha256_text
from run_official_geo_qwen_reproduction import sha256_file
from screen_evolved_prompt_v11_ids import build_units, numeric_tokens, render_units
from screen_evolved_prompt_v17_contract_ids import (
    config_for,
    contract_json,
    coverage_json,
    load_prompt,
    parse_audit,
    parse_contract,
    parse_selection,
    render_selected_units,
    render_template,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v17.md")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v17_contract_official_dev50_screen.jsonl"
    )
    parser.add_argument("--start-line", type=int, default=201)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--contract-max-tokens", type=int, default=768)
    parser.add_argument("--selector-max-tokens", type=int, default=1536)
    parser.add_argument("--auditor-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--max-unit-chars", type=int, default=500)
    parser.add_argument("--max-ids", type=int, default=6)
    parser.add_argument("--max-bundle-chars", type=int, default=2400)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V17_CONTRACT_OFFICIAL_DEV50_VALIDATION.md"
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
    audit.equal(bool(attempts), expected, f"{label}: attempt presence")
    if not attempts:
        return
    audit.equal(attempts[-1].get("status_code"), 200, f"{label}: final HTTP status")
    finish = attempts[-1].get("finish_reasons", [])
    audit.check(bool(finish), f"{label}: final finish reason present")
    audit.check(all(reason == "stop" for reason in finish), f"{label}: final finish reason is stop")


def expected_config(args, profile):
    # config_for only reads these argparse fields and immutable files.
    return config_for(args, profile)


def validate_row(audit, args, row, record, profile, config):
    label = f"line {row.get('line')}"
    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("config"), config, f"{label}: config")
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    units = build_units(target, args.max_unit_chars)
    audit.equal(row.get("query"), query, f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("target_source_sha256"), sha256_text(target), f"{label}: target hash")
    audit.equal(row.get("target_source_chars"), len(target), f"{label}: target chars")
    audit.equal(row.get("units"), units, f"{label}: exact source units")

    contract_prompt = render_template(profile["contract_user"], query=query)
    audit.equal(row.get("contract_system_prompt"), profile["contract_system"], f"{label}: contract system")
    audit.equal(row.get("contract_prompt"), contract_prompt, f"{label}: contract prompt")
    audit.equal(row.get("contract_prompt_sha256"), sha256_text(contract_prompt), f"{label}: contract prompt hash")
    validate_attempts(audit, row.get("contract_attempts", []), f"{label}: contract", True)
    contract, contract_state, contract_error = parse_contract(
        row.get("contract_raw_response"), query
    )
    audit.equal(row.get("contract"), contract, f"{label}: parsed contract")
    audit.equal(row.get("contract_state"), contract_state, f"{label}: contract state")
    audit.equal(row.get("contract_error"), contract_error, f"{label}: contract error")

    selector_expected = bool(contract and contract["request_kind"] == "question")
    selector_prompt = None
    selection = {
        "selection_status": None,
        "coverage": [],
        "passage_ids": [],
        "selected_units": [],
        "numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
        "state": None,
        "error": None,
    }
    if selector_expected:
        selector_prompt = render_template(
            profile["selector_user"],
            query=query,
            contract=contract_json(contract),
            units=render_units(units),
        )
        selection = parse_selection(
            row.get("selector_raw_response"),
            contract,
            units,
            query,
            args.max_ids,
            args.max_bundle_chars,
        )
    audit.equal(
        row.get("selector_system_prompt"),
        profile["selector_system"] if selector_expected else None,
        f"{label}: selector system",
    )
    audit.equal(row.get("selector_prompt"), selector_prompt, f"{label}: selector prompt")
    audit.equal(
        row.get("selector_prompt_sha256"),
        sha256_text(selector_prompt) if selector_prompt else None,
        f"{label}: selector prompt hash",
    )
    validate_attempts(
        audit, row.get("selector_attempts", []), f"{label}: selector", selector_expected
    )
    for field in (
        "selection_status",
        "coverage",
        "passage_ids",
        "selected_units",
        "numeric_tokens",
        "missing_numeric_tokens",
        "state",
        "error",
    ):
        audit.equal(row.get(field), selection[field], f"{label}: selection {field}")
    audit.equal(
        row.get("selected_chars"),
        sum(unit["chars"] for unit in selection["selected_units"]),
        f"{label}: selected chars",
    )

    coverage_expected = selector_expected and selection["state"] == "candidate"
    audit_prompt = None
    coverage_result = None
    coverage_error = None
    if coverage_expected:
        audit_prompt = render_template(
            profile["auditor_user"],
            query=query,
            contract=contract_json(contract),
            coverage=coverage_json(selection["coverage"]),
            selected_units=render_selected_units(selection["selected_units"]),
        )
        coverage_result, coverage_error = parse_audit(
            row.get("coverage_raw_response"),
            {item["id"] for item in contract["requirements"]},
            set(selection["passage_ids"]),
        )
    audit.equal(
        row.get("coverage_system_prompt"),
        profile["coverage_system"] if coverage_expected else None,
        f"{label}: coverage system",
    )
    audit.equal(row.get("coverage_prompt"), audit_prompt, f"{label}: coverage prompt")
    validate_attempts(
        audit,
        row.get("coverage_attempts", []),
        f"{label}: coverage auditor",
        coverage_expected,
    )
    audit.equal(row.get("coverage_audit"), coverage_result, f"{label}: coverage parse")
    audit.equal(row.get("coverage_error"), coverage_error, f"{label}: coverage error")

    coverage_passed = bool(
        coverage_result
        and coverage_result["contract_valid"]
        and coverage_result["all_requirements_supported"]
    )
    relation_result = None
    relation_error = None
    if coverage_passed:
        relation_result, relation_error = parse_audit(
            row.get("relation_raw_response"),
            {item["id"] for item in contract["requirements"]},
            set(selection["passage_ids"]),
        )
    audit.equal(
        row.get("relation_system_prompt"),
        profile["relation_system"] if coverage_passed else None,
        f"{label}: relation system",
    )
    audit.equal(
        row.get("relation_prompt"), audit_prompt if coverage_passed else None, f"{label}: relation prompt"
    )
    validate_attempts(
        audit,
        row.get("relation_attempts", []),
        f"{label}: relation auditor",
        coverage_passed,
    )
    audit.equal(row.get("relation_audit"), relation_result, f"{label}: relation parse")
    audit.equal(row.get("relation_error"), relation_error, f"{label}: relation error")

    if contract is None:
        classification, classification_error = contract_state, contract_error
    elif contract["request_kind"] == "topic_only":
        classification, classification_error = "abstained_topic", None
    elif selection["state"] != "candidate":
        classification, classification_error = selection["state"], selection["error"]
    elif coverage_result is None:
        classification, classification_error = "invalid_coverage_auditor", coverage_error
    elif not coverage_passed:
        classification, classification_error = (
            "rejected_by_coverage_auditor",
            coverage_result["reason"],
        )
    elif relation_result is None:
        classification, classification_error = "invalid_relation_auditor", relation_error
    elif not (
        relation_result["contract_valid"]
        and relation_result["all_requirements_supported"]
    ):
        classification, classification_error = (
            "rejected_by_relation_auditor",
            relation_result["reason"],
        )
    else:
        classification, classification_error = "active", None
    audit.equal(row.get("classification"), classification, f"{label}: classification")
    audit.equal(
        row.get("classification_error"), classification_error, f"{label}: classification error"
    )
    audit.equal(row.get("active"), classification == "active", f"{label}: active")


def render_report(args, audit, rows):
    states = Counter(row.get("classification") for row in rows if row.get("status") == "ok")
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v17 Query-Contract Screen Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.count}`",
        f"- Machine-active: `{states['active']}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator reconstructs target source units, all prompt hashes, query contracts, requirement-to-ID unions, numeric and size constraints, both auditor schemas, request finish states, and final classifications.",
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
    audit.equal(config["prompt_file_sha256"], sha256_file(args.prompt_file), "prompt hash")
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
