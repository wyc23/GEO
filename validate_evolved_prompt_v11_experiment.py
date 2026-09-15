#!/usr/bin/env python3
"""Independently validate the v11 held-out ID-evidence answer experiment."""

import argparse
import math
import tempfile
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    build_answer_prompt,
    load_dataset,
    load_jsonl,
    sha256_text,
    shared_prefix,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    score_answers,
    sha256_file,
)


CONDITIONS = ("baseline", "query_header", "id_evidence_expansion")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v11_ids_official_heldout20_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v11_ids_official_heldout20_manual_audit.jsonl"
    )
    parser.add_argument(
        "--experiment-jsonl",
        default="evolved_prompt_v11_qwen36_official_heldout20.jsonl",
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
        "--output",
        default="EVOLVED_PROMPT_V11_QWEN36_OFFICIAL_HELDOUT20_VALIDATION.md",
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
        "conditions": list(CONDITIONS),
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


def expected_payloads(record, screen, manual, template):
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    target = sources[target_index]
    evidence = [unit["text"] for unit in screen["selected_units"]]
    active = bool(screen["active"] and manual["state"] == "accept")
    targets = {
        "baseline": target,
        "query_header": f"{shared_prefix(record['query'], [])}\n\n{target}",
        "id_evidence_expansion": (
            f"{shared_prefix(record['query'], evidence)}\n\n{target}" if active else target
        ),
    }
    payloads = {}
    for condition in CONDITIONS:
        modified = list(sources)
        modified[target_index] = targets[condition]
        payloads[condition] = {
            "target": targets[condition],
            "prompt": build_answer_prompt(template, record["query"], modified),
            "active": condition == "query_header"
            or (condition == "id_evidence_expansion" and active),
            "units": screen["selected_units"]
            if condition == "id_evidence_expansion" and active
            else [],
        }
    return sources, target, active, payloads


def validate_row(audit, args, row, record, screen, manual, template, utils):
    line = row.get("line")
    label = f"line {line}"
    target_index = int(record["sugg_idx"])
    sources, target, active, payloads = expected_payloads(
        record, screen, manual, template
    )

    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("target_index"), target_index, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_index + 1, f"{label}: target rank")
    audit.equal(row.get("screen"), screen, f"{label}: embedded screen")
    audit.equal(row.get("manual_audit"), manual, f"{label}: embedded manual audit")
    audit.equal(sha256_text(target), screen["target_source_sha256"], f"{label}: source hash")
    audit.equal(len(sources), 5, f"{label}: source count")
    audit.check(all(source.strip() for source in sources), f"{label}: sources nonempty")

    selected_ids = []
    for unit in screen["selected_units"]:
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
        prompt_hash = sha256_text(expected["prompt"])
        target_hash = sha256_text(expected["target"])
        cache_from = first_condition_by_prompt.get(prompt_hash)

        audit.equal(result.get("condition"), condition, f"{condition_label}: name")
        audit.equal(
            result.get("treatment_active"), expected["active"],
            f"{condition_label}: activity",
        )
        audit.equal(
            result.get("evidence_units"), expected["units"],
            f"{condition_label}: evidence units",
        )
        audit.equal(result.get("target_source"), expected["target"], f"{condition_label}: target")
        audit.equal(result.get("target_source_sha256"), target_hash, f"{condition_label}: target hash")
        audit.equal(result.get("answer_prompt"), expected["prompt"], f"{condition_label}: prompt")
        audit.equal(result.get("answer_prompt_sha256"), prompt_hash, f"{condition_label}: prompt hash")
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
                result.get("evaluations"), results[cache_from]["evaluations"],
                f"{condition_label}: cached metrics",
            )
        recomputed = score_answers(utils, answers, len(sources), target_index)
        audit.check(
            nested_close(result.get("evaluations"), recomputed),
            f"{condition_label}: official metrics recompute exactly",
        )
        first_condition_by_prompt.setdefault(prompt_hash, condition)

    if active:
        audit.check(
            payloads["id_evidence_expansion"]["target"].endswith(target),
            f"{label}: active expansion retains original source",
        )
    else:
        audit.equal(
            payloads["id_evidence_expansion"]["target"], target,
            f"{label}: inactive evidence is exact no-op",
        )


def render_report(args, audit, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    active = sum(
        bool(row.get("results", {}).get("id_evidence_expansion", {}).get("treatment_active"))
        for row in ok
    )
    cache_hits = sum(
        bool(result.get("answer_cache_hit"))
        for row in ok
        for result in row.get("results", {}).values()
    )
    status = "PASS" if not audit.failures else "FAIL"
    lines = [
        "# Evolved Prompt v11 Held-Out Experiment Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Experiment rows: `{len(rows)}/{args.expected_rows}`",
        f"- Active manually accepted ID-evidence treatments: `{active}`",
        f"- Exact prompt-cache reuses: `{cache_hits}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator independently reconstructs all three target-source transformations and official answer prompts, verifies ID offsets and the manual activity gate, checks exact prompt-cache reuse and request completion, and recomputes all three pinned official GEO metrics from saved answers.",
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
    screen = {row.get("line"): row for row in screen_list}
    manual = {row.get("line"): row for row in manual_list}
    experiment = {row.get("line"): row for row in rows}
    expected_lines = list(range(args.start_line, args.start_line + args.expected_rows))
    for name, source_list, source_map in (
        ("screen", screen_list, screen),
        ("manual", manual_list, manual),
        ("experiment", rows, experiment),
    ):
        audit.equal(len(source_list), args.expected_rows, f"{name} row count")
        audit.equal(len(source_map), len(source_list), f"{name} lines unique")
        audit.equal(sorted(source_map), expected_lines, f"{name} line coverage")

    with tempfile.TemporaryDirectory(prefix="geo-v11-answer-validation-") as temp_dir:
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
