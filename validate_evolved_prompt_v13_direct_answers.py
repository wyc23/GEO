#!/usr/bin/env python3
"""Independently validate the v13 grounded direct-answer screen."""

import argparse
import json
import re
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    fenced_text_after_heading,
    load_dataset,
    load_jsonl,
    sha256_text,
)
from run_official_geo_qwen_reproduction import DEFAULT_COMMIT, sha256_file


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--v11-screen", default="evolved_v11_ids_official_heldout20_screen.jsonl"
    )
    parser.add_argument(
        "--v11-manual", default="evolved_v11_ids_official_heldout20_manual_audit.jsonl"
    )
    parser.add_argument("--prompt-file", default="evolved_prompt_v13.md")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v13_direct_answer_dev20_screen.jsonl"
    )
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--start-line", type=int, default=51)
    parser.add_argument("--expected-rows", type=int, default=20)
    parser.add_argument("--optimizer-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V13_DIRECT_ANSWER_DEV20_SCREEN_VALIDATION.md"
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


def load_profile(path):
    markdown = Path(path).read_text(encoding="utf-8")
    return {
        "direct_system": fenced_text_after_heading(markdown, "## Direct Answer System Prompt"),
        "direct_user": fenced_text_after_heading(markdown, "## Direct Answer User Prompt"),
        "support_system": fenced_text_after_heading(markdown, "## Support Auditor System Prompt"),
        "unsupported_system": fenced_text_after_heading(markdown, "## Unsupported Claim Auditor System Prompt"),
    }


def expected_config(args, profile):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "v11_screen": args.v11_screen,
        "v11_screen_sha256": sha256_file(args.v11_screen),
        "v11_manual": args.v11_manual,
        "v11_manual_sha256": sha256_file(args.v11_manual),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "direct_system_sha256": sha256_text(profile["direct_system"]),
        "direct_user_sha256": sha256_text(profile["direct_user"]),
        "support_system_sha256": sha256_text(profile["support_system"]),
        "unsupported_system_sha256": sha256_text(profile["unsupported_system"]),
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.expected_rows,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "source_field": "cleaned_text",
        "development_source": "v11_manual_true_positives",
    }


def render_units(units):
    return "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in units)


def render_direct_prompt(profile, query, units):
    return profile["direct_user"].replace("{query}", query).replace(
        "{units}", render_units(units)
    )


def render_audit_prompt(query, units, answer):
    return (
        f"Question:\n{query}\n\nSelected exact source units:\n{render_units(units)}"
        f"\n\nProposed direct answer:\n{answer}"
    )


def number_tokens(text):
    return list(dict.fromkeys(re.findall(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)", text)))


def parse_direct(raw, units):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return "invalid_json", str(exc), "", [], [], []
    if not isinstance(value, dict) or set(value) != {"direct_answer", "evidence_ids"}:
        return "invalid_schema", "unexpected direct-answer schema", "", [], [], []
    answer = value["direct_answer"]
    ids = value["evidence_ids"]
    if not isinstance(answer, str) or not isinstance(ids, list) or any(
        not isinstance(item, str) for item in ids
    ):
        return "invalid_schema", "invalid field types", "", [], [], []
    answer = answer.strip()
    if not answer:
        state = "abstained" if not ids else "invalid_constraints"
        error = None if not ids else "empty answer has IDs"
        return state, error, answer, ids, [], []
    if len(answer) > 400 or "\n" in answer:
        return "invalid_constraints", "answer exceeds format limit", answer, ids, [], []
    if ids != [unit["id"] for unit in units]:
        return "invalid_constraints", "evidence IDs differ from supplied IDs", answer, ids, [], []
    numbers = number_tokens(answer)
    evidence = "\n".join(unit["text"] for unit in units)
    unsupported = [token for token in numbers if token not in evidence]
    if unsupported:
        return (
            "invalid_numeric_claim",
            f"answer numbers absent from evidence: {unsupported}",
            answer,
            ids,
            numbers,
            unsupported,
        )
    if re.search(r"\[[1-9][0-9]*(?:\s*,\s*[1-9][0-9]*)*\]", answer):
        return "invalid_constraints", "answer contains citation markers", answer, ids, numbers, []
    return "candidate", None, answer, ids, numbers, []


def parse_audit(raw, field):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    if not isinstance(value, dict) or set(value) != {field, "reason"}:
        return None, f"invalid {field} audit schema"
    if not isinstance(value[field], bool) or not isinstance(value["reason"], str):
        return None, f"invalid {field} audit field types"
    return value, None


def validate_attempts(audit, attempts, label, required):
    audit.check(isinstance(attempts, list), f"{label}: attempts list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), required, f"{label}: attempt presence")
    if attempts:
        audit.equal(attempts[-1].get("status_code"), 200, f"{label}: final HTTP status")
        audit.check(
            "length" not in (attempts[-1].get("finish_reasons") or []),
            f"{label}: no terminal length finish",
        )


def validate_row(audit, row, record, v11, manual, profile):
    line = row.get("line")
    label = f"line {line}"
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    eligible = bool(v11["active"] and manual["state"] == "accept")
    units = v11["selected_units"] if eligible else []

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("target_source_sha256"), sha256_text(target), f"{label}: target hash")
    audit.equal(sha256_text(target), v11["target_source_sha256"], f"{label}: v11 target hash")
    audit.equal(row.get("v11_classification"), v11["classification"], f"{label}: v11 class")
    audit.equal(row.get("v11_manual_state"), manual["state"], f"{label}: manual state")
    audit.equal(row.get("eligible"), eligible, f"{label}: eligibility")
    audit.equal(row.get("selected_units"), units, f"{label}: selected units")
    for unit in v11["selected_units"]:
        audit.equal(
            target[unit["start"] : unit["end"]], unit["text"],
            f"{label}: unit {unit['id']} exact offset",
        )

    if not eligible:
        audit.equal(row.get("classification"), "inherited_noop", f"{label}: no-op class")
        audit.equal(row.get("active"), False, f"{label}: no-op inactive")
        for field in ("direct_attempts", "support_attempts", "unsupported_attempts"):
            validate_attempts(audit, row.get(field), f"{label} {field}", False)
        audit.equal(row.get("direct_answer"), "", f"{label}: empty direct answer")
        return

    expected_prompt = render_direct_prompt(profile, record["query"], units)
    audit.equal(row.get("direct_system_prompt"), profile["direct_system"], f"{label}: direct system")
    audit.equal(row.get("direct_prompt"), expected_prompt, f"{label}: direct prompt")
    audit.equal(row.get("direct_prompt_sha256"), sha256_text(expected_prompt), f"{label}: direct hash")
    validate_attempts(audit, row.get("direct_attempts"), f"{label} direct", True)
    state, error, answer, ids, numbers, unsupported_numbers = parse_direct(
        row.get("direct_raw_response"), units
    )
    audit.equal(row.get("direct_state"), state, f"{label}: direct state")
    audit.equal(row.get("direct_error"), error, f"{label}: direct error")
    audit.equal(row.get("direct_answer"), answer, f"{label}: direct answer")
    audit.equal(row.get("evidence_ids"), ids, f"{label}: evidence IDs")
    audit.equal(row.get("answer_numeric_tokens"), numbers, f"{label}: answer numbers")
    audit.equal(
        row.get("unsupported_numeric_tokens"), unsupported_numbers,
        f"{label}: unsupported numbers",
    )

    classification = state
    classification_error = error
    expected_audit_prompt = None
    support = None
    support_error = None
    unsupported = None
    unsupported_error = None
    if state == "candidate":
        expected_audit_prompt = render_audit_prompt(record["query"], units, answer)
        support, support_error = parse_audit(row.get("support_raw_response"), "supported")
        if support is None:
            classification = "invalid_support_audit"
            classification_error = support_error
        elif not support["supported"]:
            classification = "rejected_by_support_audit"
            classification_error = support["reason"]
        else:
            unsupported, unsupported_error = parse_audit(
                row.get("unsupported_raw_response"), "unsupported"
            )
            if unsupported is None:
                classification = "invalid_unsupported_audit"
                classification_error = unsupported_error
            elif unsupported["unsupported"]:
                classification = "rejected_by_unsupported_audit"
                classification_error = unsupported["reason"]
            else:
                classification = "active"
                classification_error = None
    audit.equal(row.get("audit_prompt"), expected_audit_prompt, f"{label}: audit prompt")
    audit.equal(row.get("support"), support, f"{label}: support parse")
    audit.equal(row.get("support_error"), support_error, f"{label}: support error")
    audit.equal(row.get("unsupported_audit"), unsupported, f"{label}: unsupported parse")
    audit.equal(row.get("unsupported_error"), unsupported_error, f"{label}: unsupported error")
    audit.equal(row.get("classification"), classification, f"{label}: classification")
    audit.equal(row.get("classification_error"), classification_error, f"{label}: class error")
    audit.equal(row.get("active"), classification == "active", f"{label}: active flag")
    audit.equal(
        row.get("support_system_prompt"), profile["support_system"] if expected_audit_prompt else None,
        f"{label}: support system",
    )
    audit.equal(
        row.get("unsupported_system_prompt"),
        profile["unsupported_system"] if unsupported is not None or row.get("unsupported_raw_response") is not None else None,
        f"{label}: unsupported system",
    )
    validate_attempts(
        audit, row.get("support_attempts"), f"{label} support", state == "candidate"
    )
    validate_attempts(
        audit,
        row.get("unsupported_attempts"),
        f"{label} unsupported",
        state == "candidate" and support is not None and support["supported"],
    )


def render_report(args, audit, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v13 Direct-Answer Screen Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(rows)}/{args.expected_rows}`",
        f"- Eligible rows: `{sum(row.get('eligible', False) for row in ok)}`",
        f"- Machine-active direct answers: `{sum(row.get('active', False) for row in ok)}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently reconstructs v11 eligibility, exact source offsets, all generation and audit prompts, strict JSON and numeric checks, request completion, and final machine classifications. No answer-evaluation call occurs in this screen.",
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
    v11_list = load_jsonl(args.v11_screen)
    manual_list = load_jsonl(args.v11_manual)
    rows = load_jsonl(args.screen_jsonl)
    v11 = {row.get("line"): row for row in v11_list}
    manual = {row.get("line"): row for row in manual_list}
    screen = {row.get("line"): row for row in rows}
    expected_lines = list(range(args.start_line, args.start_line + args.expected_rows))
    for name, source_list, source_map in (
        ("v11", v11_list, v11),
        ("manual", manual_list, manual),
        ("screen", rows, screen),
    ):
        audit.equal(len(source_list), args.expected_rows, f"{name} row count")
        audit.equal(len(source_map), len(source_list), f"{name} lines unique")
        audit.equal(sorted(source_map), expected_lines, f"{name} line coverage")
    profile = load_profile(args.prompt_file)
    config = expected_config(args, profile)
    for line in expected_lines:
        row = screen.get(line)
        if row is None:
            continue
        audit.equal(row.get("config"), config, f"line {line}: pinned config")
        validate_row(audit, row, dataset[line - 1], v11[line], manual[line], profile)
    report = render_report(args, audit, rows)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    if audit.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
