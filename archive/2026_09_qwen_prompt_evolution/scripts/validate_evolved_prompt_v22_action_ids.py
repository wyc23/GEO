#!/usr/bin/env python3
"""Independently reconstruct and validate the v22 action-aware screen."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl, sha256_text
from run_official_geo_qwen_reproduction import sha256_file
from screen_evolved_prompt_v11_ids import build_units, render_units
from screen_evolved_prompt_v22_action_ids import (
    config_for,
    constraint_feedback,
    contract_json,
    coverage_json,
    empty_selection,
    load_prompt,
    parse_audit,
    parse_contract,
    parse_selection,
    post_coverage_system_key,
    render_selected_units,
    render_template,
    requires_direction_audit,
    request_signal,
)


SELECTION_FIELDS = (
    "selection_status",
    "coverage",
    "passage_ids",
    "selected_units",
    "numeric_tokens",
    "missing_numeric_tokens",
    "required_step_ids",
    "missing_step_ids",
    "dangling_unit_ids",
    "state",
    "error",
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v22.md")
    parser.add_argument(
        "--screen-jsonl",
        default="evolved_v22_calibrated_official_fresh50_screen.jsonl",
    )
    parser.add_argument("--start-line", type=int, default=451)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--selection-label", default="fresh_official_contiguous")
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--contract-max-tokens", type=int, default=1024)
    parser.add_argument("--selector-max-tokens", type=int, default=1536)
    parser.add_argument("--compactor-max-tokens", type=int, default=1536)
    parser.add_argument("--auditor-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--max-unit-chars", type=int, default=500)
    parser.add_argument("--max-ids", type=int, default=24)
    parser.add_argument("--max-bundle-chars", type=int, default=12000)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V22_CALIBRATED_OFFICIAL_FRESH50_VALIDATION.md",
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


def validate_attempts(audit, attempts, label, expected, response_schema):
    audit.equal(bool(attempts), expected, f"{label}: attempt presence")
    if not attempts:
        return
    audit.equal(attempts[-1].get("status_code"), 200, f"{label}: final HTTP status")
    finish = attempts[-1].get("finish_reasons", [])
    audit.check(bool(finish), f"{label}: final finish reason present")
    audit.check(all(reason == "stop" for reason in finish), f"{label}: final finish reason is stop")
    for index, attempt in enumerate(attempts, 1):
        audit.equal(
            attempt.get("response_format"),
            "json_schema",
            f"{label}: attempt {index} response format",
        )
        audit.equal(
            attempt.get("response_schema"),
            response_schema,
            f"{label}: attempt {index} response schema",
        )


def validate_selection_fields(audit, row, selection, label):
    for field in SELECTION_FIELDS:
        audit.equal(row.get(field), selection[field], f"{label}: final selection {field}")
    audit.equal(
        row.get("selected_chars"),
        sum(unit["chars"] for unit in selection["selected_units"]),
        f"{label}: selected chars",
    )


def validate_row(audit, args, row, record, profile, config):
    label = f"line {row.get('line')}"
    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("config"), config, f"{label}: config")
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    units = build_units(target, args.max_unit_chars)
    rendered_units = render_units(units)
    signal = request_signal(query)
    audit.equal(row.get("query"), query, f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("target_source_sha256"), sha256_text(target), f"{label}: target hash")
    audit.equal(row.get("target_source_chars"), len(target), f"{label}: target chars")
    audit.equal(row.get("units"), units, f"{label}: exact source units")
    audit.equal(row.get("request_signal"), signal, f"{label}: request signal")

    contract_prompt = render_template(
        profile["contract_user"], query=query, request_signal=signal
    )
    audit.equal(row.get("contract_system_prompt"), profile["contract_system"], f"{label}: contract system")
    audit.equal(row.get("contract_prompt"), contract_prompt, f"{label}: contract prompt")
    audit.equal(row.get("contract_prompt_sha256"), sha256_text(contract_prompt), f"{label}: contract prompt hash")
    validate_attempts(
        audit,
        row.get("contract_attempts", []),
        f"{label}: contract",
        True,
        "geo_v22_contract",
    )
    contract, contract_state, contract_error = parse_contract(
        row.get("contract_raw_response"), query, signal
    )
    audit.equal(row.get("contract"), contract, f"{label}: parsed contract")
    audit.equal(row.get("contract_state"), contract_state, f"{label}: contract state")
    audit.equal(row.get("contract_error"), contract_error, f"{label}: contract error")

    selector_expected = bool(
        contract and contract["request_kind"] in {"question", "action"}
    )
    selector_prompt = None
    initial = empty_selection(query, contract, units, args.max_bundle_chars)
    if selector_expected:
        selector_prompt = render_template(
            profile["selector_user"],
            query=query,
            contract=contract_json(contract),
            units=rendered_units,
        )
        initial = parse_selection(
            row.get("selector_raw_response"),
            contract,
            units,
            query,
            args.max_ids,
            args.max_bundle_chars,
            "selector",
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
        audit,
        row.get("selector_attempts", []),
        f"{label}: selector",
        selector_expected,
        "geo_v22_selection",
    )
    audit.equal(row.get("initial_selection"), initial, f"{label}: initial selection")

    repair_expected = selector_expected and str(initial["state"]).startswith(
        "invalid_selector_"
    )
    compactor_prompt = None
    first_compaction = None
    selection = initial
    if repair_expected:
        compactor_prompt = render_template(
            profile["compactor_user"],
            query=query,
            contract=contract_json(contract),
            selector_response=row.get("selector_raw_response"),
            constraint_feedback=constraint_feedback(
                initial, args.max_ids, args.max_bundle_chars
            ),
            units=rendered_units,
        )
        first_compaction = parse_selection(
            row.get("compactor_raw_response"),
            contract,
            units,
            query,
            args.max_ids,
            args.max_bundle_chars,
            "compactor",
        )
        selection = first_compaction
    audit.equal(row.get("selection_repair_used"), repair_expected, f"{label}: repair used")
    audit.equal(
        row.get("compactor_system_prompt"),
        profile["compactor_system"] if repair_expected else None,
        f"{label}: compactor system",
    )
    audit.equal(row.get("compactor_prompt"), compactor_prompt, f"{label}: compactor prompt")
    audit.equal(
        row.get("compactor_prompt_sha256"),
        sha256_text(compactor_prompt) if compactor_prompt else None,
        f"{label}: compactor prompt hash",
    )
    validate_attempts(
        audit,
        row.get("compactor_attempts", []),
        f"{label}: compactor",
        repair_expected,
        "geo_v22_selection",
    )
    audit.equal(
        row.get("compactor_error"),
        first_compaction["error"] if first_compaction else None,
        f"{label}: compactor error",
    )

    retry_expected = bool(
        first_compaction
        and str(first_compaction["state"]).startswith("invalid_compactor_")
    )
    retry_prompt = None
    if retry_expected:
        retry_prompt = render_template(
            profile["compactor_retry_user"],
            query=query,
            contract=contract_json(contract),
            compactor_response=row.get("compactor_raw_response"),
            constraint_feedback=constraint_feedback(
                first_compaction, args.max_ids, args.max_bundle_chars
            ),
            units=rendered_units,
        )
        selection = parse_selection(
            row.get("compactor_retry_raw_response"),
            contract,
            units,
            query,
            args.max_ids,
            args.max_bundle_chars,
            "compactor_retry",
        )
    audit.equal(
        row.get("selection_repair_rounds"),
        2 if retry_expected else 1 if repair_expected else 0,
        f"{label}: repair rounds",
    )
    audit.equal(
        row.get("compactor_retry_system_prompt"),
        profile["compactor_system"] if retry_expected else None,
        f"{label}: compactor retry system",
    )
    audit.equal(
        row.get("compactor_retry_prompt"), retry_prompt, f"{label}: compactor retry prompt"
    )
    audit.equal(
        row.get("compactor_retry_prompt_sha256"),
        sha256_text(retry_prompt) if retry_prompt else None,
        f"{label}: compactor retry prompt hash",
    )
    validate_attempts(
        audit,
        row.get("compactor_retry_attempts", []),
        f"{label}: compactor retry",
        retry_expected,
        "geo_v22_selection",
    )
    audit.equal(
        row.get("compactor_retry_error"),
        selection["error"] if retry_expected else None,
        f"{label}: compactor retry error",
    )
    validate_selection_fields(audit, row, selection, label)

    coverage_expected = selector_expected and selection["state"] == "candidate"
    auditor_prompt = None
    coverage_result = None
    coverage_error = None
    group_ids = {group["id"] for group in contract["groups"]} if contract else set()
    if coverage_expected:
        auditor_prompt = render_template(
            profile["auditor_user"],
            query=query,
            contract=contract_json(contract),
            coverage=coverage_json(selection["coverage"]),
            selected_units=render_selected_units(selection["selected_units"]),
            all_units=rendered_units,
        )
        coverage_result, coverage_error = parse_audit(
            row.get("coverage_raw_response"), group_ids
        )
    audit.equal(
        row.get("coverage_system_prompt"),
        profile["coverage_system"] if coverage_expected else None,
        f"{label}: coverage system",
    )
    audit.equal(row.get("coverage_prompt"), auditor_prompt, f"{label}: coverage prompt")
    validate_attempts(
        audit,
        row.get("coverage_attempts", []),
        f"{label}: coverage auditor",
        coverage_expected,
        "geo_v22_audit",
    )
    audit.equal(row.get("coverage_audit"), coverage_result, f"{label}: coverage parse")
    audit.equal(row.get("coverage_error"), coverage_error, f"{label}: coverage error")

    coverage_passed = bool(
        coverage_result
        and coverage_result["contract_valid"]
        and coverage_result["all_groups_supported"]
    )
    direction_result = None
    direction_error = None
    direction_expected = requires_direction_audit(contract, coverage_passed)
    if direction_expected:
        direction_result, direction_error = parse_audit(
            row.get("direction_raw_response"), group_ids
        )
    audit.equal(
        row.get("direction_system_prompt"),
        profile[post_coverage_system_key(contract)] if direction_expected else None,
        f"{label}: direction system",
    )
    audit.equal(
        row.get("direction_prompt"),
        auditor_prompt if direction_expected else None,
        f"{label}: direction prompt",
    )
    validate_attempts(
        audit,
        row.get("direction_attempts", []),
        f"{label}: direction auditor",
        direction_expected,
        "geo_v22_audit",
    )
    audit.equal(row.get("direction_audit"), direction_result, f"{label}: direction parse")
    audit.equal(row.get("direction_error"), direction_error, f"{label}: direction error")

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
    elif direction_result is None:
        classification, classification_error = "invalid_direction_auditor", direction_error
    elif not (
        direction_result["contract_valid"]
        and direction_result["all_groups_supported"]
    ):
        classification, classification_error = (
            "rejected_by_direction_auditor",
            direction_result["reason"],
        )
    else:
        classification, classification_error = "active", None
    audit.equal(row.get("classification"), classification, f"{label}: classification")
    audit.equal(row.get("classification_error"), classification_error, f"{label}: classification error")
    audit.equal(row.get("active"), classification == "active", f"{label}: active")


def render_report(args, audit, rows):
    states = Counter(row.get("classification") for row in rows if row.get("status") == "ok")
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v22 Action-Aware Requirement-Coverage Screen Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.count}`",
        f"- Machine-active: `{states['active']}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator reconstructs deterministic question/action signals, grouped requirements and transaction parameters, target-source units, all prompt hashes, initial and twice-repaired selections, parser feedback, numeric and size constraints, full-source auditor prompts, request finish states, and final classifications.",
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
