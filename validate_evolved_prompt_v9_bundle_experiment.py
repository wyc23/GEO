#!/usr/bin/env python3
"""Independently validate the v9 generated-bundle answer experiment."""

import argparse
import math
import tempfile
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    build_answer_prompt,
    load_dataset,
    load_jsonl,
    shared_prefix,
)
from run_evolved_prompt_v9_bundle_experiment import (
    ALL_REFERENCES,
    BUNDLE_CONDITION,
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
        "--context-jsonl", default="evolved_prompt_v9_qwen36_context_dev18.jsonl"
    )
    parser.add_argument(
        "--screen-jsonl", default="evolved_v9_generated_bundle_dev18_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v9_generated_bundle_manual_audit.jsonl"
    )
    parser.add_argument(
        "--experiment-jsonl",
        default="evolved_prompt_v9_qwen36_generated_bundle_dev18.jsonl",
    )
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--expected-rows", type=int, default=18)
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_VALIDATION.md",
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


def expected_config(args, resolved):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "context_jsonl": args.context_jsonl,
        "context_jsonl_sha256": sha256_file(args.context_jsonl),
        "screen_jsonl": args.screen_jsonl,
        "screen_jsonl_sha256": sha256_file(args.screen_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": resolved,
        "base_url": args.base_url,
        "model": args.model,
        "answer_temperature": args.answer_temperature,
        "num_completions": args.num_completions,
        "answer_max_tokens": args.answer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "source_field": "cleaned_text",
        "condition": BUNDLE_CONDITION,
        "development_gate": "machine_active_and_manual_accept",
    }


def validate_attempts(audit, attempts, label, require_attempt):
    audit.check(isinstance(attempts, list), f"{label}: attempts is a list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), require_attempt, f"{label}: API attempt presence")
    if attempts:
        final = attempts[-1]
        audit.equal(final.get("status_code"), 200, f"{label}: final HTTP status")
        audit.check(
            "length" not in (final.get("finish_reasons") or []),
            f"{label}: final request did not finish by length",
        )


def validate_row(audit, args, row, record, context, screen, manual, template, utils):
    line = row.get("line")
    label = f"line {line}"
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    target = sources[target_index]
    passages = screen["context_passages"] + screen["answer_passages"]
    active = bool(screen["active"] and manual["state"] == "accept")
    expected_target = (
        f"{shared_prefix(record['query'], passages)}\n\n{target}" if active else target
    )
    expected_sources = list(sources)
    expected_sources[target_index] = expected_target
    expected_prompt = build_answer_prompt(template, record["query"], expected_sources)

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("screen"), screen, f"{label}: embedded screen")
    audit.equal(row.get("manual_audit"), manual, f"{label}: embedded manual audit")
    expected_references = {
        condition: context["results"][condition] for condition in ALL_REFERENCES
    }
    audit.equal(
        row.get("context_source", {}).get("results"),
        expected_references,
        f"{label}: context references",
    )
    results = row.get("results") or {}
    audit.equal(
        tuple(results), ALL_REFERENCES + (BUNDLE_CONDITION,), f"{label}: condition order"
    )
    for condition in ALL_REFERENCES:
        audit.equal(results.get(condition), expected_references[condition], f"{label}: {condition} exact reuse")

    result = results.get(BUNDLE_CONDITION) or {}
    audit.equal(result.get("condition"), BUNDLE_CONDITION, f"{label}: condition")
    audit.equal(result.get("bundle_passages"), passages, f"{label}: bundle passages")
    audit.equal(result.get("bundle_chars"), sum(map(len, passages)), f"{label}: bundle chars")
    audit.equal(result.get("machine_active"), bool(screen["active"]), f"{label}: machine active")
    audit.equal(result.get("manual_state"), manual["state"], f"{label}: manual state")
    audit.equal(result.get("manual_reason"), manual["reason"], f"{label}: manual reason")
    audit.equal(result.get("treatment_active"), active, f"{label}: treatment active")
    audit.equal(result.get("target_source"), expected_target, f"{label}: target source")
    audit.equal(result.get("target_source_sha256"), sha256_text(expected_target), f"{label}: target hash")
    audit.equal(result.get("answer_prompt"), expected_prompt, f"{label}: answer prompt")
    audit.equal(result.get("answer_prompt_sha256"), sha256_text(expected_prompt), f"{label}: prompt hash")
    if active:
        audit.check(expected_target.endswith(target), f"{label}: original target retained")
        audit.check(all(passage in target for passage in passages), f"{label}: exact source passages")
    else:
        audit.equal(expected_target, target, f"{label}: inactive exact no-op")

    expected_cache_from = next(
        (
            condition
            for condition in ALL_REFERENCES
            if context["results"][condition]["answer_prompt_sha256"]
            == sha256_text(expected_prompt)
        ),
        None,
    )
    cache_hit = expected_cache_from is not None
    audit.equal(result.get("answer_cache_hit"), cache_hit, f"{label}: cache hit")
    audit.equal(result.get("answer_cache_from"), expected_cache_from, f"{label}: cache source")
    answers = result.get("answers") or []
    audit.equal(len(answers), args.num_completions, f"{label}: answer count")
    audit.check(all(isinstance(answer, str) and answer for answer in answers), f"{label}: answers nonempty")
    if cache_hit:
        cached = context["results"][expected_cache_from]
        audit.equal(answers, cached["answers"], f"{label}: cached answers")
        audit.equal(result.get("evaluations"), cached["evaluations"], f"{label}: cached metrics")
    validate_attempts(
        audit,
        result.get("answer_attempts"),
        label,
        require_attempt=not cache_hit,
    )
    recomputed = score_answers(utils, answers, len(sources), target_index)
    audit.check(
        nested_close(result.get("evaluations"), recomputed),
        f"{label}: all official metrics recompute exactly",
    )


def render_report(args, audit, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    active = sum(
        row.get("results", {}).get(BUNDLE_CONDITION, {}).get("treatment_active")
        for row in ok
    )
    cache_hits = sum(
        row.get("results", {}).get(BUNDLE_CONDITION, {}).get("answer_cache_hit")
        for row in ok
    )
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v9 Generated-Bundle Experiment Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Experiment rows: `{len(rows)}/{args.expected_rows}`",
        f"- Active generated-bundle treatments: `{active}`",
        f"- New answer batches: `{len(ok) - cache_hits}`; exact reused batches: `{cache_hits}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently reconstructs the manual activity gate, target transformations, exact prompts, all reference and prompt-cache reuse, request completion state, and all three pinned official GEO metrics.",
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
    context_list = load_jsonl(args.context_jsonl)
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    rows = load_jsonl(args.experiment_jsonl)
    context = {row.get("line"): row for row in context_list}
    screen = {row.get("line"): row for row in screen_list}
    manual = {row.get("line"): row for row in manual_list}
    experiment = {row.get("line"): row for row in rows}
    expected_lines = sorted(context)
    for name, source_list, source_map in (
        ("context", context_list, context),
        ("screen", screen_list, screen),
        ("manual", manual_list, manual),
        ("experiment", rows, experiment),
    ):
        audit.equal(len(source_list), args.expected_rows, f"{name} row count")
        audit.equal(len(source_map), len(source_list), f"{name} lines unique")
        audit.equal(sorted(source_map), expected_lines, f"{name} line coverage")
    with tempfile.TemporaryDirectory(prefix="geo-v9-bundle-validation-") as temp_dir:
        resolved, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config = expected_config(args, resolved)
        for line in expected_lines:
            row = experiment.get(line)
            if row is None:
                continue
            audit.equal(row.get("config"), config, f"line {line}: pinned config")
            validate_row(
                audit,
                args,
                row,
                dataset[line - 1],
                context[line],
                screen[line],
                manual[line],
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
