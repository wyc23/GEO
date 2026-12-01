#!/usr/bin/env python3
"""Score the v22 development replay against v21's manual target audit."""

import argparse
from collections import Counter
from pathlib import Path

from analyze_evolved_v17_contract_audit import calculate, validate_inputs
from run_evolved_prompt_v8_experiment import load_jsonl


ATTEMPT_FIELDS = (
    "contract_attempts",
    "selector_attempts",
    "compactor_attempts",
    "compactor_retry_attempts",
    "coverage_attempts",
    "direction_attempts",
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl",
        default="evolved_v22_calibrated_v21_audited_replay50.jsonl",
    )
    parser.add_argument(
        "--manual-audit",
        default="evolved_v22_calibrated_v21_audited_replay50_manual_audit.jsonl",
    )
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V22_CALIBRATED_V21_AUDITED_REPLAY50_AUDIT.md",
    )
    parser.add_argument("--start-line", type=int, default=401)
    parser.add_argument("--count", type=int, default=50)
    return parser.parse_args()


def render_report(args, screen, manual, result):
    classifications = Counter(row.get("classification") for row in screen.values())
    repairs = sum(row.get("selection_repair_used", False) for row in screen.values())
    repair_rounds = sum(row.get("selection_repair_rounds", 0) for row in screen.values())
    lines = [
        "# Evolved Prompt v22 Calibrated Development Replay Audit",
        "",
        "## Result",
        "",
        f"- Machine-active selections: `{len(result['active'])}/{args.count}`",
        f"- Manually answerable targets: `{len(result['answerable'])}/{args.count}`",
        f"- Valid active selections: `{len(result['true_positive'])}`",
        f"- Active incomplete or inapplicable selections: `{len(result['active_failure'])}`",
        f"- Answerable targets missed by the final machine gate: `{len(result['answerable_miss'])}`",
        f"- Selection compaction repairs used: `{repairs}`",
        f"- Total selection compaction rounds: `{repair_rounds}`",
        f"- Precision: `{100 * result['precision']:.1f}%`",
        f"- Recall: `{100 * result['recall']:.1f}%`",
        f"- F1: `{100 * result['f1']:.1f}%`",
        f"- Valid treatment lines: `{sorted(result['true_positive'])}`",
        f"- Active failures: `{sorted(result['active_failure'])}`",
        f"- Answerable misses: `{sorted(result['answerable_miss'])}`",
        "",
        "`target_answerable` audits the complete target source. `selection_complete` separately audits whether the returned IDs alone support a complete, non-misleading answer. A semantically complete but machine-invalid selection remains diagnostic and cannot count as a valid active treatment.",
        "",
        "## Development Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Machine-active precision at least 90% | {100 * result['precision']:.1f}% | `{'yes' if result['gates']['precision'] else 'no'}` |",
        f"| Recall over all answerable targets at least 70% | {100 * result['recall']:.1f}% | `{'yes' if result['gates']['recall'] else 'no'}` |",
        f"| At least ten valid machine-active selections | {len(result['true_positive'])} | `{'yes' if result['gates']['activity'] else 'no'}` |",
        f"| No request / length / final constraint failure | {result['request_errors']} / {result['length_finishes']} / {result['constraint_failures']} | `{'yes' if result['gates']['execution'] else 'no'}` |",
        f"| Advance v22 to frozen fresh screen |  | `{'yes' if result['launch'] else 'no'}` |",
        "",
        "## Classification Matrix",
        "",
        "| Machine classification | Target answerable | Selection complete | Total |",
        "|---|---:|---:|---:|",
    ]
    for classification in sorted(classifications, key=str):
        group = {
            line
            for line, row in screen.items()
            if row.get("classification") == classification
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
            f"| {line} | `{screen[line].get('classification')}` | "
            f"`{'yes' if screen[line].get('active') else 'no'}` | "
            f"`{'yes' if manual[line]['target_answerable'] else 'no'}` | "
            f"`{'yes' if manual[line]['selection_complete'] else 'no'}` | "
            f"{query} | {reason} |"
        )
    decision = (
        "Freeze v22 and run an untouched fresh selector screen: every development gate passed. No answer-model call belongs in this development phase."
        if result["launch"]
        else "Do not freeze v22: at least one development selector gate failed. No answer-model call belongs in this development phase."
    )
    lines.extend(["", "## Decision", "", decision, ""])
    return "\n".join(lines)


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen, manual = validate_inputs(
        screen_list, manual_list, args.start_line, args.count
    )
    result = calculate(screen, manual, ATTEMPT_FIELDS)
    report = render_report(args, screen, manual, result)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report, end="")
    if not result["launch"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
