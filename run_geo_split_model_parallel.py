#!/usr/bin/env python3
"""Run split-model GEO experiments in resumable query shards."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import run_geo_split_model_experiment as experiment


ROOT = Path(__file__).resolve().parent


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--start-line", type=int, default=1)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--output-jsonl", required=True)
    parser.add_argument("--output-md", required=True)
    parser.add_argument("--official-commit", default=experiment.DEFAULT_COMMIT)
    parser.add_argument("--answer-base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--answer-model", default="qwen3.6-27b")
    parser.add_argument("--optimizer-base-url", default="http://127.0.0.1:18001/v1")
    parser.add_argument("--optimizer-model", default="qwen3.8-27b-unsensored")
    parser.add_argument(
        "--prompt-profile", choices=("official", "refined"), default="official"
    )
    parser.add_argument("--prompt-file", default="refined_prompt.md")
    parser.add_argument(
        "--verified-evidence-mode",
        choices=("none", "target_raw", "target_structured"),
        default="target_raw",
    )
    parser.add_argument("--include-retrieval-control", action="store_true")
    parser.add_argument("--methods")
    parser.add_argument(
        "--optimizer-output-mode",
        choices=(
            "full_source",
            "prepend_opening",
            "promote_opening",
            "promote_quotes",
        ),
        default="full_source",
    )
    parser.add_argument(
        "--optimizer-abstention-mode",
        choices=("keep_output", "no_op"),
        default="keep_output",
    )
    parser.add_argument("--optimizer-replay-jsonl")
    parser.add_argument(
        "--optimizer-replay-inactive-mode",
        choices=("keep", "no_op"),
        default="keep",
    )
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--optimizer-temperature", type=float, default=0.0)
    parser.add_argument("--optimizer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument(
        "--optimizer-failure-mode",
        choices=("error", "no_op"),
        default="error",
    )
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--poll-seconds", type=int, default=30)
    return parser.parse_args()


def partition(start_line, count, workers):
    workers = min(count, workers)
    size, remainder = divmod(count, workers)
    shards = []
    current = start_line
    for index in range(1, workers + 1):
        shard_size = size + int(index <= remainder)
        end = current + shard_size - 1
        shards.append((index, current, end))
        current = end + 1
    return shards


def load_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    try:
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except (OSError, json.JSONDecodeError):
        return []


def write_jsonl(path, rows):
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item.get("line", 0)):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def row_has_terminal_length(row):
    conditions = [row.get("baseline") or {}, *(row.get("methods") or [])]
    for condition in conditions:
        for field in ("optimizer_attempts", "answer_attempts"):
            attempts = condition.get(field, [])
            if field == "optimizer_attempts" and condition.get("optimizer_failed"):
                continue
            if attempts and any(
                reason == "length"
                for reason in attempts[-1].get("finish_reasons", [])
            ):
                return True
    return False


def row_has_inconsistent_answer_cache(row):
    seen = {}
    conditions = [row.get("baseline") or {}, *(row.get("methods") or [])]
    for condition in conditions:
        prompt = condition.get("answer_prompt")
        if not prompt:
            return True
        existing = seen.get(prompt)
        if existing is None:
            seen[prompt] = condition
            continue
        if condition.get("answers") != existing.get("answers"):
            return True
        if condition.get("answer_attempts"):
            return True
    return row.get("answer_api_calls") != len(seen)


def seed_shards(work_dir, output_jsonl, shards, shard_paths):
    by_line = {}
    seed_paths = [Path(output_jsonl), *sorted(work_dir.glob("shard_*.jsonl"))]
    for path in seed_paths:
        for row in load_jsonl(path):
            line = row.get("line")
            if (
                not isinstance(line, int)
                or row.get("status") != "ok"
                or row_has_terminal_length(row)
                or row_has_inconsistent_answer_cache(row)
            ):
                continue
            existing = by_line.get(line)
            if existing is None or row.get("status") == "ok":
                by_line[line] = row
    for (_, start, end), path in zip(shards, shard_paths):
        write_jsonl(
            path,
            [row for line, row in by_line.items() if start <= line <= end],
        )
    return len(by_line)


def merge(shard_paths, output_jsonl, output_md, parallel_config):
    by_line = {}
    for path in shard_paths:
        for row in load_jsonl(path):
            if row_has_terminal_length(row):
                continue
            if row.get("status") == "ok" and row_has_inconsistent_answer_cache(row):
                continue
            line = row.get("line")
            if line is None:
                continue
            existing = by_line.get(line)
            if existing is None or row.get("status") == "ok":
                by_line[line] = row
    rows = [by_line[line] for line in sorted(by_line)]
    temporary = Path(f"{output_jsonl}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(output_jsonl)
    config = next((row.get("config") for row in rows if row.get("config")), None)
    if config:
        report = experiment.summarize(rows, config)
        metadata = (
            f"- Parallel query workers: `{parallel_config['workers']}`\n"
            f"- Requested filtered line range: `{parallel_config['start_line']}-"
            f"{parallel_config['end_line']}`\n"
        )
        report = report.replace("\n\n", f"\n\n{metadata}", 1)
        Path(output_md).write_text(report, encoding="utf-8")
    return rows


def main():
    args = parse_args()
    if args.count < 1 or args.workers < 1:
        raise SystemExit("--count and --workers must be positive")
    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    shards = partition(args.start_line, args.count, args.workers)
    shard_paths = [work_dir / f"shard_{index:03d}.jsonl" for index, _, _ in shards]
    seeded = seed_shards(work_dir, args.output_jsonl, shards, shard_paths)
    if seeded:
        print(f"seeded {seeded} existing query rows into new shard ranges", flush=True)
    parallel_config = {
        "workers": len(shards),
        "start_line": args.start_line,
        "end_line": args.start_line + args.count - 1,
    }
    children = []
    for (index, start, end), shard_path in zip(shards, shard_paths):
        shard_md = work_dir / f"shard_{index:03d}.md"
        log_path = work_dir / f"shard_{index:03d}.log"
        command = [
            sys.executable,
            str(ROOT / "run_geo_split_model_experiment.py"),
            "--dataset",
            args.dataset,
            "--official-commit",
            args.official_commit,
            "--answer-base-url",
            args.answer_base_url,
            "--answer-model",
            args.answer_model,
            "--optimizer-base-url",
            args.optimizer_base_url,
            "--optimizer-model",
            args.optimizer_model,
            "--prompt-profile",
            args.prompt_profile,
            "--prompt-file",
            args.prompt_file,
            "--verified-evidence-mode",
            args.verified_evidence_mode,
            "--start-line",
            str(start),
            "--end-line",
            str(end),
            "--output-jsonl",
            str(shard_path),
            "--output-md",
            str(shard_md),
            "--answer-temperature",
            str(args.answer_temperature),
            "--answer-max-tokens",
            str(args.answer_max_tokens),
            "--optimizer-temperature",
            str(args.optimizer_temperature),
            "--optimizer-max-tokens",
            str(args.optimizer_max_tokens),
            "--adaptive-max-tokens",
            str(args.adaptive_max_tokens),
            "--optimizer-failure-mode",
            args.optimizer_failure_mode,
            "--num-completions",
            str(args.num_completions),
            "--retries",
            str(args.retries),
            "--timeout",
            str(args.timeout),
            "--resume",
            "--optimizer-output-mode",
            args.optimizer_output_mode,
            "--optimizer-abstention-mode",
            args.optimizer_abstention_mode,
        ]
        if args.include_retrieval_control:
            command.append("--include-retrieval-control")
        if args.methods:
            command.extend(["--methods", args.methods])
        if args.optimizer_replay_jsonl:
            command.extend(
                ["--optimizer-replay-jsonl", args.optimizer_replay_jsonl]
            )
            command.extend(
                [
                    "--optimizer-replay-inactive-mode",
                    args.optimizer_replay_inactive_mode,
                ]
            )
        log_handle = log_path.open("a", encoding="utf-8")
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
        )
        children.append((index, process, log_handle, log_path))
        print(
            f"started shard {index}: lines {start}-{end}, pid={process.pid}",
            flush=True,
        )

    try:
        while any(process.poll() is None for _, process, _, _ in children):
            rows = merge(
                shard_paths,
                args.output_jsonl,
                args.output_md,
                parallel_config,
            )
            status_counts = {
                status: sum(row.get("status") == status for row in rows)
                for status in ("ok", "error")
            }
            print(
                f"progress rows={len(rows)}/{args.count} ok={status_counts['ok']} "
                f"errors={status_counts['error']} "
                f"running={sum(process.poll() is None for _, process, _, _ in children)}",
                flush=True,
            )
            time.sleep(args.poll_seconds)
    finally:
        for _, process, log_handle, _ in children:
            if process.poll() is None:
                process.terminate()
            log_handle.close()

    rows = merge(
        shard_paths, args.output_jsonl, args.output_md, parallel_config
    )
    failed = [
        (index, process.returncode, str(log_path))
        for index, process, _, log_path in children
        if process.returncode != 0
    ]
    errors = [row for row in rows if row.get("status") == "error"]
    print(
        f"final rows={len(rows)}/{args.count} errors={len(errors)}; "
        f"wrote {args.output_jsonl}",
        flush=True,
    )
    if failed or len(rows) != args.count or errors:
        raise SystemExit(
            f"incomplete run: failed={failed}, rows={len(rows)}, errors={len(errors)}"
        )


if __name__ == "__main__":
    main()
