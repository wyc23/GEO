#!/usr/bin/env python3
"""Audit v10 bundle precision, recall, and the predeclared launch gate."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl", default="evolved_v10_generated_bundle_dev18_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v10_generated_bundle_manual_audit.jsonl"
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V10_GENERATED_BUNDLE_MANUAL_AUDIT.md"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    audit_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in audit_list}
    if not (
        len(screen_list) == len(screen) == 18
        and len(audit_list) == len(manual) == 18
        and set(screen) == set(manual)
    ):
        raise ValueError("screen and manual audit must share 18 unique lines")
    if any(row.get("state") not in {"accept", "reject_strict"} or not row.get("reason") for row in audit_list):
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
    v9_precision = 8 / 9
    v9_recall = 8 / 13
    known_high_gain = {16, 31, 39}
    recovered = tp & known_high_gain
    states = Counter(row["classification"] for row in screen.values())
    precision_gate = precision > v9_precision
    recall_gate = recall > v9_recall
    recovery_gate = recovered == known_high_gain
    launch = precision_gate and recall_gate and recovery_gate
    lines = [
        "# Evolved Prompt v10 Generated-Bundle Manual Audit",
        "",
        "## Result",
        "",
        f"- Semantically valid outputs: `{len(semantic)}/18`",
        f"- Machine-active outputs: `{len(predicted)}/18`",
        f"- TP / FP / FN / TN: `{len(tp)} / {len(fp)} / {len(fn)} / {len(tn)}`",
        f"- Precision: `{100 * precision:.1f}%` (v9: `{100 * v9_precision:.1f}%`)",
        f"- Recall: `{100 * recall:.1f}%` (v9: `{100 * v9_recall:.1f}%`)",
        f"- F1: `{100 * f1:.1f}%`",
        f"- Known high-gain rows recovered by the valid machine gate: `{sorted(recovered)}` of `{sorted(known_high_gain)}`",
        "",
        "## Predeclared Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Precision above v9 88.9% | {100 * precision:.1f}% | `{'yes' if precision_gate else 'no'}` |",
        f"| Recall above v9 61.5% | {100 * recall:.1f}% | `{'yes' if recall_gate else 'no'}` |",
        f"| Recover lines 16, 31, 39 | {sorted(recovered)} | `{'yes' if recovery_gate else 'no'}` |",
        f"| Launch answer experiment |  | `{'yes' if launch else 'no'}` |",
        "",
        "The answer experiment is not launched because v10 fails two of the three predeclared requirements.",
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
        query = screen[line]["query"].replace("|", "&#124;")
        reason = manual[line]["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{screen[line]['classification']}` | `{manual[line]['state']}` | {query} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Diagnosis",
            "",
            "- The explicit disjoint-field rule removed v9's nested and duplicate passage failures. Line 44 remained over the length cap because Qwen ignored the instruction to return only the first three ranked items.",
            "- The stricter named-work auditor correctly rejected lines 29, 33, and 37, but the optimizer still omitted the 2016 qualifier on line 8.",
            "- Line 50 was a semantically complete bundle but the support verifier changed `cracks` to `crack` in a claimed exact span, so deterministic grounding correctly invalidated it.",
            "- Line 31 is semantically useful for the benchmark but its `which of the following` query contains no answer choices. The missing-link auditor's rejection is defensible; this underspecified, high-gain query should not be used as the main evidence for generalization.",
            "- v10 improves recall but does not improve strict precision and recovers only two of the three known high-gain rows. Further answer evaluation on this same dev18 set would add selection bias without resolving the mechanism question.",
            "",
            "Decision: close the context-bundle prompt family on this development set. A future iteration should be evaluated first on held-out queries and should use deterministic source-span indices or paragraph selection rather than asking another LLM to reproduce exact support substrings.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"))
    if launch:
        raise SystemExit("unexpected launch gate pass; review before answer evaluation")


if __name__ == "__main__":
    main()
