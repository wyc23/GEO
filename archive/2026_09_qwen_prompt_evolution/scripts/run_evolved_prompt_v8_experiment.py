#!/usr/bin/env python3
"""Run the v8 explicit-query-evidence experiment on official GEO-Bench."""

import argparse
import hashlib
import itertools
import json
import math
import random
import re
import statistics
import tempfile
import threading
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    request_chat,
    score_answers,
    sha256_file,
)


CONDITIONS = (
    "baseline",
    "query_header",
    "low_relevance_evidence",
    "v7_promoted_evidence",
    "v8_expanded_evidence",
)
METRICS = ("simple_wordpos", "simple_word", "simple_pos")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "had", "has", "have", "how", "i", "in", "is", "it", "its",
    "may", "of", "on", "or", "that", "the", "their", "this", "to", "was", "were",
    "what", "when", "where", "which", "who", "why", "will", "with", "would", "you",
}
EVIDENCE_VERIFIER_SYSTEM_PROMPT = """You audit whether candidate source passages explicitly answer a user question. Use only the supplied passages. Every passage must be self-contained and explicitly state a concrete answer value and the relation requested by the question. Reject unresolved pronouns, heading-dependent fragments, keyword overlap, related but different facts, and inferred answers. A language name or adjective (for example, Kannada) does not by itself establish a geographic relation (for example, in Karnataka). Never accept a relation because it is implied, suggested, likely, or known from outside the passages. If the question requests N names or examples, the passages together must explicitly establish at least N distinct qualifying items.

Return JSON only: {"supported": true, "reason": "brief reason"}"""
LOW_CONTROL_VERIFIER_SYSTEM_PROMPT = """You audit a negative-control passage set. Decide whether any supplied passage explicitly provides a fact, name, value, or relation that helps answer any part of the user question. Related subject matter without the requested answer relation does not answer it.

Return JSON only: {"answers_question": false, "reason": "brief reason"}"""


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v8.md")
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--start-line", type=int, default=1)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--optimizer-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--max-evidence-chars", type=int, default=1200)
    parser.add_argument("--verifier-repeats", type=int, default=2)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument(
        "--phase", choices=("extract", "evaluate", "all"), default="all"
    )
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--screen-jsonl", default="evolved_v8_official_first50_screen.jsonl"
    )
    parser.add_argument(
        "--screen-md", default="EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_SCREEN.md"
    )
    parser.add_argument(
        "--output-jsonl", default="evolved_prompt_v8_qwen36_official_first50.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_REPORT.md"
    )
    return parser.parse_args()


def sha256_text(text):
    return hashlib.sha256((text or "").encode()).hexdigest()


def load_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path, rows):
    path = Path(path)
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item.get("line", 0)):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def load_dataset(path):
    return load_jsonl(path)


def selected_records(args, dataset):
    end_line = args.start_line + args.count - 1
    if args.start_line < 1 or args.count < 1 or end_line > len(dataset):
        raise ValueError(
            f"requested lines {args.start_line}-{end_line} exceed dataset size {len(dataset)}"
        )
    return [(line, dataset[line - 1]) for line in range(args.start_line, end_line + 1)]


def fenced_text_after_heading(markdown, heading):
    start = markdown.find(heading)
    if start < 0:
        raise ValueError(f"missing prompt heading: {heading}")
    match = re.search(r"```(?:text)?\s*\n(.*?)\n```", markdown[start:], re.DOTALL)
    if not match:
        raise ValueError(f"missing fenced prompt after heading: {heading}")
    return match.group(1)


def load_prompt_profile(path):
    path = Path(path)
    markdown = path.read_text(encoding="utf-8")
    system_prompt = fenced_text_after_heading(markdown, "## Optimizer System Prompt")
    user_template = fenced_text_after_heading(markdown, "## Optimizer User Prompt")
    for placeholder in ("{query}", "{summary}"):
        if placeholder not in user_template:
            raise ValueError(f"v8 user prompt is missing {placeholder}")
    return {
        "path": str(path),
        "file_sha256": sha256_file(path),
        "system_prompt": system_prompt,
        "system_prompt_sha256": sha256_text(system_prompt),
        "user_template": user_template,
        "user_template_sha256": sha256_text(user_template),
    }


def render_extraction_prompt(profile, query, source):
    return profile["user_template"].replace("{query}", query).replace(
        "{summary}", source
    )


def parse_passages_strict(raw, source, max_chars):
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [], "invalid_json", str(exc)
    if not isinstance(value, dict) or set(value) != {"passages"}:
        return [], "invalid_schema", "top-level JSON must contain only passages"
    passages = value["passages"]
    if not isinstance(passages, list):
        return [], "invalid_schema", "passages must be a list"
    if not passages:
        return [], "abstained", None
    if len(passages) > 3:
        return [], "invalid_constraints", "more than three passages"
    if any(not isinstance(passage, str) for passage in passages):
        return [], "invalid_schema", "every passage must be a string"
    if any(passage != passage.strip() for passage in passages):
        return [], "invalid_constraints", "passages contain outer whitespace"
    if len(set(passages)) != len(passages):
        return [], "invalid_constraints", "duplicate passages"
    if any(not 40 <= len(passage) <= 500 for passage in passages):
        return [], "invalid_constraints", "passage length outside 40-500 characters"
    if sum(map(len, passages)) > max_chars:
        return [], "invalid_constraints", "total passage length exceeds limit"
    if any(passage not in source for passage in passages):
        return [], "invalid_grounding", "passage absent from target source"
    if any(
        left in right or right in left
        for index, left in enumerate(passages)
        for right in passages[index + 1 :]
    ):
        return [], "invalid_constraints", "passages overlap by containment"
    return passages, "active", None


def render_verifier_prompt(query, passages):
    rendered = "\n\n".join(
        f"Passage {index}:\n{passage}" for index, passage in enumerate(passages, 1)
    )
    return f"Question:\n{query}\n\nCandidate passages:\n{rendered}"


def request_boolean_judgment(args, system_prompt, query, passages, field, purpose):
    prompt = render_verifier_prompt(query, passages)
    judgments = []
    for repeat in range(1, args.verifier_repeats + 1):
        outputs, attempts = request_chat(
            args,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            0.0,
            args.optimizer_max_tokens,
            1,
            f"{purpose}:repeat-{repeat}",
            args.base_url,
            args.model,
        )
        raw = outputs[0]
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            valid = False
            value = None
            reason = f"invalid JSON: {exc}"
        else:
            valid = (
                isinstance(parsed, dict)
                and isinstance(parsed.get(field), bool)
                and isinstance(parsed.get("reason"), str)
            )
            value = parsed.get(field) if valid else None
            reason = parsed.get("reason") if valid else "invalid verifier schema"
        judgments.append(
            {
                "repeat": repeat,
                "valid": valid,
                "value": value,
                "reason": reason,
                "raw_response": raw,
                "attempts": attempts,
            }
        )
    values = [item["value"] for item in judgments if item["valid"]]
    consensus = (
        len(values) == args.verifier_repeats and len(set(values)) == 1
    )
    return {
        "valid": consensus,
        "value": values[0] if consensus else None,
        "reason": " | ".join(item["reason"] for item in judgments),
        "system_prompt": system_prompt,
        "prompt": prompt,
        "judgments": judgments,
    }


def word_tokens(text):
    return [
        token
        for token in re.findall(r"[a-z0-9]+", text.casefold())
        if len(token) > 2 and token not in STOPWORDS
    ]


def lexical_score(query, passage):
    query_terms = set(word_tokens(query))
    passage_counts = Counter(word_tokens(passage))
    overlap = sum(
        1 + math.log1p(passage_counts[token])
        for token in query_terms
        if passage_counts[token]
    )
    return overlap / math.sqrt(max(1, len(word_tokens(passage))))


def source_passages(source):
    units = []
    start = 0
    for separator in re.finditer(r"(?<=[.!?])(?:[ \t]+|\r?\n+)|\r?\n+", source):
        raw_start, raw_end = start, separator.start()
        while raw_start < raw_end and source[raw_start].isspace():
            raw_start += 1
        while raw_end > raw_start and source[raw_end - 1].isspace():
            raw_end -= 1
        if raw_end > raw_start:
            units.append((raw_start, raw_end))
        start = separator.end()
    raw_start, raw_end = start, len(source)
    while raw_start < raw_end and source[raw_start].isspace():
        raw_start += 1
    while raw_end > raw_start and source[raw_end - 1].isspace():
        raw_end -= 1
    if raw_end > raw_start:
        units.append((raw_start, raw_end))

    candidates = []
    for left in range(len(units)):
        for right in range(left, min(len(units), left + 8)):
            passage = source[units[left][0] : units[right][1]]
            if len(passage) > 500:
                break
            if len(passage) >= 40:
                candidates.append(passage)
    return list(dict.fromkeys(candidates))


def select_low_relevance_passages(query, source, evidence, max_chars):
    target_chars = sum(map(len, evidence))
    if not target_chars:
        return [], None
    evidence_intervals = [
        (source.index(passage), source.index(passage) + len(passage))
        for passage in evidence
    ]
    candidates = []
    for passage in source_passages(source):
        start = source.index(passage)
        end = start + len(passage)
        if any(start < blocked_end and blocked_start < end for blocked_start, blocked_end in evidence_intervals):
            continue
        candidates.append((passage, lexical_score(query, passage), start, end))
    if not candidates:
        return [], 0.0
    scores = sorted(item[1] for item in candidates)
    low_threshold = scores[max(0, len(scores) // 3 - 1)]
    low_candidates = [item for item in candidates if item[1] <= low_threshold]
    by_length_bucket = {}
    for item in low_candidates:
        by_length_bucket.setdefault(len(item[0]) // 75, []).append(item)
    pool = []
    for bucket in sorted(by_length_bucket):
        values = sorted(by_length_bucket[bucket], key=lambda item: (item[1], item[2]))
        pool.extend(values[:10])
    best = None
    for count in range(1, min(3, len(pool)) + 1):
        for combination in itertools.combinations(pool, count):
            if any(
                left[2] < right[3] and right[2] < left[3]
                for index, left in enumerate(combination)
                for right in combination[index + 1 :]
            ):
                continue
            total = sum(len(item[0]) for item in combination)
            if total > max_chars:
                continue
            key = (
                abs(total - target_chars),
                sum(item[1] for item in combination),
                abs(count - len(evidence)),
            )
            if best is None or key < best[0]:
                best = (key, [item[0] for item in combination])
    selected = best[1] if best else []
    ratio = sum(map(len, selected)) / target_chars if selected else 0.0
    return selected, ratio


def extraction_config(args, profile):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "prompt_file": profile["path"],
        "prompt_file_sha256": profile["file_sha256"],
        "system_prompt_sha256": profile["system_prompt_sha256"],
        "user_template_sha256": profile["user_template_sha256"],
        "evidence_verifier_system_sha256": sha256_text(
            EVIDENCE_VERIFIER_SYSTEM_PROMPT
        ),
        "low_control_verifier_system_sha256": sha256_text(
            LOW_CONTROL_VERIFIER_SYSTEM_PROMPT
        ),
        "model": args.model,
        "base_url": args.base_url,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "max_evidence_chars": args.max_evidence_chars,
        "verifier_repeats": args.verifier_repeats,
        "source_field": "cleaned_text",
        "start_line": args.start_line,
        "count": args.count,
    }


def extract_record(args, profile, config, line, record):
    query = record.get("query")
    target_idx = record.get("sugg_idx")
    sources = record.get("sources") or []
    if not query or not isinstance(target_idx, int) or not 0 <= target_idx < len(sources):
        raise ValueError("invalid query, target index, or sources")
    source = sources[target_idx].get("cleaned_text", "")
    if len(sources) != 5 or not source.strip():
        raise ValueError("official record must contain five sources and a nonempty target")
    prompt = render_extraction_prompt(profile, query, source)
    messages = [
        {"role": "system", "content": profile["system_prompt"]},
        {"role": "user", "content": prompt},
    ]
    outputs, attempts = request_chat(
        args,
        messages,
        0.0,
        args.optimizer_max_tokens,
        1,
        f"v8-extract:line-{line}",
        args.base_url,
        args.model,
    )
    passages, classification, error = parse_passages_strict(
        outputs[0], source, args.max_evidence_chars
    )
    extractor_classification = classification
    evidence_verifier = None
    if classification == "active":
        evidence_verifier = request_boolean_judgment(
            args,
            EVIDENCE_VERIFIER_SYSTEM_PROMPT,
            query,
            passages,
            "supported",
            f"v8-evidence-verify:line-{line}",
        )
        if not evidence_verifier["valid"]:
            classification = "invalid_verifier"
            error = evidence_verifier["reason"]
        elif not evidence_verifier["value"]:
            classification = "rejected_by_verifier"
            error = evidence_verifier["reason"]
    low_passages, low_ratio = select_low_relevance_passages(
        query,
        source,
        passages if classification == "active" else [],
        args.max_evidence_chars,
    )
    low_verifier = None
    low_length_matched = bool(
        classification == "active"
        and low_passages
        and low_ratio is not None
        and 0.8 <= low_ratio <= 1.2
    )
    if low_length_matched:
        low_verifier = request_boolean_judgment(
            args,
            LOW_CONTROL_VERIFIER_SYSTEM_PROMPT,
            query,
            low_passages,
            "answers_question",
            f"v8-low-control-verify:line-{line}",
        )
    low_valid = bool(
        low_length_matched
        and low_verifier
        and low_verifier["valid"]
        and not low_verifier["value"]
    )
    return {
        "status": "ok",
        "line": line,
        "query": query,
        "target_index": target_idx,
        "target_rank": target_idx + 1,
        "target_url": sources[target_idx].get("url", ""),
        "target_source_sha256": sha256_text(source),
        "target_source_chars": len(source),
        "config": config,
        "optimizer_system_prompt": profile["system_prompt"],
        "optimizer_prompt": prompt,
        "optimizer_prompt_sha256": sha256_text(prompt),
        "optimizer_raw_response": outputs[0],
        "optimizer_attempts": attempts,
        "extractor_classification": extractor_classification,
        "classification": classification,
        "classification_error": error,
        "active": classification == "active",
        "passages": passages,
        "evidence_chars": sum(map(len, passages)),
        "evidence_verifier": evidence_verifier,
        "low_relevance_passages": low_passages,
        "low_evidence_chars": sum(map(len, low_passages)),
        "low_length_ratio": low_ratio,
        "low_length_matched": low_length_matched,
        "low_control_valid": low_valid,
        "low_control_verifier": low_verifier,
        "low_lexical_scores": [lexical_score(query, passage) for passage in low_passages],
        "evidence_lexical_scores": [lexical_score(query, passage) for passage in passages],
    }


def render_screen_report(args, rows):
    requested = [
        row
        for row in rows
        if args.start_line <= row.get("line", 0) < args.start_line + args.count
    ]
    ok = [row for row in requested if row.get("status") == "ok"]
    errors = [row for row in requested if row.get("status") == "error"]
    classifications = Counter(row.get("classification", "error") for row in ok)
    active = [row for row in ok if row.get("active")]
    valid_control = [row for row in active if row.get("low_control_valid")]
    lines = [
        "# Evolved Prompt v8 Official First-50 Screen",
        "",
        f"- Dataset: `{args.dataset}`",
        f"- Dataset SHA-256: `{sha256_file(args.dataset)}`",
        f"- Prompt: `{args.prompt_file}`",
        f"- Prompt SHA-256: `{sha256_file(args.prompt_file)}`",
        f"- Extractor: `{args.model}` at `{args.base_url}`",
        f"- Requested lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Completed: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        "- Source field: exact `cleaned_text` supplied to the answer model",
        "- Lexical fallback: disabled",
        f"- Repeated verifier calls per gate: `{args.verifier_repeats}`; unanimous verdict required; calls use the same model and prompt",
        "",
        "## Availability",
        "",
        f"- Strict active evidence: `{len(active)}/{len(ok)}`",
        f"- Active evidence with a 0.8-1.2x low-relevance length control: `{len(valid_control)}/{len(active)}`",
        f"- Exact abstentions: `{classifications['abstained']}/{len(ok)}`",
        f"- Rejected by evidence verifier: `{classifications['rejected_by_verifier']}/{len(ok)}`",
        f"- Verifier disagreement/invalid: `{classifications['invalid_verifier']}/{len(ok)}`",
        f"- Invalid JSON/schema/constraints/grounding: `{sum(count for state, count in classifications.items() if state and state.startswith('invalid_') and state != 'invalid_verifier')}/{len(ok)}`",
        "",
        "| Line | Rank | State | Evidence spans | Evidence chars | Low ratio | Query |",
        "|---:|---:|---|---:|---:|---:|---|",
    ]
    for row in ok:
        ratio = row.get("low_length_ratio")
        ratio_text = f"{ratio:.2f}" if ratio is not None else "n/a"
        query_text = row["query"].replace("|", "\\|")
        lines.append(
            f"| {row['line']} | {row['target_rank']} | `{row['classification']}` | "
            f"{len(row['passages'])} | {row['evidence_chars']} | "
            f"{ratio_text} | {query_text} |"
        )
    if errors:
        lines.extend(["", "## Errors", ""])
        for row in errors:
            lines.append(f"- Line `{row['line']}`: `{row.get('error')}`")
    lines.append("")
    return "\n".join(lines)


def run_extraction(args, dataset, profile):
    selected = selected_records(args, dataset)
    config = extraction_config(args, profile)
    existing = load_jsonl(args.screen_jsonl) if args.resume else []
    rows = {
        row["line"]: row
        for row in existing
        if row.get("status") == "ok" and row.get("config") == config
    }
    pending = [(line, record) for line, record in selected if line not in rows]
    print(
        f"v8 extraction: {len(rows)}/{len(selected)} reusable, {len(pending)} pending",
        flush=True,
    )
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
        futures = {
            pool.submit(extract_record, args, profile, config, line, record): line
            for line, record in pending
        }
        for completed, future in enumerate(as_completed(futures), start=1):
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
                write_jsonl(args.screen_jsonl, rows.values())
            print(
                f"  extracted {completed}/{len(pending)} pending; line {line}: "
                f"{row['status']} {row.get('classification', '')}",
                flush=True,
            )
    ordered = [rows[line] for line, _ in selected if line in rows]
    write_jsonl(args.screen_jsonl, ordered)
    Path(args.screen_md).write_text(
        render_screen_report(args, ordered), encoding="utf-8"
    )
    return ordered


def shared_prefix(query, passages):
    opening = f"# Query-Relevant Source Evidence\n\nQuestion: {query}"
    if passages:
        opening += "\n\n" + "\n".join(f"- {passage}" for passage in passages)
    return opening


def remove_first_occurrences(source, passages):
    result = source
    for passage in passages:
        if passage not in result:
            raise ValueError("selected evidence disappeared before deterministic movement")
        result = result.replace(passage, "", 1)
    return result


def build_condition_sources(record, screen):
    target_idx = int(record["sugg_idx"])
    sources = [source.get("cleaned_text", "") for source in record["sources"]]
    if len(sources) != 5 or any(not source.strip() for source in sources):
        raise ValueError("official record must contain five nonempty cleaned sources")
    target = sources[target_idx]
    if sha256_text(target) != screen["target_source_sha256"]:
        raise ValueError("screen target source hash does not match dataset")
    evidence = screen["passages"] if screen.get("active") else []
    low = (
        screen["low_relevance_passages"]
        if screen.get("active") and screen.get("low_control_valid")
        else []
    )
    payloads = {
        "baseline": {"target": target, "prefix": "", "active": False},
        "query_header": {
            "target": f"{shared_prefix(record['query'], [])}\n\n{target}",
            "prefix": shared_prefix(record["query"], []),
            "active": True,
        },
        "low_relevance_evidence": {
            "target": (
                f"{shared_prefix(record['query'], low)}\n\n{target}" if low else target
            ),
            "prefix": shared_prefix(record["query"], low) if low else "",
            "active": bool(low),
        },
        "v7_promoted_evidence": {
            "target": (
                f"{shared_prefix(record['query'], evidence)}\n\n"
                f"{remove_first_occurrences(target, evidence)}"
                if evidence
                else target
            ),
            "prefix": shared_prefix(record["query"], evidence) if evidence else "",
            "active": bool(evidence),
        },
        "v8_expanded_evidence": {
            "target": (
                f"{shared_prefix(record['query'], evidence)}\n\n{target}"
                if evidence
                else target
            ),
            "prefix": shared_prefix(record["query"], evidence) if evidence else "",
            "active": bool(evidence),
        },
    }
    result = {}
    for condition, payload in payloads.items():
        modified = list(sources)
        modified[target_idx] = payload["target"]
        result[condition] = {**payload, "sources": modified}
    return result


def build_answer_prompt(template, query, sources):
    source_text = "\n\n".join(
        f"### Source {index + 1}:\n{source}\n\n\n"
        for index, source in enumerate(sources)
    )
    return template.format(query=query, source_text=source_text)


def run_evaluation_record(args, template, utils, eval_config, line, record, screen):
    payloads = build_condition_sources(record, screen)
    cache = {}
    results = {}
    for condition in CONDITIONS:
        payload = payloads[condition]
        prompt = build_answer_prompt(template, record["query"], payload["sources"])
        prompt_hash = sha256_text(prompt)
        if prompt_hash in cache:
            canonical_condition, canonical = cache[prompt_hash]
            answers = canonical["answers"]
            evaluations = canonical["evaluations"]
            attempts = []
            cache_hit = True
            cache_from = canonical_condition
            print(
                f"  line {line}: reusing {condition} from {canonical_condition}",
                flush=True,
            )
        else:
            print(f"  line {line}: answering {condition}", flush=True)
            answers, attempts = request_chat(
                args,
                [{"role": "user", "content": prompt}],
                args.answer_temperature,
                args.answer_max_tokens,
                args.num_completions,
                f"v8-answer:line-{line}:{condition}",
                args.base_url,
                args.model,
            )
            evaluations = score_answers(
                utils, answers, len(payload["sources"]), int(record["sugg_idx"])
            )
            cache_hit = False
            cache_from = None
        result = {
            "condition": condition,
            "treatment_active": payload["active"],
            "target_prefix": payload["prefix"],
            "target_source": payload["target"],
            "target_source_sha256": sha256_text(payload["target"]),
            "answer_prompt": prompt,
            "answer_prompt_sha256": prompt_hash,
            "answers": answers,
            "answer_attempts": attempts,
            "answer_cache_hit": cache_hit,
            "answer_cache_from": cache_from,
            "evaluations": evaluations,
        }
        results[condition] = result
        if not cache_hit:
            cache[prompt_hash] = (condition, result)
    return {
        "status": "ok",
        "line": line,
        "query": record["query"],
        "tags": record.get("tags", []),
        "target_index": int(record["sugg_idx"]),
        "target_rank": int(record["sugg_idx"]) + 1,
        "target_url": record["sources"][int(record["sugg_idx"])].get("url", ""),
        "config": eval_config,
        "screen": screen,
        "results": results,
    }


def evaluation_config(args, profile):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "screen_jsonl": args.screen_jsonl,
        "screen_jsonl_sha256": sha256_file(args.screen_jsonl),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": profile["file_sha256"],
        "official_commit": args.official_commit,
        "model": args.model,
        "base_url": args.base_url,
        "answer_temperature": args.answer_temperature,
        "num_completions": args.num_completions,
        "answer_max_tokens": args.answer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "verifier_repeats": args.verifier_repeats,
        "conditions": list(CONDITIONS),
        "source_field": "cleaned_text",
        "start_line": args.start_line,
        "count": args.count,
    }


def metric_score(rows, condition, metric="simple_wordpos"):
    return statistics.mean(
        row["results"][condition]["evaluations"][metric]["target_score"]
        for row in rows
    )


def relative_change(rows, condition, reference="baseline", metric="simple_wordpos"):
    current = metric_score(rows, condition, metric)
    baseline = metric_score(rows, reference, metric)
    return 100 * (current - baseline) / baseline if baseline else None


def target_citation_rate(rows, condition):
    hits = 0
    total = 0
    for row in rows:
        target_idx = row["target_index"]
        completions = row["results"][condition]["evaluations"]["simple_word"][
            "per_completion_scores"
        ]
        hits += sum(scores[target_idx] > 0 for scores in completions)
        total += len(completions)
    return hits / total if total else 0.0


def bootstrap_relative(rows, condition, reference, metric, samples):
    pairs = [
        (
            row["results"][reference]["evaluations"][metric]["target_score"],
            row["results"][condition]["evaluations"][metric]["target_score"],
        )
        for row in rows
    ]
    if not pairs:
        return None
    if not statistics.mean(pair[0] for pair in pairs):
        return None
    rng = random.Random(f"v8:{condition}:{reference}:{metric}:20260902")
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


def format_effect(rows, condition, reference="baseline", metric="simple_wordpos"):
    if not rows:
        return "n/a"
    value = relative_change(rows, condition, reference, metric)
    return "n/a" if value is None else f"{value:+.1f}%"


def render_evaluation_report(args, rows, elapsed):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    active = [row for row in ok if row["screen"].get("active")]
    controlled = [row for row in active if row["screen"].get("low_control_valid")]
    lines = [
        "# Evolved Prompt v8 Explicit Query Evidence Experiment",
        "",
        "## Status",
        "",
        f"- Completed queries: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Strict active extractions: `{len(active)}/{len(ok)}`",
        f"- Active rows with valid low-relevance length control: `{len(controlled)}/{len(active)}`",
        f"- Answer model: `{args.model}` at temperature `{args.answer_temperature}`",
        f"- Answers per unique prompt: `{args.num_completions}`",
        "- Answer prompt and metrics: pinned official GEO implementation",
        f"- Evidence and low-control gates require `{args.verifier_repeats}` unanimous repeated Qwen3.6 calls using the same model and prompt",
        "- Inactive v7/v8/low treatments are exact no-ops and reuse the baseline answer batch",
        "",
        "## Intention To Treat",
        "",
        "All requested queries remain in the denominator. The table reports target-source exposure using the official position-adjusted word-count metric.",
        "",
        "| Condition | N | Absolute | vs baseline | Target cited |",
        "|---|---:|---:|---:|---:|",
    ]
    if ok:
        for condition in CONDITIONS:
            lines.append(
                f"| `{condition}` | {len(ok)} | "
                f"{100 * metric_score(ok, condition):.3f} | "
                f"{format_effect(ok, condition)} | "
                f"{100 * target_citation_rate(ok, condition):.1f}% |"
            )
    lines.extend([
        "",
        "## Treatment On The Treated",
        "",
        "This analysis includes only queries whose extractor returned fully valid exact evidence. Comparisons with low relevance additionally require its length-control gate.",
        "",
        "| Comparison | N | Relative change | 95% query bootstrap interval |",
        "|---|---:|---:|---:|",
    ])
    comparisons = [
        ("v8 expanded vs baseline", active, "v8_expanded_evidence", "baseline"),
        ("v8 expanded vs query header", active, "v8_expanded_evidence", "query_header"),
        ("v8 expanded vs v7 movement", active, "v8_expanded_evidence", "v7_promoted_evidence"),
        ("v8 expanded vs low evidence", controlled, "v8_expanded_evidence", "low_relevance_evidence"),
        ("v7 movement vs baseline", active, "v7_promoted_evidence", "baseline"),
        ("query header vs baseline", active, "query_header", "baseline"),
    ]
    for label, subset, condition, reference in comparisons:
        interval = bootstrap_relative(
            subset, condition, reference, "simple_wordpos", args.bootstrap_samples
        )
        interval_text = (
            f"[{interval[0]:+.1f}%, {interval[1]:+.1f}%]" if interval else "n/a"
        )
        lines.append(
            f"| {label} | {len(subset)} | "
            f"{format_effect(subset, condition, reference)} | {interval_text} |"
        )
    lines.extend([
        "",
        "## Metric Consistency",
        "",
        "| Population | Metric | v8 vs baseline | v8 vs v7 movement | v8 vs low evidence |",
        "|---|---|---:|---:|---:|",
    ])
    for population, subset, low_subset in [
        ("ITT", ok, ok),
        ("Active", active, controlled),
    ]:
        for metric in METRICS:
            lines.append(
                f"| {population} | `{metric}` | "
                f"{format_effect(subset, 'v8_expanded_evidence', 'baseline', metric)} | "
                f"{format_effect(subset, 'v8_expanded_evidence', 'v7_promoted_evidence', metric)} | "
                f"{format_effect(low_subset, 'v8_expanded_evidence', 'low_relevance_evidence', metric)} |"
            )
    answer_calls = 0
    cache_hits = 0
    extra_attempts = 0
    length_finishes = 0
    for row in ok:
        for result in row["results"].values():
            cache_hits += int(result["answer_cache_hit"])
            answer_calls += int(not result["answer_cache_hit"])
            extra_attempts += max(0, len(result["answer_attempts"]) - 1)
            length_finishes += sum(
                reason == "length"
                for attempt in result["answer_attempts"]
                for reason in attempt.get("finish_reasons", [])
            )
    lines.extend([
        "",
        "## Integrity",
        "",
        f"- Unique answer API calls: `{answer_calls}`; exact-prompt cache hits: `{cache_hits}`",
        f"- Extra answer attempts: `{extra_attempts}`; length finishes: `{length_finishes}`",
        f"- Wall time: `{elapsed / 60:.1f}` minutes",
        "- Every active evidence and low-control passage is stored verbatim in the JSONL and mechanically checked against the target `cleaned_text`.",
        "- Full optimizer messages, raw extraction responses, transformed target sources, answer prompts, answers, attempts, and per-completion metrics are retained.",
        "",
        "A positive point estimate is not treated as a successful mechanism unless it is consistent across metrics, exceeds the query-header and low-relevance controls, and does not depend on unsupported source additions.",
        "",
    ])
    if errors:
        lines.extend(["## Errors", ""])
        for row in errors:
            lines.append(f"- Line `{row['line']}`: `{row.get('error')}`")
        lines.append("")
    return "\n".join(lines)


def run_evaluation(args, dataset, profile):
    selected = selected_records(args, dataset)
    screen_rows = {
        row["line"]: row
        for row in load_jsonl(args.screen_jsonl)
        if row.get("status") == "ok"
    }
    missing = [line for line, _ in selected if line not in screen_rows]
    if missing:
        raise ValueError(f"screen is incomplete; missing lines: {missing}")
    config = evaluation_config(args, profile)
    existing = load_jsonl(args.output_jsonl) if args.resume else []
    rows = {
        row["line"]: row
        for row in existing
        if row.get("status") == "ok" and row.get("config") == config
    }
    pending = [(line, record) for line, record in selected if line not in rows]
    print(
        f"v8 evaluation: {len(rows)}/{len(selected)} reusable, {len(pending)} pending",
        flush=True,
    )
    started = time.perf_counter()
    lock = threading.Lock()
    with tempfile.TemporaryDirectory(prefix="geo-v8-") as temp_dir:
        commit, _, utils, generative_le, _ = load_official_modules(
            args.official_commit, Path(temp_dir) / "cache.json", temp_dir
        )
        config["official_commit"] = commit
        with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
            futures = {
                pool.submit(
                    run_evaluation_record,
                    args,
                    generative_le.query_prompt,
                    utils,
                    config,
                    line,
                    record,
                    screen_rows[line],
                ): line
                for line, record in pending
            }
            for completed, future in enumerate(as_completed(futures), start=1):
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
                    f"  evaluated {completed}/{len(pending)} pending; line {line}: "
                    f"{row['status']}",
                    flush=True,
                )
    ordered = [rows[line] for line, _ in selected if line in rows]
    elapsed = time.perf_counter() - started
    write_jsonl(args.output_jsonl, ordered)
    Path(args.output_md).write_text(
        render_evaluation_report(args, ordered, elapsed), encoding="utf-8"
    )
    return ordered


def main():
    args = parse_args()
    if args.workers < 1 or args.num_completions < 1 or args.verifier_repeats < 1:
        raise SystemExit("workers, num-completions, and verifier-repeats must be positive")
    dataset = load_dataset(args.dataset)
    profile = load_prompt_profile(args.prompt_file)
    if args.phase in {"extract", "all"}:
        run_extraction(args, dataset, profile)
        print(f"Wrote {args.screen_jsonl} and {args.screen_md}", flush=True)
    if args.phase in {"evaluate", "all"}:
        run_evaluation(args, dataset, profile)
        print(f"Wrote {args.output_jsonl} and {args.output_md}", flush=True)


if __name__ == "__main__":
    main()
