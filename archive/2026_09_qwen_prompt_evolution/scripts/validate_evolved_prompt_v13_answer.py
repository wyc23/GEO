#!/usr/bin/env python3
"""Independently validate the v13 grounded direct-answer replay."""

import argparse
import math
import tempfile
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    build_answer_prompt,
    load_dataset,
    load_jsonl,
    sha256_text,
)
from run_evolved_prompt_v12_extract_replay import CONDITIONS as V12_REFERENCES
from run_evolved_prompt_v13_answer_replay import DIRECT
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
        "--v12-jsonl", default="evolved_prompt_v12_qwen36_extract_dev20.jsonl"
    )
    parser.add_argument(
        "--screen-jsonl", default="evolved_v13_direct_answer_dev20_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v13_direct_answer_manual_audit.jsonl"
    )
    parser.add_argument(
        "--experiment-jsonl", default="evolved_prompt_v13_qwen36_direct_dev20.jsonl"
    )
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--start-line", type=int, default=51)
    parser.add_argument("--expected-rows", type=int, default=20)
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V13_QWEN36_DIRECT_DEV20_VALIDATION.md"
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
        "v12_jsonl": args.v12_jsonl,
        "v12_jsonl_sha256": sha256_file(args.v12_jsonl),
        "screen_jsonl": args.screen_jsonl,
        "screen_jsonl_sha256": sha256_file(args.screen_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": resolved,
        "start_line": args.start_line,
        "count": args.expected_rows,
        "base_url": args.base_url,
        "model": args.model,
        "answer_temperature": args.answer_temperature,
        "num_completions": args.num_completions,
        "answer_max_tokens": args.answer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "source_field": "cleaned_text",
        "reference_conditions": list(V12_REFERENCES),
        "condition": DIRECT,
        "development_gate": "v13_machine_active_and_manual_accept",
        "application": "prepend_grounded_direct_answer_and_exact_evidence_to_full_target",
    }


def make_prefix(query, answer, units):
    evidence = "\n".join(f"- {unit['text']}" for unit in units)
    return (
        "# Direct Answer to the Query\n\n"
        f"Question: {query}\n\n"
        f"Answer: {answer}\n\n"
        "# Verbatim Supporting Evidence\n\n"
        f"{evidence}"
    )


def validate_attempts(audit, attempts, label, required):
    audit.check(isinstance(attempts, list), f"{label}: attempts list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), required, f"{label}: API attempt presence")
    if attempts:
        audit.equal(attempts[-1].get("status_code"), 200, f"{label}: final HTTP status")
        audit.check(
            "length" not in (attempts[-1].get("finish_reasons") or []),
            f"{label}: no terminal length finish",
        )


def validate_row(audit, args, row, record, screen, manual, v12, template, utils):
    line = row.get("line")
    label = f"line {line}"
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    target = sources[target_index]
    active = bool(screen["active"] and manual["state"] == "accept")
    if active:
        prefix = make_prefix(record["query"], screen["direct_answer"], screen["selected_units"])
        expected_target = f"{prefix}\n\n# Full Source\n\n{target}"
    else:
        prefix = ""
        expected_target = target
    modified = list(sources)
    modified[target_index] = expected_target
    expected_prompt = build_answer_prompt(template, record["query"], modified)
    prompt_hash = sha256_text(expected_prompt)

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("screen"), screen, f"{label}: embedded screen")
    audit.equal(row.get("manual_audit"), manual, f"{label}: embedded manual audit")
    audit.equal(row.get("v12_config"), v12["config"], f"{label}: v12 config")
    audit.equal(sha256_text(target), screen["target_source_sha256"], f"{label}: target hash")
    for unit in screen["selected_units"]:
        audit.equal(
            target[unit["start"] : unit["end"]], unit["text"],
            f"{label}: unit {unit['id']} exact offset",
        )

    results = row.get("results") or {}
    audit.equal(tuple(results), V12_REFERENCES + (DIRECT,), f"{label}: condition order")
    for condition in V12_REFERENCES:
        audit.equal(
            results.get(condition), v12["results"][condition],
            f"{label}: {condition} exact v12 reuse",
        )
    result = results.get(DIRECT) or {}
    cache_from = next(
        (
            condition
            for condition in V12_REFERENCES
            if v12["results"][condition]["answer_prompt_sha256"] == prompt_hash
        ),
        None,
    )
    audit.equal(result.get("condition"), DIRECT, f"{label}: condition")
    audit.equal(result.get("treatment_active"), active, f"{label}: activity")
    audit.equal(result.get("direct_answer"), screen["direct_answer"] if active else "", f"{label}: direct answer")
    audit.equal(result.get("evidence_units"), screen["selected_units"] if active else [], f"{label}: evidence units")
    audit.equal(result.get("prefix"), prefix, f"{label}: prefix")
    audit.equal(result.get("target_source"), expected_target, f"{label}: target")
    audit.equal(result.get("target_source_sha256"), sha256_text(expected_target), f"{label}: target hash")
    audit.equal(result.get("answer_prompt"), expected_prompt, f"{label}: prompt")
    audit.equal(result.get("answer_prompt_sha256"), prompt_hash, f"{label}: prompt hash")
    audit.equal(result.get("answer_cache_hit"), cache_from is not None, f"{label}: cache hit")
    audit.equal(result.get("answer_cache_from"), cache_from, f"{label}: cache source")
    answers = result.get("answers") or []
    audit.equal(len(answers), args.num_completions, f"{label}: answer count")
    audit.check(all(isinstance(answer, str) and answer.strip() for answer in answers), f"{label}: answers nonempty")
    validate_attempts(audit, result.get("answer_attempts"), label, cache_from is None)
    if cache_from is not None:
        cached = v12["results"][cache_from]
        audit.equal(answers, cached["answers"], f"{label}: cached answers")
        audit.equal(result.get("evaluations"), cached["evaluations"], f"{label}: cached metrics")
    if active:
        audit.check(expected_target.endswith(target), f"{label}: full target retained")
        audit.check(screen["direct_answer"] in prefix, f"{label}: direct answer retained")
    else:
        audit.equal(expected_target, target, f"{label}: inactive exact no-op")
    recomputed = score_answers(utils, answers, len(sources), target_index)
    audit.check(
        nested_close(result.get("evaluations"), recomputed),
        f"{label}: official metrics recompute exactly",
    )


def render_report(args, audit, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    active = sum(
        bool(row.get("results", {}).get(DIRECT, {}).get("treatment_active"))
        for row in ok
    )
    cache_hits = sum(
        bool(row.get("results", {}).get(DIRECT, {}).get("answer_cache_hit"))
        for row in ok
    )
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v13 Grounded Direct-Answer Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Experiment rows: `{len(rows)}/{args.expected_rows}`",
        f"- Active direct-answer prefixes: `{active}`",
        f"- New answer batches: `{len(ok) - cache_hits}`; exact baseline reuses: `{cache_hits}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently reconstructs every v13 target and official prompt from the generated answer and exact dataset offsets, verifies byte-identical reuse of all v12 references and inactive baselines, checks request completion, and recomputes all pinned official metrics from saved answers.",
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
    v12_list = load_jsonl(args.v12_jsonl)
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    rows = load_jsonl(args.experiment_jsonl)
    v12 = {row.get("line"): row for row in v12_list}
    screen = {row.get("line"): row for row in screen_list}
    manual = {row.get("line"): row for row in manual_list}
    experiment = {row.get("line"): row for row in rows}
    expected_lines = list(range(args.start_line, args.start_line + args.expected_rows))
    for name, source_list, source_map in (
        ("v12", v12_list, v12),
        ("screen", screen_list, screen),
        ("manual", manual_list, manual),
        ("experiment", rows, experiment),
    ):
        audit.equal(len(source_list), args.expected_rows, f"{name} row count")
        audit.equal(len(source_map), len(source_list), f"{name} lines unique")
        audit.equal(sorted(source_map), expected_lines, f"{name} line coverage")
    with tempfile.TemporaryDirectory(prefix="geo-v13-answer-validation-") as temp_dir:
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
                screen[line],
                manual[line],
                v12[line],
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
