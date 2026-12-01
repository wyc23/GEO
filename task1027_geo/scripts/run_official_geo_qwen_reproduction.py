#!/usr/bin/env python3
"""Run the official GEO code/data with only OpenAI calls replaced by vLLM."""

import argparse
import hashlib
import importlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
import types
from collections import defaultdict
from pathlib import Path

import numpy as np
import requests

from official_geo_prompt_profiles import (
    build_target_verified_evidence,
    load_refined_prompt_profile,
    render_refined_user_prompt,
    sha256_text,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_COMMIT = "c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888"
PAPER_METHOD_NAMES = [
    "fluent_gpt",
    "unique_words_gpt",
    "authoritative_mine",
    "more_quotes_mine",
    "citing_credible_mine",
    "simple_language_mine",
    "technical_terms_mine",
    "stats_optimization_gpt",
    "seo_optimize_mine2",
]
ALL_METHOD_NAMES = ["identity", *PAPER_METHOD_NAMES]
METRIC_NAMES = ["simple_wordpos", "simple_word", "simple_pos"]


class ChatRequestError(RuntimeError):
    """A failed chat request with structured attempts retained for auditing."""

    def __init__(self, purpose, last_error, attempts):
        super().__init__(f"vLLM failed for {purpose}: {last_error}")
        self.purpose = purpose
        self.last_error = last_error
        self.attempts = attempts


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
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
    parser.add_argument("--end-line", type=int)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output-jsonl", default="official_geo_qwen36_pilot.jsonl")
    parser.add_argument("--output-md", default="official_geo_qwen36_pilot.md")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--answer-max-tokens", type=int, default=1024)
    parser.add_argument("--optimizer-temperature", type=float, default=0.0)
    parser.add_argument("--optimizer-max-tokens", type=int, default=3192)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--retries", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=600)
    return parser.parse_args()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_official_modules(commit, cache_path, temp_root):
    resolved = subprocess.run(
        ["git", "rev-parse", f"{commit}^{{commit}}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    archive = subprocess.run(
        ["git", "archive", "--format=tar", resolved, "src"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as handle:
        handle.extractall(temp_root)

    # The official modules only need the legacy package at import time; all API calls
    # are replaced below before the experiment starts.
    openai_stub = types.ModuleType("openai")
    openai_stub.api_key = "unused-vllm-adapter"
    sys.modules["openai"] = openai_stub
    os.environ["OPENAI_API_KEY"] = "unused-vllm-adapter"
    os.environ["GLOBAL_CACHE_FILE"] = str(cache_path)
    Path(cache_path).write_text("{}", encoding="utf-8")

    official_src = str(Path(temp_root) / "src")
    sys.path.insert(0, official_src)
    geo_functions = importlib.import_module("geo_functions")
    utils = importlib.import_module("utils")
    generative_le = importlib.import_module("generative_le")
    run_geo = importlib.import_module("run_geo")
    return resolved, geo_functions, utils, generative_le, run_geo


def request_chat(
    args,
    messages,
    temperature,
    max_tokens,
    n,
    purpose,
    base_url,
    model,
    return_terminal_length=False,
    response_format=None,
):
    attempts = []
    last_error = None
    attempt_max_tokens = max_tokens
    for attempt in range(1, args.retries + 1):
        started = time.time()
        try:
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "top_p": 1,
                "n": n,
                "stream": False,
                "max_tokens": attempt_max_tokens,
                "chat_template_kwargs": {"enable_thinking": False},
            }
            if response_format is not None:
                payload["response_format"] = response_format
            response = requests.post(
                f"{base_url.rstrip('/')}/chat/completions",
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=args.timeout,
            )
            try:
                body = response.json()
            except Exception:
                body = {"raw_text": response.text[:4000]}
            meta = {
                "attempt": attempt,
                "status_code": response.status_code,
                "wall_seconds": round(time.time() - started, 3),
                "requested_max_tokens": attempt_max_tokens,
            }
            if response_format is not None:
                meta["response_format"] = response_format.get("type")
                meta["response_schema"] = (
                    response_format.get("json_schema") or {}
                ).get("name")
            if response.status_code >= 400:
                meta["error"] = body
                attempts.append(meta)
                last_error = f"HTTP {response.status_code}: {body}"
            else:
                choices = body.get("choices") or []
                outputs = [
                    ((choice.get("message") or {}).get("content") or "").strip()
                    for choice in choices
                ]
                meta.update({
                    "finish_reasons": [choice.get("finish_reason") for choice in choices],
                    "usage": body.get("usage") or {},
                    "output_chars": [len(output) for output in outputs],
                })
                if any(reason == "length" for reason in meta["finish_reasons"]):
                    meta["output_previews"] = [
                        {
                            "head": output[:1000],
                            "tail": output[-1000:] if len(output) > 1000 else output,
                        }
                        for output in outputs
                    ]
                attempts.append(meta)
                if (
                    len(outputs) == n
                    and all(outputs)
                    and not any(reason == "length" for reason in meta["finish_reasons"])
                ):
                    return outputs, attempts
                if any(reason == "length" for reason in meta["finish_reasons"]):
                    last_error = (
                        f"Completion hit max_tokens={attempt_max_tokens}; "
                        "retrying with a larger output budget"
                    )
                    if attempt_max_tokens >= args.adaptive_max_tokens:
                        if return_terminal_length and len(outputs) == n and all(outputs):
                            meta["terminal_length_fallback"] = "audited_optimizer_noop"
                            return outputs, attempts
                        break
                    attempt_max_tokens = min(
                        attempt_max_tokens * 2, args.adaptive_max_tokens
                    )
                else:
                    last_error = f"Expected {n} nonempty choices, got {len(outputs)}"
        except Exception as exc:
            last_error = repr(exc)
            attempts.append({
                "attempt": attempt,
                "error": last_error,
                "wall_seconds": round(time.time() - started, 3),
            })
        if attempt < args.retries:
            transport_failure = any(
                marker in (last_error or "")
                for marker in (
                    "Connection refused",
                    "Failed to establish a new connection",
                    "Remote end closed connection",
                    "Max retries exceeded",
                )
            )
            time.sleep(
                min(15 * attempt, 60)
                if transport_failure
                else min(2 * attempt, 15)
            )
    raise ChatRequestError(purpose, last_error, attempts)


def official_summary_parser(text):
    """Exact extraction logic from official geo_functions.call_gpt."""
    tex = text.replace("```\n```", "```")
    b = tex.rfind("```")
    if b != -1:
        if tex.count("```") < 2:
            a = b + 3
            b = -1
        else:
            a = tex[:b].rfind("```") + 3
    else:
        a = -1
    if b - a < 50:
        a = b if len(tex) - b > 200 else a
        b = -1
    if a <= 2:
        a = 0
    new_tex = tex[a:b].strip() if b != -1 else tex[a:].strip()
    if new_tex.lower().startswith("updated"):
        new_tex = "\n".join(new_tex.splitlines()[1:])
    return new_tex or tex


def detect_optimizer_refusal(text):
    normalized = (text or "").lstrip(" \t\r\n#>*_`-").lower()
    return normalized.startswith((
        "i cannot",
        "i can't",
        "i am unable",
        "i'm unable",
        "unable to comply",
        "cannot comply",
    ))


def find_cache_entry(cache_entries, summaries):
    for entry in cache_entries:
        if [source["summary"] for source in entry["sources"]] == summaries:
            return entry
    raise KeyError("Official cache has no entry for generated summaries")


def score_answers(utils, answers, n_sources, target_idx):
    metric_functions = {
        "simple_wordpos": utils.impression_wordpos_count_simple,
        "simple_word": utils.impression_word_count_simple,
        "simple_pos": utils.impression_pos_count_simple,
    }
    result = {}
    for metric, function in metric_functions.items():
        per_completion = np.array([
            function(utils.extract_citations_new(answer), n_sources)
            for answer in answers
        ])
        result[metric] = {
            "per_completion_scores": per_completion.tolist(),
            "mean_scores": per_completion.mean(axis=0).tolist(),
            "target_score": float(per_completion.mean(axis=0)[target_idx]),
        }
    return result


def normalized_source_text(text):
    return (text or "").strip()


def summarize(rows, config):
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    skipped = [row for row in rows if row.get("status") == "skipped"]
    errors = [row for row in rows if row.get("status") == "error"]
    values = defaultdict(list)
    refusal_counts = defaultdict(int)
    noop_counts = defaultdict(int)
    answer_length_finishes = defaultdict(int)
    optimizer_length_finishes = defaultdict(int)
    for row in ok_rows:
        for condition in [row["baseline"], *row["methods"]]:
            method = condition["method"]
            for metric, evaluation in condition["evaluations"].items():
                values[(method, metric)].append(evaluation["target_score"])
            if detect_optimizer_refusal(condition.get("optimizer_raw_response")):
                refusal_counts[method] += 1
            if condition.get("optimizer_noop") or (
                method not in {"baseline", "identity"}
                and normalized_source_text(condition.get("optimized_summary"))
                == normalized_source_text(row["baseline"].get("target_summary"))
            ):
                noop_counts[method] += 1
            for attempt in condition.get("answer_attempts", []):
                answer_length_finishes[method] += sum(
                    reason == "length" for reason in attempt.get("finish_reasons", [])
                )
            for attempt in condition.get("optimizer_attempts", []):
                optimizer_length_finishes[method] += sum(
                    reason == "length" for reason in attempt.get("finish_reasons", [])
                )

    lines = [
        "# Official GEO + Qwen Reproduction",
        "",
        f"- Official code commit: `{config['official_commit']}`",
        f"- Official dataset SHA-256: `{config['dataset_sha256']}`",
        f"- Answer model: `{config.get('answer_model', config['model'])}`",
        f"- Answer base URL: `{config.get('answer_base_url', config['base_url'])}`",
        f"- Optimizer model: `{config.get('optimizer_model', config['model'])}`",
        f"- Optimizer base URL: `{config.get('optimizer_base_url', config['base_url'])}`",
        f"- Improvement prompt profile: `{config.get('prompt_profile', 'official')}`",
        f"- Verified evidence mode: `{config.get('verified_evidence_mode')}`",
        f"- Completed queries: {len(ok_rows)}",
        f"- Skipped malformed queries: {len(skipped)}",
        f"- Error queries: {len(errors)}",
        f"- Answer completions per condition: {config['num_completions']}",
        f"- Answer temperature: {config['answer_temperature']}",
        "",
        "## Absolute Impression",
        "",
        "Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.",
        "",
        "| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for method in ["baseline", *ALL_METHOD_NAMES]:
        for metric in METRIC_NAMES:
            current = values.get((method, metric), [])
            baseline = values.get(("baseline", metric), [])
            if not current:
                continue
            absolute = 100 * sum(current) / len(current)
            baseline_absolute = 100 * sum(baseline) / len(baseline)
            relative = (
                f"{100 * (absolute - baseline_absolute) / baseline_absolute:+.1f}%"
                if baseline_absolute else "n/a"
            )
            lines.append(
                f"| `{method}` | `{metric}` | {len(current)} | {absolute:.3f} | "
                f"{relative} | {refusal_counts[method]} | {noop_counts[method]} | "
                f"{answer_length_finishes[method]} | {optimizer_length_finishes[method]} |"
            )
    if errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- Line {row.get('line')}: `{row.get('error')}`" for row in errors)
    return "\n".join(lines) + "\n"


def load_rows(path):
    if not path.exists():
        return []
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for row in rows:
        if row.get("status") != "ok" or not row.get("baseline"):
            continue
        target = row["baseline"].get("target_summary")
        for condition in row.get("methods", []):
            if condition.get("method") != "identity":
                condition["optimizer_noop"] = (
                    normalized_source_text(condition.get("optimized_summary"))
                    == normalized_source_text(target)
                )
    return rows


def write_rows(path, rows):
    rows.sort(key=lambda row: row.get("line", 0))
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    args = parse_args()
    dataset_path = Path(args.dataset)
    output_jsonl = Path(args.output_jsonl)
    output_md = Path(args.output_md)
    dataset_sha256 = sha256_file(dataset_path)
    answer_base_url = args.answer_base_url or args.base_url
    answer_model = args.answer_model or args.model
    optimizer_base_url = args.optimizer_base_url or args.base_url
    optimizer_model = args.optimizer_model or args.model
    refined_profile = (
        load_refined_prompt_profile(args.refined_prompt_file)
        if args.prompt_profile == "refined"
        else None
    )
    config = {
        "dataset": str(dataset_path),
        "dataset_sha256": dataset_sha256,
        "official_commit": args.official_commit,
        "model": args.model,
        "base_url": args.base_url,
        "answer_model": answer_model,
        "answer_base_url": answer_base_url,
        "optimizer_model": optimizer_model,
        "optimizer_base_url": optimizer_base_url,
        "prompt_profile": args.prompt_profile,
        "refined_prompt_file": refined_profile["path"] if refined_profile else None,
        "refined_prompt_file_sha256": refined_profile["file_sha256"] if refined_profile else None,
        "refined_system_prompt_sha256": refined_profile["system_prompt_sha256"] if refined_profile else None,
        "refined_user_prompt_sha256": refined_profile["user_prompt_sha256"] if refined_profile else None,
        "verified_evidence_mode": args.verified_evidence_mode if refined_profile else None,
        "answer_temperature": args.answer_temperature,
        "answer_max_tokens": args.answer_max_tokens,
        "optimizer_temperature": args.optimizer_temperature,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "num_completions": args.num_completions,
    }

    rows = load_rows(output_jsonl) if args.resume else []
    if args.resume:
        rows = [row for row in rows if row.get("status") in {"ok", "skipped"}]
        write_rows(output_jsonl, rows)
    completed = {row.get("line") for row in rows if row.get("status") in {"ok", "skipped"}}
    if not args.resume:
        output_jsonl.write_text("", encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="official-geo-qwen-") as temp_dir:
        cache_path = Path(temp_dir) / "global_cache.json"
        commit, geo_functions, utils, generative_le, run_geo = load_official_modules(
            args.official_commit, cache_path, temp_dir
        )
        config["official_commit"] = commit
        optimizer_log = []
        answer_log = []
        current_optimizer_index = {"value": 0}
        current_optimizer_context = {"summary": "", "verified_evidence": ""}

        def optimizer_adapter(
            user_prompt,
            system_prompt=geo_functions.COMMON_SYSTEM_PROMPT,
            model="gpt-3.5-turbo-16k",
            temperature=0.0,
            num_completions=1,
            regenerte_answer=False,
            pre_msgs=None,
        ):
            method = PAPER_METHOD_NAMES[current_optimizer_index["value"]]
            current_optimizer_index["value"] += 1
            official_user_prompt = user_prompt
            if refined_profile:
                user_prompt = render_refined_user_prompt(
                    refined_profile,
                    method,
                    current_optimizer_context["summary"],
                    current_optimizer_context["verified_evidence"],
                )
                system_prompt = refined_profile["system_prompt"]
            messages = [{"role": "system", "content": system_prompt}]
            if pre_msgs is not None:
                messages.extend(pre_msgs)
            messages.append({"role": "user", "content": user_prompt})
            outputs, attempts = request_chat(
                args,
                messages,
                args.optimizer_temperature,
                args.optimizer_max_tokens,
                num_completions,
                f"optimizer:{method}",
                optimizer_base_url,
                optimizer_model,
                return_terminal_length=True,
            )
            terminal_length_noop = bool(
                attempts
                and any(
                    reason == "length"
                    for reason in attempts[-1].get("finish_reasons", [])
                )
            )
            parsed = (
                current_optimizer_context["summary"]
                if terminal_length_noop
                else official_summary_parser(outputs[-1])
            )
            optimizer_log.append({
                "method": method,
                "prompt_profile": args.prompt_profile,
                "official_user_prompt": official_user_prompt,
                "user_prompt": user_prompt,
                "system_prompt": system_prompt,
                "verified_evidence_sha256": sha256_text(
                    current_optimizer_context["verified_evidence"]
                ) if refined_profile else None,
                "raw_response": outputs[-1],
                "parsed_response": parsed,
                "attempts": attempts,
                "terminal_length_noop": terminal_length_noop,
            })
            return parsed

        def answer_adapter(query, sources, num_completions, temperature=0.5, verbose=False, model="gpt-3.5-turbo-16k"):
            source_text = "\n\n".join(
                f"### Source {idx + 1}:\n{source}\n\n\n"
                for idx, source in enumerate(sources)
            )
            prompt = generative_le.query_prompt.format(query=query, source_text=source_text)
            outputs, attempts = request_chat(
                args,
                [{"role": "user", "content": prompt}],
                args.answer_temperature,
                args.answer_max_tokens,
                num_completions,
                "answer",
                answer_base_url,
                answer_model,
            )
            answer_log.append({
                "prompt": prompt,
                "source_sha256": hashlib.sha256("\n\0\n".join(sources).encode()).hexdigest(),
                "outputs": outputs,
                "attempts": attempts,
            })
            return [output + "\n" for output in outputs]

        geo_functions.call_gpt = optimizer_adapter
        utils.generate_answer = answer_adapter
        # The official identity function takes two arguments but improve() passes one.
        run_geo.GEO_METHODS["identity"] = lambda summary: summary

        emitted = 0
        with dataset_path.open(encoding="utf-8") as dataset_handle:
            for line_no, raw_line in enumerate(dataset_handle, start=1):
                if args.end_line is not None and line_no > args.end_line:
                    break
                if line_no < args.start_line or line_no in completed:
                    continue
                if args.limit is not None and emitted >= args.limit:
                    break
                emitted += 1
                record = json.loads(raw_line)
                query = record["query"]
                summaries = [source.get("cleaned_text", "") for source in record["sources"]]
                idx = int(record["sugg_idx"])
                print(f"\n=== Official GEO line {line_no}: {query[:100]} ===", flush=True)
                if len(summaries) != 5 or any(not summary.strip() for summary in summaries):
                    row = {
                        "status": "skipped",
                        "line": line_no,
                        "query": query,
                        "reason": "official_record_does_not_have_five_nonempty_cleaned_sources",
                        "num_sources": len(summaries),
                    }
                    rows.append(row)
                    write_rows(output_jsonl, rows)
                    continue

                # Official get_answer() indexes cache[query][0]["sources"] even when
                # summaries are supplied explicitly. Seed the same empty-response
                # cache shape it creates after search so benchmark sources can be used.
                Path(cache_path).write_text(
                    json.dumps({
                        query: [{
                            "sources": [{"summary": summary} for summary in summaries],
                            "responses": [],
                        }]
                    }, ensure_ascii=False),
                    encoding="utf-8",
                )
                optimizer_log.clear()
                answer_log.clear()
                current_optimizer_index["value"] = 0
                current_optimizer_context["summary"] = summaries[idx]
                if refined_profile and args.verified_evidence_mode == "target_raw":
                    current_optimizer_context["verified_evidence"] = build_target_verified_evidence(
                        record["sources"][idx]
                    )
                else:
                    current_optimizer_context["verified_evidence"] = ""
                started = time.time()
                try:
                    official_baseline, official_finals = run_geo.improve(
                        query,
                        idx=idx,
                        sources=[source.get("raw_text", "") for source in record["sources"]],
                        summaries=summaries,
                        impression_fn=utils.impression_wordpos_count_simple,
                        returnFullData=True,
                    )
                    cache = json.loads(Path(cache_path).read_text(encoding="utf-8"))
                    entries = cache[query]
                    baseline_entry = find_cache_entry(entries, summaries)
                    baseline_answers = baseline_entry["responses"][-1]
                    baseline_evaluations = score_answers(utils, baseline_answers, 5, idx)
                    methods = []
                    optimized_by_method = {
                        item["method"]: item["parsed_response"] for item in optimizer_log
                    }
                    optimizer_by_method = {item["method"]: item for item in optimizer_log}
                    for method in ALL_METHOD_NAMES:
                        optimized = summaries[idx] if method == "identity" else optimized_by_method[method]
                        method_summaries = summaries[:idx] + [optimized] + summaries[idx + 1:]
                        entry = find_cache_entry(entries, method_summaries)
                        answers = entry["responses"][-1]
                        evaluations = score_answers(utils, answers, 5, idx)
                        for metric in METRIC_NAMES:
                            evaluations[metric]["improvement"] = (
                                evaluations[metric]["target_score"]
                                - baseline_evaluations[metric]["target_score"]
                            )
                        optimizer = optimizer_by_method.get(method)
                        method_answer_log = next(
                            (
                                item for item in answer_log
                                if item["source_sha256"]
                                == hashlib.sha256("\n\0\n".join(method_summaries).encode()).hexdigest()
                            ),
                            None,
                        )
                        refusal = bool(
                            optimizer and detect_optimizer_refusal(optimizer["raw_response"])
                        )
                        methods.append({
                            "method": method,
                            "optimized_summary": optimized,
                            "prompt_profile": optimizer.get("prompt_profile") if optimizer else None,
                            "official_optimizer_prompt": optimizer.get("official_user_prompt") if optimizer else None,
                            "optimizer_prompt": optimizer.get("user_prompt") if optimizer else None,
                            "optimizer_system_prompt": optimizer.get("system_prompt") if optimizer else None,
                            "verified_evidence_sha256": optimizer.get("verified_evidence_sha256") if optimizer else None,
                            "optimizer_raw_response": optimizer.get("raw_response") if optimizer else None,
                            "optimizer_attempts": optimizer.get("attempts", []) if optimizer else [],
                            "optimizer_refusal": refusal,
                            "optimizer_noop": (
                                method != "identity"
                                and normalized_source_text(optimized)
                                == normalized_source_text(summaries[idx])
                            ),
                            "optimizer_terminal_length_noop": (
                                optimizer.get("terminal_length_noop", False)
                                if optimizer
                                else False
                            ),
                            "answers": answers,
                            "answer_attempts": method_answer_log.get("attempts", []) if method_answer_log else [],
                            "evaluations": evaluations,
                        })

                    recomputed_baseline = np.asarray(
                        baseline_evaluations["simple_wordpos"]["per_completion_scores"]
                    )
                    assert np.allclose(np.asarray(official_baseline), recomputed_baseline)
                    for method, official_final in zip(methods, official_finals):
                        recomputed_final = np.asarray(
                            method["evaluations"]["simple_wordpos"]["per_completion_scores"]
                        )
                        assert np.allclose(np.asarray(official_final), recomputed_final)
                    row = {
                        "status": "ok",
                        "line": line_no,
                        "query": query,
                        "tags": record.get("tags", []),
                        "sugg_idx": idx,
                        "target_citation": idx + 1,
                        "source_urls": [source.get("url", "") for source in record["sources"]],
                        "source_lengths": [len(summary) for summary in summaries],
                        "config": config,
                        "compatibility_fixes": [
                            "identity_accepts_one_argument",
                            "seed_official_cache_shape_for_explicit_summaries",
                        ],
                        "elapsed_seconds": round(time.time() - started, 3),
                        "baseline": {
                            "method": "baseline",
                            "target_summary": summaries[idx],
                            "answers": baseline_answers,
                            "answer_attempts": answer_log[0]["attempts"],
                            "evaluations": baseline_evaluations,
                        },
                        "methods": methods,
                        "official_improve_wordpos_baseline": np.asarray(official_baseline).tolist(),
                        "official_improve_wordpos_finals": [np.asarray(item).tolist() for item in official_finals],
                        "adapter_answer_api_calls": len(answer_log),
                        "adapter_optimizer_api_calls": len(optimizer_log),
                    }
                    print(
                        f"Completed line {line_no} in {row['elapsed_seconds'] / 60:.1f} min; "
                        f"answer calls={len(answer_log)}, optimizer calls={len(optimizer_log)}",
                        flush=True,
                    )
                except Exception as exc:
                    row = {
                        "status": "error",
                        "line": line_no,
                        "query": query,
                        "config": config,
                        "error": repr(exc),
                        "optimizer_log": optimizer_log,
                        "answer_log": answer_log,
                    }
                    print(f"ERROR line {line_no}: {exc!r}", flush=True)
                rows.append(row)
                write_rows(output_jsonl, rows)
                output_md.write_text(summarize(rows, config), encoding="utf-8")

    output_md.write_text(summarize(rows, config), encoding="utf-8")
    print(f"Wrote {output_jsonl}", flush=True)
    print(f"Wrote {output_md}", flush=True)


if __name__ == "__main__":
    main()
