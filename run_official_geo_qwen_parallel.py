#!/usr/bin/env python3
"""Run independent official-GEO query shards and merge their diagnostics."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import run_official_geo_qwen_reproduction as reproduction


ROOT = Path(__file__).resolve().parent


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--base-url", default="http://127.0.0.1:18001/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--answer-base-url")
    parser.add_argument("--answer-model")
    parser.add_argument("--optimizer-base-url")
    parser.add_argument("--optimizer-model")
    parser.add_argument("--prompt-profile", choices=["official", "refined"], default="official")
    parser.add_argument("--refined-prompt-file", default="refined_prompt.md")
    parser.add_argument(
        "--verified-evidence-mode",
        choices=["none", "target_raw"],
        default="target_raw",
    )
    parser.add_argument("--start-line", type=int, default=1)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--output-jsonl", default="official_geo_qwen36_first50_diagnostics.jsonl")
    parser.add_argument("--output-md", default="official_geo_qwen36_first50_summary.md")
    parser.add_argument("--work-dir", default="scratch/official_geo_qwen36_first50_shards")
    parser.add_argument("--answer-max-tokens", type=int, default=1024)
    parser.add_argument("--optimizer-max-tokens", type=int, default=3192)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--poll-seconds", type=int, default=30)
    return parser.parse_args()


def partition(start_line, count, workers):
    workers = min(workers, count)
    size, remainder = divmod(count, workers)
    shards = []
    current = start_line
    for index in range(workers):
        shard_size = size + (1 if index < remainder else 0)
        end = current + shard_size - 1
        shards.append((index + 1, current, end))
        current = end + 1
    return shards


def load_jsonl(path):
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


def merge_results(shard_paths, output_jsonl, output_md, parallel_config):
    by_line = {}
    for path in shard_paths:
        for row in load_jsonl(path):
            line = row.get("line")
            if line is None:
                continue
            existing = by_line.get(line)
            if existing is None or row.get("status") in {"ok", "skipped"}:
                by_line[line] = row
    rows = [by_line[line] for line in sorted(by_line)]

    temporary = output_jsonl.with_suffix(output_jsonl.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    os.replace(temporary, output_jsonl)

    config = next((row.get("config") for row in rows if row.get("config")), None)
    if config:
        summary = reproduction.summarize(rows, config)
        metadata = (
            f"- Parallel query workers: {parallel_config['workers']}\n"
            f"- Requested line range: {parallel_config['start_line']}-"
            f"{parallel_config['end_line']}\n"
        )
        summary = summary.replace("\n\n", f"\n\n{metadata}", 1)
        output_md.write_text(summary, encoding="utf-8")
    return rows


def main():
    args = parse_args()
    if args.count < 1 or args.workers < 1:
        raise SystemExit("--count and --workers must be positive")

    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    output_jsonl = Path(args.output_jsonl)
    output_md = Path(args.output_md)
    shards = partition(args.start_line, args.count, args.workers)
    shard_paths = [work_dir / f"shard_{index:02d}.jsonl" for index, _, _ in shards]
    parallel_config = {
        "workers": len(shards),
        "start_line": args.start_line,
        "end_line": args.start_line + args.count - 1,
    }

    children = []
    for (index, start, end), shard_path in zip(shards, shard_paths):
        shard_md = work_dir / f"shard_{index:02d}.md"
        log_path = work_dir / f"shard_{index:02d}.log"
        command = [
            sys.executable,
            str(ROOT / "run_official_geo_qwen_reproduction.py"),
            "--dataset", args.dataset,
            "--base-url", args.base_url,
            "--model", args.model,
            "--prompt-profile", args.prompt_profile,
            "--refined-prompt-file", args.refined_prompt_file,
            "--verified-evidence-mode", args.verified_evidence_mode,
            "--start-line", str(start),
            "--end-line", str(end),
            "--output-jsonl", str(shard_path),
            "--output-md", str(shard_md),
            "--answer-max-tokens", str(args.answer_max_tokens),
            "--optimizer-max-tokens", str(args.optimizer_max_tokens),
            "--num-completions", str(args.num_completions),
            "--resume",
        ]
        for option, value in (
            ("--answer-base-url", args.answer_base_url),
            ("--answer-model", args.answer_model),
            ("--optimizer-base-url", args.optimizer_base_url),
            ("--optimizer-model", args.optimizer_model),
        ):
            if value:
                command.extend([option, value])
        log_handle = log_path.open("a", encoding="utf-8")
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
        )
        children.append((index, start, end, process, log_handle, log_path))
        print(f"Started shard {index}: lines {start}-{end}, pid={process.pid}", flush=True)

    try:
        while any(process.poll() is None for _, _, _, process, _, _ in children):
            rows = merge_results(shard_paths, output_jsonl, output_md, parallel_config)
            counts = {
                status: sum(row.get("status") == status for row in rows)
                for status in ("ok", "skipped", "error")
            }
            running = sum(process.poll() is None for _, _, _, process, _, _ in children)
            print(
                f"Progress: rows={len(rows)}/{args.count}, ok={counts['ok']}, "
                f"skipped={counts['skipped']}, errors={counts['error']}, "
                f"running_shards={running}",
                flush=True,
            )
            time.sleep(args.poll_seconds)
    finally:
        for _, _, _, process, log_handle, _ in children:
            if process.poll() is None:
                process.terminate()
            log_handle.close()

    rows = merge_results(shard_paths, output_jsonl, output_md, parallel_config)
    failed_processes = [
        (index, process.returncode, str(log_path))
        for index, _, _, process, _, log_path in children
        if process.returncode != 0
    ]
    errors = [row for row in rows if row.get("status") == "error"]
    print(f"Final rows: {len(rows)}/{args.count}; errors={len(errors)}", flush=True)
    print(f"Wrote {output_jsonl}", flush=True)
    print(f"Wrote {output_md}", flush=True)
    if failed_processes or len(rows) != args.count or errors:
        raise SystemExit(
            f"Incomplete run: failed_processes={failed_processes}, "
            f"rows={len(rows)}, errors={len(errors)}"
        )


if __name__ == "__main__":
    main()
