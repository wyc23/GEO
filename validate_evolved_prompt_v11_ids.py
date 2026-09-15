#!/usr/bin/env python3
"""Independently validate the v11 held-out ID-selection screen."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl, sha256_text
from run_official_geo_qwen_reproduction import sha256_file
from screen_evolved_prompt_v11_ids import (
    ID_SUPPORT_VERIFIER_SYSTEM_PROMPT,
    V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT,
    build_units,
    load_prompt,
    parse_id_support,
    parse_missing_link_response,
    parse_selection,
    render_optimizer_prompt,
    render_selected_prompt,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v11.md")
    parser.add_argument("--screen-jsonl", default="evolved_v11_ids_official_heldout20_screen.jsonl")
    parser.add_argument("--start-line", type=int, default=51)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--optimizer-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--max-unit-chars", type=int, default=900)
    parser.add_argument("--max-bundle-chars", type=int, default=1600)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V11_IDS_OFFICIAL_HELDOUT20_SCREEN_VALIDATION.md"
    )
    parser.add_argument(
        "--report-title", default="Evolved Prompt v11 ID Selection Screen Validation"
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
        "system_prompt_sha256": profile["system_sha256"],
        "user_template_sha256": profile["user_template_sha256"],
        "support_system_sha256": sha256_text(ID_SUPPORT_VERIFIER_SYSTEM_PROMPT),
        "missing_link_system_sha256": sha256_text(V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT),
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_bundle_chars": args.max_bundle_chars,
        "source_field": "cleaned_text",
        "selection": "heldout_official_contiguous",
    }


def validate_attempts(audit, attempts, label, expected):
    audit.check(isinstance(attempts, list), f"{label}: attempts is a list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), expected, f"{label}: attempt presence")
    if attempts:
        final = attempts[-1]
        audit.equal(final.get("status_code"), 200, f"{label}: final HTTP 200")
        audit.check(
            "length" not in (final.get("finish_reasons") or []),
            f"{label}: final response did not finish by length",
        )


def validate_row(audit, args, row, record, profile, config):
    line = row.get("line")
    label = f"line {line}"
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    units = build_units(target, args.max_unit_chars)
    prompt = render_optimizer_prompt(profile, query, units)
    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), query, f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("target_source_sha256"), sha256_text(target), f"{label}: target hash")
    audit.equal(row.get("target_source_chars"), len(target), f"{label}: target chars")
    audit.equal(row.get("config"), config, f"{label}: pinned config")
    audit.equal(row.get("units"), units, f"{label}: deterministic units")
    for unit in row.get("units") or []:
        audit.equal(target[unit["start"] : unit["end"]], unit["text"], f"{label} {unit['id']}: exact offset")
        audit.check(unit["chars"] <= args.max_unit_chars, f"{label} {unit['id']}: unit cap")
    audit.equal(row.get("optimizer_system_prompt"), profile["system"], f"{label}: optimizer system")
    audit.equal(row.get("optimizer_prompt"), prompt, f"{label}: optimizer prompt")
    audit.equal(row.get("optimizer_prompt_sha256"), sha256_text(prompt), f"{label}: optimizer prompt hash")
    validate_attempts(audit, row.get("optimizer_attempts"), f"{label} optimizer", True)

    parsed = parse_selection(
        row.get("optimizer_raw_response"), units, query, args.max_bundle_chars
    )
    for field in (
        "passage_ids",
        "selected_units",
        "numeric_tokens",
        "missing_numeric_tokens",
        "state",
        "error",
    ):
        audit.equal(row.get(field), parsed[field], f"{label}: parsed {field}")
    audit.equal(
        row.get("selected_chars"),
        sum(unit["chars"] for unit in parsed["selected_units"]),
        f"{label}: selected chars",
    )

    verifier_prompt = None
    support = None
    support_error = None
    missing = None
    missing_error = None
    classification = parsed["state"]
    classification_error = parsed["error"]
    if parsed["state"] == "candidate":
        verifier_prompt = render_selected_prompt(query, parsed["selected_units"])
        support, support_error = parse_id_support(
            row.get("support_raw_response"), parsed["passage_ids"]
        )
        if support is None:
            classification = "invalid_support_verifier"
            classification_error = support_error
        elif not support["supported"]:
            classification = "rejected_by_support_verifier"
            classification_error = support["reason"]
        else:
            missing, missing_error = parse_missing_link_response(
                row.get("missing_link_raw_response")
            )
            if missing is None:
                classification = "invalid_missing_link_auditor"
                classification_error = missing_error
            elif missing["missing_link"]:
                classification = "rejected_by_missing_link_auditor"
                classification_error = missing["reason"]
            else:
                classification = "active"
                classification_error = None

    support_expected = parsed["state"] == "candidate"
    audit.equal(row.get("verifier_prompt"), verifier_prompt, f"{label}: verifier prompt")
    audit.equal(
        row.get("support_system_prompt"),
        ID_SUPPORT_VERIFIER_SYSTEM_PROMPT if support_expected else None,
        f"{label}: support system",
    )
    validate_attempts(audit, row.get("support_attempts"), f"{label} support", support_expected)
    audit.equal(row.get("support"), support, f"{label}: support parse")
    audit.equal(row.get("support_error"), support_error, f"{label}: support error")
    missing_expected = bool(support and support["supported"])
    audit.equal(
        row.get("missing_link_system_prompt"),
        V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT if missing_expected else None,
        f"{label}: missing-link system",
    )
    validate_attempts(
        audit,
        row.get("missing_link_attempts"),
        f"{label} missing-link",
        missing_expected,
    )
    audit.equal(row.get("missing_link"), missing, f"{label}: missing-link parse")
    audit.equal(row.get("missing_link_error"), missing_error, f"{label}: missing-link error")
    audit.equal(row.get("classification"), classification, f"{label}: classification")
    audit.equal(row.get("classification_error"), classification_error, f"{label}: classification error")
    audit.equal(row.get("active"), classification == "active", f"{label}: active")


def render_report(args, audit, rows):
    states = Counter(row.get("classification") for row in rows if row.get("status") == "ok")
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        f"# {args.report_title}",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.count}`",
        f"- Machine-active: `{states['active']}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator reconstructs every source-unit offset and text, optimizer prompt, strict ID and numeric gates, verifier ID schema, missing-link decision, request finish state, and final classification.",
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
