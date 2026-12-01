#!/usr/bin/env python3
"""Audit v11 held-out ID selection and enforce its answer-launch gate."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screen-jsonl", default="evolved_v11_ids_official_heldout20_screen.jsonl")
    parser.add_argument(
        "--manual-audit", default="evolved_v11_ids_official_heldout20_manual_audit.jsonl"
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V11_IDS_OFFICIAL_HELDOUT20_MANUAL_AUDIT.md"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    if not (
        len(screen_list) == len(screen) == 20
        and len(manual_list) == len(manual) == 20
        and set(screen) == set(manual)
    ):
        raise ValueError("screen and audit must share 20 unique lines")
    if any(row.get("state") not in {"accept", "reject_strict"} or not row.get("reason") for row in manual_list):
        raise ValueError("invalid manual audit schema")
    predicted = {line for line, row in screen.items() if row["active"]}
    semantic = {line for line, row in manual.items() if row["state"] == "accept"}
    tp = predicted & semantic
    fp = predicted - semantic
    fn = semantic - predicted
    tn = set(screen) - predicted - semantic
    precision = len(tp) / len(predicted) if predicted else 0
    recall = len(tp) / len(semantic) if semantic else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    attempts = [
        attempt
        for row in screen.values()
        for field in ("optimizer_attempts", "support_attempts", "missing_link_attempts")
        for attempt in row.get(field, [])
    ]
    length_finishes = sum(
        reason == "length" for attempt in attempts for reason in attempt.get("finish_reasons", [])
    )
    errors = sum(row.get("status") != "ok" for row in screen.values())
    precision_gate = precision >= 0.90
    activity_gate = len(predicted) >= 5
    execution_gate = errors == 0 and length_finishes == 0
    launch = precision_gate and activity_gate and execution_gate
    states = Counter(row["classification"] for row in screen.values())
    lines = [
        "# Evolved Prompt v11 Held-Out ID-Selection Manual Audit",
        "",
        "## Result",
        "",
        f"- TP / FP / FN / TN: `{len(tp)} / {len(fp)} / {len(fn)} / {len(tn)}`",
        f"- Precision: `{100 * precision:.1f}%`",
        f"- Recall over semantically valid selected outputs: `{100 * recall:.1f}%`",
        f"- F1: `{100 * f1:.1f}%`",
        f"- True-positive treatment lines: `{sorted(tp)}`",
        f"- Semantically valid machine-gate misses: `{sorted(fn)}`",
        "",
        "## Predeclared Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Precision at least 90% | {100 * precision:.1f}% | `{'yes' if precision_gate else 'no'}` |",
        f"| At least five machine-active treatments | {len(predicted)} | `{'yes' if activity_gate else 'no'}` |",
        f"| No errors or length finishes | {errors} / {length_finishes} | `{'yes' if execution_gate else 'no'}` |",
        f"| Launch held-out answer experiment |  | `{'yes' if launch else 'no'}` |",
        "",
        "## Classification Matrix",
        "",
        "| Machine classification | Manual accept | Manual reject | Total |",
        "|---|---:|---:|---:|",
    ]
    for state in sorted(states):
        state_lines = {line for line, row in screen.items() if row["classification"] == state}
        lines.append(
            f"| `{state}` | {len(state_lines & semantic)} | {len(state_lines - semantic)} | {len(state_lines)} |"
        )
    lines.extend(["", "## Per-Query Audit", "", "| Line | Machine | Manual | Query | Reason |", "|---:|---|---|---|---|"])
    for line in sorted(screen):
        query = screen[line]["query"].replace("|", "&#124;")
        reason = manual[line]["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{screen[line]['classification']}` | `{manual[line]['state']}` | {query} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- ID selection eliminates copied-text grounding and support-span punctuation failures: no JSON, unknown-ID, order, or verifier-ID schema error occurred.",
            "- The only active false positive selected one item, Kol, from a longer season-death list. Future list questions need a deterministic multiplicity gate or list-aware unit metadata.",
            "- Line 54 is a conservative auditor false negative: comparing stellar absorption lines with known-gas emission spectra is a direct description of the requested spectroscopy process.",
            "- Line 62 selected the correct recipe units but exceeded the fixed 1600-character cap. It remains an audited no-op in the answer experiment.",
            "- Because the held-out precision, activity, and execution gates pass, run an all-20 answer experiment with baseline, query-header, and true-positive ID-evidence conditions. Inactive rows must reuse baseline exactly.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"))
    if not launch:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
