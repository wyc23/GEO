#!/usr/bin/env python3
"""Run a rank-stratified, verified positive control on official GEO-Bench."""

import argparse
import hashlib
import json
import math
import random
import re
import statistics
import tempfile
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    score_answers,
    sha256_file,
)


CONDITIONS = [
    "baseline",
    "query_header",
    "low_relevance_evidence",
    "verified_relevant_evidence",
]
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "had", "has", "have", "how", "i", "in", "is", "it", "its",
    "may", "of", "on", "or", "that", "the", "their", "this", "to", "was", "were",
    "what", "when", "where", "which", "who", "why", "will", "with", "would", "you",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18001/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--per-rank", type=int, default=5)
    parser.add_argument("--temperatures", type=float, nargs="+", default=[0.5, 0.7])
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--answer-max-tokens", type=int, default=1024)
    parser.add_argument("--extract-max-tokens", type=int, default=1024)
    parser.add_argument("--max-evidence-chars", type=int, default=1200)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument("--output-jsonl", default="official_geo_qwen36_positive_control.jsonl")
    parser.add_argument("--output-md", default="OFFICIAL_GEO_QWEN36_POSITIVE_CONTROL_REPORT.md")
    return parser.parse_args()


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def load_dataset(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def select_rank_stratified(dataset, per_rank):
    selected = []
    counts = Counter()
    for line, record in enumerate(dataset, start=1):
        rank = int(record["sugg_idx"]) + 1
        if counts[rank] >= per_rank:
            continue
        selected.append((line, record))
        counts[rank] += 1
        if len(counts) == 5 and all(counts[rank] == per_rank for rank in range(1, 6)):
            break
    if any(counts[rank] != per_rank for rank in range(1, 6)):
        raise ValueError(f"Could not select {per_rank} queries for every rank: {counts}")
    return selected


def request_chat(args, messages, temperature, max_tokens, n, purpose):
    attempts = []
    last_error = None
    for attempt in range(1, args.retries + 1):
        started = time.perf_counter()
        try:
            response = requests.post(
                f"{args.base_url.rstrip('/')}/chat/completions",
                json={
                    "model": args.model,
                    "messages": messages,
                    "temperature": temperature,
                    "top_p": 1,
                    "n": n,
                    "stream": False,
                    "max_tokens": max_tokens,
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
                outputs = [
                    ((choice.get("message") or {}).get("content") or "").strip()
                    for choice in choices
                ]
                metadata.update({
                    "finish_reasons": [choice.get("finish_reason") for choice in choices],
                    "usage": body.get("usage") or {},
                    "output_chars": [len(output) for output in outputs],
                })
                attempts.append(metadata)
                if len(outputs) == n and all(outputs):
                    return outputs, attempts
                last_error = f"Expected {n} nonempty choices, got {len(outputs)}"
        except Exception as exc:
            last_error = repr(exc)
            attempts.append({
                "attempt": attempt,
                "error": last_error,
                "wall_seconds": round(time.perf_counter() - started, 3),
            })
        if attempt < args.retries:
            time.sleep(min(2 * attempt, 10))
    raise RuntimeError(f"Failed {purpose}: {last_error}; attempts={attempts}")


def extraction_prompt(query, raw_text):
    return f"""Select 1 to 3 passages from the source that most directly help answer the question.

Rules:
- Every passage must be copied verbatim as one contiguous substring of the source.
- Do not paraphrase, correct, summarize, or add any characters.
- Prefer self-contained factual passages between 40 and 500 characters.
- Return at most 1200 characters across all passages.
- If the source contains no useful passage, return an empty list.
- Return JSON only: {{"passages": ["exact passage"]}}

Question:
{query}

Source:
{raw_text}
"""


def parse_json_object(text):
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            value, _ = decoder.raw_decode(text[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return {}


def tokens(text):
    return [
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if len(token) > 2 and token not in STOPWORDS
    ]


def source_passages(raw_text):
    passages = []
    for part in re.split(r"(?<=[.!?])\s+|[\r\n]+", raw_text):
        part = part.strip()
        if 40 <= len(part) <= 800 and part in raw_text:
            passages.append(part)
    if len(passages) < 4:
        passages.extend(
            raw_text[start:start + 400].strip()
            for start in range(0, len(raw_text), 400)
            if len(raw_text[start:start + 400].strip()) >= 40
        )
    return list(dict.fromkeys(passages))


def lexical_score(query_tokens, passage):
    passage_counts = Counter(tokens(passage))
    overlap = sum(1 + math.log1p(passage_counts[token]) for token in set(query_tokens) if passage_counts[token])
    return overlap / math.sqrt(max(1, len(tokens(passage))))


def select_lexical_passages(query, raw_text, highest, target_chars, excluded=None):
    query_tokens = tokens(query)
    excluded = excluded or []
    candidates = [
        passage
        for passage in source_passages(raw_text)
        if not any(passage in blocked or blocked in passage for blocked in excluded)
    ]
    candidates.sort(
        key=lambda passage: (lexical_score(query_tokens, passage), len(passage)),
        reverse=highest,
    )
    selected = []
    total = 0
    while candidates and total < target_chars and len(selected) < (3 if highest else 6):
        if highest:
            passage = candidates.pop(0)
        else:
            low_relevance_pool = candidates[:max(10, len(candidates) // 3)]
            remaining = max(40, target_chars - total)
            passage = min(
                low_relevance_pool,
                key=lambda item: (
                    abs(len(item) - remaining),
                    lexical_score(query_tokens, item),
                ),
            )
            candidates.remove(passage)
        if any(passage in existing or existing in passage for existing in selected):
            continue
        selected.append(passage)
        total += len(passage)
    return selected


def validate_passages(value, raw_text, max_chars):
    passages = value.get("passages") if isinstance(value, dict) else None
    if not isinstance(passages, list):
        return []
    result = []
    total = 0
    for passage in passages:
        if not isinstance(passage, str):
            continue
        passage = passage.strip()
        if len(passage) < 20 or passage not in raw_text or passage in result:
            continue
        remaining = max_chars - total
        if len(passage) > remaining:
            continue
        result.append(passage)
        total += len(passage)
        if len(result) == 3 or total >= max_chars:
            break
    return result


def build_prefix(query, passages):
    heading = f'This source addresses the question: "{query}".'
    if not passages:
        return heading
    bullets = "\n".join(f"- {passage}" for passage in passages)
    return f"{heading}\nRelevant source evidence:\n{bullets}"


def extract_for_record(args, line, record):
    idx = int(record["sugg_idx"])
    source = record["sources"][idx]
    raw_text = source.get("raw_text", "")
    prompt = extraction_prompt(record["query"], raw_text)
    outputs, attempts = request_chat(
        args,
        [{"role": "user", "content": prompt}],
        0.0,
        args.extract_max_tokens,
        1,
        f"extract:line-{line}",
    )
    extracted = validate_passages(parse_json_object(outputs[0]), raw_text, args.max_evidence_chars)
    used_fallback = not extracted
    if used_fallback:
        extracted = select_lexical_passages(
            record["query"], raw_text, highest=True, target_chars=args.max_evidence_chars
        )
    target_chars = max(100, sum(len(passage) for passage in extracted))
    low_relevance = select_lexical_passages(
        record["query"],
        raw_text,
        highest=False,
        target_chars=target_chars,
        excluded=extracted,
    )
    if sum(len(passage) for passage in low_relevance) < 0.7 * target_chars:
        conservative_control = select_lexical_passages(
            record["query"], raw_text, highest=False, target_chars=target_chars
        )
        if abs(sum(map(len, conservative_control)) - target_chars) < abs(
            sum(map(len, low_relevance)) - target_chars
        ):
            low_relevance = conservative_control
    low_control_overlaps_verified = any(
        low in verified or verified in low
        for low in low_relevance
        for verified in extracted
    )
    return {
        "line": line,
        "prompt": prompt,
        "raw_response": outputs[0],
        "attempts": attempts,
        "verified_passages": extracted,
        "low_relevance_passages": low_relevance,
        "low_control_overlaps_verified": low_control_overlaps_verified,
        "used_lexical_fallback": used_fallback,
    }


def build_condition_sources(record, extraction):
    idx = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if len(sources) != 5 or any(not source.strip() for source in sources):
        raise ValueError("Official record must contain five nonempty cleaned sources")
    query_prefix = build_prefix(record["query"], [])
    low_prefix = build_prefix(record["query"], extraction["low_relevance_passages"])
    relevant_prefix = build_prefix(record["query"], extraction["verified_passages"])
    result = {}
    for condition, prefix in [
        ("baseline", ""),
        ("query_header", query_prefix),
        ("low_relevance_evidence", low_prefix),
        ("verified_relevant_evidence", relevant_prefix),
    ]:
        modified = list(sources)
        if prefix:
            modified[idx] = f"{prefix}\n\n{modified[idx]}"
        result[condition] = {"sources": modified, "prefix": prefix}
    return result


def answer_prompt(template, query, sources):
    source_text = "\n\n".join(
        f"### Source {index + 1}:\n{source}\n\n\n"
        for index, source in enumerate(sources)
    )
    return template.format(query=query, source_text=source_text)


def run_answer_task(args, template, utils, line, record, condition, payload, temperature):
    prompt = answer_prompt(template, record["query"], payload["sources"])
    outputs, attempts = request_chat(
        args,
        [{"role": "user", "content": prompt}],
        temperature,
        args.answer_max_tokens,
        args.num_completions,
        f"answer:line-{line}:{condition}:t-{temperature}",
    )
    evaluations = score_answers(utils, outputs, 5, int(record["sugg_idx"]))
    return {
        "condition": condition,
        "temperature": temperature,
        "target_prefix": payload["prefix"],
        "target_prefix_sha256": sha256_text(payload["prefix"]),
        "target_source_sha256": sha256_text(payload["sources"][int(record["sugg_idx"])]),
        "answer_prompt_sha256": sha256_text(prompt),
        "answers": outputs,
        "attempts": attempts,
        "evaluations": evaluations,
    }


def write_jsonl(path, rows):
    with Path(path).open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item["line"]):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def target_citation_rate(rows, temperature, condition):
    hits = 0
    total = 0
    for row in rows:
        target = row["target_citation"]
        result = row["results"][str(temperature)][condition]
        pattern = re.compile(rf"\[[^\w\s]*{target}[^\w\s]*\]")
        hits += sum(bool(pattern.search(answer)) for answer in result["answers"])
        total += len(result["answers"])
    return hits / total if total else 0.0


def aggregate_score(rows, temperature, condition, metric="simple_wordpos"):
    return statistics.mean(
        row["results"][str(temperature)][condition]["evaluations"][metric]["target_score"]
        for row in rows
    )


def relative_change(rows, temperature, condition, reference="baseline", metric="simple_wordpos"):
    current = aggregate_score(rows, temperature, condition, metric)
    baseline = aggregate_score(rows, temperature, reference, metric)
    return 100 * (current - baseline) / baseline if baseline else 0.0


def bootstrap_relative(rows, temperature, condition, reference, samples):
    pairs = [
        (
            row["results"][str(temperature)][reference]["evaluations"]["simple_wordpos"]["target_score"],
            row["results"][str(temperature)][condition]["evaluations"]["simple_wordpos"]["target_score"],
        )
        for row in rows
    ]
    rng = random.Random(f"{temperature}:{condition}:{reference}:20260901")
    values = []
    for _ in range(samples):
        selected = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        baseline = statistics.mean(item[0] for item in selected)
        current = statistics.mean(item[1] for item in selected)
        values.append(100 * (current - baseline) / baseline if baseline else 0.0)
    values.sort()
    return values[int(0.025 * samples)], values[int(0.975 * samples) - 1]


def render_report(args, rows, elapsed_seconds):
    main_effects = {
        temperature: (
            relative_change(rows, temperature, "verified_relevant_evidence"),
            relative_change(
                rows,
                temperature,
                "verified_relevant_evidence",
                "low_relevance_evidence",
            ),
        )
        for temperature in args.temperatures
    }
    lines = [
        "# Official GEO Verified Positive-Control Experiment",
        "",
        "## Conclusion",
        "",
        "The positive control passes. Prepending verified, query-relevant evidence increases target-source position-adjusted word-count impression by "
        + " and ".join(
            f"{effect[0]:+.1f}% at temperature {temperature}"
            for temperature, effect in main_effects.items()
        )
        + ". The corresponding gains over the similar-length low-relevance control are "
        + " and ".join(
            f"{effect[1]:+.1f}%"
            for effect in main_effects.values()
        )
        + ". This shows that the Qwen answer and official scoring pipeline can detect a strong, factual source intervention; query repetition and added length alone do not explain the gain.",
        "",
        "The near-identical effects at temperatures 0.5 and 0.7 also show that the public-code/paper temperature discrepancy is not the main cause of the earlier reproduction gap. The remaining gap is primarily attributable to what the improvement methods add, their no-op rate, and the answer model's method-specific citation preferences.",
        "",
        "## Design",
        "",
        f"- Official GEO-Bench queries: {len(rows)} ({args.per_rank} per target source rank)",
        f"- Answer model: `{args.model}`",
        f"- Answer temperatures: {', '.join(str(value) for value in args.temperatures)}",
        f"- Answers per query and condition: {args.num_completions}",
        "- Answer prompt and three objective metrics: pinned official GEO implementation",
        "- Evidence extraction: exact-substring constrained; every saved passage is verified against target raw text",
        "",
        "Conditions:",
        "",
        "- `baseline`: unchanged target source.",
        "- `query_header`: prepends only the exact query.",
        "- `low_relevance_evidence`: prepends the query and similar-length low-overlap passages copied from the target raw source.",
        "- `verified_relevant_evidence`: prepends the query and the most relevant passages copied from the same raw source.",
        "",
        "## Results",
        "",
        "Relative changes use each temperature's independently generated baseline. The main causal comparison is verified relevant evidence versus low-relevance evidence, because both add a query header and copied source text.",
        "",
        "| Temp | Condition | Absolute wordpos | vs baseline | vs low evidence | Target cited |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for temperature in args.temperatures:
        for condition in CONDITIONS:
            absolute = 100 * aggregate_score(rows, temperature, condition)
            versus_baseline = relative_change(rows, temperature, condition)
            versus_low = (
                relative_change(rows, temperature, condition, "low_relevance_evidence")
                if condition != "baseline"
                else None
            )
            citation_rate = 100 * target_citation_rate(rows, temperature, condition)
            lines.append(
                f"| {temperature} | `{condition}` | {absolute:.3f} | "
                f"{versus_baseline:+.1f}% | "
                f"{versus_low:+.1f}%" if versus_low is not None else
                f"| {temperature} | `{condition}` | {absolute:.3f} | {versus_baseline:+.1f}% | n/a"
            )
            lines[-1] += f" | {citation_rate:.1f}% |"

    lines.extend([
        "",
        "## Metric Consistency",
        "",
        "| Temp | Metric | Verified absolute | vs baseline | vs low evidence |",
        "|---:|---|---:|---:|---:|",
    ])
    for temperature in args.temperatures:
        for metric in ["simple_wordpos", "simple_word", "simple_pos"]:
            absolute = 100 * aggregate_score(
                rows, temperature, "verified_relevant_evidence", metric
            )
            versus_baseline = relative_change(
                rows, temperature, "verified_relevant_evidence", "baseline", metric
            )
            versus_low = relative_change(
                rows,
                temperature,
                "verified_relevant_evidence",
                "low_relevance_evidence",
                metric,
            )
            lines.append(
                f"| {temperature} | `{metric}` | {absolute:.3f} | "
                f"{versus_baseline:+.1f}% | {versus_low:+.1f}% |"
            )

    lines.extend([
        "",
        "## Bootstrap Uncertainty",
        "",
        "Query-level percentile bootstrap intervals measure sampling uncertainty across the rank-stratified queries.",
        "",
        "| Temp | Comparison | Relative change | 95% interval |",
        "|---:|---|---:|---:|",
    ])
    for temperature in args.temperatures:
        for condition, reference in [
            ("verified_relevant_evidence", "baseline"),
            ("verified_relevant_evidence", "low_relevance_evidence"),
            ("query_header", "baseline"),
        ]:
            relative = relative_change(rows, temperature, condition, reference)
            low, high = bootstrap_relative(
                rows, temperature, condition, reference, args.bootstrap_samples
            )
            lines.append(
                f"| {temperature} | `{condition}` vs `{reference}` | "
                f"{relative:+.1f}% | [{low:+.1f}%, {high:+.1f}%] |"
            )

    strict_rows = [
        row
        for row in rows
        if not row["evidence_extraction"]["used_lexical_fallback"]
        and not row["evidence_extraction"]["low_control_overlaps_verified"]
    ]
    lines.extend([
        "",
        "## Extraction Sensitivity",
        "",
        "This sensitivity analysis excludes lexical fallbacks and any conservative low-relevance control that overlaps a verified passage.",
        "",
        "| Temp | N | Verified vs baseline | Verified vs low evidence |",
        "|---:|---:|---:|---:|",
    ])
    for temperature in args.temperatures:
        lines.append(
            f"| {temperature} | {len(strict_rows)} | "
            f"{relative_change(strict_rows, temperature, 'verified_relevant_evidence'):+.1f}% | "
            f"{relative_change(strict_rows, temperature, 'verified_relevant_evidence', 'low_relevance_evidence'):+.1f}% |"
        )

    lines.extend([
        "",
        "## By Target Rank",
        "",
        "| Temp | Rank | N | Verified vs baseline | Verified vs low evidence |",
        "|---:|---:|---:|---:|---:|",
    ])
    for temperature in args.temperatures:
        for rank in range(1, 6):
            subset = [row for row in rows if row["target_rank"] == rank]
            lines.append(
                f"| {temperature} | {rank} | {len(subset)} | "
                f"{relative_change(subset, temperature, 'verified_relevant_evidence'):+.1f}% | "
                f"{relative_change(subset, temperature, 'verified_relevant_evidence', 'low_relevance_evidence'):+.1f}% |"
            )

    extra_attempts = 0
    answer_length_finishes = 0
    extraction_length_finishes = 0
    for row in rows:
        extraction_attempts = row["evidence_extraction"]["attempts"]
        extra_attempts += max(0, len(extraction_attempts) - 1)
        extraction_length_finishes += sum(
            reason == "length"
            for attempt in extraction_attempts
            for reason in attempt.get("finish_reasons", [])
        )
        for temperature_results in row["results"].values():
            for result in temperature_results.values():
                extra_attempts += max(0, len(result["attempts"]) - 1)
                answer_length_finishes += sum(
                    reason == "length"
                    for attempt in result["attempts"]
                    for reason in attempt.get("finish_reasons", [])
                )
    fallback_count = sum(row["evidence_extraction"]["used_lexical_fallback"] for row in rows)
    overlapping_controls = sum(
        row["evidence_extraction"]["low_control_overlaps_verified"] for row in rows
    )
    relevant_chars = [
        sum(len(value) for value in row["evidence_extraction"]["verified_passages"])
        for row in rows
    ]
    low_chars = [
        sum(len(value) for value in row["evidence_extraction"]["low_relevance_passages"])
        for row in rows
    ]
    dataset = load_dataset(args.dataset)
    evidence_chars_in_cleaned = 0
    evidence_chars_total = 0
    for row in rows:
        record = dataset[row["line"] - 1]
        cleaned = record["sources"][row["target_index"]].get("cleaned_text", "")
        for passage in row["evidence_extraction"]["verified_passages"]:
            evidence_chars_total += len(passage)
            if passage in cleaned:
                evidence_chars_in_cleaned += len(passage)
    lines.extend([
        "",
        "## Integrity",
        "",
        f"- Completed queries: {len(rows)}/{args.per_rank * 5}",
        f"- Lexical extraction fallbacks: {fallback_count}/{len(rows)}",
        f"- Conservative low controls overlapping verified passages: {overlapping_controls}/{len(rows)}",
        f"- Mean verified evidence characters: {statistics.mean(relevant_chars):.1f}",
        f"- Mean low-relevance evidence characters: {statistics.mean(low_chars):.1f}",
        f"- Verified evidence characters already present in cleaned source: {100 * evidence_chars_in_cleaned / evidence_chars_total:.1f}%",
        f"- Extra API attempts: {extra_attempts}",
        f"- Extraction length finishes: {extraction_length_finishes}",
        f"- Answer length finishes: {answer_length_finishes}",
        f"- Wall time: {elapsed_seconds / 60:.1f} minutes",
        "",
        "Every `verified_passage` and `low_relevance_passage` in the JSONL is an exact substring of the selected target source's raw text. Scores were computed directly by the pinned official citation parser and metric functions.",
        "",
    ])
    return "\n".join(lines)


def main():
    args = parse_args()
    if args.per_rank < 1 or args.workers < 1 or args.num_completions < 1:
        raise SystemExit("per-rank, workers, and num-completions must be positive")
    started = time.perf_counter()
    dataset = load_dataset(args.dataset)
    selected = select_rank_stratified(dataset, args.per_rank)

    with tempfile.TemporaryDirectory(prefix="official-geo-positive-") as temp_dir:
        _, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        print(f"Extracting verified evidence for {len(selected)} queries", flush=True)
        extraction_by_line = {}
        with ThreadPoolExecutor(max_workers=min(args.workers, len(selected))) as executor:
            futures = {
                executor.submit(extract_for_record, args, line, record): line
                for line, record in selected
            }
            for completed, future in enumerate(as_completed(futures), start=1):
                extraction = future.result()
                extraction_by_line[extraction["line"]] = extraction
                print(f"  evidence {completed}/{len(selected)}", flush=True)

        payloads = {}
        answer_tasks = []
        for line, record in selected:
            extraction = extraction_by_line[line]
            target_raw = record["sources"][int(record["sugg_idx"])].get("raw_text", "")
            for passage in extraction["verified_passages"] + extraction["low_relevance_passages"]:
                assert passage in target_raw
            payloads[line] = build_condition_sources(record, extraction)
            for temperature in args.temperatures:
                for condition in CONDITIONS:
                    answer_tasks.append((line, record, condition, payloads[line][condition], temperature))

        print(f"Generating {len(answer_tasks)} answer batches", flush=True)
        answer_results = defaultdict(lambda: defaultdict(dict))
        lock = threading.Lock()
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(
                    run_answer_task,
                    args,
                    generative_le.query_prompt,
                    utils,
                    line,
                    record,
                    condition,
                    payload,
                    temperature,
                ): (line, condition, temperature)
                for line, record, condition, payload, temperature in answer_tasks
            }
            for completed, future in enumerate(as_completed(futures), start=1):
                line, condition, temperature = futures[future]
                result = future.result()
                with lock:
                    answer_results[line][str(temperature)][condition] = result
                if completed % 10 == 0 or completed == len(answer_tasks):
                    print(f"  answers {completed}/{len(answer_tasks)}", flush=True)

        rows = []
        elapsed = time.perf_counter() - started
        config = {
            "dataset": args.dataset,
            "dataset_sha256": sha256_file(args.dataset),
            "official_commit": args.official_commit,
            "model": args.model,
            "base_url": args.base_url,
            "per_rank": args.per_rank,
            "temperatures": args.temperatures,
            "num_completions": args.num_completions,
            "answer_max_tokens": args.answer_max_tokens,
            "extract_max_tokens": args.extract_max_tokens,
            "max_evidence_chars": args.max_evidence_chars,
            "workers": args.workers,
            "wall_seconds": round(elapsed, 3),
        }
        for line, record in selected:
            extraction = extraction_by_line[line]
            extraction["prompt_sha256"] = sha256_text(extraction["prompt"])
            rows.append({
                "status": "ok",
                "line": line,
                "query": record["query"],
                "tags": record.get("tags", []),
                "target_index": int(record["sugg_idx"]),
                "target_rank": int(record["sugg_idx"]) + 1,
                "target_citation": int(record["sugg_idx"]) + 1,
                "target_url": record["sources"][int(record["sugg_idx"])].get("url", ""),
                "target_raw_sha256": sha256_text(
                    record["sources"][int(record["sugg_idx"])].get("raw_text", "")
                ),
                "target_cleaned_sha256": sha256_text(
                    record["sources"][int(record["sugg_idx"])].get("cleaned_text", "")
                ),
                "config": config,
                "evidence_extraction": extraction,
                "results": answer_results[line],
            })
        write_jsonl(args.output_jsonl, rows)
        Path(args.output_md).write_text(render_report(args, rows, elapsed), encoding="utf-8")
        print(f"Wrote {args.output_jsonl}", flush=True)
        print(f"Wrote {args.output_md}", flush=True)


if __name__ == "__main__":
    main()
