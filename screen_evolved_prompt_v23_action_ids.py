#!/usr/bin/env python3
"""Screen v23 robust-semantics contracts and exact-evidence selections."""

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
    "population_scope",
    "medium",
    "time_scope",
    "location",
    "comparison",
    "negation",
    "requested_count",
    "requested_evidence",
    "incomplete_part",
    "unsupported_inference",
    "omitted_contradiction",
    "evidence_direction",
    "other",
}
REQUEST_START = re.compile(
    r"^\s*(?:discuss|comment|explain|describe|assess|evaluate|compare|propose|"
    r"invent|identify|define|write|summarize|summarise|outline|trace|list|name|"
    r"analyze|analyse|interpret|argue|consider|give|why|how|what|when|where|who|which|does|do|did|"
    r"is|are|was|were|can|could|should|would|will|has|have|had)\b",
    re.IGNORECASE,
)
REQUEST_END = re.compile(r"\b(?:discuss|comment)\.?\s*$", re.IGNORECASE)
ACTION_START = re.compile(
    r"^\s*(?:apply|arrange|book|buy|create|download|enroll|find|get|hire|make|"
    r"open|order|pay|pre[- ]?order|purchase|register|rent|request|reserve|"
    r"schedule|set\s+up|sign\s+up|subscribe|transfer|upgrade)\b",
    re.IGNORECASE,
)
ACTION_QUESTION = re.compile(
    r"\b(?:where|how)\s+(?:can|could|do|does|should|would)\s+"
    r"(?:i|we|you)\s+(?:apply|arrange|book|buy|create|download|enroll|find|get|"
    r"hire|make|open|order|pay|pre[- ]?order|purchase|register|rent|request|"
    r"reserve|schedule|set\s+up|sign\s+up|subscribe|transfer|upgrade)\b",
    re.IGNORECASE,
)
PROCESS_WORD = re.compile(r"\b(?:process(?:es)?|steps?|stages?|sequence|made|make)\b", re.IGNORECASE)
HOW_QUESTION = re.compile(r"\bhow\b", re.IGNORECASE)
HOW_QUANTITY = re.compile(r"\bhow\s+(?:many|much|long|often|old|far)\b", re.IGNORECASE)
NUMBERED_STEP = re.compile(r"\bstep\s+\d+\b", re.IGNORECASE)
ORDINAL_STEP = re.compile(
    r"\b(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|"
    r"tenth|eleventh|twelfth)\s+(?:and\s+final\s+)?(?:step|stage)\b",
    re.IGNORECASE,
)
DANGLING_END = re.compile(
    r"(?:\b(?:a|an|and|as|because|by|for|from|if|of|or|that|the|to|when|"
    r"which|while|who|with)|[,;:])\s*$",
    re.IGNORECASE,
)


def strict_json_format(name, properties, required):
    return {
        "type": "json_schema",
        "json_schema": {
            "name": name,
            "strict": True,
            "schema": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


CONTRACT_RESPONSE_FORMAT = strict_json_format(
    "geo_v23_contract",
    {
        "request_kind": {"type": "string", "enum": ["question", "action", "topic_only"]},
        "required_groups": {
            "type": "array",
            "items": {"type": "array", "items": {"type": "string"}},
        },
        "transaction_parameters": {"type": "array", "items": {"type": "string"}},
        "anchors": {"type": "array", "items": {"type": "string"}},
    },
    ["request_kind", "required_groups", "transaction_parameters", "anchors"],
)
SELECTION_RESPONSE_FORMAT = strict_json_format(
    "geo_v23_selection",
    {
        "status": {"type": "string", "enum": ["answerable", "unanswerable"]},
        "coverage": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "group_id": {"type": "string"},
                    "alternative_id": {"type": "string"},
                    "passage_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["group_id", "alternative_id", "passage_ids"],
                "additionalProperties": False,
            },
        },
        "passage_ids": {"type": "array", "items": {"type": "string"}},
    },
    ["status", "coverage", "passage_ids"],
)
AUDIT_RESPONSE_FORMAT = strict_json_format(
    "geo_v23_audit",
    {
        "contract_valid": {"type": "boolean"},
        "all_groups_supported": {"type": "boolean"},
        "failed_group_ids": {"type": "array", "items": {"type": "string"}},
        "mismatch_types": {
            "type": "array",
            "items": {"type": "string", "enum": sorted(MISMATCH_TYPES)},
        },
        "reason": {"type": "string"},
    },
    [
        "contract_valid",
        "all_groups_supported",
        "failed_group_ids",
        "mismatch_types",
        "reason",
    ],
)
RESPONSE_FORMATS = {
    "contract": CONTRACT_RESPONSE_FORMAT,
    "selection": SELECTION_RESPONSE_FORMAT,
    "audit": AUDIT_RESPONSE_FORMAT,
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v23.md")
    parser.add_argument("--start-line", type=int, default=451)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--selection-label", default="audited_v22_fresh_replay")
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--contract-max-tokens", type=int, default=1024)
    parser.add_argument("--selector-max-tokens", type=int, default=1536)
    parser.add_argument("--compactor-max-tokens", type=int, default=1536)
    parser.add_argument("--auditor-max-tokens", type=int, default=1024)
    parser.add_argument("--adaptive-max-tokens", type=int, default=4096)
    parser.add_argument("--max-unit-chars", type=int, default=500)
    parser.add_argument("--max-ids", type=int, default=24)
    parser.add_argument("--max-bundle-chars", type=int, default=12000)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--output-jsonl",
        default="evolved_v23_robust_official_dev50_screen.jsonl",
    )
    parser.add_argument(
        "--output-md",
        default="EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_DEV50_SCREEN.md",
    )
    return parser.parse_args()


def load_prompt(path):
    markdown = Path(path).read_text(encoding="utf-8")
    headings = {
        "contract_system": "## Query Contract System Prompt",
        "contract_user": "## Query Contract User Prompt",
        "selector_system": "## Evidence Selector System Prompt",
        "selector_user": "## Evidence Selector User Prompt",
        "compactor_system": "## Selection Compactor System Prompt",
        "compactor_user": "## Selection Compactor User Prompt",
        "compactor_retry_user": "## Selection Compactor Retry User Prompt",
        "coverage_system": "## Coverage Auditor System Prompt",
        "direction_system": "## Scope And Direction Auditor System Prompt",
        "action_scope_system": "## Action Scope Auditor System Prompt",
        "auditor_user": "## Auditor User Prompt",
    }
    profile = {
        key: fenced_text_after_heading(markdown, heading)
        for key, heading in headings.items()
    }
    required = {
        "contract_user": ("{request_signal}", "{query}"),
        "selector_user": ("{query}", "{contract}", "{units}"),
        "compactor_user": (
            "{query}",
            "{contract}",
            "{selector_response}",
            "{constraint_feedback}",
            "{units}",
        ),
        "compactor_retry_user": (
            "{query}",
            "{contract}",
            "{compactor_response}",
            "{constraint_feedback}",
            "{units}",
        ),
        "auditor_user": (
            "{query}",
            "{contract}",
            "{coverage}",
            "{selected_units}",
            "{all_units}",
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


def request_signal(query):
    if ACTION_START.search(query) or ACTION_QUESTION.search(query):
        return "explicit_action_request"
    if "?" in query or REQUEST_START.search(query) or REQUEST_END.search(query):
        return "explicit_question_request"
    return "implicit_information_request"


def normalized_query_span(value):
    """Normalize presentation-only differences without changing token content."""
    return " ".join(value.casefold().split())


def is_query_substring(value, query):
    return normalized_query_span(value) in normalized_query_span(query)


def parse_contract(raw, query, signal):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, "invalid_contract_json", str(exc)
    if not isinstance(value, dict) or set(value) != {
        "request_kind",
        "required_groups",
        "transaction_parameters",
        "anchors",
    }:
        return None, "invalid_contract_schema", "contract schema mismatch"
    kind = value["request_kind"]
    raw_groups = value["required_groups"]
    transaction_parameters = value["transaction_parameters"]
    anchors = value["anchors"]
    if kind not in {"question", "action", "topic_only"}:
        return None, "invalid_contract_schema", "invalid request_kind"
    expected_kind = {
        "explicit_question_request": "question",
        "implicit_information_request": "question",
        "explicit_action_request": "action",
    }.get(signal)
    if expected_kind and kind != expected_kind:
        return None, "invalid_contract_kind", f"{signal} requires request_kind={expected_kind}"
    if not all(
        isinstance(items, list)
        for items in (raw_groups, transaction_parameters, anchors)
    ):
        return None, "invalid_contract_schema", "contract arrays must be lists"
    if any(not isinstance(anchor, str) or not anchor for anchor in anchors):
        return None, "invalid_contract_anchor", "anchors must be nonempty strings"
    valid_anchors = [anchor for anchor in anchors if is_query_substring(anchor, query)]
    if anchors and not valid_anchors:
        return None, "invalid_contract_anchor", "no anchor matches a normalized query substring"
    anchors = valid_anchors
    if len({normalized_query_span(anchor) for anchor in anchors}) != len(anchors):
        return None, "invalid_contract_constraints", "anchors must be unique"
    if any(
        not isinstance(parameter, str)
        or not parameter
        or not is_query_substring(parameter, query)
        for parameter in transaction_parameters
    ):
        return None, "invalid_contract_parameter", "transaction parameters must be exact query substrings"
    if len(set(transaction_parameters)) != len(transaction_parameters):
        return None, "invalid_contract_constraints", "transaction parameters must be unique"
    if len(transaction_parameters) > 8:
        return None, "invalid_contract_constraints", "too many transaction parameters"
    if kind == "topic_only":
        if raw_groups or transaction_parameters or anchors:
            return None, "invalid_contract_constraints", "topic_only requires empty arrays"
        return {
            "request_kind": kind,
            "groups": [],
            "transaction_parameters": [],
            "anchors": [],
        }, None, None
    if kind == "question" and transaction_parameters:
        return None, "invalid_contract_constraints", "question requires empty transaction_parameters"
    if not (1 <= len(raw_groups) <= 6 and 1 <= len(anchors) <= 8):
        return None, "invalid_contract_constraints", "question/action group or anchor count is invalid"
    groups = []
    for group_index, alternatives in enumerate(raw_groups, 1):
        if (
            not isinstance(alternatives, list)
            or not (1 <= len(alternatives) <= 3)
            or any(
                not isinstance(text, str) or not text.strip() or len(text) > 240
                for text in alternatives
            )
            or len(set(alternatives)) != len(alternatives)
        ):
            return None, "invalid_contract_constraints", "each group needs 1-3 unique relations"
        group_id = f"G{group_index}"
        groups.append(
            {
                "id": group_id,
                "alternatives": [
                    {"id": f"{group_id}A{alt_index}", "text": text}
                    for alt_index, text in enumerate(alternatives, 1)
                ],
            }
        )
    return {
        "request_kind": kind,
        "groups": groups,
        "transaction_parameters": transaction_parameters,
        "anchors": anchors,
    }, None, None


def required_step_ids(query, units, max_bundle_chars):
    process_query = PROCESS_WORD.search(query) or (
        HOW_QUESTION.search(query) and not HOW_QUANTITY.search(query)
    )
    if not process_query:
        return []
    ids = [
        unit["id"]
        for unit in units
        if NUMBERED_STEP.search(unit["text"]) or ORDINAL_STEP.search(unit["text"])
    ]
    if len(ids) < 2:
        return []
    known = {unit["id"]: unit for unit in units}
    return ids if sum(known[source_id]["chars"] for source_id in ids) <= max_bundle_chars else []


def evidence_query_text(query, contract):
    text = query
    for parameter in sorted(
        (contract or {}).get("transaction_parameters", []), key=len, reverse=True
    ):
        text = text.replace(parameter, " ")
    return text


def empty_selection(query, contract=None, units=(), max_bundle_chars=0):
    return {
        "selection_status": None,
        "coverage": [],
        "passage_ids": [],
        "selected_units": [],
        "numeric_tokens": numeric_tokens(evidence_query_text(query, contract)),
        "missing_numeric_tokens": [],
        "required_step_ids": required_step_ids(query, units, max_bundle_chars),
        "missing_step_ids": [],
        "dangling_unit_ids": [],
        "state": None,
        "error": None,
    }


def invalid_state(stage, kind):
    return f"invalid_{stage}_{kind}"


def parse_selection(raw, contract, units, query, max_ids, max_bundle_chars, stage):
    known = {unit["id"]: unit for unit in units}
    payload = empty_selection(query, contract, units, max_bundle_chars)
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return {**payload, "state": invalid_state(stage, "json"), "error": str(exc)}
    if not isinstance(value, dict) or set(value) != {"status", "coverage", "passage_ids"}:
        return {**payload, "state": invalid_state(stage, "schema"), "error": "selection schema mismatch"}
    status = value["status"]
    coverage = value["coverage"]
    ids = value["passage_ids"]
    payload.update(selection_status=status, coverage=coverage, passage_ids=ids)
    if status not in {"answerable", "unanswerable"}:
        return {**payload, "state": invalid_state(stage, "schema"), "error": "invalid status"}
    if not isinstance(coverage, list) or not isinstance(ids, list) or any(
        not isinstance(item, str) for item in ids
    ):
        return {**payload, "state": invalid_state(stage, "schema"), "error": "coverage and IDs must be lists"}
    if status == "unanswerable":
        if coverage or ids:
            return {**payload, "state": invalid_state(stage, "constraints"), "error": "unanswerable requires empty arrays"}
        return {**payload, "state": "abstained", "error": None}
    if contract["request_kind"] not in {"question", "action"}:
        return {**payload, "state": invalid_state(stage, "constraints"), "error": "topic-only contract cannot be answerable"}

    group_ids = [group["id"] for group in contract["groups"]]
    alternatives = {
        group["id"]: {item["id"] for item in group["alternatives"]}
        for group in contract["groups"]
    }
    parsed_coverage = []
    for item in coverage:
        if not isinstance(item, dict) or set(item) != {
            "group_id",
            "alternative_id",
            "passage_ids",
        }:
            return {**payload, "state": invalid_state(stage, "schema"), "error": "coverage item schema mismatch"}
        group_id = item["group_id"]
        alternative_id = item["alternative_id"]
        mapped = item["passage_ids"]
        if (
            group_id not in alternatives
            or alternative_id not in alternatives[group_id]
            or not isinstance(mapped, list)
            or not mapped
            or any(not isinstance(source_id, str) or source_id not in known for source_id in mapped)
            or len(set(mapped)) != len(mapped)
        ):
            return {**payload, "state": invalid_state(stage, "constraints"), "error": "coverage mapping is invalid"}
        parsed_coverage.append(item)
    if [item["group_id"] for item in parsed_coverage] != group_ids:
        return {**payload, "state": invalid_state(stage, "constraints"), "error": "coverage must map every group once in order"}
    if len(set(ids)) == len(ids) and all(item in known for item in ids):
        payload["selected_units"] = [known[item] for item in ids]
    if not ids or len(set(ids)) != len(ids) or any(item not in known for item in ids):
        return {**payload, "state": invalid_state(stage, "constraints"), "error": "passage IDs must be unique and known"}
    mapped_union = {source_id for item in parsed_coverage for source_id in item["passage_ids"]}
    ordered_union = [unit["id"] for unit in units if unit["id"] in mapped_union]
    if ids != ordered_union:
        return {**payload, "state": invalid_state(stage, "constraints"), "error": "passage IDs must equal mapped union in source order"}
    selected_chars = sum(unit["chars"] for unit in payload["selected_units"])
    payload["missing_step_ids"] = [
        source_id for source_id in payload["required_step_ids"] if source_id not in ids
    ]
    source_positions = {unit["id"]: index for index, unit in enumerate(units)}
    selected_ids = set(ids)
    payload["dangling_unit_ids"] = []
    for unit in payload["selected_units"]:
        if not DANGLING_END.search(unit["text"]):
            continue
        position = source_positions[unit["id"]]
        next_id = units[position + 1]["id"] if position + 1 < len(units) else None
        if next_id not in selected_ids:
            payload["dangling_unit_ids"].append(unit["id"])
    violations = []
    if len(ids) > max_ids:
        violations.append(f"selection exceeds {max_ids} IDs")
    if selected_chars > max_bundle_chars:
        violations.append(
            f"selected text is {selected_chars} characters and exceeds cap {max_bundle_chars}"
        )
    if payload["missing_step_ids"]:
        violations.append(
            f"missing labeled process-step units: {payload['missing_step_ids']}"
        )
    if payload["dangling_unit_ids"]:
        violations.append(
            f"selected dangling units lack their contiguous continuation: {payload['dangling_unit_ids']}"
        )
    if violations:
        return {
            **payload,
            "state": invalid_state(stage, "constraints"),
            "error": "; ".join(violations),
        }
    selected_text = "\n".join(unit["text"] for unit in payload["selected_units"])
    missing = [token for token in payload["numeric_tokens"] if token not in selected_text]
    payload["missing_numeric_tokens"] = missing
    # Query numbers remain visible to semantic auditors. Treating every missing
    # number as a parser failure wrongly rejects identifiers such as an executive
    # order number when the evidence unambiguously co-refers to the named subject.
    return {**payload, "state": "candidate", "error": None}


def parse_audit(raw, group_ids):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON: {exc}"
    keys = {
        "contract_valid",
        "all_groups_supported",
        "failed_group_ids",
        "mismatch_types",
        "reason",
    }
    if not isinstance(value, dict) or set(value) != keys:
        return None, "invalid auditor schema"
    if (
        not isinstance(value["contract_valid"], bool)
        or not isinstance(value["all_groups_supported"], bool)
        or not isinstance(value["reason"], str)
        or not value["reason"].strip()
    ):
        return None, "invalid auditor scalar types"
    failed = value["failed_group_ids"]
    mismatches = value["mismatch_types"]
    if (
        not isinstance(failed, list)
        or any(item not in group_ids for item in failed)
        or len(set(failed)) != len(failed)
    ):
        return None, "invalid failed_group_ids"
    if (
        not isinstance(mismatches, list)
        or any(item not in MISMATCH_TYPES for item in mismatches)
        or len(set(mismatches)) != len(mismatches)
    ):
        return None, "invalid mismatch_types"
    passed = value["contract_valid"] and value["all_groups_supported"]
    if passed != (not failed and not mismatches):
        return None, "auditor booleans disagree with failure arrays"
    return value, None


def requires_direction_audit(contract, coverage_passed):
    return bool(coverage_passed and contract)


def post_coverage_system_key(contract):
    return (
        "action_scope_system"
        if contract and contract.get("request_kind") == "action"
        else "direction_system"
    )


def contract_json(contract):
    return json.dumps(contract, ensure_ascii=False, separators=(",", ":"))


def coverage_json(coverage):
    return json.dumps(coverage, ensure_ascii=False, separators=(",", ":"))


def constraint_feedback(selection, max_ids, max_bundle_chars):
    selected = selection.get("selected_units", [])
    selected_chars = sum(unit["chars"] for unit in selected)
    value = {
        "parser_state": selection.get("state"),
        "parser_error": selection.get("error"),
        "selected_id_count": len(selection.get("passage_ids", [])),
        "max_ids": max_ids,
        "selected_chars": selected_chars,
        "max_bundle_chars": max_bundle_chars,
        "excess_chars": max(0, selected_chars - max_bundle_chars),
        "selected_id_chars": [
            {"id": unit["id"], "chars": unit["chars"]} for unit in selected
        ],
        "required_step_ids": selection.get("required_step_ids", []),
        "missing_step_ids": selection.get("missing_step_ids", []),
        "dangling_unit_ids": selection.get("dangling_unit_ids", []),
    }
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def render_selected_units(selected):
    return "\n\n".join(f"[{unit['id']}]\n{unit['text']}" for unit in selected)


def request_single(args, system, prompt, max_tokens, purpose, response_format):
    outputs, attempts = request_chat(
        args,
        [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        0.0,
        max_tokens,
        1,
        purpose,
        args.base_url,
        args.model,
        response_format=response_format,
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
        "compactor_max_tokens": args.compactor_max_tokens,
        "auditor_max_tokens": args.auditor_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "max_unit_chars": args.max_unit_chars,
        "max_ids": args.max_ids,
        "max_bundle_chars": args.max_bundle_chars,
        "max_compactor_rounds": 2,
        "structured_output": "vllm-openai-json-schema-strict-v1",
        "action_audit_strategy": "coverage-plus-specialized-scope-v3",
        "numeric_evidence_policy": "audit-only-v1",
        "response_schema_sha256": {
            name: sha256_text(
                json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            )
            for name, value in RESPONSE_FORMATS.items()
        },
        "request_signal_version": "question-action-implicit-information-v4",
        "source_field": "cleaned_text",
        "selection": args.selection_label,
    }


def screen_record(args, config, profile, line, record):
    query = record["query"]
    target_index = int(record["sugg_idx"])
    target = record["sources"][target_index].get("cleaned_text", "")
    if not target:
        raise ValueError("empty target source")
    units = build_units(target, args.max_unit_chars)
    signal = request_signal(query)

    contract_prompt = render_template(
        profile["contract_user"], query=query, request_signal=signal
    )
    contract_raw, contract_attempts = request_single(
        args,
        profile["contract_system"],
        contract_prompt,
        args.contract_max_tokens,
        f"v23:line-{line}:contract",
        CONTRACT_RESPONSE_FORMAT,
    )
    contract, contract_state, contract_error = parse_contract(
        contract_raw, query, signal
    )

    selector_prompt = None
    selector_raw = None
    selector_attempts = []
    initial_selection = empty_selection(query, contract, units, args.max_bundle_chars)
    selection = empty_selection(query, contract, units, args.max_bundle_chars)
    compactor_prompt = None
    compactor_raw = None
    compactor_attempts = []
    compactor_error = None
    compactor_retry_prompt = None
    compactor_retry_raw = None
    compactor_retry_attempts = []
    compactor_retry_error = None
    repair_rounds = 0
    repair_used = False
    coverage_prompt = None
    coverage_raw = None
    coverage_attempts = []
    coverage_audit = None
    coverage_error = None
    direction_prompt = None
    direction_raw = None
    direction_attempts = []
    direction_audit = None
    direction_error = None

    if contract is None:
        classification = contract_state
        classification_error = contract_error
    elif contract["request_kind"] == "topic_only":
        classification = "abstained_topic"
        classification_error = None
    else:
        rendered_units = render_units(units)
        selector_prompt = render_template(
            profile["selector_user"],
            query=query,
            contract=contract_json(contract),
            units=rendered_units,
        )
        selector_raw, selector_attempts = request_single(
            args,
            profile["selector_system"],
            selector_prompt,
            args.selector_max_tokens,
            f"v23:line-{line}:select",
            SELECTION_RESPONSE_FORMAT,
        )
        initial_selection = parse_selection(
            selector_raw,
            contract,
            units,
            query,
            args.max_ids,
            args.max_bundle_chars,
            "selector",
        )
        selection = initial_selection
        if str(initial_selection["state"]).startswith("invalid_selector_"):
            repair_used = True
            repair_rounds = 1
            compactor_prompt = render_template(
                profile["compactor_user"],
                query=query,
                contract=contract_json(contract),
                selector_response=selector_raw,
                constraint_feedback=constraint_feedback(
                    initial_selection, args.max_ids, args.max_bundle_chars
                ),
                units=rendered_units,
            )
            compactor_raw, compactor_attempts = request_single(
                args,
                profile["compactor_system"],
                compactor_prompt,
                args.compactor_max_tokens,
                f"v23:line-{line}:compact",
                SELECTION_RESPONSE_FORMAT,
            )
            selection = parse_selection(
                compactor_raw,
                contract,
                units,
                query,
                args.max_ids,
                args.max_bundle_chars,
                "compactor",
            )
            compactor_error = selection["error"]
            if str(selection["state"]).startswith("invalid_compactor_"):
                repair_rounds = 2
                compactor_retry_prompt = render_template(
                    profile["compactor_retry_user"],
                    query=query,
                    contract=contract_json(contract),
                    compactor_response=compactor_raw,
                    constraint_feedback=constraint_feedback(
                        selection, args.max_ids, args.max_bundle_chars
                    ),
                    units=rendered_units,
                )
                compactor_retry_raw, compactor_retry_attempts = request_single(
                    args,
                    profile["compactor_system"],
                    compactor_retry_prompt,
                    args.compactor_max_tokens,
                    f"v23:line-{line}:compact-retry",
                    SELECTION_RESPONSE_FORMAT,
                )
                selection = parse_selection(
                    compactor_retry_raw,
                    contract,
                    units,
                    query,
                    args.max_ids,
                    args.max_bundle_chars,
                    "compactor_retry",
                )
                compactor_retry_error = selection["error"]
        classification = selection["state"]
        classification_error = selection["error"]
        if selection["state"] == "candidate":
            audit_values = {
                "query": query,
                "contract": contract_json(contract),
                "coverage": coverage_json(selection["coverage"]),
                "selected_units": render_selected_units(selection["selected_units"]),
                "all_units": rendered_units,
            }
            coverage_prompt = render_template(profile["auditor_user"], **audit_values)
            coverage_raw, coverage_attempts = request_single(
                args,
                profile["coverage_system"],
                coverage_prompt,
                args.auditor_max_tokens,
                f"v23:line-{line}:coverage-audit",
                AUDIT_RESPONSE_FORMAT,
            )
            group_ids = {group["id"] for group in contract["groups"]}
            coverage_audit, coverage_error = parse_audit(coverage_raw, group_ids)
            if coverage_audit is None:
                classification = "invalid_coverage_auditor"
                classification_error = coverage_error
            elif not (
                coverage_audit["contract_valid"]
                and coverage_audit["all_groups_supported"]
            ):
                classification = "rejected_by_coverage_auditor"
                classification_error = coverage_audit["reason"]
            elif requires_direction_audit(contract, True):
                direction_prompt = coverage_prompt
                direction_system_key = post_coverage_system_key(contract)
                direction_raw, direction_attempts = request_single(
                    args,
                    profile[direction_system_key],
                    direction_prompt,
                    args.auditor_max_tokens,
                    f"v23:line-{line}:direction-audit",
                    AUDIT_RESPONSE_FORMAT,
                )
                direction_audit, direction_error = parse_audit(
                    direction_raw, group_ids
                )
                if direction_audit is None:
                    classification = "invalid_direction_auditor"
                    classification_error = direction_error
                elif not (
                    direction_audit["contract_valid"]
                    and direction_audit["all_groups_supported"]
                ):
                    classification = "rejected_by_direction_auditor"
                    classification_error = direction_audit["reason"]
                else:
                    classification = "active"
                    classification_error = None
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
        "request_signal": signal,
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
        "initial_selection": initial_selection,
        "selection_repair_used": repair_used,
        "selection_repair_rounds": repair_rounds,
        "compactor_system_prompt": profile["compactor_system"] if compactor_prompt else None,
        "compactor_prompt": compactor_prompt,
        "compactor_prompt_sha256": sha256_text(compactor_prompt) if compactor_prompt else None,
        "compactor_raw_response": compactor_raw,
        "compactor_attempts": compactor_attempts,
        "compactor_error": compactor_error,
        "compactor_retry_system_prompt": profile["compactor_system"] if compactor_retry_prompt else None,
        "compactor_retry_prompt": compactor_retry_prompt,
        "compactor_retry_prompt_sha256": sha256_text(compactor_retry_prompt) if compactor_retry_prompt else None,
        "compactor_retry_raw_response": compactor_retry_raw,
        "compactor_retry_attempts": compactor_retry_attempts,
        "compactor_retry_error": compactor_retry_error,
        **selection,
        "selected_chars": sum(unit["chars"] for unit in selection["selected_units"]),
        "coverage_system_prompt": profile["coverage_system"] if coverage_prompt else None,
        "coverage_prompt": coverage_prompt,
        "coverage_raw_response": coverage_raw,
        "coverage_attempts": coverage_attempts,
        "coverage_audit": coverage_audit,
        "coverage_error": coverage_error,
        "direction_system_prompt": (
            profile[post_coverage_system_key(contract)] if direction_prompt else None
        ),
        "direction_prompt": direction_prompt,
        "direction_raw_response": direction_raw,
        "direction_attempts": direction_attempts,
        "direction_audit": direction_audit,
        "direction_error": direction_error,
        "classification": classification,
        "classification_error": classification_error,
        "active": classification == "active",
    }


def render_report(args, rows):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    states = Counter(row.get("classification") for row in ok)
    active = [row for row in ok if row.get("active")]
    fields = (
        "contract_attempts",
        "selector_attempts",
        "compactor_attempts",
        "compactor_retry_attempts",
        "coverage_attempts",
        "direction_attempts",
    )
    attempts = [
        attempt for row in ok for field in fields for attempt in row.get(field, [])
    ]
    lines = [
        "# Evolved Prompt v23 Robust Evidence-Semantics Screen",
        "",
        f"- Official lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Completed: `{len(ok)}/{args.count}`; errors: `{len(errors)}`",
        f"- Machine-active: `{len(active)}/{args.count}`",
        f"- Selections using compaction: `{sum(row.get('selection_repair_used', False) for row in ok)}`",
        f"- Total compaction rounds: `{sum(row.get('selection_repair_rounds', 0) for row in ok)}`",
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
            "| Line | Groups | IDs | Chars | Repair rounds | Query |",
            "|---:|---:|---|---:|---:|---|",
        ]
    )
    for row in active:
        query = row["query"].replace("|", "&#124;")
        lines.append(
            f"| {row['line']} | {len(row['contract']['groups'])} | "
            f"`{', '.join(row['passage_ids'])}` | {row['selected_chars']} | "
            f"`{row['selection_repair_rounds']}` | {query} |"
        )
    lines.extend(
        [
            "",
            "## Execution",
            "",
            f"- Successful API batches: `{sum(attempt.get('status_code') == 200 for attempt in attempts)}`",
            f"- Additional attempts: `{sum(max(0, len(row.get(field, [])) - 1) for row in ok for field in fields if row.get(field))}`",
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
        f"v23 requirement screen: {len(rows)}/{args.count} reusable, {len(pending)} pending",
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
