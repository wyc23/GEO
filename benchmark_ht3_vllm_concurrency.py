#!/usr/bin/env python3
"""Benchmark client-side concurrency against the HT-3 OpenAI-compatible vLLM API."""

import argparse
import ast
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:18001/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--requests", type=int, default=4)
    parser.add_argument("--concurrency", type=int, nargs="+", default=[1, 2, 4])
    parser.add_argument("--max-tokens", type=int, default=128)
    parser.add_argument("--server-max-num-seqs", type=int)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--output-json", default="ht3_vllm_concurrency_benchmark.json")
    parser.add_argument("--output-md", default="ht3_vllm_concurrency_benchmark.md")
    return parser.parse_args()


def load_query_prompt(path):
    tree = ast.parse(Path(path).read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "query_prompt" for target in node.targets):
                return ast.literal_eval(node.value)
    raise RuntimeError(f"query_prompt not found in {path}")


def build_prompt(dataset_path):
    with Path(dataset_path).open() as handle:
        record = json.loads(next(handle))
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if not sources or any(not source for source in sources):
        raise RuntimeError("The first dataset record has missing cleaned_text sources")
    source_text = "\n\n".join(
        f"### Source {index + 1}:\n{source}\n\n\n"
        for index, source in enumerate(sources)
    )
    template = load_query_prompt("src/generative_le.py")
    return record["query"], template.format(query=record["query"], source_text=source_text)


def send_request(args, prompt, request_id, max_tokens=None):
    started = time.perf_counter()
    try:
        response = requests.post(
            f"{args.base_url.rstrip('/')}/chat/completions",
            json={
                "model": args.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "max_tokens": max_tokens if max_tokens is not None else args.max_tokens,
                "chat_template_kwargs": {"enable_thinking": False},
            },
            timeout=args.timeout,
        )
        latency = time.perf_counter() - started
        response.raise_for_status()
        body = response.json()
        usage = body.get("usage", {})
        choice = body.get("choices", [{}])[0]
        return {
            "request_id": request_id,
            "ok": True,
            "latency_seconds": latency,
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "finish_reason": choice.get("finish_reason"),
            "response_preview": choice.get("message", {}).get("content", "")[:160],
        }
    except Exception as exc:
        return {
            "request_id": request_id,
            "ok": False,
            "latency_seconds": time.perf_counter() - started,
            "error": repr(exc),
        }


def run_batch(args, prompt, concurrency):
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [
            executor.submit(send_request, args, prompt, request_id)
            for request_id in range(1, args.requests + 1)
        ]
        requests_result = [future.result() for future in as_completed(futures)]
    wall_seconds = time.perf_counter() - started
    requests_result.sort(key=lambda item: item["request_id"])
    successful = [item for item in requests_result if item["ok"]]
    completion_tokens = sum(item["completion_tokens"] for item in successful)
    return {
        "concurrency": concurrency,
        "request_count": args.requests,
        "successful_requests": len(successful),
        "wall_seconds": wall_seconds,
        "requests_per_second": len(successful) / wall_seconds,
        "completion_tokens": completion_tokens,
        "completion_tokens_per_second": completion_tokens / wall_seconds,
        "mean_latency_seconds": statistics.mean(item["latency_seconds"] for item in successful)
        if successful
        else None,
        "max_latency_seconds": max(item["latency_seconds"] for item in successful)
        if successful
        else None,
        "requests": requests_result,
    }


def render_markdown(result):
    lines = [
        "# HT-3 vLLM Concurrency Benchmark",
        "",
        f"- Model: `{result['config']['model']}`",
        f"- Query: {result['query']}",
        f"- Prompt characters: {result['prompt_characters']}",
        f"- Requests per batch: {result['config']['requests']}",
        f"- Maximum output tokens per request: {result['config']['max_tokens']}",
        "- Thinking disabled; temperature 0",
        "",
        "| Concurrency | Success | Wall time (s) | Mean latency (s) | Output tok/s | Requests/s | Speedup vs c=1 |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    baseline = result["batches"][0]["wall_seconds"]
    for batch in result["batches"]:
        lines.append(
            "| {concurrency} | {successful_requests}/{request_count} | {wall_seconds:.2f} | "
            "{mean_latency_seconds:.2f} | {completion_tokens_per_second:.2f} | "
            "{requests_per_second:.4f} | {speedup:.2f}x |".format(
                **batch,
                speedup=baseline / batch["wall_seconds"],
            )
        )
    lines.extend(["", "## Per-request Latency", ""])
    for batch in result["batches"]:
        latencies = ", ".join(
            f"{item['latency_seconds']:.2f}s" if item["ok"] else f"ERROR: {item['error']}"
            for item in batch["requests"]
        )
        lines.append(f"- Concurrency {batch['concurrency']}: {latencies}")
    lines.extend([
        "",
        "## Server Configuration",
        "",
        "The benchmark was run while HT-3 vLLM was configured with "
        f"`--max-num-seqs {result['config']['server_max_num_seqs']}`.",
        "",
    ])
    return "\n".join(lines)


def main():
    args = parse_args()
    query, prompt = build_prompt(args.dataset)

    warmup = send_request(args, prompt, "warmup", max_tokens=8)
    if not warmup["ok"]:
        raise RuntimeError(f"Warmup failed: {warmup['error']}")

    batches = []
    for concurrency in args.concurrency:
        print(f"Running concurrency={concurrency}", flush=True)
        batches.append(run_batch(args, prompt, concurrency))

    result = {
        "config": vars(args),
        "query": query,
        "prompt_characters": len(prompt),
        "warmup": warmup,
        "batches": batches,
    }
    Path(args.output_json).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    Path(args.output_md).write_text(render_markdown(result) + "\n")
    print(render_markdown(result), flush=True)


if __name__ == "__main__":
    main()
