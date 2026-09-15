#!/usr/bin/env python3
"""Independently reconstruct and validate the v20 answer experiment."""

import argparse
import math
import tempfile
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_dataset, load_jsonl, sha256_text
from run_evolved_prompt_v20_answers import (
    CONDITIONS,
    accepted_treatment,
    build_payloads,
    config_for,
    require_launch_gate,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    score_answers,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v20.md")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v20_resilient_official_dev50_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit",
        default="evolved_v20_resilient_official_dev50_manual_audit.jsonl",
    )
    parser.add_argument(
        "--experiment-jsonl", default="evolved_v20_qwen36_official_dev50_answers.jsonl"
    )
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--start-line", type=int, default=351)
    parser.add_argument("--expected-rows", type=int, default=50)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V20_QWEN36_OFFICIAL_DEV50_VALIDATION.md"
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


def validate_attempts(audit, attempts, label, require_attempt):
    audit.check(isinstance(attempts, list), f"{label}: attempts is a list")
    if not isinstance(attempts, list):
        return
    audit.equal(bool(attempts), require_attempt, f"{label}: API attempt presence")
    if attempts:
        final = attempts[-1]
        audit.equal(final.get("status_code"), 200, f"{label}: final HTTP status")
        finish = final.get("finish_reasons") or []
        audit.check(bool(finish), f"{label}: final finish reason present")
        audit.check(all(reason == "stop" for reason in finish), f"{label}: final finish is stop")


def validate_row(audit, args, row, record, screen, manual, template, utils, config):
    line = row.get("line")
    label = f"line {line}"
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    target = sources[target_index]
    payloads = build_payloads(template, record, screen, manual)

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("config"), config, f"{label}: config")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("tags"), record.get("tags", []), f"{label}: tags")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(
        row.get("target_url"), record["sources"][target_index].get("url", ""), f"{label}: target URL"
    )
    audit.equal(row.get("screen"), screen, f"{label}: embedded screen")
    audit.equal(row.get("manual_audit"), manual, f"{label}: embedded manual audit")
    audit.equal(sha256_text(target), screen.get("target_source_sha256"), f"{label}: target hash")
    audit.equal(len(sources), 5, f"{label}: source count")
    audit.check(all(source.strip() for source in sources), f"{label}: sources nonempty")

    selected_ids = []
    for unit in screen.get("selected_units", []):
        selected_ids.append(unit["id"])
        audit.equal(
            target[unit["start"] : unit["end"]], unit["text"],
            f"{label}: selected unit {unit['id']} exact offset",
        )
    audit.equal(len(selected_ids), len(set(selected_ids)), f"{label}: selected IDs unique")

    results = row.get("results") or {}
    audit.equal(tuple(results), CONDITIONS, f"{label}: condition order")
    first_condition_by_prompt = {}
    for condition in CONDITIONS:
        expected = payloads[condition]
        result = results.get(condition) or {}
        condition_label = f"{label} {condition}"
        prompt_hash = expected["answer_prompt_sha256"]
        cache_from = first_condition_by_prompt.get(prompt_hash)

        for field in (
            "condition",
            "treatment_active",
            "evidence_units",
            "target_source",
            "target_source_sha256",
            "answer_prompt",
            "answer_prompt_sha256",
        ):
            audit.equal(result.get(field), expected[field], f"{condition_label}: {field}")
        audit.equal(result.get("answer_cache_hit"), cache_from is not None, f"{condition_label}: cache hit")
        audit.equal(result.get("answer_cache_from"), cache_from, f"{condition_label}: cache source")

        answers = result.get("answers") or []
        audit.equal(len(answers), args.num_completions, f"{condition_label}: answer count")
        audit.check(
            all(isinstance(answer, str) and answer.strip() for answer in answers),
            f"{condition_label}: answers nonempty",
        )
        validate_attempts(
            audit,
            result.get("answer_attempts"),
            condition_label,
            require_attempt=cache_from is None,
        )
        if cache_from is not None:
            audit.equal(answers, results[cache_from]["answers"], f"{condition_label}: cached answers")
            audit.equal(
                result.get("evaluations"),
                results[cache_from]["evaluations"],
                f"{condition_label}: cached metrics",
            )
        recomputed = score_answers(utils, answers, len(sources), target_index)
        audit.check(
            nested_close(result.get("evaluations"), recomputed),
            f"{condition_label}: official metrics recompute exactly",
        )
        first_condition_by_prompt.setdefault(prompt_hash, condition)

    active = accepted_treatment(screen, manual)
    if active:
        audit.check(
            payloads["exact_duplication"]["target_source"].endswith(target),
            f"{label}: active duplication preserves full source",
        )
        audit.check(
            payloads["exact_movement"]["target_source"] != target,
            f"{label}: active movement changes target",
        )
    else:
        audit.equal(
            payloads["exact_movement"]["target_source"], target,
            f"{label}: inactive movement is exact no-op",
        )
        audit.equal(
            payloads["exact_duplication"]["target_source"], target,
            f"{label}: inactive duplication is exact no-op",
        )


def render_report(args, audit, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    active = sum(
        row.get("results", {}).get("exact_duplication", {}).get("treatment_active", False)
        for row in ok
    )
    cache_hits = sum(
        result.get("answer_cache_hit", False)
        for row in ok
        for result in row.get("results", {}).values()
    )
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v20 Answer Experiment Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Experiment rows: `{len(rows)}/{args.expected_rows}`",
        f"- Valid active evidence treatments: `{active}`",
        f"- Exact prompt-cache reuses: `{cache_hits}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently rechecks the frozen launch gate, reconstructs all four target-source transformations and pinned official answer prompts, verifies source-unit offsets, request completion, and exact prompt-cache reuse, and recomputes all three official GEO metrics from every saved answer.",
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
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    rows = load_jsonl(args.experiment_jsonl)
    screen, manual, gate_result = require_launch_gate(
        screen_list, manual_list, args.start_line, args.expected_rows
    )
    experiment = {row.get("line"): row for row in rows}
    expected_lines = list(range(args.start_line, args.start_line + args.expected_rows))
    audit.equal(len(rows), args.expected_rows, "experiment row count")
    audit.equal(len(experiment), len(rows), "experiment lines unique")
    audit.equal(sorted(experiment), expected_lines, "experiment line coverage")

    with tempfile.TemporaryDirectory(prefix="geo-v20-answer-validation-") as temp_dir:
        resolved, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config_args = argparse.Namespace(
            dataset=args.dataset,
            prompt_file=args.prompt_file,
            screen_jsonl=args.screen_jsonl,
            manual_audit=args.manual_audit,
            start_line=args.start_line,
            count=args.expected_rows,
            base_url=args.base_url,
            model=args.model,
            answer_temperature=args.answer_temperature,
            num_completions=args.num_completions,
            answer_max_tokens=args.answer_max_tokens,
            adaptive_max_tokens=args.adaptive_max_tokens,
        )
        config = config_for(config_args, resolved, gate_result)
        for line in expected_lines:
            row = experiment.get(line)
            if row is not None:
                validate_row(
                    audit,
                    args,
                    row,
                    dataset[line - 1],
                    screen[line],
                    manual[line],
                    generative_le.query_prompt,
                    utils,
                    config,
                )
    report = render_report(args, audit, rows)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    if audit.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
