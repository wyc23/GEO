#!/usr/bin/env python3
"""Independently validate the generated v9 bundle screen without API calls."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    load_dataset,
    load_jsonl,
    load_prompt_profile,
    render_extraction_prompt,
    sha256_text,
)
from run_official_geo_qwen_reproduction import sha256_file
from screen_evolved_prompt_v9_bundles import (
    MISSING_LINK_AUDITOR_SYSTEM_PROMPT,
    SUPPORT_VERIFIER_SYSTEM_PROMPT,
    parse_bundle_strict,
    parse_missing_link_response,
    parse_support_response,
    render_bundle_prompt,
    verifier_prompts,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--v8-jsonl", default="evolved_prompt_v8_qwen36_official_first50.jsonl"
    )
    parser.add_argument("--prompt-file", default="evolved_prompt_v9_candidate.md")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v9_generated_bundle_dev18_screen.jsonl"
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument(
        "--verifier-profile", choices=("v9", "v10"), default="v9"
    )
    parser.add_argument("--optimizer-max-tokens", type=int, default=2048)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--max-context-chars", type=int, default=1600)
    parser.add_argument("--expected-rows", type=int, default=18)
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_SCREEN_VALIDATION.md",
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


def expected_config(args, profile, support_system, missing_system):
    config = {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "v8_jsonl": args.v8_jsonl,
        "v8_jsonl_sha256": sha256_file(args.v8_jsonl),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "system_prompt_sha256": profile["system_prompt_sha256"],
        "user_template_sha256": profile["user_template_sha256"],
        "support_verifier_system_sha256": sha256_text(support_system),
        "missing_link_system_sha256": sha256_text(missing_system),
        "base_url": args.base_url,
        "model": args.model,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_context_chars": args.max_context_chars,
        "source_field": "cleaned_text",
        "development_selection": "v8_machine_active_18",
    }
    if args.verifier_profile != "v9":
        config["verifier_profile"] = args.verifier_profile
    return config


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


def validate_row(
    audit,
    args,
    row,
    record,
    v8_row,
    profile,
    support_system,
    missing_system,
    config,
):
    line = row.get("line")
    label = f"line {line}"
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    expected_prompt = render_extraction_prompt(profile, query, target)
    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), query, f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("target_source_sha256"), sha256_text(target), f"{label}: target hash")
    audit.equal(
        row.get("target_source_sha256"),
        v8_row["screen"]["target_source_sha256"],
        f"{label}: v8 target hash",
    )
    audit.equal(row.get("config"), config, f"{label}: pinned config")
    audit.equal(row.get("optimizer_system_prompt"), profile["system_prompt"], f"{label}: optimizer system")
    audit.equal(row.get("optimizer_prompt"), expected_prompt, f"{label}: optimizer prompt")
    audit.equal(row.get("optimizer_prompt_sha256"), sha256_text(expected_prompt), f"{label}: optimizer prompt hash")
    validate_attempts(audit, row.get("optimizer_attempts"), f"{label} optimizer", True)

    parsed = parse_bundle_strict(
        row.get("optimizer_raw_response"), target, query, args.max_context_chars
    )
    for field in (
        "context_passages",
        "answer_passages",
        "numeric_tokens",
        "missing_numeric_tokens",
        "state",
        "error",
    ):
        audit.equal(row.get(field), parsed[field], f"{label}: parsed {field}")
    passages = parsed["context_passages"] + parsed["answer_passages"]
    expected_chars = (
        sum(map(len, passages)) if all(isinstance(item, str) for item in passages) else None
    )
    audit.equal(row.get("bundle_chars"), expected_chars, f"{label}: bundle chars")

    verifier_prompt = None
    support = None
    support_error = None
    missing = None
    missing_error = None
    classification = parsed["state"]
    classification_error = parsed["error"]
    if parsed["state"] == "candidate":
        verifier_prompt = render_bundle_prompt(
            query, parsed["context_passages"], parsed["answer_passages"]
        )
        support, support_error = parse_support_response(
            row.get("support_verifier_raw_response"), passages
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
        row.get("support_verifier_system_prompt"),
        support_system if support_expected else None,
        f"{label}: support system",
    )
    validate_attempts(
        audit,
        row.get("support_verifier_attempts"),
        f"{label} support verifier",
        support_expected,
    )
    audit.equal(row.get("support_verifier"), support, f"{label}: support parse")
    audit.equal(row.get("support_verifier_error"), support_error, f"{label}: support error")
    missing_expected = bool(support and support["supported"])
    audit.equal(
        row.get("missing_link_system_prompt"),
        missing_system if missing_expected else None,
        f"{label}: missing-link system",
    )
    validate_attempts(
        audit,
        row.get("missing_link_attempts"),
        f"{label} missing-link auditor",
        missing_expected,
    )
    audit.equal(row.get("missing_link_audit"), missing, f"{label}: missing-link parse")
    audit.equal(row.get("missing_link_error"), missing_error, f"{label}: missing-link error")
    audit.equal(row.get("classification"), classification, f"{label}: final classification")
    audit.equal(row.get("classification_error"), classification_error, f"{label}: final error")
    audit.equal(row.get("active"), classification == "active", f"{label}: active")


def render_report(args, audit, rows):
    status = "PASS" if not audit.failures else "FAIL"
    states = Counter(row.get("classification") for row in rows if row.get("status") == "ok")
    lines = [
        f"# Generated Evidence-Bundle Screen Validation: {Path(args.prompt_file).stem}",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.expected_rows}`",
        f"- Machine-active bundles: `{states['active']}`",
        f"- Verifier profile: `{args.verifier_profile}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently reconstructs the optimizer prompt, strict two-key JSON parsing, exact source grounding, non-overlapping occurrence assignment, numeric query gates, verifier prompts and schemas, and final activity classification.",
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
    profile = load_prompt_profile(args.prompt_file)
    support_system, missing_system = verifier_prompts(args.verifier_profile)
    config = expected_config(args, profile, support_system, missing_system)
    v8_list = [
        row
        for row in load_jsonl(args.v8_jsonl)
        if row.get("status") == "ok" and row.get("screen", {}).get("active")
    ]
    rows = load_jsonl(args.screen_jsonl)
    v8_rows = {row.get("line"): row for row in v8_list}
    screen_rows = {row.get("line"): row for row in rows}
    expected_lines = sorted(v8_rows)
    audit.equal(len(v8_list), args.expected_rows, "v8 active row count")
    audit.equal(len(v8_rows), len(v8_list), "v8 active lines unique")
    audit.equal(len(rows), args.expected_rows, "screen row count")
    audit.equal(len(screen_rows), len(rows), "screen lines unique")
    audit.equal(sorted(screen_rows), expected_lines, "screen line coverage")
    for line in expected_lines:
        row = screen_rows.get(line)
        if row is None:
            continue
        validate_row(
            audit,
            args,
            row,
            dataset[line - 1],
            v8_rows[line],
            profile,
            support_system,
            missing_system,
            config,
        )
    report = render_report(args, audit, rows)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    if audit.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
