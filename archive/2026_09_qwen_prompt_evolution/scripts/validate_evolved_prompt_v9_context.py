#!/usr/bin/env python3
"""Independently validate the v9 paragraph-context replay without API calls."""

import argparse
import math
import tempfile
from pathlib import Path
from types import SimpleNamespace

from run_evolved_prompt_v8_experiment import (
    build_answer_prompt,
    load_dataset,
    load_jsonl,
    shared_prefix,
)
from run_evolved_prompt_v9_context_replay import (
    PARAGRAPH_CONDITION,
    REFERENCE_CONDITIONS,
    enclosing_paragraphs,
    sha256_text,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    score_answers,
    sha256_file,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--v8-jsonl", default="evolved_prompt_v8_qwen36_official_first50.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v9_context_manual_audit.jsonl"
    )
    parser.add_argument(
        "--experiment-jsonl", default="evolved_prompt_v9_qwen36_context_dev18.jsonl"
    )
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--max-paragraph-chars", type=int, default=1200)
    parser.add_argument("--max-context-chars", type=int, default=1600)
    parser.add_argument("--expected-rows", type=int, default=18)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V9_CONTEXT_DEV18_VALIDATION.md"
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


def nested_close(actual, expected):
    if isinstance(actual, dict) and isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            nested_close(actual[key], expected[key]) for key in actual
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            nested_close(left, right) for left, right in zip(actual, expected)
        )
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
    return actual == expected


def expected_config(args, resolved_commit):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "v8_jsonl": args.v8_jsonl,
        "v8_jsonl_sha256": sha256_file(args.v8_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": resolved_commit,
        "base_url": args.base_url,
        "model": args.model,
        "answer_temperature": args.answer_temperature,
        "num_completions": args.num_completions,
        "answer_max_tokens": args.answer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_paragraph_chars": args.max_paragraph_chars,
        "max_context_chars": args.max_context_chars,
        "source_field": "cleaned_text",
        "condition": PARAGRAPH_CONDITION,
    }


def validate_attempts(audit, attempts, label, require_attempt):
    audit.check(isinstance(attempts, list), f"{label}: attempts is a list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), require_attempt, f"{label}: API attempt presence")
    if not attempts:
        return
    final = attempts[-1]
    audit.equal(final.get("status_code"), 200, f"{label}: final HTTP status")
    audit.check(
        "length" not in (final.get("finish_reasons") or []),
        f"{label}: final request did not finish by length",
    )


def validate_row(audit, args, row, record, v8_row, manual, template, utils):
    line = row.get("line")
    label = f"line {line}"
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    target = sources[target_index]
    paragraphs, construction_error = enclosing_paragraphs(
        target,
        v8_row["screen"]["passages"],
        args.max_paragraph_chars,
        args.max_context_chars,
    )
    expected_active = manual["state"] == "accept"
    expected_target = (
        f"{shared_prefix(record['query'], paragraphs)}\n\n{target}"
        if expected_active
        else target
    )
    expected_sources = list(sources)
    expected_sources[target_index] = expected_target
    expected_prompt = build_answer_prompt(template, record["query"], expected_sources)

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("v8_source", {}).get("screen"), v8_row["screen"], f"{label}: v8 screen")
    audit.equal(
        row.get("v8_source", {}).get("results"),
        {condition: v8_row["results"][condition] for condition in REFERENCE_CONDITIONS},
        f"{label}: v8 reference results",
    )
    results = row.get("results") or {}
    audit.equal(
        tuple(results), REFERENCE_CONDITIONS + (PARAGRAPH_CONDITION,),
        f"{label}: result condition order",
    )
    for condition in REFERENCE_CONDITIONS:
        audit.equal(
            results.get(condition),
            v8_row["results"][condition],
            f"{label}: {condition} retained byte-for-byte",
        )

    result = results.get(PARAGRAPH_CONDITION) or {}
    audit.equal(result.get("condition"), PARAGRAPH_CONDITION, f"{label}: condition")
    audit.equal(result.get("paragraphs"), paragraphs, f"{label}: paragraphs")
    audit.equal(result.get("paragraph_chars"), sum(map(len, paragraphs)), f"{label}: paragraph chars")
    audit.equal(result.get("construction_error"), construction_error, f"{label}: construction error")
    expected_state = "unavailable" if construction_error else manual["state"]
    audit.equal(manual["state"], expected_state, f"{label}: manual availability")
    audit.equal(result.get("manual_state"), manual["state"], f"{label}: manual state")
    audit.equal(result.get("manual_reason"), manual["reason"], f"{label}: manual reason")
    audit.equal(result.get("treatment_active"), expected_active, f"{label}: active")
    audit.equal(result.get("target_source"), expected_target, f"{label}: target source")
    audit.equal(result.get("target_source_sha256"), sha256_text(expected_target), f"{label}: target hash")
    audit.equal(result.get("answer_prompt"), expected_prompt, f"{label}: answer prompt")
    audit.equal(result.get("answer_prompt_sha256"), sha256_text(expected_prompt), f"{label}: prompt hash")
    if expected_active:
        audit.check(expected_target.endswith(target), f"{label}: complete original target retained")
        audit.check(all(paragraph in target for paragraph in paragraphs), f"{label}: exact paragraph grounding")
    else:
        audit.equal(expected_target, target, f"{label}: inactive treatment is exact no-op")

    expected_cache_from = next(
        (
            condition
            for condition in REFERENCE_CONDITIONS
            if v8_row["results"][condition]["answer_prompt_sha256"]
            == sha256_text(expected_prompt)
        ),
        None,
    )
    expected_cache_hit = expected_cache_from is not None
    audit.equal(result.get("answer_cache_hit"), expected_cache_hit, f"{label}: cache hit")
    audit.equal(result.get("answer_cache_from"), expected_cache_from, f"{label}: cache source")
    answers = result.get("answers") or []
    audit.equal(len(answers), args.num_completions, f"{label}: answer count")
    audit.check(all(isinstance(answer, str) and answer for answer in answers), f"{label}: answers nonempty")
    if expected_cache_hit:
        cached = v8_row["results"][expected_cache_from]
        audit.equal(answers, cached["answers"], f"{label}: cached answers")
        audit.equal(result.get("evaluations"), cached["evaluations"], f"{label}: cached evaluations")
    validate_attempts(
        audit,
        result.get("answer_attempts"),
        label,
        require_attempt=not expected_cache_hit,
    )
    recomputed = score_answers(utils, answers, len(sources), target_index)
    audit.check(
        nested_close(result.get("evaluations"), recomputed),
        f"{label}: all official metrics recompute exactly",
    )


def render_report(args, audit, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    active = sum(
        row.get("results", {}).get(PARAGRAPH_CONDITION, {}).get("treatment_active")
        for row in ok
    )
    cache_hits = sum(
        row.get("results", {}).get(PARAGRAPH_CONDITION, {}).get("answer_cache_hit")
        for row in ok
    )
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v9 Context Replay Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Experiment rows: `{len(rows)}/{args.expected_rows}`",
        f"- Active paragraph treatments: `{active}`",
        f"- New answer batches: `{len(ok) - cache_hits}`; reused v8 batches: `{cache_hits}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently reconstructs paragraph availability, target transformations, exact answer prompts, v8 cache reuse, request completion state, and all three pinned official GEO metrics.",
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
    v8_list = [
        row
        for row in load_jsonl(args.v8_jsonl)
        if row.get("status") == "ok" and row.get("screen", {}).get("active")
    ]
    manual_list = load_jsonl(args.manual_audit)
    rows = load_jsonl(args.experiment_jsonl)
    v8_rows = {row.get("line"): row for row in v8_list}
    manual_rows = {row.get("line"): row for row in manual_list}
    experiment_rows = {row.get("line"): row for row in rows}
    expected_lines = sorted(v8_rows)
    audit.equal(len(v8_list), args.expected_rows, "v8 active row count")
    audit.equal(len(v8_rows), len(v8_list), "v8 active lines unique")
    audit.equal(len(manual_list), args.expected_rows, "manual audit row count")
    audit.equal(len(manual_rows), len(manual_list), "manual audit lines unique")
    audit.equal(sorted(manual_rows), expected_lines, "manual audit line coverage")
    audit.equal(len(rows), args.expected_rows, "experiment row count")
    audit.equal(len(experiment_rows), len(rows), "experiment lines unique")
    audit.equal(sorted(experiment_rows), expected_lines, "experiment line coverage")

    with tempfile.TemporaryDirectory(prefix="geo-v9-validation-") as temp_dir:
        resolved, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config = expected_config(args, resolved)
        for line in expected_lines:
            row = experiment_rows.get(line)
            if row is None:
                continue
            audit.equal(row.get("config"), config, f"line {line}: pinned config")
            validate_row(
                audit,
                args,
                row,
                dataset[line - 1],
                v8_rows[line],
                manual_rows[line],
                generative_le.query_prompt,
                utils,
            )

    report = render_report(args, audit, rows)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    if audit.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
