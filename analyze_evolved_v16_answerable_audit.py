#!/usr/bin/env python3
"""Summarize v16's full manual audit and enforce its frozen selector gate."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


INVALID_CLASSIFICATIONS = {
    "invalid_constraints",
    "invalid_id",
    "invalid_json",
    "invalid_numeric_qualifier",
    "invalid_schema",
    "invalid_support_verifier",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl", default="evolved_v16_answerable_official_dev50_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit",
        default="evolved_v16_answerable_official_dev50_manual_audit.jsonl",
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V16_ANSWERABLE_MANUAL_AUDIT.md"
    )
    parser.add_argument("--start-line", type=int, default=151)
    parser.add_argument("--count", type=int, default=50)
    return parser.parse_args()


def calculate(screen, manual):
    active = {line for line, row in screen.items() if row.get("active")}
    answerable = {line for line, row in manual.items() if row["target_answerable"]}
    complete = {line for line, row in manual.items() if row["selection_complete"]}
    true_positive = active & answerable & complete
    active_failure = active - true_positive
    answerable_miss = answerable - true_positive
    precision = len(true_positive) / len(active) if active else 0.0
    recall = len(true_positive) / len(answerable) if answerable else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    attempts = [
        attempt
        for row in screen.values()
        for field in ("optimizer_attempts", "support_attempts", "missing_link_attempts")
        for attempt in row.get(field, [])
    ]
    request_errors = sum(row.get("status") != "ok" for row in screen.values())
    length_finishes = sum(
        reason == "length"
        for attempt in attempts
        for reason in attempt.get("finish_reasons", [])
    )
    constraint_failures = sum(
        row.get("classification") in INVALID_CLASSIFICATIONS
        or str(row.get("classification", "")).startswith("invalid_")
        for row in screen.values()
    )
    gates = {
        "precision": precision >= 0.90,
        "recall": recall >= 0.70,
        "activity": len(true_positive) >= 10,
        "execution": request_errors == 0
        and length_finishes == 0
        and constraint_failures == 0,
    }
    return {
        "active": active,
        "answerable": answerable,
        "complete": complete,
        "true_positive": true_positive,
        "active_failure": active_failure,
        "answerable_miss": answerable_miss,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "request_errors": request_errors,
        "length_finishes": length_finishes,
        "constraint_failures": constraint_failures,
        "gates": gates,
        "launch": all(gates.values()),
    }


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    expected = set(range(args.start_line, args.start_line + args.count))
    if not (
        len(screen_list) == len(screen) == args.count
        and len(manual_list) == len(manual) == args.count
        and set(screen) == set(manual) == expected
    ):
        raise ValueError("screen and audit do not have the exact requested line coverage")
    for row in manual_list:
        if (
            not isinstance(row.get("target_answerable"), bool)
            or not isinstance(row.get("selection_complete"), bool)
            or row.get("selection_complete") and not row.get("target_answerable")
            or not row.get("reason")
        ):
            raise ValueError(f"invalid manual audit row for line {row.get('line')}")
        if row["selection_complete"] and not screen[row["line"]].get("passage_ids"):
            raise ValueError(f"complete selection has no IDs on line {row['line']}")

    result = calculate(screen, manual)
    classifications = Counter(row["classification"] for row in screen.values())
    lines = [
        "# Evolved Prompt v16 Answerable-Target Manual Audit",
        "",
        "## Result",
        "",
        f"- Machine-active selections: `{len(result['active'])}/{args.count}`",
        f"- Manually answerable targets: `{len(result['answerable'])}/{args.count}`",
        f"- Valid active selections: `{len(result['true_positive'])}`",
        f"- Active incomplete or inapplicable selections: `{len(result['active_failure'])}`",
        f"- Answerable targets missed by the final machine gate: `{len(result['answerable_miss'])}`",
        f"- Precision: `{100 * result['precision']:.1f}%`",
        f"- Recall: `{100 * result['recall']:.1f}%`",
        f"- F1: `{100 * result['f1']:.1f}%`",
        f"- Valid treatment lines: `{sorted(result['true_positive'])}`",
        f"- Active failures: `{sorted(result['active_failure'])}`",
        f"- Answerable misses: `{sorted(result['answerable_miss'])}`",
        "",
        "`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs, without unselected context, completely answer the query. This prevents an active but incomplete selection from being counted as successful merely because the full target contains an answer.",
        "",
        "## Frozen Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Machine-active precision at least 90% | {100 * result['precision']:.1f}% | `{'yes' if result['gates']['precision'] else 'no'}` |",
        f"| Recall over all answerable targets at least 70% | {100 * result['recall']:.1f}% | `{'yes' if result['gates']['recall'] else 'no'}` |",
        f"| At least ten valid machine-active selections | {len(result['true_positive'])} | `{'yes' if result['gates']['activity'] else 'no'}` |",
        f"| No request / length / final constraint failure | {result['request_errors']} / {result['length_finishes']} / {result['constraint_failures']} | `{'yes' if result['gates']['execution'] else 'no'}` |",
        f"| Launch v16 answer experiment |  | `{'yes' if result['launch'] else 'no'}` |",
        "",
        "## Classification Matrix",
        "",
        "| Machine classification | Target answerable | Selection complete | Total |",
        "|---|---:|---:|---:|",
    ]
    for classification in sorted(classifications):
        group = {
            line
            for line, row in screen.items()
            if row["classification"] == classification
        }
        lines.append(
            f"| `{classification}` | {len(group & result['answerable'])} | "
            f"{len(group & result['complete'])} | {len(group)} |"
        )
    lines.extend(
        [
            "",
            "## Per-Query Audit",
            "",
            "| Line | Machine | Active | Target answerable | Selection complete | Query | Reason |",
            "|---:|---|---:|---:|---:|---|---|",
        ]
    )
    for line in sorted(screen):
        query = screen[line]["query"].replace("|", "&#124;")
        reason = manual[line]["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{screen[line]['classification']}` | "
            f"`{'yes' if screen[line]['active'] else 'no'}` | "
            f"`{'yes' if manual[line]['target_answerable'] else 'no'}` | "
            f"`{'yes' if manual[line]['selection_complete'] else 'no'}` | "
            f"{query} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Decision",
            "",
            "Do not run the v16 answer experiment. The frozen selector gate fails precision, recall, valid-treatment count, and final-constraint requirements. No answer-model call was made for v16.",
            "",
            "Two active false positives expose the central semantic failure particularly clearly. Line 159 treats a bare topic as if it requested a Volhynia-massacre answer. Line 193 changes a question about differently named stores selling the same products into a question about corporate and product-family naming. Exact IDs guarantee provenance, but they do not guarantee that the selected relation is the relation the user asked for.",
            "",
            "The answerable misses separate three mechanisms: conservative subject matching (line 164), selections that violate count or size constraints despite containing useful evidence (lines 167, 177, and 184), and incomplete evidence selection from an answerable source (lines 174, 178, 190, and 197). The next prompt version must improve query-relation parsing and compact evidence selection before another answer-effect test is justified.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"), end="")
    if not result["launch"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
