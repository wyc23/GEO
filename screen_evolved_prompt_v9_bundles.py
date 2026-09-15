#!/usr/bin/env python3
"""Screen the generated v9 context-bundle prompt on v8 active rows."""

import argparse
import json
import re
import threading
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    load_dataset,
    load_jsonl,
    load_prompt_profile,
    render_extraction_prompt,
    sha256_text,
)
from run_official_geo_qwen_reproduction import request_chat, sha256_file


SUPPORT_VERIFIER_SYSTEM_PROMPT = """You audit whether an exact source bundle explicitly answers a user question. Use only the supplied bundle. Identify literal support spans for (1) the named subject or category, (2) the answer value and requested relation, and (3) material qualifiers such as event, date, location, role, negation, comparison, or legal concept. Every returned span must be copied exactly from one supplied bundle passage. Reject a bundle that requires outside knowledge, an unresolved antecedent, adjacency, or inference.

Return JSON only in this schema: {"supported": true, "subject_spans": ["exact span"], "answer_spans": ["exact span"], "qualifier_spans": ["exact span"], "reason": "brief reason"}"""

MISSING_LINK_AUDITOR_SYSTEM_PROMPT = """Act as an adversarial missing-link auditor. Use only the supplied exact source bundle and question. Look specifically for an omitted subject or category, event, date, location, role, legal concept, comparison basis, negation, scope restriction, or antecedent that prevents the bundle from explicitly answering every material part of the question. Related facts and plausible implications do not fill a missing link.

Return JSON only in this schema: {"missing_link": true, "missing_type": "subject", "reason": "brief reason"}. `missing_type` must be one of subject, category, event, date, location, role, legal_concept, comparison, negation, scope, antecedent, other, or none. Use none only when missing_link is false."""

V10_SUPPORT_VERIFIER_SYSTEM_PROMPT = """You audit whether an exact source bundle explicitly answers a user question. Use only the supplied bundle. The bundle must itself name the requested subject, work, series, film, event, role, location, category, or legal concept; page context outside the bundle is unavailable. Identify literal support for (1) that subject, (2) the answer value and requested relation, and (3) material qualifiers. A direct phrase such as `long before`, `after`, or `preceded` answers an ordering question without exact dates. Do not demand facts the question did not request.

Every returned support span must be copied exactly, including punctuation, from one supplied bundle passage. Prefer copying a complete supplied passage instead of shortening it when exact punctuation is uncertain. Reject outside knowledge, unresolved antecedents, adjacency, implicit list roles, and permission presented as a legal right.

Return JSON only in this schema: {"supported": true, "subject_spans": ["exact span"], "answer_spans": ["exact span"], "qualifier_spans": ["exact span"], "reason": "brief reason"}"""

V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT = """Act as an adversarial missing-link auditor. Use only the supplied exact source bundle and question; page titles and surrounding source text are unavailable. Check each named work, series, film, event, location, role, category, and legal concept in the question. If the bundle identifies a character, family, actor, list item, or answer but omits the named work or relation that connects it to the question, report that missing link. Also check dates, comparisons, negation, scope, and antecedents. A direct phrase such as `long before` is complete evidence for a which-came-first question and needs no date.

Return JSON only in this schema: {"missing_link": true, "missing_type": "subject", "reason": "brief reason"}. `missing_type` must be one of subject, category, event, date, location, role, legal_concept, comparison, negation, scope, antecedent, other, or none. Use none only when missing_link is false."""

MISSING_TYPES = {
    "subject",
    "category",
    "event",
    "date",
    "location",
    "role",
    "legal_concept",
    "comparison",
    "negation",
    "scope",
    "antecedent",
    "other",
    "none",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--v8-jsonl", default="evolved_prompt_v8_qwen36_official_first50.jsonl"
    )
    parser.add_argument("--prompt-file", default="evolved_prompt_v9_candidate.md")
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument(
        "--verifier-profile", choices=("v9", "v10"), default="v9"
    )
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--optimizer-max-tokens", type=int, default=2048)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--max-context-chars", type=int, default=1600)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl", default="evolved_v9_generated_bundle_dev18_screen.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V9_GENERATED_BUNDLE_DEV18_SCREEN.md"
    )
    return parser.parse_args()


def write_jsonl(path, rows):
    path = Path(path)
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item["line"]):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def numeric_tokens(query):
    return list(dict.fromkeys(re.findall(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)", query)))


def occurrence_ranges(source, passage):
    ranges = []
    start = 0
    while True:
        index = source.find(passage, start)
        if index < 0:
            return ranges
        ranges.append((index, index + len(passage)))
        start = index + 1


def passages_have_nonoverlapping_occurrences(source, passages):
    candidates = [(passage, occurrence_ranges(source, passage)) for passage in passages]
    if any(not ranges for _, ranges in candidates):
        return False
    candidates.sort(key=lambda item: len(item[1]))

    def assign(index, used):
        if index == len(candidates):
            return True
        for start, end in candidates[index][1]:
            if all(end <= old_start or start >= old_end for old_start, old_end in used):
                if assign(index + 1, used + [(start, end)]):
                    return True
        return False

    return assign(0, [])


def parse_bundle_strict(raw, source, query, max_context_chars):
    empty = {
        "context_passages": [],
        "answer_passages": [],
        "numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
    }
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**empty, "state": "invalid_json", "error": str(exc)}
    expected_keys = {"context_passages", "answer_passages"}
    if not isinstance(value, dict) or set(value) != expected_keys:
        return {**empty, "state": "invalid_schema", "error": "JSON must contain exactly context_passages and answer_passages"}
    context = value["context_passages"]
    answers = value["answer_passages"]
    if not isinstance(context, list) or not isinstance(answers, list):
        return {**empty, "state": "invalid_schema", "error": "both fields must be lists"}
    payload = {
        "context_passages": context,
        "answer_passages": answers,
        "numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
    }
    if not context and not answers:
        return {**payload, "state": "abstained", "error": None}
    if not answers or not 1 <= len(answers) <= 3 or len(context) > 2:
        return {**payload, "state": "invalid_constraints", "error": "requires 1-3 answer and 0-2 context passages"}
    passages = context + answers
    if any(not isinstance(passage, str) for passage in passages):
        return {**payload, "state": "invalid_schema", "error": "every passage must be a string"}
    if any(not passage or passage != passage.strip() for passage in passages):
        return {**payload, "state": "invalid_constraints", "error": "passages must be nonempty and have no outer whitespace"}
    if len(set(passages)) != len(passages):
        return {**payload, "state": "invalid_constraints", "error": "duplicate passages"}
    if sum(map(len, passages)) > max_context_chars:
        return {**payload, "state": "invalid_constraints", "error": "combined passage length exceeds cap"}
    if any(passage not in source for passage in passages):
        return {**payload, "state": "invalid_grounding", "error": "passage absent from target source"}
    if not passages_have_nonoverlapping_occurrences(source, passages):
        return {**payload, "state": "invalid_constraints", "error": "passages cannot be assigned to non-overlapping source spans"}
    rendered = "\n".join(passages)
    missing_numbers = [token for token in payload["numeric_tokens"] if token not in rendered]
    payload["missing_numeric_tokens"] = missing_numbers
    if missing_numbers:
        return {**payload, "state": "invalid_numeric_qualifier", "error": f"missing query numeric tokens: {missing_numbers}"}
    return {**payload, "state": "candidate", "error": None}


def render_bundle_prompt(query, context, answers):
    context_text = "\n\n".join(
        f"Context passage {index}:\n{passage}"
        for index, passage in enumerate(context, 1)
    ) or "(none)"
    answer_text = "\n\n".join(
        f"Answer passage {index}:\n{passage}"
        for index, passage in enumerate(answers, 1)
    )
    return f"Question:\n{query}\n\nContext passages:\n{context_text}\n\nAnswer passages:\n{answer_text}"


def span_is_grounded(span, passages):
    return isinstance(span, str) and bool(span) and any(span in passage for passage in passages)


def parse_support_response(raw, passages):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    keys = {"supported", "subject_spans", "answer_spans", "qualifier_spans", "reason"}
    if not isinstance(value, dict) or set(value) != keys:
        return None, "invalid support-verifier schema"
    if not isinstance(value["supported"], bool) or not isinstance(value["reason"], str):
        return None, "invalid support-verifier scalar types"
    for field in ("subject_spans", "answer_spans", "qualifier_spans"):
        spans = value[field]
        if not isinstance(spans, list) or any(not span_is_grounded(span, passages) for span in spans):
            return None, f"{field} must contain only exact nonempty bundle substrings"
    if value["supported"] and (not value["subject_spans"] or not value["answer_spans"]):
        return None, "supported=true requires subject and answer support spans"
    return value, None


def parse_missing_link_response(raw):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    if not isinstance(value, dict) or set(value) != {"missing_link", "missing_type", "reason"}:
        return None, "invalid missing-link schema"
    if (
        not isinstance(value["missing_link"], bool)
        or not isinstance(value["missing_type"], str)
        or value["missing_type"] not in MISSING_TYPES
        or not isinstance(value["reason"], str)
    ):
        return None, "invalid missing-link field types"
    if value["missing_link"] == (value["missing_type"] == "none"):
        return None, "missing_type must be none exactly when missing_link is false"
    return value, None


def request_single(args, system, prompt, purpose):
    outputs, attempts = request_chat(
        args,
        [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        0.0,
        args.optimizer_max_tokens,
        1,
        purpose,
        args.base_url,
        args.model,
    )
    return outputs[0], attempts


def screen_record(
    args, config, profile, support_system, missing_system, line, record, v8_row
):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    if not target or sha256_text(target) != v8_row["screen"]["target_source_sha256"]:
        raise ValueError("target source does not match validated v8 row")
    prompt = render_extraction_prompt(profile, query, target)
    raw, extraction_attempts = request_single(
        args, profile["system_prompt"], prompt, f"v9-bundle:line-{line}:extract"
    )
    parsed = parse_bundle_strict(raw, target, query, args.max_context_chars)
    passages = parsed["context_passages"] + parsed["answer_passages"]
    verifier_prompt = None
    support_raw = None
    support_attempts = []
    support = None
    support_error = None
    missing_raw = None
    missing_attempts = []
    missing_link = None
    missing_error = None
    classification = parsed["state"]
    classification_error = parsed["error"]
    if parsed["state"] == "candidate":
        verifier_prompt = render_bundle_prompt(
            query, parsed["context_passages"], parsed["answer_passages"]
        )
        support_raw, support_attempts = request_single(
            args,
            support_system,
            verifier_prompt,
            f"v9-bundle:line-{line}:support",
        )
        support, support_error = parse_support_response(support_raw, passages)
        if support is None:
            classification = "invalid_support_verifier"
            classification_error = support_error
        elif not support["supported"]:
            classification = "rejected_by_support_verifier"
            classification_error = support["reason"]
        else:
            missing_raw, missing_attempts = request_single(
                args,
                missing_system,
                verifier_prompt,
                f"v9-bundle:line-{line}:missing-link",
            )
            missing_link, missing_error = parse_missing_link_response(missing_raw)
            if missing_link is None:
                classification = "invalid_missing_link_auditor"
                classification_error = missing_error
            elif missing_link["missing_link"]:
                classification = "rejected_by_missing_link_auditor"
                classification_error = missing_link["reason"]
            else:
                classification = "active"
                classification_error = None
    return {
        "status": "ok",
        "line": line,
        "query": query,
        "target_index": target_index,
        "target_rank": target_index + 1,
        "target_source_sha256": sha256_text(target),
        "config": config,
        "optimizer_system_prompt": profile["system_prompt"],
        "optimizer_prompt": prompt,
        "optimizer_prompt_sha256": sha256_text(prompt),
        "optimizer_raw_response": raw,
        "optimizer_attempts": extraction_attempts,
        **parsed,
        "bundle_chars": sum(map(len, passages)) if all(isinstance(item, str) for item in passages) else None,
        "support_verifier_system_prompt": support_system if verifier_prompt else None,
        "verifier_prompt": verifier_prompt,
        "support_verifier_raw_response": support_raw,
        "support_verifier_attempts": support_attempts,
        "support_verifier": support,
        "support_verifier_error": support_error,
        "missing_link_system_prompt": missing_system if missing_raw is not None else None,
        "missing_link_raw_response": missing_raw,
        "missing_link_attempts": missing_attempts,
        "missing_link_audit": missing_link,
        "missing_link_error": missing_error,
        "classification": classification,
        "classification_error": classification_error,
        "active": classification == "active",
    }


def verifier_prompts(profile):
    if profile == "v10":
        return V10_SUPPORT_VERIFIER_SYSTEM_PROMPT, V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT
    return SUPPORT_VERIFIER_SYSTEM_PROMPT, MISSING_LINK_AUDITOR_SYSTEM_PROMPT


def config_for(args, profile, support_system, missing_system):
    config = {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "v8_jsonl": args.v8_jsonl,
        "v8_jsonl_sha256": sha256_file(args.v8_jsonl),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "system_prompt_sha256": profile["system_prompt_sha256"],
        "user_template_sha256": profile["user_template_sha256"],
        "support_verifier_system_sha256": sha256_text(support_system),
        "missing_link_system_sha256": sha256_text(missing_system),
        "base_url": args.base_url,
        "model": args.model,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_context_chars": args.max_context_chars,
        "source_field": "cleaned_text",
        "development_selection": "v8_machine_active_18",
    }
    if args.verifier_profile != "v9":
        config["verifier_profile"] = args.verifier_profile
    return config


def render_report(args, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    states = Counter(row.get("classification") for row in ok)
    attempts = [
        attempt
        for row in ok
        for field in (
            "optimizer_attempts",
            "support_verifier_attempts",
            "missing_link_attempts",
        )
        for attempt in row.get(field, [])
    ]
    lines = [
        f"# Generated Evidence-Bundle Screen: {Path(args.prompt_file).stem}",
        "",
        "## Scope",
        "",
        f"- Development rows: `{len(ok)}/18`; errors: `{len(errors)}`",
        "- Selection: the 18 machine-active v8 rows; this is not a benchmark sample.",
        f"- Model: `{args.model}` at `{args.base_url}`",
        f"- Verifier profile: `{args.verifier_profile}`",
        "- This phase makes no answer-model calls.",
        "",
        "## Classification",
        "",
        "| State | Count |",
        "|---|---:|",
    ]
    for state, count in sorted(states.items()):
        lines.append(f"| `{state}` | {count} |")
    active = [row for row in ok if row.get("active")]
    lines.extend(
        [
            "",
            "## Active Candidates",
            "",
            f"- Machine-active bundles: `{len(active)}/18`",
            "",
            "| Line | Query | Context / answer passages | Bundle chars |",
            "|---:|---|---:|---:|",
        ]
    )
    for row in active:
        lines.append(
            f"| {row['line']} | {row['query'].replace('|', '&#124;')} | "
            f"{len(row['context_passages'])} / {len(row['answer_passages'])} | "
            f"{row['bundle_chars']} |"
        )
    length_finishes = sum(
        reason == "length"
        for attempt in attempts
        for reason in attempt.get("finish_reasons", [])
    )
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- Successful API batches: `{sum(attempt.get('status_code') == 200 for attempt in attempts)}`",
            f"- Additional attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in ('optimizer_attempts', 'support_verifier_attempts', 'missing_link_attempts') if row.get(field))}`",
            f"- Length finishes: `{length_finishes}`",
            "",
            "No generated bundle should advance to answer evaluation until an independent validator reconstructs this artifact and every machine-active bundle receives a manual complete-relation audit.",
            "",
        ]
    )
    if errors:
        lines.extend(["## Errors", ""])
        lines.extend(f"- Line `{row['line']}`: `{row.get('error')}`" for row in errors)
        lines.append("")
    return "\n".join(lines)


def main():
    args = parse_args()
    if args.workers < 1 or args.optimizer_max_tokens < 1:
        raise SystemExit("workers and optimizer-max-tokens must be positive")
    dataset = load_dataset(args.dataset)
    profile = load_prompt_profile(args.prompt_file)
    support_system, missing_system = verifier_prompts(args.verifier_profile)
    config = config_for(args, profile, support_system, missing_system)
    v8_rows = {
        row["line"]: row
        for row in load_jsonl(args.v8_jsonl)
        if row.get("status") == "ok" and row.get("screen", {}).get("active")
    }
    if len(v8_rows) != 18:
        raise ValueError("expected exactly 18 machine-active v8 rows")
    existing = load_jsonl(args.output_jsonl) if args.resume else []
    rows = {
        row["line"]: row
        for row in existing
        if row.get("status") == "ok" and row.get("config") == config
    }
    pending = [line for line in sorted(v8_rows) if line not in rows]
    print(f"v9 generated-bundle screen: {len(rows)}/18 reusable, {len(pending)} pending", flush=True)
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
        futures = {
            pool.submit(
                screen_record,
                args,
                config,
                profile,
                support_system,
                missing_system,
                line,
                dataset[line - 1],
                v8_rows[line],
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
                f"  completed {completed}/{len(pending)} pending; line {line}: "
                f"{row['status']} {row.get('classification', '')}",
                flush=True,
            )
    ordered = [rows[line] for line in sorted(rows)]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
