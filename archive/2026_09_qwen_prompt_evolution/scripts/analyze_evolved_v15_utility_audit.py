#!/usr/bin/env python3
"""Summarize v15's full manual audit and enforce its selector gate."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl
from screen_evolved_prompt_v15_utility import parse_selection


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl", default="evolved_v15_utility_official_dev20_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v15_utility_manual_audit.jsonl"
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V15_UTILITY_MANUAL_AUDIT.md"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    expected = set(range(101, 121))
    if not (
        len(screen_list) == len(screen) == 20
        and len(manual_list) == len(manual) == 20
        and set(screen) == set(manual) == expected
    ):
        raise ValueError("screen and audit must contain exactly official lines 101-120")
    for row in manual_list:
        if (
            row.get("state") not in {"accept_stronger", "reject_not_stronger"}
            or row.get("stronger") != (row.get("state") == "accept_stronger")
            or not isinstance(row.get("target_answerable"), bool)
            or not row.get("reason")
        ):
            raise ValueError(f"invalid manual audit row for line {row.get('line')}")

    predicted = {line for line, row in screen.items() if row.get("active")}
    semantic = {line for line, row in manual.items() if row["stronger"]}
    tp = predicted & semantic
    fp = predicted - semantic
    fn = semantic - predicted
    tn = set(screen) - predicted - semantic
    precision = len(tp) / len(predicted) if predicted else None
    recall = len(tp) / len(semantic) if semantic else None
    precision_text = "N/A" if precision is None else f"{100 * precision:.1f}%"
    recall_text = "N/A" if recall is None else f"{100 * recall:.1f}%"

    attempts = [
        attempt
        for row in screen.values()
        for field in ("optimizer_initial_attempts", "format_repair_attempts")
        for attempt in row.get(field, [])
    ]
    request_errors = sum(row.get("status") != "ok" for row in screen.values())
    length_finishes = sum(
        reason == "length"
        for attempt in attempts
        for reason in attempt.get("finish_reasons", [])
    )
    constraint_failures = sum(
        str(row.get("classification", "")).startswith("invalid_")
        for row in screen.values()
    )
    repaired = [row for row in screen.values() if row.get("format_repair_used")]
    repaired_successfully = sum(
        not str(row.get("classification", "")).startswith("invalid_")
        for row in repaired
    )
    precision_gate = precision is not None and precision >= 0.85
    recall_gate = recall is not None and recall >= 0.70
    activity_gate = len(tp) >= 8
    execution_gate = (
        request_errors == 0 and length_finishes == 0 and constraint_failures == 0
    )
    launch = precision_gate and recall_gate and activity_gate and execution_gate
    classifications = Counter(row["classification"] for row in screen.values())

    lines = [
        "# Evolved Prompt v15 Graded-Utility Manual Audit",
        "",
        "## Result",
        "",
        f"- TP / FP / FN / TN: `{len(tp)} / {len(fp)} / {len(fn)} / {len(tn)}`",
        f"- Machine precision: `{precision_text}` (no machine-active rows)",
        f"- Recall over manually confirmed stronger targets: `{recall_text}`",
        f"- Manually confirmed stronger lines: `{sorted(semantic)}`",
        f"- Machine-gate misses: `{sorted(fn)}`",
        f"- Format repairs used / successful: `{len(repaired)} / {repaired_successfully}`",
        "",
        "## Predeclared Selector Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Manual precision at least 85% | {precision_text} | `{'yes' if precision_gate else 'no'}` |",
        f"| Recall at least 70% | {recall_text} | `{'yes' if recall_gate else 'no'}` |",
        f"| At least eight true-positive stronger targets | {len(tp)} | `{'yes' if activity_gate else 'no'}` |",
        f"| No request, length, or final constraint failure | {request_errors} / {length_finishes} / {constraint_failures} | `{'yes' if execution_gate else 'no'}` |",
        f"| Run development answer replay |  | `{'yes' if launch else 'no'}` |",
        "",
        "## Classification Matrix",
        "",
        "| Machine classification | Manual stronger | Manual not stronger | Total |",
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
            "| Line | Machine | Target answerable | Manual stronger | Query | Reason |",
            "|---:|---|---:|---:|---|---|",
        ]
    )
    for line in sorted(screen):
        query = screen[line]["query"].replace("|", "&#124;")
        reason = manual[line]["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{screen[line]['classification']}` | "
            f"`{'yes' if manual[line]['target_answerable'] else 'no'}` | "
            f"`{'yes' if manual[line]['stronger'] else 'no'}` | {query} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Decision",
            "",
            "Do not run the v15 development answer replay and do not inspect reserved official lines 121-150. Only one of twenty random targets had a defensible relative answer advantage, far below the predeclared eight-treatment requirement. Qwen identified that row's advantage but selected four target units instead of at most three, and the one allowed repair repeated the same violation. Two other repaired outputs also retained ordering or count violations.",
            "",
            "The dominant limitation is now treatment availability, not fabricated content or refusal. Only three targets completely answered their query under full manual review: line 105 was equivalent to competitors, line 115 was equivalent, and line 112 was stronger. Fourteen model abstentions were substantively correct; the remaining nonstronger outputs were incomplete or weaker. A method that requires the randomly assigned target to beat all four existing sources therefore cannot support a broad ITT intervention on this benchmark segment.",
            "",
            "The next experiment should stop using relative superiority as an eligibility gate. To continue testing the original GEO idea on current models, it should select any complete target answer with deterministic IDs and apply a source-preserving structural transformation, while stratifying results afterward by baseline answerability, target rank, competitor redundancy, and baseline citation headroom. That directly estimates whether optimization works when the target has usable evidence without conditioning the treatment on being uniquely better.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"), end="")
    if not launch:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
