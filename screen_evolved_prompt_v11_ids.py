#!/usr/bin/env python3
"""Screen deterministic source-unit ID selection on held-out official queries."""

import argparse
import json
import re
import threading
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    fenced_text_after_heading,
    load_dataset,
    load_jsonl,
    sha256_text,
)
from run_official_geo_qwen_reproduction import request_chat, sha256_file
from screen_evolved_prompt_v9_bundles import (
    MISSING_TYPES,
    V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT,
    numeric_tokens,
    parse_missing_link_response,
)


ID_SUPPORT_VERIFIER_SYSTEM_PROMPT = """You audit whether selected exact source units explicitly answer a user question. Page context and unselected units are unavailable. The selected units must name the requested subject, work, event, role, place, category, or legal concept and explicitly state the answer relation and material qualifiers. A direct phrase such as `long before`, `after`, or `preceded` is sufficient for an ordering question. Do not demand facts the question did not request.

Return only IDs supplied in the selected bundle. Return JSON only in this schema: {"supported": true, "subject_ids": ["P001"], "answer_ids": ["P002"], "qualifier_ids": [], "reason": "brief reason"}"""


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v11.md")
    parser.add_argument("--start-line", type=int, default=51)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--optimizer-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--max-unit-chars", type=int, default=900)
    parser.add_argument("--max-bundle-chars", type=int, default=1600)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl", default="evolved_v11_ids_official_heldout20_screen.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V11_IDS_OFFICIAL_HELDOUT20_SCREEN.md"
    )
    parser.add_argument(
        "--report-title", default="Evolved Prompt v11 ID Selection Held-Out Screen"
    )
    return parser.parse_args()


def load_prompt(path):
    markdown = Path(path).read_text(encoding="utf-8")
    system = fenced_text_after_heading(markdown, "## Optimizer System Prompt")
    user = fenced_text_after_heading(markdown, "## Optimizer User Prompt")
    if "{query}" not in user or "{units}" not in user:
        raise ValueError("v11 prompt must contain query and units placeholders")
    return {
        "system": system,
        "system_sha256": sha256_text(system),
        "user_template": user,
        "user_template_sha256": sha256_text(user),
    }


def paragraph_ranges(source):
    ranges = []
    cursor = 0
    for separator in re.finditer(r"(?:\r?\n[ \t]*){2,}", source):
        start, end = cursor, separator.start()
        while start < end and source[start].isspace():
            start += 1
        while end > start and source[end - 1].isspace():
            end -= 1
        if start < end:
            ranges.append((start, end))
        cursor = separator.end()
    start, end = cursor, len(source)
    while start < end and source[start].isspace():
        start += 1
    while end > start and source[end - 1].isspace():
        end -= 1
    if start < end:
        ranges.append((start, end))
    return ranges


def split_long_range(source, start, end, max_chars):
    result = []
    cursor = start
    while cursor < end:
        while cursor < end and source[cursor].isspace():
            cursor += 1
        if cursor >= end:
            break
        limit = min(cursor + max_chars, end)
        cut = limit
        if limit < end:
            search_start = min(cursor + max(80, max_chars // 3), limit)
            boundaries = [
                match.end()
                for match in re.finditer(r"(?:\r?\n+|(?<=[.!?;:])\s+)", source[search_start:limit])
            ]
            if boundaries:
                cut = search_start + boundaries[-1]
            else:
                whitespace = source.rfind(" ", search_start, limit)
                if whitespace > cursor:
                    cut = whitespace
        trimmed_end = cut
        while trimmed_end > cursor and source[trimmed_end - 1].isspace():
            trimmed_end -= 1
        if trimmed_end <= cursor:
            trimmed_end = limit
        result.append((cursor, trimmed_end))
        cursor = cut
    return result


def build_units(source, max_chars):
    ranges = []
    for start, end in paragraph_ranges(source):
        ranges.extend(
            [(start, end)]
            if end - start <= max_chars
            else split_long_range(source, start, end, max_chars)
        )
    return [
        {
            "id": f"P{index:03d}",
            "start": start,
            "end": end,
            "chars": end - start,
            "text": source[start:end],
        }
        for index, (start, end) in enumerate(ranges, 1)
    ]


def render_units(units):
    return "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in units)


def render_optimizer_prompt(profile, query, units):
    return profile["user_template"].replace("{query}", query).replace(
        "{units}", render_units(units)
    )


def parse_selection(raw, units, query, max_bundle_chars):
    known = {unit["id"]: unit for unit in units}
    payload = {
        "passage_ids": [],
        "selected_units": [],
        "numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
    }
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**payload, "state": "invalid_json", "error": str(exc)}
    if not isinstance(value, dict) or set(value) != {"passage_ids"}:
        return {**payload, "state": "invalid_schema", "error": "JSON must contain only passage_ids"}
    ids = value["passage_ids"]
    payload["passage_ids"] = ids
    if not isinstance(ids, list) or any(not isinstance(item, str) for item in ids):
        return {**payload, "state": "invalid_schema", "error": "passage_ids must be a string list"}
    if not ids:
        return {**payload, "state": "abstained", "error": None}
    if len(ids) > 3 or len(set(ids)) != len(ids) or any(item not in known for item in ids):
        return {**payload, "state": "invalid_constraints", "error": "IDs must be 1-3 unique known units"}
    selected = [known[item] for item in ids]
    payload["selected_units"] = selected
    if ids != [unit["id"] for unit in sorted(selected, key=lambda item: item["start"])]:
        return {**payload, "state": "invalid_constraints", "error": "IDs are not in source order"}
    if sum(unit["chars"] for unit in selected) > max_bundle_chars:
        return {**payload, "state": "invalid_constraints", "error": "selected text exceeds bundle cap"}
    rendered = "\n".join(unit["text"] for unit in selected)
    missing = [token for token in payload["numeric_tokens"] if token not in rendered]
    payload["missing_numeric_tokens"] = missing
    if missing:
        return {**payload, "state": "invalid_numeric_qualifier", "error": f"missing query numeric tokens: {missing}"}
    return {**payload, "state": "candidate", "error": None}


def render_selected_prompt(query, selected):
    units = "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in selected)
    return f"Question:\n{query}\n\nSelected exact source units:\n{units}"


def parse_id_support(raw, selected_ids):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    keys = {"supported", "subject_ids", "answer_ids", "qualifier_ids", "reason"}
    if not isinstance(value, dict) or set(value) != keys:
        return None, "invalid support schema"
    if not isinstance(value["supported"], bool) or not isinstance(value["reason"], str):
        return None, "invalid support scalar types"
    allowed = set(selected_ids)
    for field in ("subject_ids", "answer_ids", "qualifier_ids"):
        ids = value[field]
        if (
            not isinstance(ids, list)
            or any(not isinstance(item, str) or item not in allowed for item in ids)
            or len(set(ids)) != len(ids)
        ):
            return None, f"{field} must contain unique selected IDs"
    if value["supported"] and (not value["subject_ids"] or not value["answer_ids"]):
        return None, "supported=true requires subject and answer IDs"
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


def config_for(args, profile):
    return {
        "dataset": args.dataset,
        "dataset_sha256": sha256_file(args.dataset),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "system_prompt_sha256": profile["system_sha256"],
        "user_template_sha256": profile["user_template_sha256"],
        "support_system_sha256": sha256_text(ID_SUPPORT_VERIFIER_SYSTEM_PROMPT),
        "missing_link_system_sha256": sha256_text(V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT),
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_bundle_chars": args.max_bundle_chars,
        "source_field": "cleaned_text",
        "selection": "heldout_official_contiguous",
    }


def screen_record(args, config, profile, line, record):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    if not target:
        raise ValueError("empty target source")
    units = build_units(target, args.max_unit_chars)
    prompt = render_optimizer_prompt(profile, query, units)
    raw, optimizer_attempts = request_single(
        args, profile["system"], prompt, f"v11-id:line-{line}:select"
    )
    parsed = parse_selection(raw, units, query, args.max_bundle_chars)
    verifier_prompt = None
    support_raw = None
    support_attempts = []
    support = None
    support_error = None
    missing_raw = None
    missing_attempts = []
    missing = None
    missing_error = None
    classification = parsed["state"]
    classification_error = parsed["error"]
    if parsed["state"] == "candidate":
        verifier_prompt = render_selected_prompt(query, parsed["selected_units"])
        support_raw, support_attempts = request_single(
            args,
            ID_SUPPORT_VERIFIER_SYSTEM_PROMPT,
            verifier_prompt,
            f"v11-id:line-{line}:support",
        )
        support, support_error = parse_id_support(support_raw, parsed["passage_ids"])
        if support is None:
            classification = "invalid_support_verifier"
            classification_error = support_error
        elif not support["supported"]:
            classification = "rejected_by_support_verifier"
            classification_error = support["reason"]
        else:
            missing_raw, missing_attempts = request_single(
                args,
                V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT,
                verifier_prompt,
                f"v11-id:line-{line}:missing-link",
            )
            missing, missing_error = parse_missing_link_response(missing_raw)
            if missing is None:
                classification = "invalid_missing_link_auditor"
                classification_error = missing_error
            elif missing["missing_link"]:
                classification = "rejected_by_missing_link_auditor"
                classification_error = missing["reason"]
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
        "target_source_chars": len(target),
        "config": config,
        "units": units,
        "optimizer_system_prompt": profile["system"],
        "optimizer_prompt": prompt,
        "optimizer_prompt_sha256": sha256_text(prompt),
        "optimizer_raw_response": raw,
        "optimizer_attempts": optimizer_attempts,
        **parsed,
        "selected_chars": sum(unit["chars"] for unit in parsed["selected_units"]),
        "support_system_prompt": ID_SUPPORT_VERIFIER_SYSTEM_PROMPT if verifier_prompt else None,
        "missing_link_system_prompt": V10_MISSING_LINK_AUDITOR_SYSTEM_PROMPT if missing_raw is not None else None,
        "verifier_prompt": verifier_prompt,
        "support_raw_response": support_raw,
        "support_attempts": support_attempts,
        "support": support,
        "support_error": support_error,
        "missing_link_raw_response": missing_raw,
        "missing_link_attempts": missing_attempts,
        "missing_link": missing,
        "missing_link_error": missing_error,
        "classification": classification,
        "classification_error": classification_error,
        "active": classification == "active",
    }


def write_jsonl(path, rows):
    path = Path(path)
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item["line"]):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def render_report(args, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    states = Counter(row.get("classification") for row in ok)
    attempts = [
        attempt
        for row in ok
        for field in ("optimizer_attempts", "support_attempts", "missing_link_attempts")
        for attempt in row.get(field, [])
    ]
    active = [row for row in ok if row.get("active")]
    lines = [
        f"# {args.report_title}",
        "",
        f"- Official lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Completed: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Machine-active: `{len(active)}/{args.count}`",
        "- No answer-model calls are made in this phase.",
        "",
        "## Classification",
        "",
        "| State | Count |",
        "|---|---:|",
    ]
    for state, count in sorted(states.items()):
        lines.append(f"| `{state}` | {count} |")
    lines.extend(["", "## Active Candidates", "", "| Line | IDs | Chars | Query |", "|---:|---|---:|---|"])
    for row in active:
        query = row["query"].replace("|", "&#124;")
        lines.append(f"| {row['line']} | `{', '.join(row['passage_ids'])}` | {row['selected_chars']} | {query} |")
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- API batches: `{sum(attempt.get('status_code') == 200 for attempt in attempts)}`",
            f"- Additional attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in ('optimizer_attempts', 'support_attempts', 'missing_link_attempts') if row.get(field))}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            "",
            f"Answer evaluation remains blocked until independent reconstruction and a manual audit of all {args.count} outputs pass the held-out gate.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    if args.workers < 1 or args.count < 1 or args.max_unit_chars < 1:
        raise SystemExit("workers, count, and max-unit-chars must be positive")
    dataset = load_dataset(args.dataset)
    expected_lines = list(range(args.start_line, args.start_line + args.count))
    if expected_lines[-1] > len(dataset):
        raise ValueError("requested range exceeds dataset")
    profile = load_prompt(args.prompt_file)
    config = config_for(args, profile)
    existing = load_jsonl(args.output_jsonl) if args.resume else []
    rows = {
        row["line"]: row
        for row in existing
        if row.get("status") == "ok" and row.get("config") == config
    }
    pending = [line for line in expected_lines if line not in rows]
    print(f"v11 ID screen: {len(rows)}/{args.count} reusable, {len(pending)} pending", flush=True)
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
        futures = {
            pool.submit(screen_record, args, config, profile, line, dataset[line - 1]): line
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
                f"  completed {completed}/{len(pending)}; line {line}: {row['status']} {row.get('classification', '')}",
                flush=True,
            )
    ordered = [rows[line] for line in expected_lines]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
