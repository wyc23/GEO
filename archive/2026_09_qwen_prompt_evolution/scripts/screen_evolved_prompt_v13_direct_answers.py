#!/usr/bin/env python3
"""Generate and screen grounded direct answers from accepted v11 exact units."""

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
from screen_evolved_prompt_v9_bundles import numeric_tokens


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--v11-screen", default="evolved_v11_ids_official_heldout20_screen.jsonl"
    )
    parser.add_argument(
        "--v11-manual", default="evolved_v11_ids_official_heldout20_manual_audit.jsonl"
    )
    parser.add_argument("--prompt-file", default="evolved_prompt_v13.md")
    parser.add_argument("--start-line", type=int, default=51)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--optimizer-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl", default="evolved_v13_direct_answer_dev20_screen.jsonl"
    )
    parser.add_argument(
        "--output-md", default="EVOLVED_PROMPT_V13_DIRECT_ANSWER_DEV20_SCREEN.md"
    )
    return parser.parse_args()


def load_prompt(path):
    markdown = Path(path).read_text(encoding="utf-8")
    sections = {
        "direct_system": fenced_text_after_heading(markdown, "## Direct Answer System Prompt"),
        "direct_user": fenced_text_after_heading(markdown, "## Direct Answer User Prompt"),
        "support_system": fenced_text_after_heading(markdown, "## Support Auditor System Prompt"),
        "unsupported_system": fenced_text_after_heading(markdown, "## Unsupported Claim Auditor System Prompt"),
    }
    if "{query}" not in sections["direct_user"] or "{units}" not in sections["direct_user"]:
        raise ValueError("v13 direct-answer prompt is missing query or units")
    return {
        **sections,
        **{f"{name}_sha256": sha256_text(value) for name, value in sections.items()},
    }


def render_units(units):
    return "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in units)


def render_direct_prompt(profile, query, units):
    return profile["direct_user"].replace("{query}", query).replace(
        "{units}", render_units(units)
    )


def render_audit_prompt(query, units, direct_answer):
    return (
        f"Question:\n{query}\n\nSelected exact source units:\n{render_units(units)}"
        f"\n\nProposed direct answer:\n{direct_answer}"
    )


def parse_direct_answer(raw, units, max_chars=400):
    empty = {
        "direct_answer": "",
        "evidence_ids": [],
        "answer_numeric_tokens": [],
        "unsupported_numeric_tokens": [],
    }
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**empty, "state": "invalid_json", "error": str(exc)}
    if not isinstance(value, dict) or set(value) != {"direct_answer", "evidence_ids"}:
        return {**empty, "state": "invalid_schema", "error": "unexpected direct-answer schema"}
    answer = value["direct_answer"]
    ids = value["evidence_ids"]
    if not isinstance(answer, str) or not isinstance(ids, list) or any(
        not isinstance(item, str) for item in ids
    ):
        return {**empty, "state": "invalid_schema", "error": "invalid field types"}
    answer = answer.strip()
    expected_ids = [unit["id"] for unit in units]
    payload = {**empty, "direct_answer": answer, "evidence_ids": ids}
    if not answer:
        if ids:
            return {**payload, "state": "invalid_constraints", "error": "empty answer has IDs"}
        return {**payload, "state": "abstained", "error": None}
    if len(answer) > max_chars or "\n" in answer:
        return {**payload, "state": "invalid_constraints", "error": "answer exceeds format limit"}
    if ids != expected_ids:
        return {**payload, "state": "invalid_constraints", "error": "evidence IDs differ from supplied IDs"}
    evidence = "\n".join(unit["text"] for unit in units)
    answer_numbers = numeric_tokens(answer)
    unsupported_numbers = [token for token in answer_numbers if token not in evidence]
    payload["answer_numeric_tokens"] = answer_numbers
    payload["unsupported_numeric_tokens"] = unsupported_numbers
    if unsupported_numbers:
        return {
            **payload,
            "state": "invalid_numeric_claim",
            "error": f"answer numbers absent from evidence: {unsupported_numbers}",
        }
    if re.search(r"\[[1-9][0-9]*(?:\s*,\s*[1-9][0-9]*)*\]", answer):
        return {**payload, "state": "invalid_constraints", "error": "answer contains citation markers"}
    return {**payload, "state": "candidate", "error": None}


def parse_boolean_audit(raw, field):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    if not isinstance(value, dict) or set(value) != {field, "reason"}:
        return None, f"invalid {field} audit schema"
    if not isinstance(value[field], bool) or not isinstance(value["reason"], str):
        return None, f"invalid {field} audit field types"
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
        "v11_screen": args.v11_screen,
        "v11_screen_sha256": sha256_file(args.v11_screen),
        "v11_manual": args.v11_manual,
        "v11_manual_sha256": sha256_file(args.v11_manual),
        "prompt_file": args.prompt_file,
        "prompt_file_sha256": sha256_file(args.prompt_file),
        "direct_system_sha256": profile["direct_system_sha256"],
        "direct_user_sha256": profile["direct_user_sha256"],
        "support_system_sha256": profile["support_system_sha256"],
        "unsupported_system_sha256": profile["unsupported_system_sha256"],
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "optimizer_temperature": 0.0,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "source_field": "cleaned_text",
        "development_source": "v11_manual_true_positives",
    }


def screen_record(args, config, profile, line, record, v11, manual):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    if sha256_text(target) != v11["target_source_sha256"]:
        raise ValueError("v11 target hash differs from dataset")
    for unit in v11["selected_units"]:
        if target[unit["start"] : unit["end"]] != unit["text"]:
            raise ValueError("v11 selected unit offset differs from dataset")
    eligible = bool(v11["active"] and manual["state"] == "accept")
    base = {
        "status": "ok",
        "line": line,
        "query": query,
        "target_index": target_index,
        "target_rank": target_index + 1,
        "target_source_sha256": sha256_text(target),
        "config": config,
        "v11_classification": v11["classification"],
        "v11_manual_state": manual["state"],
        "eligible": eligible,
        "selected_units": v11["selected_units"] if eligible else [],
    }
    if not eligible:
        return {
            **base,
            "direct_system_prompt": None,
            "direct_prompt": None,
            "direct_prompt_sha256": None,
            "direct_raw_response": None,
            "direct_attempts": [],
            "direct_answer": "",
            "evidence_ids": [],
            "answer_numeric_tokens": [],
            "unsupported_numeric_tokens": [],
            "direct_state": "inherited_noop",
            "direct_error": None,
            "audit_prompt": None,
            "support_system_prompt": None,
            "support_raw_response": None,
            "support_attempts": [],
            "support": None,
            "support_error": None,
            "unsupported_system_prompt": None,
            "unsupported_raw_response": None,
            "unsupported_attempts": [],
            "unsupported_audit": None,
            "unsupported_error": None,
            "classification": "inherited_noop",
            "classification_error": None,
            "active": False,
        }

    units = v11["selected_units"]
    direct_prompt = render_direct_prompt(profile, query, units)
    direct_raw, direct_attempts = request_single(
        args, profile["direct_system"], direct_prompt, f"v13-direct:line-{line}:generate"
    )
    parsed = parse_direct_answer(direct_raw, units)
    classification = parsed["state"]
    classification_error = parsed["error"]
    audit_prompt = None
    support_raw = None
    support_attempts = []
    support = None
    support_error = None
    unsupported_raw = None
    unsupported_attempts = []
    unsupported = None
    unsupported_error = None
    if parsed["state"] == "candidate":
        audit_prompt = render_audit_prompt(query, units, parsed["direct_answer"])
        support_raw, support_attempts = request_single(
            args,
            profile["support_system"],
            audit_prompt,
            f"v13-direct:line-{line}:support",
        )
        support, support_error = parse_boolean_audit(support_raw, "supported")
        if support is None:
            classification = "invalid_support_audit"
            classification_error = support_error
        elif not support["supported"]:
            classification = "rejected_by_support_audit"
            classification_error = support["reason"]
        else:
            unsupported_raw, unsupported_attempts = request_single(
                args,
                profile["unsupported_system"],
                audit_prompt,
                f"v13-direct:line-{line}:unsupported",
            )
            unsupported, unsupported_error = parse_boolean_audit(
                unsupported_raw, "unsupported"
            )
            if unsupported is None:
                classification = "invalid_unsupported_audit"
                classification_error = unsupported_error
            elif unsupported["unsupported"]:
                classification = "rejected_by_unsupported_audit"
                classification_error = unsupported["reason"]
            else:
                classification = "active"
                classification_error = None
    return {
        **base,
        "direct_system_prompt": profile["direct_system"],
        "direct_prompt": direct_prompt,
        "direct_prompt_sha256": sha256_text(direct_prompt),
        "direct_raw_response": direct_raw,
        "direct_attempts": direct_attempts,
        **{f"direct_{key}" if key in {"state", "error"} else key: value for key, value in parsed.items()},
        "audit_prompt": audit_prompt,
        "support_system_prompt": profile["support_system"] if audit_prompt else None,
        "support_raw_response": support_raw,
        "support_attempts": support_attempts,
        "support": support,
        "support_error": support_error,
        "unsupported_system_prompt": profile["unsupported_system"] if unsupported_raw is not None else None,
        "unsupported_raw_response": unsupported_raw,
        "unsupported_attempts": unsupported_attempts,
        "unsupported_audit": unsupported,
        "unsupported_error": unsupported_error,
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
    active = [row for row in ok if row.get("active")]
    attempts = [
        attempt
        for row in ok
        for field in ("direct_attempts", "support_attempts", "unsupported_attempts")
        for attempt in row.get(field, [])
    ]
    lines = [
        "# Evolved Prompt v13 Grounded Direct-Answer Screen",
        "",
        f"- Development lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Completed: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Eligible v11 manual true positives: `{sum(row.get('eligible', False) for row in ok)}`",
        f"- Machine-active direct answers: `{len(active)}`",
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
            "## Generated Candidates",
            "",
            "| Line | Machine state | Direct answer | Query |",
            "|---:|---|---|---|",
        ]
    )
    for row in ok:
        if not row.get("eligible"):
            continue
        answer = row.get("direct_answer", "").replace("|", "&#124;").replace("\n", " ")
        query = row["query"].replace("|", "&#124;")
        lines.append(f"| {row['line']} | `{row['classification']}` | {answer} | {query} |")
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- API batches: `{len(attempts)}`",
            f"- Additional attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in ('direct_attempts', 'support_attempts', 'unsupported_attempts') if row.get(field))}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            "",
            "Answer evaluation remains blocked until independent reconstruction and manual support audit complete.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    dataset = load_dataset(args.dataset)
    v11_list = load_jsonl(args.v11_screen)
    manual_list = load_jsonl(args.v11_manual)
    v11 = {row["line"]: row for row in v11_list}
    manual = {row["line"]: row for row in manual_list}
    expected_lines = list(range(args.start_line, args.start_line + args.count))
    for name, source_list, source_map in (
        ("v11", v11_list, v11),
        ("manual", manual_list, manual),
    ):
        if not (
            len(source_list) == len(source_map) == args.count
            and sorted(source_map) == expected_lines
        ):
            raise ValueError(f"{name} artifact must match requested range")
    profile = load_prompt(args.prompt_file)
    config = config_for(args, profile)
    existing = load_jsonl(args.output_jsonl) if args.resume else []
    rows = {
        row["line"]: row
        for row in existing
        if row.get("status") == "ok" and row.get("config") == config
    }
    pending = [line for line in expected_lines if line not in rows]
    print(f"v13 direct screen: {len(rows)}/{args.count} reusable, {len(pending)} pending", flush=True)
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=min(args.workers, max(1, len(pending)))) as pool:
        futures = {
            pool.submit(
                screen_record,
                args,
                config,
                profile,
                line,
                dataset[line - 1],
                v11[line],
                manual[line],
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
