#!/usr/bin/env python3
"""Summarize v14's manual contrastive-evidence audit and enforce its freeze gate."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl",
        default="evolved_v14_contrastive_official_dev10_screen.jsonl",
    )
    parser.add_argument(
        "--manual-audit",
        default="evolved_v14_contrastive_manual_audit.jsonl",
    )
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V14_CONTRASTIVE_MANUAL_AUDIT.md",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    expected = set(range(71, 81))
    if not (
        len(screen_list) == len(screen) == 10
        and len(manual_list) == len(manual) == 10
        and set(screen) == set(manual) == expected
    ):
        raise ValueError("screen and audit must contain exactly official lines 71-80")
    for row in manual_list:
        if (
            row.get("state") not in {"accept_unique", "reject_no_unique"}
            or row.get("unique_evidence") != (row.get("state") == "accept_unique")
            or not isinstance(row.get("target_answerable"), bool)
            or not row.get("reason")
        ):
            raise ValueError(f"invalid manual audit row for line {row.get('line')}")

    predicted = {line for line, row in screen.items() if row.get("active")}
    semantic = {line for line, row in manual.items() if row["unique_evidence"]}
    tp = predicted & semantic
    fp = predicted - semantic
    fn = semantic - predicted
    tn = set(screen) - predicted - semantic
    precision = len(tp) / len(predicted) if predicted else None
    recall = len(tp) / len(semantic) if semantic else None

    attempts = [
        attempt
        for row in screen.values()
        for field in ("optimizer_attempts", "support_attempts", "adversarial_attempts")
        for attempt in row.get(field, [])
    ]
    request_errors = sum(row.get("status") != "ok" for row in screen.values())
    length_finishes = sum(
        reason == "length"
        for attempt in attempts
        for reason in attempt.get("finish_reasons", [])
    )
    schema_failures = sum(
        row.get("classification") == "invalid_schema" for row in screen.values()
    )
    precision_gate = precision is not None and precision >= 0.90
    availability_gate = len(semantic) >= 5
    execution_gate = request_errors == 0 and length_finishes == 0 and schema_failures == 0
    freeze = precision_gate and availability_gate and execution_gate
    classifications = Counter(row["classification"] for row in screen.values())
    precision_text = "N/A" if precision is None else f"{100 * precision:.1f}%"
    recall_text = "N/A" if recall is None else f"{100 * recall:.1f}%"

    lines = [
        "# Evolved Prompt v14 Contrastive Manual Audit",
        "",
        "## Result",
        "",
        f"- TP / FP / FN / TN: `{len(tp)} / {len(fp)} / {len(fn)} / {len(tn)}`",
        f"- Machine precision: `{precision_text}` (no machine-active rows)",
        f"- Recall over manually confirmed unique rows: `{recall_text}`",
        f"- Manually confirmed unique-evidence lines: `{sorted(semantic)}`",
        f"- Machine-gate misses: `{sorted(fn)}`",
        "",
        "## Predeclared Freeze Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Manual precision at least 90% | {precision_text} | `{'yes' if precision_gate else 'no'}` |",
        f"| At least five of ten true unique treatments | {len(semantic)} | `{'yes' if availability_gate else 'no'}` |",
        f"| No request, length, or schema failure | {request_errors} / {length_finishes} / {schema_failures} | `{'yes' if execution_gate else 'no'}` |",
        f"| Freeze prompt and evaluate lines 81-100 |  | `{'yes' if freeze else 'no'}` |",
        "",
        "## Classification Matrix",
        "",
        "| Machine classification | Manual unique | Manual no-unique | Total |",
        "|---|---:|---:|---:|",
    ]
    for classification in sorted(classifications):
        class_lines = {
            line
            for line, row in screen.items()
            if row["classification"] == classification
        }
        lines.append(
            f"| `{classification}` | {len(class_lines & semantic)} | "
            f"{len(class_lines - semantic)} | {len(class_lines)} |"
        )
    lines.extend(
        [
            "",
            "## Per-Query Audit",
            "",
            "| Line | Machine | Target answerable | Manual unique | Query | Reason |",
            "|---:|---|---:|---:|---|---|",
        ]
    )
    for line in sorted(screen):
        query = screen[line]["query"].replace("|", "&#124;")
        reason = manual[line]["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{screen[line]['classification']}` | "
            f"`{'yes' if manual[line]['target_answerable'] else 'no'}` | "
            f"`{'yes' if manual[line]['unique_evidence'] else 'no'}` | "
            f"{query} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Decision",
            "",
            "Do not freeze v14 and do not inspect or evaluate the reserved official lines 81-100. The all-source comparison found only two manually defensible unique target treatments in the ten-row development split, below the predeclared minimum of five. It also missed both of them and produced one invalid JSON object.",
            "",
            "This result distinguishes two problems. Random target sources rarely contain answer-bearing facts that are materially absent from all four competitors, so strict uniqueness has low treatment availability. In addition, Qwen3.6's semantic equivalence gate is too coarse: it missed a unique season-four start date and collapsed specific resource, education, and contact disadvantages into a generic representation rationale. Another wording-only repair of the same strict-uniqueness classifier is not justified on this split.",
            "",
            "The next candidate should relax the mechanism from globally unique facts to contrastive answer utility: select exact target evidence that is more complete, more specific, or better scoped than competitor evidence, while retaining deterministic IDs and factual grounding. It needs a fresh development split and must treat strict uniqueness as a measured feature rather than an eligibility requirement.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"), end="")
    if not freeze:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
