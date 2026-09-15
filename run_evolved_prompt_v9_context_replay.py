#!/usr/bin/env python3
"""Evaluate exact enclosing-paragraph context on the v8 machine-active rows."""

import argparse
import hashlib
import json
import random
import re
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
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    request_chat,
    score_answers,
    sha256_file,
)


PARAGRAPH_CONDITION = "paragraph_context_expansion"
REFERENCE_CONDITIONS = (
    "baseline",
    "query_header",
    "low_relevance_evidence",
    "v7_promoted_evidence",
    "v8_expanded_evidence",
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
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--max-paragraph-chars", type=int, default=1200)
    parser.add_argument("--max-context-chars", type=int, default=1600)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl", default="evolved_prompt_v9_qwen36_context_dev18.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V9_CONTEXT_DEV18_REPORT.md"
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


def source_paragraphs(source):
    return [
        raw.strip()
        for raw in re.split(r"(?:\r?\n[ \t]*){2,}", source)
        if raw.strip()
    ]


def enclosing_paragraphs(source, passages, max_paragraph_chars, max_context_chars):
    paragraphs = source_paragraphs(source)
    selected = []
    for passage in passages:
        paragraph = next((item for item in paragraphs if passage in item), None)
        if paragraph is None:
            raise ValueError("v8 passage is absent from every exact source paragraph")
        if paragraph not in selected:
            selected.append(paragraph)
    if not selected:
        return [], "no v8 evidence passages"
    if any(len(paragraph) > max_paragraph_chars for paragraph in selected):
        return [], "enclosing paragraph exceeds per-paragraph cap"
    if sum(map(len, selected)) > max_context_chars:
        return [], "enclosing paragraphs exceed combined context cap"
    return selected, None


def config_for(args):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "v8_jsonl": args.v8_jsonl,
        "v8_jsonl_sha256": sha256_file(args.v8_jsonl),
        "manual_audit": args.manual_audit,
        "manual_audit_sha256": sha256_file(args.manual_audit),
        "official_commit": args.official_commit,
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


def build_task(args, template, record, v8_row, audit):
    target_index = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if len(sources) != 5 or any(not source.strip() for source in sources):
        raise ValueError("official record must contain five nonempty cleaned sources")
    target = sources[target_index]
    if sha256_text(target) != v8_row["screen"]["target_source_sha256"]:
        raise ValueError("target source differs from validated v8 artifact")
    paragraphs, unavailable_reason = enclosing_paragraphs(
        target,
        v8_row["screen"]["passages"],
        args.max_paragraph_chars,
        args.max_context_chars,
    )
    expected_state = "unavailable" if unavailable_reason else None
    if expected_state and audit["state"] != expected_state:
        raise ValueError(
            f"manual audit must be unavailable when paragraph construction fails: {unavailable_reason}"
        )
    if not expected_state and audit["state"] == "unavailable":
        raise ValueError("manual audit marks an available paragraph unavailable")
    treatment_active = audit["state"] == "accept"
    transformed = (
        f"{shared_prefix(record['query'], paragraphs)}\n\n{target}"
        if treatment_active
        else target
    )
    transformed_sources = list(sources)
    transformed_sources[target_index] = transformed
    prompt = build_answer_prompt(template, record["query"], transformed_sources)
    return {
        "paragraphs": paragraphs,
        "paragraph_chars": sum(map(len, paragraphs)),
        "construction_error": unavailable_reason,
        "manual_state": audit["state"],
        "manual_reason": audit["reason"],
        "treatment_active": treatment_active,
        "target_source": transformed,
        "target_source_sha256": sha256_text(transformed),
        "answer_prompt": prompt,
        "answer_prompt_sha256": sha256_text(prompt),
    }


def evaluate_task(args, utils, config, line, record, v8_row, task):
    reused_from = None
    source_result = None
    for condition in REFERENCE_CONDITIONS:
        candidate = v8_row["results"][condition]
        if candidate["answer_prompt_sha256"] == task["answer_prompt_sha256"]:
            reused_from = condition
            source_result = candidate
            break
    if source_result is not None:
        answers = source_result["answers"]
        evaluations = source_result["evaluations"]
        attempts = []
        cache_hit = True
    else:
        answers, attempts = request_chat(
            args,
            [{"role": "user", "content": task["answer_prompt"]}],
            args.answer_temperature,
            args.answer_max_tokens,
            args.num_completions,
            f"v9-context:line-{line}",
            args.base_url,
            args.model,
        )
        evaluations = score_answers(
            utils, answers, len(record["sources"]), int(record["sugg_idx"])
        )
        cache_hit = False
    paragraph_result = {
        "condition": PARAGRAPH_CONDITION,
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
        "v8_source": {
            "screen": v8_row["screen"],
            "results": {
                condition: v8_row["results"][condition]
                for condition in REFERENCE_CONDITIONS
            },
        },
        "results": {
            **{
                condition: v8_row["results"][condition]
                for condition in REFERENCE_CONDITIONS
            },
            PARAGRAPH_CONDITION: paragraph_result,
        },
    }


def target_score(row, condition, metric):
    return row["results"][condition]["evaluations"][metric]["target_score"]


def relative_change(rows, condition, reference, metric="simple_wordpos"):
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
    if not statistics.mean(pair[0] for pair in pairs):
        return None
    rng = random.Random(
        f"v9-context:{condition}:{reference}:{metric}:20260902"
    )
    values = []
    for _ in range(samples):
        selected = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        baseline = statistics.mean(pair[0] for pair in selected)
        current = statistics.mean(pair[1] for pair in selected)
        if baseline:
            values.append(100 * (current - baseline) / baseline)
    values.sort()
    return (
        values[int(0.025 * len(values))],
        values[max(0, int(0.975 * len(values)) - 1)],
    )


def fmt_effect(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def fmt_interval(value):
    return "n/a" if value is None else f"[{value[0]:+.1f}%, {value[1]:+.1f}%]"


def render_report(args, rows, elapsed):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    active = [
        row
        for row in ok
        if row["results"][PARAGRAPH_CONDITION]["treatment_active"]
    ]
    rejected = [
        row
        for row in ok
        if row["results"][PARAGRAPH_CONDITION]["manual_state"] == "reject_strict"
    ]
    unavailable = [
        row
        for row in ok
        if row["results"][PARAGRAPH_CONDITION]["manual_state"] == "unavailable"
    ]
    controlled = [
        row for row in active if row["v8_source"]["screen"]["low_control_valid"]
    ]
    lines = [
        "# Evolved Prompt v9 Context-Complete Paragraph Replay",
        "",
        "## Scope",
        "",
        f"- Rows: `{len(ok)}/18`; errors: `{len(errors)}`",
        f"- Human-gated paragraph treatments: `{len(active)}/18`",
        f"- Strict semantic rejects: `{len(rejected)}/18`",
        f"- Paragraph unavailable under cap: `{len(unavailable)}/18`",
        "- Baseline, query-header, low-relevance, v7 movement, and v8 answer-only results are reused byte-for-byte from the validated v8 artifact.",
        "- Only the exact enclosing-paragraph condition can make a new answer call.",
        "- This is a treatment-on-the-treated development mechanism test, not an unbiased benchmark estimate.",
        "",
        "## Active Paragraph Results",
        "",
        "| Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    comparisons = (
        ("paragraph vs baseline", "baseline", active),
        ("paragraph vs query header", "query_header", active),
        ("paragraph vs v8 answer-only", "v8_expanded_evidence", active),
        ("paragraph vs v7 movement", "v7_promoted_evidence", active),
        ("paragraph vs valid low evidence", "low_relevance_evidence", controlled),
    )
    for label, reference, comparison_rows in comparisons:
        interval = bootstrap_relative(
            comparison_rows,
            PARAGRAPH_CONDITION,
            reference,
            "simple_wordpos",
            args.bootstrap_samples,
        )
        effects = [
            relative_change(
                comparison_rows, PARAGRAPH_CONDITION, reference, metric
            )
            for metric in METRICS
        ]
        lines.append(
            f"| {label} | {len(comparison_rows)} | {fmt_effect(effects[0])} | "
            f"{fmt_interval(interval)} | {fmt_effect(effects[1])} | "
            f"{fmt_effect(effects[2])} |"
        )
    strict_effects = [
        relative_change(ok, PARAGRAPH_CONDITION, "baseline", metric)
        for metric in METRICS
    ]
    strict_interval = bootstrap_relative(
        ok,
        PARAGRAPH_CONDITION,
        "baseline",
        "simple_wordpos",
        args.bootstrap_samples,
    )
    new_calls = sum(
        not row["results"][PARAGRAPH_CONDITION]["answer_cache_hit"] for row in ok
    )
    cache_hits = len(ok) - new_calls
    retries = sum(
        max(0, len(row["results"][PARAGRAPH_CONDITION]["answer_attempts"]) - 1)
        for row in ok
    )
    length_finishes = sum(
        reason == "length"
        for row in ok
        for attempt in row["results"][PARAGRAPH_CONDITION]["answer_attempts"]
        for reason in attempt.get("finish_reasons", [])
    )
    lines.extend(
        [
            "",
            "## Integrity",
            "",
            f"- New answer calls: `{new_calls}`; reused validated v8 answer batches: `{cache_hits}`",
            f"- Additional attempts: `{retries}`; length finishes: `{length_finishes}`",
            f"- Wall time: `{elapsed / 60:.1f}` minutes",
            "- Every paragraph is retained verbatim and the complete original target source remains unchanged after the prefix.",
            "",
            "## Strict-Gate Development ITT",
            "",
            "Rejected or unavailable paragraph treatments reuse baseline answers.",
            "",
            "| N | Wordpos | 95% query bootstrap interval | Word | Position |",
            "|---:|---:|---:|---:|---:|",
            f"| {len(ok)} | {fmt_effect(strict_effects[0])} | "
            f"{fmt_interval(strict_interval)} | {fmt_effect(strict_effects[1])} | "
            f"{fmt_effect(strict_effects[2])} |",
            "",
            "Context completion is worth moving into a generated v9 prompt only if paragraph evidence improves all three metrics beyond both query-header and v8 answer-only evidence on the same human-accepted rows.",
            "",
        ]
    )
    if errors:
        lines.extend(["## Errors", ""])
        for row in errors:
            lines.append(f"- Line `{row['line']}`: `{row.get('error')}`")
        lines.append("")
    return "\n".join(lines)


def main():
    args = parse_args()
    if args.workers < 1 or args.num_completions < 1:
        raise SystemExit("workers and num-completions must be positive")
    dataset = load_dataset(args.dataset)
    v8_rows = {
        row["line"]: row
        for row in load_jsonl(args.v8_jsonl)
        if row.get("status") == "ok" and row.get("screen", {}).get("active")
    }
    audit_rows = {row["line"]: row for row in load_jsonl(args.manual_audit)}
    if len(v8_rows) != 18 or set(v8_rows) != set(audit_rows):
        raise ValueError("v8 active rows and context audit must contain the same 18 lines")
    allowed_states = {"accept", "reject_strict", "unavailable"}
    for line, row in audit_rows.items():
        if row.get("line") != line or row.get("state") not in allowed_states:
            raise ValueError(f"invalid manual-audit schema on line {line}")
        if not isinstance(row.get("reason"), str) or not row["reason"].strip():
            raise ValueError(f"missing manual-audit reason on line {line}")
    with tempfile.TemporaryDirectory(prefix="geo-v9-context-") as temp_dir:
        commit, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config = config_for(args)
        config["official_commit"] = commit
        existing = load_jsonl(args.output_jsonl) if args.resume else []
        rows = {
            row["line"]: row
            for row in existing
            if row.get("status") == "ok" and row.get("config") == config
        }
        pending = [line for line in sorted(v8_rows) if line not in rows]
        print(
            f"v9 context replay: {len(rows)}/18 reusable, {len(pending)} pending",
            flush=True,
        )
        started = time.perf_counter()
        lock = threading.Lock()
        tasks = {}
        for line in pending:
            tasks[line] = build_task(
                args,
                generative_le.query_prompt,
                dataset[line - 1],
                v8_rows[line],
                audit_rows[line],
            )
        with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
            futures = {
                pool.submit(
                    evaluate_task,
                    args,
                    utils,
                    config,
                    line,
                    dataset[line - 1],
                    v8_rows[line],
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
