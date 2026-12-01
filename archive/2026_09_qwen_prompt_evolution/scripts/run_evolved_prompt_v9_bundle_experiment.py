#!/usr/bin/env python3
"""Evaluate manually accepted generated v9 bundles on the dev18 rows."""

import argparse
import hashlib
import json
import random
import statistics
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    METRICS,
    build_answer_prompt,
    load_dataset,
    load_jsonl,
    shared_prefix,
)
from run_evolved_prompt_v9_context_replay import (
    PARAGRAPH_CONDITION,
    REFERENCE_CONDITIONS,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    request_chat,
    score_answers,
    sha256_file,
)


BUNDLE_CONDITION = "generated_bundle_expansion"
ALL_REFERENCES = REFERENCE_CONDITIONS + (PARAGRAPH_CONDITION,)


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
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl",
        default="evolved_prompt_v9_qwen36_generated_bundle_dev18.jsonl",
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_REPORT.md"
    )
    return parser.parse_args()


def sha256_text(value):
    return hashlib.sha256((value or "").encode("utf-8")).hexdigest()


def write_jsonl(path, rows):
    path = Path(path)
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item["line"]):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def config_for(args, resolved_commit):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "context_jsonl": args.context_jsonl,
        "context_jsonl_sha256": sha256_file(args.context_jsonl),
        "screen_jsonl": args.screen_jsonl,
        "screen_jsonl_sha256": sha256_file(args.screen_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": resolved_commit,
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


def build_task(template, record, screen, manual):
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if len(sources) != 5 or any(not source.strip() for source in sources):
        raise ValueError("official record must contain five nonempty cleaned sources")
    target = sources[target_index]
    if sha256_text(target) != screen["target_source_sha256"]:
        raise ValueError("screen target source hash differs from dataset")
    passages = screen["context_passages"] + screen["answer_passages"]
    active = bool(screen["active"] and manual["state"] == "accept")
    if active and not passages:
        raise ValueError("active bundle must contain passages")
    transformed = (
        f"{shared_prefix(record['query'], passages)}\n\n{target}" if active else target
    )
    transformed_sources = list(sources)
    transformed_sources[target_index] = transformed
    prompt = build_answer_prompt(template, record["query"], transformed_sources)
    return {
        "bundle_passages": passages,
        "bundle_chars": sum(map(len, passages)),
        "machine_active": bool(screen["active"]),
        "manual_state": manual["state"],
        "manual_reason": manual["reason"],
        "treatment_active": active,
        "target_source": transformed,
        "target_source_sha256": sha256_text(transformed),
        "answer_prompt": prompt,
        "answer_prompt_sha256": sha256_text(prompt),
    }


def evaluate_task(args, utils, config, line, record, context_row, screen, manual, task):
    reused_from = None
    cached = None
    for condition in ALL_REFERENCES:
        candidate = context_row["results"][condition]
        if candidate["answer_prompt_sha256"] == task["answer_prompt_sha256"]:
            reused_from = condition
            cached = candidate
            break
    if cached is not None:
        answers = cached["answers"]
        evaluations = cached["evaluations"]
        attempts = []
        cache_hit = True
    else:
        answers, attempts = request_chat(
            args,
            [{"role": "user", "content": task["answer_prompt"]}],
            args.answer_temperature,
            args.answer_max_tokens,
            args.num_completions,
            f"v9-generated-bundle:line-{line}",
            args.base_url,
            args.model,
        )
        evaluations = score_answers(
            utils, answers, len(record["sources"]), int(record["sugg_idx"])
        )
        cache_hit = False
    result = {
        "condition": BUNDLE_CONDITION,
        **task,
        "answers": answers,
        "answer_attempts": attempts,
        "answer_cache_hit": cache_hit,
        "answer_cache_from": reused_from,
        "evaluations": evaluations,
    }
    return {
        "status": "ok",
        "line": line,
        "query": record["query"],
        "target_index": int(record["sugg_idx"]),
        "target_rank": int(record["sugg_idx"]) + 1,
        "config": config,
        "screen": screen,
        "manual_audit": manual,
        "context_source": {
            "results": {
                condition: context_row["results"][condition]
                for condition in ALL_REFERENCES
            }
        },
        "results": {
            **{
                condition: context_row["results"][condition]
                for condition in ALL_REFERENCES
            },
            BUNDLE_CONDITION: result,
        },
    }


def target_score(row, condition, metric):
    return row["results"][condition]["evaluations"][metric]["target_score"]


def relative_change(rows, condition, reference, metric):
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
    rng = random.Random(f"v9-bundle:{condition}:{reference}:{metric}:20260902")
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
    return (
        values[int(0.025 * len(values))],
        values[max(0, int(0.975 * len(values)) - 1)],
    )


def fmt(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def fmt_interval(value):
    return "n/a" if value is None else f"[{value[0]:+.1f}%, {value[1]:+.1f}%]"


def render_report(args, rows, elapsed):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    active = [row for row in ok if row["results"][BUNDLE_CONDITION]["treatment_active"]]
    controlled = [row for row in active if row["screen"].get("line") and row["context_source"]["results"]["low_relevance_evidence"]["treatment_active"]]
    lines = [
        "# Evolved Prompt v9 Generated-Bundle Answer Experiment",
        "",
        "## Scope",
        "",
        f"- Rows: `{len(ok)}/18`; errors: `{len(errors)}`",
        f"- Machine-active and manually accepted treatments: `{len(active)}/18`",
        "- All reference answer batches are reused byte-for-byte from the validated v9 context replay.",
        "- Inactive generated bundles are exact no-ops and reuse baseline answers.",
        "- This is a post-hoc treatment-on-the-treated development experiment, not a benchmark estimate.",
        "",
        "## Active Generated-Bundle Results",
        "",
        "| Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    comparisons = (
        ("bundle vs baseline", "baseline", active),
        ("bundle vs query header", "query_header", active),
        ("bundle vs v8 answer-only", "v8_expanded_evidence", active),
        ("bundle vs complete paragraph", PARAGRAPH_CONDITION, active),
        ("bundle vs v7 movement", "v7_promoted_evidence", active),
        ("bundle vs valid low evidence", "low_relevance_evidence", controlled),
    )
    for label, reference, comparison_rows in comparisons:
        effects = [
            relative_change(comparison_rows, BUNDLE_CONDITION, reference, metric)
            for metric in METRICS
        ]
        interval = bootstrap_relative(
            comparison_rows,
            BUNDLE_CONDITION,
            reference,
            "simple_wordpos",
            args.bootstrap_samples,
        )
        lines.append(
            f"| {label} | {len(comparison_rows)} | {fmt(effects[0])} | "
            f"{fmt_interval(interval)} | {fmt(effects[1])} | {fmt(effects[2])} |"
        )
    itt = [relative_change(ok, BUNDLE_CONDITION, "baseline", metric) for metric in METRICS]
    itt_interval = bootstrap_relative(
        ok, BUNDLE_CONDITION, "baseline", "simple_wordpos", args.bootstrap_samples
    )
    new_calls = sum(not row["results"][BUNDLE_CONDITION]["answer_cache_hit"] for row in ok)
    attempts = [
        attempt
        for row in ok
        for attempt in row["results"][BUNDLE_CONDITION]["answer_attempts"]
    ]
    lines.extend(
        [
            "",
            "## Strict-Gate Development ITT",
            "",
            "| N | Wordpos | 95% query bootstrap interval | Word | Position |",
            "|---:|---:|---:|---:|---:|",
            f"| {len(ok)} | {fmt(itt[0])} | {fmt_interval(itt_interval)} | {fmt(itt[1])} | {fmt(itt[2])} |",
            "",
            "## Integrity",
            "",
            f"- New answer batches: `{new_calls}`; exact cache reuse: `{len(ok) - new_calls}`",
            f"- Additional attempts: `{sum(max(0, len(row['results'][BUNDLE_CONDITION]['answer_attempts']) - 1) for row in ok)}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            f"- Wall time: `{elapsed / 60:.1f}` minutes",
            "",
        ]
    )
    if errors:
        lines.extend(["## Errors", ""])
        lines.extend(f"- Line `{row['line']}`: `{row.get('error')}`" for row in errors)
        lines.append("")
    return "\n".join(lines)


def main():
    args = parse_args()
    if args.workers < 1 or args.num_completions < 1:
        raise SystemExit("workers and num-completions must be positive")
    dataset = load_dataset(args.dataset)
    context_list = load_jsonl(args.context_jsonl)
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    context = {row["line"]: row for row in context_list if row.get("status") == "ok"}
    screen = {row["line"]: row for row in screen_list if row.get("status") == "ok"}
    manual = {row["line"]: row for row in manual_list}
    if not (
        len(context_list) == len(context) == 18
        and len(screen_list) == len(screen) == 18
        and len(manual_list) == len(manual) == 18
        and set(context) == set(screen) == set(manual)
    ):
        raise ValueError("context, screen, and manual artifacts must share 18 unique lines")
    with tempfile.TemporaryDirectory(prefix="geo-v9-bundle-") as temp_dir:
        resolved, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config = config_for(args, resolved)
        existing = load_jsonl(args.output_jsonl) if args.resume else []
        rows = {
            row["line"]: row
            for row in existing
            if row.get("status") == "ok" and row.get("config") == config
        }
        pending = [line for line in sorted(context) if line not in rows]
        print(f"v9 bundle experiment: {len(rows)}/18 reusable, {len(pending)} pending", flush=True)
        tasks = {
            line: build_task(
                generative_le.query_prompt,
                dataset[line - 1],
                screen[line],
                manual[line],
            )
            for line in pending
        }
        started = time.perf_counter()
        lock = threading.Lock()
        with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
            futures = {
                pool.submit(
                    evaluate_task,
                    args,
                    utils,
                    config,
                    line,
                    dataset[line - 1],
                    context[line],
                    screen[line],
                    manual[line],
                    tasks[line],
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
                    f"  completed {completed}/{len(pending)} pending; line {line}: {row['status']}",
                    flush=True,
                )
    ordered = [rows[line] for line in sorted(rows)]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered, time.perf_counter() - started)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
