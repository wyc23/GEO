#!/usr/bin/env python3
"""Evaluate v13 grounded direct-answer prefixes with exact v12 reference reuse."""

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
)
from run_evolved_prompt_v12_extract_replay import CONDITIONS as V12_REFERENCES
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    request_chat,
    score_answers,
    sha256_file,
)


DIRECT = "grounded_direct_answer_prefix"
CONDITIONS = V12_REFERENCES + (DIRECT,)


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
        "--output-jsonl", default="evolved_prompt_v13_qwen36_direct_dev20.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V13_QWEN36_DIRECT_DEV20_REPORT.md"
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
        "v12_jsonl": args.v12_jsonl,
        "v12_jsonl_sha256": sha256_file(args.v12_jsonl),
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
        "reference_conditions": list(V12_REFERENCES),
        "condition": DIRECT,
        "development_gate": "v13_machine_active_and_manual_accept",
        "application": "prepend_grounded_direct_answer_and_exact_evidence_to_full_target",
    }


def direct_prefix(query, answer, units):
    evidence = "\n".join(f"- {unit['text']}" for unit in units)
    return (
        "# Direct Answer to the Query\n\n"
        f"Question: {query}\n\n"
        f"Answer: {answer}\n\n"
        "# Verbatim Supporting Evidence\n\n"
        f"{evidence}"
    )


def build_direct_payload(template, record, screen, manual):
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
    active = bool(screen["active"] and manual["state"] == "accept")
    if active:
        prefix = direct_prefix(
            record["query"], screen["direct_answer"], screen["selected_units"]
        )
        transformed = f"{prefix}\n\n# Full Source\n\n{target}"
    else:
        prefix = ""
        transformed = target
    modified = list(sources)
    modified[target_index] = transformed
    prompt = build_answer_prompt(template, record["query"], modified)
    return {
        "condition": DIRECT,
        "treatment_active": active,
        "direct_answer": screen["direct_answer"] if active else "",
        "evidence_units": screen["selected_units"] if active else [],
        "prefix": prefix,
        "target_source": transformed,
        "target_source_sha256": sha256_text(transformed),
        "answer_prompt": prompt,
        "answer_prompt_sha256": sha256_text(prompt),
    }


def evaluate_row(args, utils, config, template, line, record, screen, manual, v12):
    if v12.get("status") != "ok":
        raise ValueError("v12 reference row is not successful")
    references = {condition: v12["results"][condition] for condition in V12_REFERENCES}
    payload = build_direct_payload(template, record, screen, manual)
    cache_from = next(
        (
            condition
            for condition in V12_REFERENCES
            if references[condition]["answer_prompt_sha256"]
            == payload["answer_prompt_sha256"]
        ),
        None,
    )
    if cache_from is not None:
        cached = references[cache_from]
        answers = cached["answers"]
        evaluations = cached["evaluations"]
        attempts = []
    else:
        answers, attempts = request_chat(
            args,
            [{"role": "user", "content": payload["answer_prompt"]}],
            args.answer_temperature,
            args.answer_max_tokens,
            args.num_completions,
            f"v13-direct-answer:line-{line}",
            args.base_url,
            args.model,
        )
        evaluations = score_answers(
            utils, answers, len(record["sources"]), int(record["sugg_idx"])
        )
    direct_result = {
        **payload,
        "answer_cache_hit": cache_from is not None,
        "answer_cache_from": cache_from,
        "answers": answers,
        "answer_attempts": attempts,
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
        "v12_config": v12["config"],
        "results": {**references, DIRECT: direct_result},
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
    rng = random.Random(f"v13-direct:{condition}:{reference}:{metric}:20260902")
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
    active = [row for row in ok if row["results"][DIRECT]["treatment_active"]]
    attempts = [attempt for row in ok for attempt in row["results"][DIRECT]["answer_attempts"]]
    effects_vs_baseline = [relative(active, DIRECT, "baseline", metric) for metric in METRICS]
    effects_vs_expansion = [
        relative(active, DIRECT, "id_evidence_expansion", metric) for metric in METRICS
    ]
    no_execution_failure = not errors and not any(
        reason == "length"
        for attempt in attempts
        for reason in attempt.get("finish_reasons", [])
    )
    gate_items = (
        ("Direct-prefix wordpos at least +10% vs baseline", effects_vs_baseline[0] is not None and effects_vs_baseline[0] >= 10),
        ("Direct-prefix wordpos at least +5% vs v11 expansion", effects_vs_expansion[0] is not None and effects_vs_expansion[0] >= 5),
        ("At least two positive metrics vs baseline", sum(value > 0 for value in effects_vs_baseline if value is not None) >= 2),
        ("At least two positive metrics vs v11 expansion", sum(value > 0 for value in effects_vs_expansion if value is not None) >= 2),
        ("No request error or terminal length finish", no_execution_failure),
    )
    gate_pass = all(value for _, value in gate_items)
    lines = [
        "# Evolved Prompt v13 Grounded Direct-Answer Replay",
        "",
        "## Scope",
        "",
        f"- Development rows inherited through v12: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Active manually accepted direct-answer prefixes: `{len(active)}/{args.count}`",
        "- All four v12 reference conditions are reused byte-for-byte.",
        "- The only new condition prepends a grounded direct answer and exact evidence above the unchanged full target.",
        "",
        "## Effects",
        "",
        "| Population | Comparison | N | Wordpos | 95% query bootstrap interval | Word | Position |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    comparisons = (
        ("all development rows", ok, "direct prefix vs baseline", DIRECT, "baseline"),
        ("all development rows", ok, "direct prefix vs v11 expansion", DIRECT, "id_evidence_expansion"),
        ("active true positives", active, "direct prefix vs baseline", DIRECT, "baseline"),
        ("active true positives", active, "direct prefix vs query header", DIRECT, "query_header"),
        ("active true positives", active, "direct prefix vs v11 expansion", DIRECT, "id_evidence_expansion"),
        ("active true positives", active, "direct prefix vs v12 extract", DIRECT, "id_evidence_extract"),
    )
    for population, selected, label, condition, reference in comparisons:
        effects = [relative(selected, condition, reference, metric) for metric in METRICS]
        interval = bootstrap(selected, condition, reference, "simple_wordpos", args.bootstrap_samples)
        lines.append(
            f"| {population} | {label} | {len(selected)} | {fmt(effects[0])} | "
            f"{fmt_interval(interval)} | {fmt(effects[1])} | {fmt(effects[2])} |"
        )
    lines.extend(
        [
            "",
            "## Citation Rate",
            "",
            "| Population | Baseline | Query header | v11 expansion | v12 extract | v13 direct |",
            "|---|---:|---:|---:|---:|---:|",
            f"| all {len(ok)} | {target_citation_rate(ok, 'baseline'):.1f}% | {target_citation_rate(ok, 'query_header'):.1f}% | {target_citation_rate(ok, 'id_evidence_expansion'):.1f}% | {target_citation_rate(ok, 'id_evidence_extract'):.1f}% | {target_citation_rate(ok, DIRECT):.1f}% |",
            f"| active {len(active)} | {target_citation_rate(active, 'baseline'):.1f}% | {target_citation_rate(active, 'query_header'):.1f}% | {target_citation_rate(active, 'id_evidence_expansion'):.1f}% | {target_citation_rate(active, 'id_evidence_extract'):.1f}% | {target_citation_rate(active, DIRECT):.1f}% |",
            "",
            "## Fresh Held-Out Launch Gate",
            "",
            "| Requirement | Pass |",
            "|---|---:|",
        ]
    )
    lines.extend(f"| {label} | `{'yes' if value else 'no'}` |" for label, value in gate_items)
    lines.extend(
        [
            "",
            f"Overall gate: `{'PASS' if gate_pass else 'FAIL'}`.",
            "",
            "## Integrity",
            "",
            f"- New direct-prefix answer batches: `{sum(not row['results'][DIRECT]['answer_cache_hit'] for row in ok)}`; exact baseline reuses: `{sum(row['results'][DIRECT]['answer_cache_hit'] for row in ok)}`",
            f"- Additional attempts: `{sum(max(0, len(row['results'][DIRECT]['answer_attempts']) - 1) for row in ok)}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            f"- Wall time: `{elapsed / 60:.1f}` minutes",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    dataset = load_dataset(args.dataset)
    v12_list = load_jsonl(args.v12_jsonl)
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    v12 = {row["line"]: row for row in v12_list}
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    expected_lines = list(range(args.start_line, args.start_line + args.count))
    for name, source_list, source_map in (
        ("v12", v12_list, v12),
        ("screen", screen_list, screen),
        ("manual", manual_list, manual),
    ):
        if not (
            len(source_list) == len(source_map) == args.count
            and sorted(source_map) == expected_lines
        ):
            raise ValueError(f"{name} artifact must match requested range")
    with tempfile.TemporaryDirectory(prefix="geo-v13-direct-answer-") as temp_dir:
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
        print(f"v13 direct replay: {len(rows)}/{args.count} reusable, {len(pending)} pending", flush=True)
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
                    v12[line],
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
