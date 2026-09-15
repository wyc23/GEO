#!/usr/bin/env python3
"""Evaluate replayed Quotations outputs with the pinned official GEO metrics."""

import argparse
import hashlib
import json
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    score_answers,
    sha256_file,
)


METRICS = ("simple_wordpos", "simple_word", "simple_pos")
PAPER_QUOTATIONS_WORDPOS = 40.9


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replay", default="original_quotation_qwen38u_replay.jsonl"
    )
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=1024)
    parser.add_argument("--workers", type=int, default=15)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument(
        "--output-jsonl", default="original_quotation_qwen38u_evaluation.jsonl"
    )
    parser.add_argument(
        "--output-md", default="ORIGINAL_QUOTATION_QWEN38U_EVALUATION_REPORT.md"
    )
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def answer_prompt(template, query, sources):
    source_text = "\n\n".join(
        f"### Source {index + 1}:\n{source}\n\n\n"
        for index, source in enumerate(sources)
    )
    return template.format(query=query, source_text=source_text)


def request_answers(task, args):
    condition_id, line, query, target_idx, sources, template = task
    prompt = answer_prompt(template, query, sources)
    attempts = []
    last_error = None
    for attempt in range(1, args.retries + 1):
        started = time.perf_counter()
        try:
            response = requests.post(
                f"{args.base_url.rstrip('/')}/chat/completions",
                json={
                    "model": args.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": args.answer_temperature,
                    "top_p": 1,
                    "n": args.num_completions,
                    "stream": False,
                    "max_tokens": args.answer_max_tokens,
                    "chat_template_kwargs": {"enable_thinking": False},
                },
                timeout=args.timeout,
            )
            try:
                body = response.json()
            except Exception:
                body = {"raw_text": response.text[:4000]}
            metadata = {
                "attempt": attempt,
                "status_code": response.status_code,
                "wall_seconds": round(time.perf_counter() - started, 3),
            }
            if response.status_code >= 400:
                metadata["error"] = body
                attempts.append(metadata)
                last_error = f"HTTP {response.status_code}: {body}"
            else:
                choices = body.get("choices") or []
                answers = [
                    ((choice.get("message") or {}).get("content") or "").strip()
                    for choice in choices
                ]
                metadata.update(
                    {
                        "finish_reasons": [
                            choice.get("finish_reason") for choice in choices
                        ],
                        "usage": body.get("usage") or {},
                        "output_chars": [len(answer) for answer in answers],
                    }
                )
                attempts.append(metadata)
                if len(answers) == args.num_completions and all(answers):
                    return {
                        "condition_id": condition_id,
                        "line": line,
                        "query": query,
                        "target_idx": target_idx,
                        "source_sha256": sha256_text("\n\0\n".join(sources)),
                        "answer_prompt": prompt,
                        "answers": answers,
                        "attempts": attempts,
                    }
                last_error = (
                    f"expected {args.num_completions} nonempty answers, "
                    f"received {len(answers)}"
                )
        except Exception as exc:
            last_error = repr(exc)
            attempts.append(
                {
                    "attempt": attempt,
                    "error": last_error,
                    "wall_seconds": round(time.perf_counter() - started, 3),
                }
            )
        if attempt < args.retries:
            time.sleep(2 * attempt)
    raise RuntimeError(f"{condition_id}: {last_error}; attempts={attempts}")


def mean(values):
    if not hasattr(values, "__len__"):
        values = list(values)
    return sum(values) / len(values)


def target_citation_rate(evaluations):
    scores = evaluations["simple_word"]["per_completion_scores"]
    target_idx = evaluations["target_idx"]
    return mean(float(completion[target_idx] > 0) for completion in scores)


def aggregate(rows, optimizer_temperature, metric):
    baseline_by_line = {}
    improved_by_line = defaultdict(list)
    for row in rows:
        if row["condition"] == "baseline":
            baseline_by_line[row["line"]] = row["evaluations"][metric]["target_score"]
        elif row["optimizer_temperature"] == optimizer_temperature:
            improved_by_line[row["line"]].append(
                row["evaluations"][metric]["target_score"]
            )
    lines = sorted(improved_by_line)
    baseline = mean([baseline_by_line[line] for line in lines])
    improved = mean([mean(improved_by_line[line]) for line in lines])
    relative = 100 * (improved - baseline) / baseline if baseline else None
    return len(lines), baseline, improved, relative


def aggregate_citation_rate(rows, optimizer_temperature, condition):
    by_line = defaultdict(list)
    for row in rows:
        if condition == "baseline" and row["condition"] == "baseline":
            by_line[row["line"]].append(row["target_citation_rate"])
        elif (
            condition == "improved"
            and row["condition"] == "improved"
            and row["optimizer_temperature"] == optimizer_temperature
        ):
            by_line[row["line"]].append(row["target_citation_rate"])
    return mean([mean(values) for values in by_line.values()])


def render_report(args, rows):
    lines = [
        "# Original Quotations + Qwen3.8 Evaluation",
        "",
        "## Design",
        "",
        f"- Official GEO code commit: `{args.official_commit}`",
        f"- Official dataset SHA-256: `{sha256_file(args.dataset)}`",
        "- Optimizer outputs: original Quotations prompt with `qwen3.8-27b-unsensored`",
        f"- Answer model: `{args.model}` at temperature `{args.answer_temperature}`",
        f"- Answers per query/optimizer repeat: `{args.num_completions}`",
        "- Five selected official queries; two independent optimizer outputs per temperature",
        "- Aggregation unit: query; optimizer repeats are averaged within each query",
        "- Answer prompt and metrics: pinned public GEO implementation",
        "",
        "## Results",
        "",
        f"Paper Quotations `simple_wordpos`: `{PAPER_QUOTATIONS_WORDPOS:+.1f}%`.",
        "",
        "| Optimizer temp | Metric | N queries | Baseline absolute | Improved absolute | Relative vs baseline |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for optimizer_temperature in (0.0, 0.7):
        for metric in METRICS:
            n, baseline, improved, relative = aggregate(
                rows, optimizer_temperature, metric
            )
            lines.append(
                f"| {optimizer_temperature:g} | `{metric}` | {n} | "
                f"{100 * baseline:.3f} | {100 * improved:.3f} | {relative:+.1f}% |"
            )
    lines.extend(
        [
            "",
            "## Target Citation Rate",
            "",
            "| Optimizer temp | Baseline | Improved |",
            "|---:|---:|---:|",
        ]
    )
    for optimizer_temperature in (0.0, 0.7):
        baseline_rate = aggregate_citation_rate(
            rows, optimizer_temperature, "baseline"
        )
        improved_rate = aggregate_citation_rate(
            rows, optimizer_temperature, "improved"
        )
        lines.append(
            f"| {optimizer_temperature:g} | {100 * baseline_rate:.1f}% | "
            f"{100 * improved_rate:.1f}% |"
        )
    length_finishes = sum(
        reason == "length"
        for row in rows
        for attempt in row["answer_attempts"]
        for reason in attempt.get("finish_reasons", [])
    )
    retries = sum(max(0, len(row["answer_attempts"]) - 1) for row in rows)
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- Saved conditions: `{len(rows)}`",
            f"- Additional retries: `{retries}`",
            f"- Answer completions ending by length: `{length_finishes}`",
            "- Full answer prompts, answers, attempts, and per-completion metric arrays are saved in the JSONL artifact.",
            "",
            "## Scope",
            "",
            "This is a focused mechanism test on five queries selected because refined Quotations previously no-op'd. It is not an unbiased benchmark estimate. The earlier first-10 full-pipeline result remains the better direct comparison with the paper; this experiment checks whether the newly generated HT-3 port-8001 outputs change that diagnosis.",
        ]
    )
    return "\n".join(lines) + "\n"


def main():
    args = parse_args()
    replay = [row for row in load_jsonl(args.replay) if row["status"] == "ok"]
    dataset = load_jsonl(args.dataset)

    with tempfile.TemporaryDirectory(prefix="geo-quotation-eval-") as temp_dir:
        cache_path = Path(temp_dir) / "global_cache.json"
        _, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, cache_path, temp_dir
        )
        tasks = []
        seen_baselines = set()
        for replay_row in replay:
            line = int(replay_row["line"])
            record = dataset[line - 1]
            query = record["query"]
            target_idx = int(record["sugg_idx"])
            summaries = [source["cleaned_text"] for source in record["sources"]]
            if replay_row["source"].strip() != summaries[target_idx].strip():
                raise ValueError(f"Line {line}: replay target does not match dataset")
            if line not in seen_baselines:
                tasks.append(
                    (
                        f"line-{line}-baseline",
                        line,
                        query,
                        target_idx,
                        summaries,
                        generative_le.query_prompt,
                    )
                )
                seen_baselines.add(line)
            improved = list(summaries)
            improved[target_idx] = replay_row["parsed_response"]
            tasks.append(
                (
                    f"line-{line}-temp-{replay_row['temperature']}-repeat-{replay_row['repeat']}",
                    line,
                    query,
                    target_idx,
                    improved,
                    generative_le.query_prompt,
                )
            )

        response_cache_path = Path(f"{args.output_jsonl}.answer-cache.jsonl")
        responses = {
            row["condition_id"]: row
            for row in load_jsonl(response_cache_path)
        } if response_cache_path.exists() else {}
        pending_tasks = [task for task in tasks if task[0] not in responses]
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(request_answers, task, args): task
                for task in pending_tasks
            }
            for future in as_completed(futures):
                result = future.result()
                responses[result["condition_id"]] = result
                with response_cache_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(result, ensure_ascii=False) + "\n")
                print(f"completed {result['condition_id']}", flush=True)

        replay_by_id = {
            f"line-{row['line']}-temp-{row['temperature']}-repeat-{row['repeat']}": row
            for row in replay
        }
        output_rows = []
        for condition_id, response in sorted(
            responses.items(), key=lambda item: (item[1]["line"], item[0])
        ):
            evaluations = score_answers(
                utils,
                response["answers"],
                5,
                response["target_idx"],
            )
            evaluations["target_idx"] = response["target_idx"]
            is_baseline = condition_id.endswith("-baseline")
            replay_row = None if is_baseline else replay_by_id[condition_id]
            output_rows.append(
                {
                    "condition_id": condition_id,
                    "condition": "baseline" if is_baseline else "improved",
                    "line": response["line"],
                    "query": response["query"],
                    "target_idx": response["target_idx"],
                    "optimizer_temperature": (
                        None if is_baseline else replay_row["temperature"]
                    ),
                    "optimizer_repeat": None if is_baseline else replay_row["repeat"],
                    "optimized_source": None if is_baseline else replay_row["parsed_response"],
                    "optimized_source_sha256": (
                        None
                        if is_baseline
                        else replay_row["parsed_response_sha256"]
                    ),
                    "source_set_sha256": response["source_sha256"],
                    "answer_prompt": response["answer_prompt"],
                    "answers": response["answers"],
                    "answer_attempts": response["attempts"],
                    "evaluations": evaluations,
                    "target_citation_rate": target_citation_rate(evaluations),
                }
            )

    output_path = Path(args.output_jsonl)
    with output_path.open("w", encoding="utf-8") as handle:
        for row in output_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    Path(args.output_md).write_text(render_report(args, output_rows), encoding="utf-8")
    response_cache_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
