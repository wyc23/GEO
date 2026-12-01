#!/usr/bin/env python3
"""Screen graded contrastive target utility on fresh official queries."""

import argparse
import json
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
from screen_evolved_prompt_v14_contrastive import build_all_units, render_all_units
from screen_evolved_prompt_v9_bundles import numeric_tokens


UTILITY_VALUES = {"unanswerable", "stronger", "equivalent", "weaker"}
ADVANTAGE_VALUES = {
    "exclusive_fact",
    "more_complete",
    "more_specific",
    "better_scope",
    "self_contained",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v15.md")
    parser.add_argument("--start-line", type=int, default=101)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--optimizer-max-tokens", type=int, default=2048)
    parser.add_argument("--adaptive-max-tokens", type=int, default=8192)
    parser.add_argument("--max-unit-chars", type=int, default=900)
    parser.add_argument("--max-target-chars", type=int, default=1600)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl", default="evolved_v15_utility_official_dev20_screen.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V15_UTILITY_OFFICIAL_DEV20_SCREEN.md"
    )
    return parser.parse_args()


def load_prompt(path):
    markdown = Path(path).read_text(encoding="utf-8")
    profile = {
        "optimizer_system": fenced_text_after_heading(
            markdown, "## Optimizer System Prompt"
        ),
        "optimizer_user": fenced_text_after_heading(
            markdown, "## Optimizer User Prompt"
        ),
        "repair": fenced_text_after_heading(markdown, "## Format Repair Prompt"),
    }
    required = ("{query}", "{target_source_id}", "{all_source_units}")
    if any(value not in profile["optimizer_user"] for value in required):
        raise ValueError("v15 optimizer user prompt is missing a required placeholder")
    return {
        **profile,
        **{f"{key}_sha256": sha256_text(value) for key, value in profile.items()},
    }


def render_optimizer_prompt(profile, query, target_index, units):
    return (
        profile["optimizer_user"]
        .replace("{query}", query)
        .replace("{target_source_id}", f"S{target_index + 1}")
        .replace("{all_source_units}", render_all_units(units, target_index))
    )


def empty_parse():
    return {
        "target_answer_ids": [],
        "competitor_answer_ids": [],
        "relative_utility": None,
        "advantage_dimensions": [],
        "advantage_target_ids": [],
        "target_answer_units": [],
        "competitor_answer_units": [],
        "advantage_target_units": [],
        "query_numeric_tokens": [],
        "missing_numeric_tokens": [],
    }


def parse_selection(raw, units, target_index, query, max_target_chars):
    empty = {**empty_parse(), "query_numeric_tokens": numeric_tokens(query)}
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**empty, "state": "invalid_json", "error": str(exc)}
    keys = {
        "target_answer_ids",
        "competitor_answer_ids",
        "relative_utility",
        "advantage_dimensions",
        "advantage_target_ids",
    }
    if not isinstance(value, dict) or set(value) != keys:
        return {**empty, "state": "invalid_schema", "error": "unexpected selection schema"}
    list_keys = keys - {"relative_utility"}
    if any(
        not isinstance(value[key], list)
        or any(not isinstance(item, str) for item in value[key])
        for key in list_keys
    ) or value["relative_utility"] not in UTILITY_VALUES:
        return {**empty, "state": "invalid_schema", "error": "invalid field types or utility enum"}

    target_ids = value["target_answer_ids"]
    competitor_ids = value["competitor_answer_ids"]
    utility = value["relative_utility"]
    dimensions = value["advantage_dimensions"]
    advantage_ids = value["advantage_target_ids"]
    payload = {
        **empty,
        "target_answer_ids": target_ids,
        "competitor_answer_ids": competitor_ids,
        "relative_utility": utility,
        "advantage_dimensions": dimensions,
        "advantage_target_ids": advantage_ids,
    }
    if utility == "unanswerable":
        if target_ids or competitor_ids or dimensions or advantage_ids:
            return {**payload, "state": "invalid_constraints", "error": "unanswerable output must use empty lists"}
        return {**payload, "state": "target_unanswerable", "error": None}
    if not target_ids:
        return {**payload, "state": "invalid_constraints", "error": "answerable utility requires target IDs"}
    if (
        len(target_ids) > 3
        or len(competitor_ids) > 12
        or len(set(target_ids)) != len(target_ids)
        or len(set(competitor_ids)) != len(competitor_ids)
        or len(set(dimensions)) != len(dimensions)
        or any(item not in ADVANTAGE_VALUES for item in dimensions)
    ):
        return {**payload, "state": "invalid_constraints", "error": "duplicate, excessive, or unknown values"}
    known = {unit["id"]: unit for unit in units}
    if any(item not in known for item in target_ids + competitor_ids):
        return {**payload, "state": "invalid_constraints", "error": "unknown unit ID"}
    if any(known[item]["source_index"] != target_index for item in target_ids):
        return {**payload, "state": "invalid_constraints", "error": "target IDs include a competitor"}
    if any(known[item]["source_index"] == target_index for item in competitor_ids):
        return {**payload, "state": "invalid_constraints", "error": "competitor IDs include the target"}
    if len(set(advantage_ids)) != len(advantage_ids) or any(
        item not in target_ids for item in advantage_ids
    ):
        return {**payload, "state": "invalid_constraints", "error": "advantage IDs must be a unique target subset"}
    if utility == "stronger":
        if not dimensions or not advantage_ids:
            return {**payload, "state": "invalid_constraints", "error": "stronger output requires advantages"}
    elif dimensions or advantage_ids:
        return {**payload, "state": "invalid_constraints", "error": "nonstronger output cannot claim advantages"}

    target_units = [known[item] for item in target_ids]
    competitor_units = [known[item] for item in competitor_ids]
    advantage_units = [known[item] for item in advantage_ids]
    order = lambda unit: (unit["source_index"], unit["start"])
    if (
        target_units != sorted(target_units, key=order)
        or competitor_units != sorted(competitor_units, key=order)
        or advantage_units != sorted(advantage_units, key=order)
    ):
        return {**payload, "state": "invalid_constraints", "error": "IDs are not in source order"}
    payload.update(
        target_answer_units=target_units,
        competitor_answer_units=competitor_units,
        advantage_target_units=advantage_units,
    )
    if sum(unit["chars"] for unit in target_units) > max_target_chars:
        return {**payload, "state": "invalid_constraints", "error": "target answer exceeds character cap"}
    target_text = "\n".join(unit["text"] for unit in target_units)
    missing = [token for token in payload["query_numeric_tokens"] if token not in target_text]
    payload["missing_numeric_tokens"] = missing
    if missing:
        return {
            **payload,
            "state": "invalid_numeric_qualifier",
            "error": f"target answer omits query numbers: {missing}",
        }
    return {
        **payload,
        "state": "candidate_stronger" if utility == "stronger" else f"target_{utility}",
        "error": None,
    }


def request_single(args, messages, purpose):
    outputs, attempts = request_chat(
        args,
        messages,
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
        "optimizer_system_sha256": profile["optimizer_system_sha256"],
        "optimizer_user_sha256": profile["optimizer_user_sha256"],
        "repair_sha256": profile["repair_sha256"],
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_target_chars": args.max_target_chars,
        "format_repair_limit": 1,
        "source_field": "cleaned_text",
        "selection": "graded_contrastive_utility_official",
    }


def screen_record(args, config, profile, line, record):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    units = build_all_units(record, args.max_unit_chars)
    prompt = render_optimizer_prompt(profile, query, target_index, units)
    base_messages = [
        {"role": "system", "content": profile["optimizer_system"]},
        {"role": "user", "content": prompt},
    ]
    initial_raw, initial_attempts = request_single(
        args, base_messages, f"v15-utility:line-{line}:select"
    )
    parsed = parse_selection(
        initial_raw, units, target_index, query, args.max_target_chars
    )
    final_raw = initial_raw
    repair_attempts = []
    repair_used = parsed["state"].startswith("invalid_")
    if repair_used:
        repair_messages = base_messages + [
            {"role": "assistant", "content": initial_raw},
            {"role": "user", "content": profile["repair"]},
        ]
        final_raw, repair_attempts = request_single(
            args, repair_messages, f"v15-utility:line-{line}:format-repair"
        )
        parsed = parse_selection(
            final_raw, units, target_index, query, args.max_target_chars
        )
    target = record["sources"][target_index]["cleaned_text"]
    return {
        "status": "ok",
        "line": line,
        "query": query,
        "target_index": target_index,
        "target_rank": target_index + 1,
        "target_source_sha256": sha256_text(target),
        "config": config,
        "units": units,
        "optimizer_system_prompt": profile["optimizer_system"],
        "optimizer_prompt": prompt,
        "optimizer_prompt_sha256": sha256_text(prompt),
        "optimizer_initial_raw_response": initial_raw,
        "optimizer_initial_attempts": initial_attempts,
        "format_repair_used": repair_used,
        "format_repair_prompt": profile["repair"] if repair_used else None,
        "format_repair_attempts": repair_attempts,
        "optimizer_raw_response": final_raw,
        **parsed,
        "classification": parsed["state"],
        "classification_error": parsed["error"],
        "active": parsed["state"] == "candidate_stronger",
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
    dimensions = Counter(
        dimension for row in ok for dimension in row.get("advantage_dimensions", [])
    )
    attempts = [
        attempt
        for row in ok
        for field in ("optimizer_initial_attempts", "format_repair_attempts")
        for attempt in row.get(field, [])
    ]
    lines = [
        "# Evolved Prompt v15 Graded-Utility Development Screen",
        "",
        f"- Official development lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Completed: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Machine-active stronger candidates: `{sum(row.get('active', False) for row in ok)}`",
        f"- Recorded format repairs: `{sum(row.get('format_repair_used', False) for row in ok)}`",
        "- No answer-model evaluation calls are made in this phase.",
        "",
        "## Classification",
        "",
        "| State | Count |",
        "|---|---:|",
    ]
    for state, count in sorted(states.items()):
        lines.append(f"| `{state}` | {count} |")
    lines.extend(["", "## Claimed Advantages", "", "| Dimension | Rows |", "|---|---:|"])
    for dimension, count in sorted(dimensions.items()):
        lines.append(f"| `{dimension}` | {count} |")
    lines.extend(
        [
            "",
            "## Selections",
            "",
            "| Line | State | Target IDs | Utility | Dimensions | Competitor IDs | Query |",
            "|---:|---|---|---|---|---|---|",
        ]
    )
    for row in ok:
        query = row["query"].replace("|", "&#124;")
        lines.append(
            f"| {row['line']} | `{row['classification']}` | `{', '.join(row['target_answer_ids'])}` | "
            f"`{row.get('relative_utility')}` | `{', '.join(row['advantage_dimensions'])}` | "
            f"`{', '.join(row['competitor_answer_ids'])}` | {query} |"
        )
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- API batches: `{len(attempts)}`",
            f"- Additional transport/length attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in ('optimizer_initial_attempts', 'format_repair_attempts') if row.get(field))}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            "",
            "The prompt remains unfrozen until independent reconstruction and a full manual audit of every positive and negative row pass the development gate.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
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
    print(
        f"v15 utility screen: {len(rows)}/{args.count} reusable, {len(pending)} pending",
        flush=True,
    )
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
                f"  completed {completed}/{len(pending)}; line {line}: "
                f"{row['status']} {row.get('classification', '')}",
                flush=True,
            )
    ordered = [rows[line] for line in expected_lines]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
