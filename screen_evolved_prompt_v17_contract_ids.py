#!/usr/bin/env python3
"""Screen v17 query contracts and compact exact-evidence ID selections."""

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
from screen_evolved_prompt_v11_ids import (
    build_units,
    numeric_tokens,
    render_units,
    write_jsonl,
)


MISMATCH_TYPES = {
    "topic_only",
    "subject",
    "relation",
    "medium",
    "time_scope",
    "location",
    "comparison",
    "negation",
    "requested_count",
    "requested_evidence",
    "incomplete_part",
    "unsupported_inference",
    "other",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v17.md")
    parser.add_argument("--start-line", type=int, default=201)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--contract-max-tokens", type=int, default=768)
    parser.add_argument("--selector-max-tokens", type=int, default=1536)
    parser.add_argument("--auditor-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--max-unit-chars", type=int, default=500)
    parser.add_argument("--max-ids", type=int, default=6)
    parser.add_argument("--max-bundle-chars", type=int, default=2400)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl",
        default="evolved_v17_contract_official_dev50_screen.jsonl",
    )
    parser.add_argument(
        "--output-md",
        default="EVOLVED_PROMPT_V17_CONTRACT_OFFICIAL_DEV50_SCREEN.md",
    )
    return parser.parse_args()


def load_prompt(path):
    markdown = Path(path).read_text(encoding="utf-8")
    headings = {
        "contract_system": "## Query Contract System Prompt",
        "contract_user": "## Query Contract User Prompt",
        "selector_system": "## Evidence Selector System Prompt",
        "selector_user": "## Evidence Selector User Prompt",
        "coverage_system": "## Coverage Auditor System Prompt",
        "relation_system": "## Relation Auditor System Prompt",
        "auditor_user": "## Auditor User Prompt",
    }
    profile = {
        key: fenced_text_after_heading(markdown, heading)
        for key, heading in headings.items()
    }
    required = {
        "contract_user": ("{query}",),
        "selector_user": ("{query}", "{contract}", "{units}"),
        "auditor_user": (
            "{query}",
            "{contract}",
            "{coverage}",
            "{selected_units}",
        ),
    }
    for key, placeholders in required.items():
        missing = [token for token in placeholders if token not in profile[key]]
        if missing:
            raise ValueError(f"{key} is missing placeholders: {missing}")
    profile["sha256"] = {key: sha256_text(value) for key, value in profile.items()}
    return profile


def render_template(template, **values):
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace("{" + key + "}", value)
    return rendered


def parse_contract(raw, query):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, "invalid_json", str(exc)
    if not isinstance(value, dict) or set(value) != {
        "request_kind",
        "requirements",
        "anchors",
    }:
        return None, "invalid_schema", "contract must contain exactly request_kind, requirements, and anchors"
    kind = value["request_kind"]
    requirements = value["requirements"]
    anchors = value["anchors"]
    if kind not in {"question", "topic_only"}:
        return None, "invalid_schema", "invalid request_kind"
    if not isinstance(requirements, list) or any(
        not isinstance(item, str) or not item.strip() or len(item) > 240
        for item in requirements
    ):
        return None, "invalid_schema", "requirements must be nonempty strings of at most 240 characters"
    if not isinstance(anchors, list) or any(
        not isinstance(item, str) or not item or item not in query for item in anchors
    ):
        return None, "invalid_anchor", "anchors must be exact nonempty query substrings"
    if len(set(requirements)) != len(requirements) or len(set(anchors)) != len(anchors):
        return None, "invalid_constraints", "requirements and anchors must be unique"
    if kind == "topic_only":
        if requirements or anchors:
            return None, "invalid_constraints", "topic_only requires empty requirements and anchors"
    elif not (1 <= len(requirements) <= 6 and 1 <= len(anchors) <= 8):
        return None, "invalid_constraints", "question requires 1-6 requirements and 1-8 anchors"
    contract = {
        "request_kind": kind,
        "requirements": [
            {"id": f"R{index}", "text": text}
            for index, text in enumerate(requirements, 1)
        ],
        "anchors": anchors,
    }
    return contract, None, None


def parse_selection(raw, contract, units, query, max_ids, max_bundle_chars):
    known = {unit["id"]: unit for unit in units}
    payload = {
        "selection_status": None,
        "coverage": [],
        "passage_ids": [],
        "selected_units": [],
        "numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
    }
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**payload, "state": "invalid_selector_json", "error": str(exc)}
    if not isinstance(value, dict) or set(value) != {"status", "coverage", "passage_ids"}:
        return {**payload, "state": "invalid_selector_schema", "error": "selector schema mismatch"}
    status = value["status"]
    coverage = value["coverage"]
    ids = value["passage_ids"]
    payload.update(selection_status=status, coverage=coverage, passage_ids=ids)
    if status not in {"answerable", "unanswerable"}:
        return {**payload, "state": "invalid_selector_schema", "error": "invalid selector status"}
    if not isinstance(coverage, list) or not isinstance(ids, list) or any(
        not isinstance(item, str) for item in ids
    ):
        return {**payload, "state": "invalid_selector_schema", "error": "coverage and passage_ids must be lists"}
    if status == "unanswerable":
        if coverage or ids:
            return {**payload, "state": "invalid_selector_constraints", "error": "unanswerable requires empty arrays"}
        return {**payload, "state": "abstained", "error": None}
    if contract["request_kind"] != "question":
        return {**payload, "state": "invalid_selector_constraints", "error": "topic-only contract cannot be answerable"}
    expected_requirements = [item["id"] for item in contract["requirements"]]
    parsed_coverage = []
    for item in coverage:
        if not isinstance(item, dict) or set(item) != {"requirement_id", "passage_ids"}:
            return {**payload, "state": "invalid_selector_schema", "error": "coverage item schema mismatch"}
        mapped = item["passage_ids"]
        if not isinstance(mapped, list) or not mapped or any(
            not isinstance(source_id, str) or source_id not in known for source_id in mapped
        ) or len(set(mapped)) != len(mapped):
            return {**payload, "state": "invalid_selector_constraints", "error": "coverage IDs must be nonempty, unique, and known"}
        parsed_coverage.append(item)
    if [item["requirement_id"] for item in parsed_coverage] != expected_requirements:
        return {**payload, "state": "invalid_selector_constraints", "error": "coverage must map every requirement exactly once in order"}
    if not (1 <= len(ids) <= max_ids) or len(set(ids)) != len(ids) or any(
        item not in known for item in ids
    ):
        return {**payload, "state": "invalid_selector_constraints", "error": f"passage_ids must contain 1-{max_ids} unique known IDs"}
    mapped_union = {
        source_id for item in parsed_coverage for source_id in item["passage_ids"]
    }
    ordered_union = [unit["id"] for unit in units if unit["id"] in mapped_union]
    if ids != ordered_union:
        return {**payload, "state": "invalid_selector_constraints", "error": "passage_ids must be the mapped union in source order"}
    selected = [known[item] for item in ids]
    payload["selected_units"] = selected
    if sum(unit["chars"] for unit in selected) > max_bundle_chars:
        return {**payload, "state": "invalid_selector_constraints", "error": "selected text exceeds bundle cap"}
    selected_text = "\n".join(unit["text"] for unit in selected)
    missing = [token for token in payload["numeric_tokens"] if token not in selected_text]
    payload["missing_numeric_tokens"] = missing
    if missing:
        return {**payload, "state": "invalid_numeric_qualifier", "error": f"missing query numeric tokens: {missing}"}
    return {**payload, "state": "candidate", "error": None}


def parse_audit(raw, requirement_ids, selected_ids):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    keys = {
        "contract_valid",
        "all_requirements_supported",
        "failed_requirement_ids",
        "mismatch_types",
        "reason",
    }
    if not isinstance(value, dict) or set(value) != keys:
        return None, "invalid auditor schema"
    if (
        not isinstance(value["contract_valid"], bool)
        or not isinstance(value["all_requirements_supported"], bool)
        or not isinstance(value["reason"], str)
        or not value["reason"].strip()
    ):
        return None, "invalid auditor scalar types"
    failed = value["failed_requirement_ids"]
    mismatches = value["mismatch_types"]
    if (
        not isinstance(failed, list)
        or any(item not in requirement_ids for item in failed)
        or len(set(failed)) != len(failed)
    ):
        return None, "invalid failed_requirement_ids"
    if (
        not isinstance(mismatches, list)
        or any(item not in MISMATCH_TYPES for item in mismatches)
        or len(set(mismatches)) != len(mismatches)
    ):
        return None, "invalid mismatch_types"
    passed = value["contract_valid"] and value["all_requirements_supported"]
    if passed != (not failed and not mismatches):
        return None, "auditor booleans disagree with failure arrays"
    return value, None


def contract_json(contract):
    return json.dumps(contract, ensure_ascii=False, separators=(",", ":"))


def coverage_json(coverage):
    return json.dumps(coverage, ensure_ascii=False, separators=(",", ":"))


def render_selected_units(selected):
    return "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in selected)


def request_single(args, system, prompt, max_tokens, purpose):
    outputs, attempts = request_chat(
        args,
        [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        0.0,
        max_tokens,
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
        "prompt_sha256": profile["sha256"],
        "base_url": args.base_url,
        "model": args.model,
        "start_line": args.start_line,
        "count": args.count,
        "temperature": 0.0,
        "contract_max_tokens": args.contract_max_tokens,
        "selector_max_tokens": args.selector_max_tokens,
        "auditor_max_tokens": args.auditor_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_ids": args.max_ids,
        "max_bundle_chars": args.max_bundle_chars,
        "source_field": "cleaned_text",
        "selection": "fresh_official_contiguous",
    }


def screen_record(args, config, profile, line, record):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    if not target:
        raise ValueError("empty target source")
    units = build_units(target, args.max_unit_chars)

    contract_prompt = render_template(profile["contract_user"], query=query)
    contract_raw, contract_attempts = request_single(
        args,
        profile["contract_system"],
        contract_prompt,
        args.contract_max_tokens,
        f"v17:line-{line}:contract",
    )
    contract, contract_state, contract_error = parse_contract(contract_raw, query)

    selector_prompt = None
    selector_raw = None
    selector_attempts = []
    selection = {
        "selection_status": None,
        "coverage": [],
        "passage_ids": [],
        "selected_units": [],
        "numeric_tokens": numeric_tokens(query),
        "missing_numeric_tokens": [],
        "state": None,
        "error": None,
    }
    coverage_prompt = None
    coverage_raw = None
    coverage_attempts = []
    coverage_audit = None
    coverage_error = None
    relation_prompt = None
    relation_raw = None
    relation_attempts = []
    relation_audit = None
    relation_error = None

    if contract is None:
        classification = contract_state
        classification_error = contract_error
    elif contract["request_kind"] == "topic_only":
        classification = "abstained_topic"
        classification_error = None
    else:
        selector_prompt = render_template(
            profile["selector_user"],
            query=query,
            contract=contract_json(contract),
            units=render_units(units),
        )
        selector_raw, selector_attempts = request_single(
            args,
            profile["selector_system"],
            selector_prompt,
            args.selector_max_tokens,
            f"v17:line-{line}:select",
        )
        selection = parse_selection(
            selector_raw,
            contract,
            units,
            query,
            args.max_ids,
            args.max_bundle_chars,
        )
        classification = selection["state"]
        classification_error = selection["error"]
        if selection["state"] == "candidate":
            audit_values = {
                "query": query,
                "contract": contract_json(contract),
                "coverage": coverage_json(selection["coverage"]),
                "selected_units": render_selected_units(selection["selected_units"]),
            }
            coverage_prompt = render_template(profile["auditor_user"], **audit_values)
            coverage_raw, coverage_attempts = request_single(
                args,
                profile["coverage_system"],
                coverage_prompt,
                args.auditor_max_tokens,
                f"v17:line-{line}:coverage-audit",
            )
            requirement_ids = {item["id"] for item in contract["requirements"]}
            coverage_audit, coverage_error = parse_audit(
                coverage_raw, requirement_ids, set(selection["passage_ids"])
            )
            if coverage_audit is None:
                classification = "invalid_coverage_auditor"
                classification_error = coverage_error
            elif not (
                coverage_audit["contract_valid"]
                and coverage_audit["all_requirements_supported"]
            ):
                classification = "rejected_by_coverage_auditor"
                classification_error = coverage_audit["reason"]
            else:
                relation_prompt = coverage_prompt
                relation_raw, relation_attempts = request_single(
                    args,
                    profile["relation_system"],
                    relation_prompt,
                    args.auditor_max_tokens,
                    f"v17:line-{line}:relation-audit",
                )
                relation_audit, relation_error = parse_audit(
                    relation_raw, requirement_ids, set(selection["passage_ids"])
                )
                if relation_audit is None:
                    classification = "invalid_relation_auditor"
                    classification_error = relation_error
                elif not (
                    relation_audit["contract_valid"]
                    and relation_audit["all_requirements_supported"]
                ):
                    classification = "rejected_by_relation_auditor"
                    classification_error = relation_audit["reason"]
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
        "contract_system_prompt": profile["contract_system"],
        "contract_prompt": contract_prompt,
        "contract_prompt_sha256": sha256_text(contract_prompt),
        "contract_raw_response": contract_raw,
        "contract_attempts": contract_attempts,
        "contract": contract,
        "contract_state": contract_state,
        "contract_error": contract_error,
        "selector_system_prompt": profile["selector_system"] if selector_prompt else None,
        "selector_prompt": selector_prompt,
        "selector_prompt_sha256": sha256_text(selector_prompt) if selector_prompt else None,
        "selector_raw_response": selector_raw,
        "selector_attempts": selector_attempts,
        **selection,
        "selected_chars": sum(unit["chars"] for unit in selection["selected_units"]),
        "coverage_system_prompt": profile["coverage_system"] if coverage_prompt else None,
        "coverage_prompt": coverage_prompt,
        "coverage_raw_response": coverage_raw,
        "coverage_attempts": coverage_attempts,
        "coverage_audit": coverage_audit,
        "coverage_error": coverage_error,
        "relation_system_prompt": profile["relation_system"] if relation_prompt else None,
        "relation_prompt": relation_prompt,
        "relation_raw_response": relation_raw,
        "relation_attempts": relation_attempts,
        "relation_audit": relation_audit,
        "relation_error": relation_error,
        "classification": classification,
        "classification_error": classification_error,
        "active": classification == "active",
    }


def render_report(args, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    states = Counter(row.get("classification") for row in ok)
    active = [row for row in ok if row.get("active")]
    attempts = [
        attempt
        for row in ok
        for field in (
            "contract_attempts",
            "selector_attempts",
            "coverage_attempts",
            "relation_attempts",
        )
        for attempt in row.get(field, [])
    ]
    lines = [
        "# Evolved Prompt v17 Query-Contract Development Screen",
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
    lines.extend(
        [
            "",
            "## Active Candidates",
            "",
            "| Line | Requirements | IDs | Chars | Query |",
            "|---:|---:|---|---:|---|",
        ]
    )
    for row in active:
        query = row["query"].replace("|", "&#124;")
        lines.append(
            f"| {row['line']} | {len(row['contract']['requirements'])} | "
            f"`{', '.join(row['passage_ids'])}` | {row['selected_chars']} | {query} |"
        )
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- Successful API batches: `{sum(attempt.get('status_code') == 200 for attempt in attempts)}`",
            f"- Additional attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in ('contract_attempts', 'selector_attempts', 'coverage_attempts', 'relation_attempts') if row.get(field))}`",
            f"- Length finishes: `{sum(reason == 'length' for attempt in attempts for reason in attempt.get('finish_reasons', []))}`",
            "",
            f"Answer evaluation remains blocked until independent reconstruction and a complete manual audit of all {args.count} rows pass the frozen gate.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    if min(
        args.workers,
        args.count,
        args.max_unit_chars,
        args.max_ids,
        args.max_bundle_chars,
    ) < 1:
        raise SystemExit("worker, count, unit, ID, and bundle limits must be positive")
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
        f"v17 contract screen: {len(rows)}/{args.count} reusable, {len(pending)} pending",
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
