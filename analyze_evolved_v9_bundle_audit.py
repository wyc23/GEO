#!/usr/bin/env python3
"""Summarize the full manual audit of generated v9 bundle outputs."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl", default="evolved_v9_generated_bundle_dev18_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v9_generated_bundle_manual_audit.jsonl"
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V9_GENERATED_BUNDLE_MANUAL_AUDIT.md"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    audit_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    audit = {row["line"]: row for row in audit_list}
    if len(screen_list) != 18 or len(screen) != 18 or set(screen) != set(audit):
        raise ValueError("screen and manual audit must contain the same 18 unique lines")
    if len(audit_list) != len(audit):
        raise ValueError("manual audit lines must be unique")
    allowed = {"accept", "reject_strict"}
    if any(row.get("state") not in allowed or not row.get("reason") for row in audit_list):
        raise ValueError("invalid manual audit schema")

    machine_positive = {line for line, row in screen.items() if row.get("active")}
    semantic_positive = {line for line, row in audit.items() if row["state"] == "accept"}
    true_positive = machine_positive & semantic_positive
    false_positive = machine_positive - semantic_positive
    false_negative = semantic_positive - machine_positive
    true_negative = set(screen) - machine_positive - semantic_positive
    precision = len(true_positive) / len(machine_positive) if machine_positive else 0
    recall = len(true_positive) / len(semantic_positive) if semantic_positive else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    states = Counter(row["classification"] for row in screen.values())
    lines = [
        "# Evolved Prompt v9 Generated-Bundle Manual Audit",
        "",
        "## Result",
        "",
        "Every generated bundle was audited for the complete question relation, including outputs rejected mechanically or by an LLM auditor.",
        "",
        f"- Semantically valid generated bundles: `{len(semantic_positive)}/18`",
        f"- Machine-active bundles: `{len(machine_positive)}/18`",
        f"- True positive / false positive: `{len(true_positive)} / {len(false_positive)}`",
        f"- False negative / true negative: `{len(false_negative)} / {len(true_negative)}`",
        f"- Machine gate precision: `{100 * precision:.1f}%`",
        f"- Machine gate recall over semantically valid generated outputs: `{100 * recall:.1f}%`",
        f"- F1: `{100 * f1:.1f}%`",
        "",
        "Only the eight true-positive bundles are eligible for the next answer-model mechanism test. This is a post-hoc development gate, not a benchmark estimate.",
        "",
        "## Classification Matrix",
        "",
        "| Machine classification | Manual accept | Manual reject | Total |",
        "|---|---:|---:|---:|",
    ]
    for state in sorted(states):
        state_lines = {line for line, row in screen.items() if row["classification"] == state}
        accepted = len(state_lines & semantic_positive)
        rejected = len(state_lines - semantic_positive)
        lines.append(f"| `{state}` | {accepted} | {rejected} | {len(state_lines)} |")
    lines.extend(
        [
            "",
            "## Per-Query Audit",
            "",
            "| Line | Machine | Manual | Query | Reason |",
            "|---:|---|---|---|---|",
        ]
    )
    for line in sorted(screen):
        row = screen[line]
        manual = audit[line]
        query = row["query"].replace("|", "&#124;")
        reason = manual["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{row['classification']}` | `{manual['state']}` | {query} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Diagnosis",
            "",
            "- Four outputs duplicated or nested answer text across context and answer fields; a fifth returned a full top-100 list over the 1600-character cap. The optimizer prompt did not state the deterministic no-overlap rule explicitly enough.",
            "- The support verifier produced two false negatives: it demanded exact dates for an explicit `long before` comparison, and it copied a qualifier span with punctuation that was not an exact substring.",
            "- One machine-active false positive omitted the named `7th Heaven` series context. Both semantic auditors missed that absent link.",
            "- The next prompt must allow one complete paragraph in `answer_passages` with empty context, explicitly forbid nested fields, request only the shortest ranked-list prefix needed by the query, and require named works/events from the query to appear in the bundle.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
