#!/usr/bin/env python3
"""Evaluate v11 true-positive ID evidence on held-out official lines 51-70."""

import argparse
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
    sha256_text,
    shared_prefix,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    request_chat,
    score_answers,
    sha256_file,
)


CONDITIONS = ("baseline", "query_header", "id_evidence_expansion")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--screen-jsonl", default="evolved_v11_ids_official_heldout20_screen.jsonl")
    parser.add_argument(
        "--manual-audit", default="evolved_v11_ids_official_heldout20_manual_audit.jsonl"
    )
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--start-line", type=int, default=51)
    parser.add_argument("--count", type=int, default=20)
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
        "--output-jsonl", default="evolved_prompt_v11_qwen36_official_heldout20.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V11_QWEN36_OFFICIAL_HELDOUT20_REPORT.md"
    )
    return parser.parse_args()


def write_jsonl(path, rows):
    path = Path(path)
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item["line"]):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def config_for(args, resolved):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "screen_jsonl": args.screen_jsonl,
        "screen_jsonl_sha256": sha256_file(args.screen_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": resolved,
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
        "development_gate": "machine_active_and_manual_accept",
    }


def build_payloads(template, record, screen, manual):
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if len(sources) != 5 or any(not source.strip() for source in sources):
        raise ValueError("official record must have five nonempty cleaned sources")
    target = sources[target_index]
    if sha256_text(target) != screen["target_source_sha256"]:
        raise ValueError("screen target hash differs from dataset")
    for unit in screen["selected_units"]:
        if target[unit["start"] : unit["end"]] != unit["text"]:
            raise ValueError("selected unit offset differs from target source")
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
        prompt = build_answer_prompt(template, record["query"], modified)
        payloads[condition] = {
            "condition": condition,
            "treatment_active": condition == "query_header" or (
                condition == "id_evidence_expansion" and active
            ),
            "evidence_units": screen["selected_units"] if condition == "id_evidence_expansion" and active else [],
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
                f"v11-answer:line-{line}:{condition}",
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
        "target_index": int(record["sugg_idx"]),
        "target_rank": int(record["sugg_idx"]) + 1,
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


def bootstrap(rows, condition, reference, metric, samples):
    if not rows:
        return None
    pairs = [
        (target_score(row, reference, metric), target_score(row, condition, metric))
        for row in rows
    ]
    rng = random.Random(f"v11-heldout:{condition}:{reference}:{metric}:20260902")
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


def target_citation_rate(rows, condition):
    hits = 0
    total = 0
    for row in rows:
        target = row["target_index"]
        completions = row["results"][condition]["evaluations"]["simple_word"][
            "per_completion_scores"
        ]
        hits += sum(scores[target] > 0 for scores in completions)
        total += len(completions)
    return 100 * hits / total if total else 0


def fmt(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def fmt_interval(value):
    return "n/a" if value is None else f"[{value[0]:+.1f}%, {value[1]:+.1f}%]"


def render_report(args, rows, elapsed):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    active = [row for row in ok if row["results"]["id_evidence_expansion"]["treatment_active"]]
    lines = [
        "# Evolved Prompt v11 Held-Out Answer Experiment",
        "",
        "## Scope",
        "",
        f"- Official held-out lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Rows: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- True-positive ID-evidence treatments: `{len(active)}/{args.count}`",
        "- Conditions: unchanged baseline, query-only header, and exact selected-unit expansion.",
        "- Machine-inactive or manually rejected evidence conditions are exact baseline prompt-cache no-ops.",
        "",
        "## Effects",
        "",
        "| Population | Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    comparisons = (
        ("all held-out rows", ok, "id evidence vs baseline", "id_evidence_expansion", "baseline"),
        ("all held-out rows", ok, "query header vs baseline", "query_header", "baseline"),
        ("all held-out rows", ok, "id evidence vs query header", "id_evidence_expansion", "query_header"),
        ("active true positives", active, "id evidence vs baseline", "id_evidence_expansion", "baseline"),
        ("active true positives", active, "query header vs baseline", "query_header", "baseline"),
        ("active true positives", active, "id evidence vs query header", "id_evidence_expansion", "query_header"),
    )
    for population, comparison_rows, label, condition, reference in comparisons:
        effects = [relative(comparison_rows, condition, reference, metric) for metric in METRICS]
        interval = bootstrap(
            comparison_rows,
            condition,
            reference,
            "simple_wordpos",
            args.bootstrap_samples,
        )
        lines.append(
            f"| {population} | {label} | {len(comparison_rows)} | {fmt(effects[0])} | "
            f"{fmt_interval(interval)} | {fmt(effects[1])} | {fmt(effects[2])} |"
        )
    lines.extend(
        [
            "",
            "## Citation Rate",
            "",
            "| Population | Baseline | Query header | ID evidence |",
            "|---|---:|---:|---:|",
            f"| all {len(ok)} | {target_citation_rate(ok, 'baseline'):.1f}% | {target_citation_rate(ok, 'query_header'):.1f}% | {target_citation_rate(ok, 'id_evidence_expansion'):.1f}% |",
            f"| active {len(active)} | {target_citation_rate(active, 'baseline'):.1f}% | {target_citation_rate(active, 'query_header'):.1f}% | {target_citation_rate(active, 'id_evidence_expansion'):.1f}% |",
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
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            f"- Wall time: `{elapsed / 60:.1f}` minutes",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    dataset = load_dataset(args.dataset)
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    expected_lines = list(range(args.start_line, args.start_line + args.count))
    if not (
        len(screen_list) == len(screen) == args.count
        and len(manual_list) == len(manual) == args.count
        and sorted(screen) == sorted(manual) == expected_lines
    ):
        raise ValueError("screen and manual artifacts must match the requested range")
    with tempfile.TemporaryDirectory(prefix="geo-v11-answer-") as temp_dir:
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
        pending = [line for line in expected_lines if line not in rows]
        print(f"v11 held-out answer: {len(rows)}/{args.count} reusable, {len(pending)} pending", flush=True)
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
                print(f"  completed {completed}/{len(pending)}; line {line}: {row['status']}", flush=True)
    ordered = [rows[line] for line in expected_lines]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered, time.perf_counter() - started)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
