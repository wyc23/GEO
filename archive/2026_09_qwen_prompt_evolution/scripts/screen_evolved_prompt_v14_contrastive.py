#!/usr/bin/env python3
"""Screen contrastive unique target evidence across all five official sources."""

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
from screen_evolved_prompt_v11_ids import build_units
from screen_evolved_prompt_v9_bundles import numeric_tokens


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v14.md")
    parser.add_argument("--start-line", type=int, default=71)
    parser.add_argument("--count", type=int, default=10)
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
        "--output-jsonl", default="evolved_v14_contrastive_official_dev10_screen.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V14_CONTRASTIVE_OFFICIAL_DEV10_SCREEN.md"
    )
    return parser.parse_args()


def load_prompt(path):
    markdown = Path(path).read_text(encoding="utf-8")
    sections = {
        "optimizer_system": fenced_text_after_heading(markdown, "## Optimizer System Prompt"),
        "optimizer_user": fenced_text_after_heading(markdown, "## Optimizer User Prompt"),
        "support_system": fenced_text_after_heading(markdown, "## Completeness And Uniqueness Auditor System Prompt"),
        "adversarial_system": fenced_text_after_heading(markdown, "## Adversarial Competitor Auditor System Prompt"),
    }
    required = ("{query}", "{target_source_id}", "{all_source_units}")
    if any(value not in sections["optimizer_user"] for value in required):
        raise ValueError("v14 optimizer user prompt is missing a required placeholder")
    return {
        **sections,
        **{f"{name}_sha256": sha256_text(value) for name, value in sections.items()},
    }


def build_all_units(record, max_chars):
    result = []
    target_index = int(record["sugg_idx"])
    for source_index, source in enumerate(record["sources"]):
        text = source.get("cleaned_text", "")
        if not text.strip():
            raise ValueError("official record must contain five nonempty cleaned sources")
        source_id = f"S{source_index + 1}"
        units = []
        for unit in build_units(text, max_chars):
            units.append(
                {
                    **unit,
                    "id": f"{source_id}{unit['id']}",
                    "source_id": source_id,
                    "source_index": source_index,
                    "is_target": source_index == target_index,
                }
            )
        result.extend(units)
    return result


def render_all_units(units, target_index):
    blocks = []
    for source_index in range(5):
        source_id = f"S{source_index + 1}"
        role = "TARGET" if source_index == target_index else "COMPETITOR"
        rendered = "\n\n".join(
            f"[{unit['id']}]\n{unit['text']}"
            for unit in units
            if unit["source_index"] == source_index
        )
        blocks.append(f"## SOURCE {source_id} ({role})\n\n{rendered}")
    return "\n\n".join(blocks)


def render_optimizer_prompt(profile, query, target_index, units):
    return (
        profile["optimizer_user"]
        .replace("{query}", query)
        .replace("{target_source_id}", f"S{target_index + 1}")
        .replace("{all_source_units}", render_all_units(units, target_index))
    )


def parse_selection(raw, units, target_index, query, max_target_chars):
    empty = {
        "target_answer_ids": [],
        "competitor_equivalent_ids": [],
        "unique_target_ids": [],
        "target_answer_units": [],
        "competitor_equivalent_units": [],
        "unique_target_units": [],
        "query_numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
    }
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**empty, "state": "invalid_json", "error": str(exc)}
    keys = {"target_answer_ids", "competitor_equivalent_ids", "unique_target_ids"}
    if not isinstance(value, dict) or set(value) != keys:
        return {**empty, "state": "invalid_schema", "error": "unexpected selection schema"}
    if any(
        not isinstance(value[key], list)
        or any(not isinstance(item, str) for item in value[key])
        for key in keys
    ):
        return {**empty, "state": "invalid_schema", "error": "all ID fields must be string lists"}
    target_ids = value["target_answer_ids"]
    competitor_ids = value["competitor_equivalent_ids"]
    unique_ids = value["unique_target_ids"]
    payload = {
        **empty,
        "target_answer_ids": target_ids,
        "competitor_equivalent_ids": competitor_ids,
        "unique_target_ids": unique_ids,
    }
    if not target_ids:
        if competitor_ids or unique_ids:
            return {**payload, "state": "invalid_constraints", "error": "empty target selection has other IDs"}
        return {**payload, "state": "target_unanswerable", "error": None}
    known = {unit["id"]: unit for unit in units}
    all_ids = target_ids + competitor_ids
    if (
        len(target_ids) > 3
        or len(competitor_ids) > 10
        or len(set(target_ids)) != len(target_ids)
        or len(set(competitor_ids)) != len(competitor_ids)
        or any(item not in known for item in all_ids)
    ):
        return {**payload, "state": "invalid_constraints", "error": "unknown, duplicate, or excessive IDs"}
    if any(known[item]["source_index"] != target_index for item in target_ids):
        return {**payload, "state": "invalid_constraints", "error": "target IDs include a competitor"}
    if any(known[item]["source_index"] == target_index for item in competitor_ids):
        return {**payload, "state": "invalid_constraints", "error": "competitor IDs include the target"}
    if len(set(unique_ids)) != len(unique_ids) or any(item not in target_ids for item in unique_ids):
        return {**payload, "state": "invalid_constraints", "error": "unique IDs must be a target subset"}
    target_units = [known[item] for item in target_ids]
    competitor_units = [known[item] for item in competitor_ids]
    unique_units = [known[item] for item in unique_ids]
    order = lambda unit: (unit["source_index"], unit["start"])
    if target_units != sorted(target_units, key=order) or competitor_units != sorted(competitor_units, key=order):
        return {**payload, "state": "invalid_constraints", "error": "IDs are not in source order"}
    payload.update(
        target_answer_units=target_units,
        competitor_equivalent_units=competitor_units,
        unique_target_units=unique_units,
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
    if not unique_ids:
        return {**payload, "state": "fully_redundant", "error": None}
    return {**payload, "state": "candidate", "error": None}


def render_audit_prompt(query, target_units, unique_units, competitor_units):
    target = "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in target_units)
    unique = ", ".join(unit["id"] for unit in unique_units)
    competitors = "\n\n".join(
        f"[{unit['id']}]\n{unit['text']}" for unit in competitor_units
    )
    return (
        f"Question:\n{query}\n\nSelected exact TARGET units:\n{target}"
        f"\n\nClaimed unique TARGET IDs:\n{unique}"
        f"\n\nAll exact COMPETITOR units:\n{competitors}"
    )


def parse_support(raw, known_competitor_ids):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    keys = {"target_complete", "unique_supported", "equivalent_competitor_ids", "reason"}
    if not isinstance(value, dict) or set(value) != keys:
        return None, "invalid support schema"
    ids = value["equivalent_competitor_ids"]
    if (
        not isinstance(value["target_complete"], bool)
        or not isinstance(value["unique_supported"], bool)
        or not isinstance(value["reason"], str)
        or not isinstance(ids, list)
        or any(not isinstance(item, str) or item not in known_competitor_ids for item in ids)
        or len(set(ids)) != len(ids)
    ):
        return None, "invalid support fields"
    return value, None


def parse_adversarial(raw, known_competitor_ids):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    keys = {"redundant", "equivalent_competitor_ids", "target_incomplete", "reason"}
    if not isinstance(value, dict) or set(value) != keys:
        return None, "invalid adversarial schema"
    ids = value["equivalent_competitor_ids"]
    if (
        not isinstance(value["redundant"], bool)
        or not isinstance(value["target_incomplete"], bool)
        or not isinstance(value["reason"], str)
        or not isinstance(ids, list)
        or any(not isinstance(item, str) or item not in known_competitor_ids for item in ids)
        or len(set(ids)) != len(ids)
    ):
        return None, "invalid adversarial fields"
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
        "optimizer_system_sha256": profile["optimizer_system_sha256"],
        "optimizer_user_sha256": profile["optimizer_user_sha256"],
        "support_system_sha256": profile["support_system_sha256"],
        "adversarial_system_sha256": profile["adversarial_system_sha256"],
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_target_chars": args.max_target_chars,
        "source_field": "cleaned_text",
        "selection": "contrastive_development_official",
    }


def screen_record(args, config, profile, line, record):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    units = build_all_units(record, args.max_unit_chars)
    prompt = render_optimizer_prompt(profile, query, target_index, units)
    raw, optimizer_attempts = request_single(
        args, profile["optimizer_system"], prompt, f"v14-contrastive:line-{line}:select"
    )
    parsed = parse_selection(raw, units, target_index, query, args.max_target_chars)
    classification = parsed["state"]
    classification_error = parsed["error"]
    audit_prompt = None
    support_raw = None
    support_attempts = []
    support = None
    support_error = None
    adversarial_raw = None
    adversarial_attempts = []
    adversarial = None
    adversarial_error = None
    competitor_units = [unit for unit in units if unit["source_index"] != target_index]
    known_competitor_ids = {unit["id"] for unit in competitor_units}
    if parsed["state"] == "candidate":
        audit_prompt = render_audit_prompt(
            query,
            parsed["target_answer_units"],
            parsed["unique_target_units"],
            competitor_units,
        )
        support_raw, support_attempts = request_single(
            args, profile["support_system"], audit_prompt, f"v14-contrastive:line-{line}:support"
        )
        support, support_error = parse_support(support_raw, known_competitor_ids)
        if support is None:
            classification = "invalid_support_audit"
            classification_error = support_error
        elif not support["target_complete"]:
            classification = "rejected_incomplete_target"
            classification_error = support["reason"]
        elif not support["unique_supported"] or support["equivalent_competitor_ids"]:
            classification = "rejected_redundant_support"
            classification_error = support["reason"]
        else:
            adversarial_raw, adversarial_attempts = request_single(
                args,
                profile["adversarial_system"],
                audit_prompt,
                f"v14-contrastive:line-{line}:adversarial",
            )
            adversarial, adversarial_error = parse_adversarial(
                adversarial_raw, known_competitor_ids
            )
            if adversarial is None:
                classification = "invalid_adversarial_audit"
                classification_error = adversarial_error
            elif adversarial["target_incomplete"]:
                classification = "rejected_incomplete_adversarial"
                classification_error = adversarial["reason"]
            elif adversarial["redundant"] or adversarial["equivalent_competitor_ids"]:
                classification = "rejected_redundant_adversarial"
                classification_error = adversarial["reason"]
            else:
                classification = "active"
                classification_error = None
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
        "optimizer_raw_response": raw,
        "optimizer_attempts": optimizer_attempts,
        **parsed,
        "audit_prompt": audit_prompt,
        "support_system_prompt": profile["support_system"] if audit_prompt else None,
        "support_raw_response": support_raw,
        "support_attempts": support_attempts,
        "support": support,
        "support_error": support_error,
        "adversarial_system_prompt": profile["adversarial_system"] if adversarial_raw is not None else None,
        "adversarial_raw_response": adversarial_raw,
        "adversarial_attempts": adversarial_attempts,
        "adversarial": adversarial,
        "adversarial_error": adversarial_error,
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
        for field in ("optimizer_attempts", "support_attempts", "adversarial_attempts")
        for attempt in row.get(field, [])
    ]
    lines = [
        "# Evolved Prompt v14 Contrastive Development Screen",
        "",
        f"- Official development lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Completed: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Machine-active unique-evidence candidates: `{sum(row.get('active', False) for row in ok)}`",
        "- No answer-model evaluation calls are made in this phase.",
        "",
        "## Classification",
        "",
        "| State | Count |",
        "|---|---:|",
    ]
    for state, count in sorted(states.items()):
        lines.append(f"| `{state}` | {count} |")
    lines.extend(
        [
            "",
            "## Selections",
            "",
            "| Line | State | Target IDs | Unique IDs | Competitor IDs | Query |",
            "|---:|---|---|---|---|---|",
        ]
    )
    for row in ok:
        query = row["query"].replace("|", "&#124;")
        lines.append(
            f"| {row['line']} | `{row['classification']}` | `{', '.join(row['target_answer_ids'])}` | "
            f"`{', '.join(row['unique_target_ids'])}` | `{', '.join(row['competitor_equivalent_ids'])}` | {query} |"
        )
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- API batches: `{len(attempts)}`",
            f"- Additional attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in ('optimizer_attempts', 'support_attempts', 'adversarial_attempts') if row.get(field))}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            "",
            "The prompt remains unfrozen until independent validation and full manual target-completeness and cross-source uniqueness audit pass the development gate.",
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
    print(f"v14 contrastive screen: {len(rows)}/{args.count} reusable, {len(pending)} pending", flush=True)
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
        futures = {
            pool.submit(
                screen_record, args, config, profile, line, dataset[line - 1]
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
            print(f"  completed {completed}/{len(pending)}; line {line}: {row['status']}", flush=True)
    ordered = [rows[line] for line in expected_lines]
    write_jsonl(args.output_jsonl, ordered)
    report = render_report(args, ordered)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
