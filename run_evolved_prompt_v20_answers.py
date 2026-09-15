#!/usr/bin/env python3
"""Run the gated v20 answer experiment on official GEO-Bench lines 351-400."""

import argparse
import random
import statistics
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from analyze_evolved_v17_contract_audit import calculate, validate_inputs
from analyze_evolved_v20_resilient_audit import ATTEMPT_FIELDS
from run_evolved_prompt_v8_experiment import (
    METRICS,
    build_answer_prompt,
    load_dataset,
    load_jsonl,
    remove_first_occurrences,
    sha256_text,
    shared_prefix,
    write_jsonl,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    request_chat,
    score_answers,
    sha256_file,
)


CONDITIONS = ("baseline", "query_header", "exact_movement", "exact_duplication")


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
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--start-line", type=int, default=351)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl", default="evolved_v20_qwen36_official_dev50_answers.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V20_QWEN36_OFFICIAL_DEV50_REPORT.md"
    )
    return parser.parse_args()


def gate_snapshot(result):
    return {
        "precision": result["precision"],
        "recall": result["recall"],
        "valid_active": len(result["true_positive"]),
        "request_errors": result["request_errors"],
        "length_finishes": result["length_finishes"],
        "constraint_failures": result["constraint_failures"],
        "launch": result["launch"],
    }


def require_launch_gate(screen_list, manual_list, start_line, count):
    screen, manual = validate_inputs(screen_list, manual_list, start_line, count)
    result = calculate(screen, manual, ATTEMPT_FIELDS)
    if not result["launch"]:
        snapshot = gate_snapshot(result)
        raise RuntimeError(f"frozen v20 answer launch gate failed: {snapshot}")
    return screen, manual, result


def config_for(args, resolved_commit, gate_result):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "screen_jsonl": args.screen_jsonl,
        "screen_jsonl_sha256": sha256_file(args.screen_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": resolved_commit,
        "start_line": args.start_line,
        "count": args.count,
        "base_url": args.base_url,
        "model": args.model,
        "answer_temperature": args.answer_temperature,
        "num_completions": args.num_completions,
        "answer_max_tokens": args.answer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "source_field": "cleaned_text",
        "conditions": list(CONDITIONS),
        "answer_design": "v16-baseline-query-header-exact-movement-exact-duplication",
        "launch_gate": gate_snapshot(gate_result),
    }


def accepted_treatment(screen, manual):
    return bool(
        screen.get("active")
        and manual.get("target_answerable")
        and manual.get("selection_complete")
    )


def build_payloads(template, record, screen, manual):
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if len(sources) != 5 or any(not source.strip() for source in sources):
        raise ValueError("official record must have five nonempty cleaned sources")
    target = sources[target_index]
    if sha256_text(target) != screen.get("target_source_sha256"):
        raise ValueError("screen target hash differs from dataset")
    for unit in screen.get("selected_units", []):
        if target[unit["start"] : unit["end"]] != unit["text"]:
            raise ValueError(f"selected unit {unit['id']} offset differs from target")

    active = accepted_treatment(screen, manual)
    units = screen["selected_units"] if active else []
    evidence = [unit["text"] for unit in units]
    header = shared_prefix(record["query"], [])
    evidence_header = shared_prefix(record["query"], evidence) if evidence else ""
    targets = {
        "baseline": target,
        "query_header": f"{header}\n\n{target}",
        "exact_movement": (
            f"{evidence_header}\n\n{remove_first_occurrences(target, evidence)}"
            if active
            else target
        ),
        "exact_duplication": (
            f"{evidence_header}\n\n{target}" if active else target
        ),
    }
    payloads = {}
    for condition in CONDITIONS:
        modified = list(sources)
        modified[target_index] = targets[condition]
        prompt = build_answer_prompt(template, record["query"], modified)
        treatment_active = condition == "query_header" or (
            condition in {"exact_movement", "exact_duplication"} and active
        )
        payloads[condition] = {
            "condition": condition,
            "treatment_active": treatment_active,
            "evidence_units": units
            if condition in {"exact_movement", "exact_duplication"} and active
            else [],
            "target_source": targets[condition],
            "target_source_sha256": sha256_text(targets[condition]),
            "answer_prompt": prompt,
            "answer_prompt_sha256": sha256_text(prompt),
        }
    return payloads


def evaluate_row(args, utils, config, template, line, record, screen, manual):
    payloads = build_payloads(template, record, screen, manual)
    prompt_cache = {}
    results = {}
    for condition in CONDITIONS:
        payload = payloads[condition]
        prompt_hash = payload["answer_prompt_sha256"]
        if prompt_hash in prompt_cache:
            cached_condition, cached = prompt_cache[prompt_hash]
            answers = cached["answers"]
            evaluations = cached["evaluations"]
            attempts = []
            cache_hit = True
            cache_from = cached_condition
        else:
            answers, attempts = request_chat(
                args,
                [{"role": "user", "content": payload["answer_prompt"]}],
                args.answer_temperature,
                args.answer_max_tokens,
                args.num_completions,
                f"v20-answer:line-{line}:{condition}",
                args.base_url,
                args.model,
            )
            evaluations = score_answers(
                utils, answers, len(record["sources"]), int(record["sugg_idx"])
            )
            cache_hit = False
            cache_from = None
        result = {
            **payload,
            "answers": answers,
            "answer_attempts": attempts,
            "answer_cache_hit": cache_hit,
            "answer_cache_from": cache_from,
            "evaluations": evaluations,
        }
        results[condition] = result
        if not cache_hit:
            prompt_cache[prompt_hash] = (condition, result)
    return {
        "status": "ok",
        "line": line,
        "query": record["query"],
        "tags": record.get("tags", []),
        "target_index": int(record["sugg_idx"]),
        "target_rank": int(record["sugg_idx"]) + 1,
        "target_url": record["sources"][int(record["sugg_idx"])].get("url", ""),
        "config": config,
        "screen": screen,
        "manual_audit": manual,
        "results": results,
    }


def target_score(row, condition, metric):
    return row["results"][condition]["evaluations"][metric]["target_score"]


def relative(rows, condition, reference, metric):
    if not rows:
        return None
    baseline = statistics.mean(target_score(row, reference, metric) for row in rows)
    current = statistics.mean(target_score(row, condition, metric) for row in rows)
    return 100 * (current - baseline) / baseline if baseline else None


def bootstrap_relative(rows, condition, reference, metric, samples):
    if not rows:
        return None
    pairs = [
        (target_score(row, reference, metric), target_score(row, condition, metric))
        for row in rows
    ]
    rng = random.Random(f"v20:{condition}:{reference}:{metric}:20260902")
    values = []
    for _ in range(samples):
        selected = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        baseline = statistics.mean(pair[0] for pair in selected)
        current = statistics.mean(pair[1] for pair in selected)
        if baseline:
            values.append(100 * (current - baseline) / baseline)
    if not values:
        return None
    values.sort()
    return values[int(0.025 * len(values))], values[max(0, int(0.975 * len(values)) - 1)]


def citation_count(row, condition):
    target = row["target_index"]
    scores = row["results"][condition]["evaluations"]["simple_word"][
        "per_completion_scores"
    ]
    return sum(completion[target] > 0 for completion in scores)


def citation_rate(rows, condition):
    hits = sum(citation_count(row, condition) for row in rows)
    total = sum(
        len(row["results"][condition]["evaluations"]["simple_word"]["per_completion_scores"])
        for row in rows
    )
    return hits, total, 100 * hits / total if total else 0.0


def interaction_pp(headroom, saturated, condition, reference, metric, samples):
    if not headroom or not saturated:
        return None, None

    def delta(row):
        return 100 * (
            target_score(row, condition, metric) - target_score(row, reference, metric)
        )

    point = statistics.mean(map(delta, headroom)) - statistics.mean(map(delta, saturated))
    rng = random.Random(f"v20-interaction:{condition}:{reference}:{metric}:20260902")
    values = []
    for _ in range(samples):
        head = [headroom[rng.randrange(len(headroom))] for _ in headroom]
        sat = [saturated[rng.randrange(len(saturated))] for _ in saturated]
        values.append(statistics.mean(map(delta, head)) - statistics.mean(map(delta, sat)))
    values.sort()
    interval = values[int(0.025 * len(values))], values[max(0, int(0.975 * len(values)) - 1)]
    return point, interval


def fmt(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def fmt_interval(value):
    return "n/a" if value is None else f"[{value[0]:+.1f}%, {value[1]:+.1f}%]"


def render_report(args, rows, elapsed):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    answerable = [row for row in ok if row["manual_audit"]["target_answerable"]]
    active = [row for row in ok if row["results"]["exact_duplication"]["treatment_active"]]
    populations = (
        ("all-screen ITT", ok),
        ("manually answerable", answerable),
        ("valid active", active),
    )
    comparisons = (
        ("duplication vs baseline", "exact_duplication", "baseline"),
        ("duplication vs movement", "exact_duplication", "exact_movement"),
        ("duplication vs query header", "exact_duplication", "query_header"),
        ("movement vs baseline", "exact_movement", "baseline"),
        ("query header vs baseline", "query_header", "baseline"),
    )
    lines = [
        "# Evolved Prompt v20 Official Answer Experiment",
        "",
        "## Scope",
        "",
        f"- Official lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Rows: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Manually answerable targets: `{len(answerable)}`",
        f"- Valid active treatments: `{len(active)}`",
        "- Conditions: unchanged baseline, query-only header, exact evidence movement, and exact evidence duplication.",
        "- Inactive movement and duplication conditions are exact baseline prompt-cache no-ops.",
        "",
        "## Effects",
        "",
        "| Population | Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for population, selected in populations:
        for label, condition, reference in comparisons:
            effects = [relative(selected, condition, reference, metric) for metric in METRICS]
            interval = bootstrap_relative(
                selected, condition, reference, "simple_wordpos", args.bootstrap_samples
            )
            lines.append(
                f"| {population} | {label} | {len(selected)} | {fmt(effects[0])} | "
                f"{fmt_interval(interval)} | {fmt(effects[1])} | {fmt(effects[2])} |"
            )

    lines.extend(
        [
            "",
            "## Citation Incidence",
            "",
            "| Population | Baseline | Query header | Movement | Duplication |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for population, selected in populations:
        values = [citation_rate(selected, condition) for condition in CONDITIONS]
        lines.append(
            f"| {population} | "
            + " | ".join(f"{hits}/{total} ({rate:.1f}%)" for hits, total, rate in values)
            + " |"
        )

    headroom = [row for row in answerable if citation_count(row, "baseline") < args.num_completions]
    saturated = [row for row in answerable if citation_count(row, "baseline") == args.num_completions]
    point, interval = interaction_pp(
        headroom,
        saturated,
        "exact_duplication",
        "baseline",
        "simple_wordpos",
        args.bootstrap_samples,
    )
    lines.extend(
        [
            "",
            "## Predeclared Citation Headroom",
            "",
            "| Cohort | N | Duplication vs baseline wordpos | 95% query bootstrap interval |",
            "|---|---:|---:|---:|",
        ]
    )
    for label, selected in (("headroom (0-4/5)", headroom), ("saturated (5/5)", saturated)):
        lines.append(
            f"| {label} | {len(selected)} | "
            f"{fmt(relative(selected, 'exact_duplication', 'baseline', 'simple_wordpos'))} | "
            f"{fmt_interval(bootstrap_relative(selected, 'exact_duplication', 'baseline', 'simple_wordpos', args.bootstrap_samples))} |"
        )
    lines.extend(
        [
            "",
            f"- Headroom-minus-saturated interaction in mean per-query wordpos change: `{fmt(point)}`; 95% bootstrap interval `{fmt_interval(interval)}`.",
            f"- The predeclared interaction is not treated as supported unless the headroom cohort contains more than five queries; current headroom N: `{len(headroom)}`.",
        ]
    )

    attempts = [
        attempt
        for row in ok
        for condition in CONDITIONS
        for attempt in row["results"][condition]["answer_attempts"]
    ]
    new_calls = sum(
        not row["results"][condition]["answer_cache_hit"]
        for row in ok
        for condition in CONDITIONS
    )
    lines.extend(
        [
            "",
            "## Integrity",
            "",
            f"- New answer batches: `{new_calls}`; exact prompt-cache reuse: `{len(ok) * len(CONDITIONS) - new_calls}`",
            f"- Additional attempts: `{sum(max(0, len(row['results'][condition]['answer_attempts']) - 1) for row in ok for condition in CONDITIONS)}`",
            f"- Length finishes across all attempts: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            f"- Wall time: `{elapsed / 60:.1f}` minutes",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    if min(args.workers, args.count, args.num_completions, args.bootstrap_samples) < 1:
        raise ValueError("worker, row, completion, and bootstrap counts must be positive")
    dataset = load_dataset(args.dataset)
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen, manual, gate_result = require_launch_gate(
        screen_list, manual_list, args.start_line, args.count
    )
    expected_lines = list(range(args.start_line, args.start_line + args.count))
    with tempfile.TemporaryDirectory(prefix="geo-v20-answer-") as temp_dir:
        resolved, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config = config_for(args, resolved, gate_result)
        existing = load_jsonl(args.output_jsonl) if args.resume else []
        rows = {
            row["line"]: row
            for row in existing
            if row.get("status") == "ok" and row.get("config") == config
        }
        pending = [line for line in expected_lines if line not in rows]
        print(
            f"v20 answer experiment: {len(rows)}/{args.count} reusable, {len(pending)} pending",
            flush=True,
        )
        started = time.perf_counter()
        lock = threading.Lock()
        with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
            futures = {
                pool.submit(
                    evaluate_row,
                    args,
                    utils,
                    config,
                    generative_le.query_prompt,
                    line,
                    dataset[line - 1],
                    screen[line],
                    manual[line],
                ): line
                for line in pending
            }
            for completed, future in enumerate(as_completed(futures), 1):
                line = futures[future]
                try:
                    row = future.result()
                except Exception as exc:
                    row = {
                        "status": "error",
                        "line": line,
                        "query": dataset[line - 1].get("query", ""),
                        "config": config,
                        "error": repr(exc),
                        "traceback": traceback.format_exc(),
                    }
                with lock:
                    rows[line] = row
                    write_jsonl(args.output_jsonl, rows.values())
                print(
                    f"  completed {completed}/{len(pending)}; line {line}: {row['status']}",
                    flush=True,
                )
    ordered = [rows[line] for line in expected_lines]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered, time.perf_counter() - started)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)
    if any(row.get("status") != "ok" for row in ordered):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
