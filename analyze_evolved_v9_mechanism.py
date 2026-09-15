#!/usr/bin/env python3
"""Diagnose selection and effect concentration across the v9 experiments."""

import argparse
import statistics
from pathlib import Path

from run_evolved_prompt_v8_experiment import METRICS, load_jsonl
from run_evolved_prompt_v9_bundle_experiment import BUNDLE_CONDITION
from run_evolved_prompt_v9_context_replay import PARAGRAPH_CONDITION


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--context-jsonl", default="evolved_prompt_v9_qwen36_context_dev18.jsonl"
    )
    parser.add_argument(
        "--context-audit", default="evolved_v9_context_manual_audit.jsonl"
    )
    parser.add_argument(
        "--screen-jsonl", default="evolved_v9_generated_bundle_dev18_screen.jsonl"
    )
    parser.add_argument(
        "--bundle-audit", default="evolved_v9_generated_bundle_manual_audit.jsonl"
    )
    parser.add_argument(
        "--bundle-jsonl",
        default="evolved_prompt_v9_qwen36_generated_bundle_dev18.jsonl",
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V9_MECHANISM_DIAGNOSIS.md"
    )
    return parser.parse_args()


def score(row, condition, metric):
    return row["results"][condition]["evaluations"][metric]["target_score"]


def relative(rows, condition, reference, metric):
    baseline = statistics.mean(score(row, reference, metric) for row in rows)
    current = statistics.mean(score(row, condition, metric) for row in rows)
    return 100 * (current - baseline) / baseline if baseline else None


def fmt(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def main():
    args = parse_args()
    context_list = load_jsonl(args.context_jsonl)
    context = {row["line"]: row for row in context_list}
    context_audit = {row["line"]: row for row in load_jsonl(args.context_audit)}
    screen = {row["line"]: row for row in load_jsonl(args.screen_jsonl)}
    bundle_audit = {row["line"]: row for row in load_jsonl(args.bundle_audit)}
    bundle_list = load_jsonl(args.bundle_jsonl)
    bundle = {row["line"]: row for row in bundle_list}
    if not (
        len(context) == len(context_audit) == len(screen) == len(bundle_audit) == len(bundle) == 18
        and set(context) == set(context_audit) == set(screen) == set(bundle_audit) == set(bundle)
    ):
        raise ValueError("all v9 artifacts must share 18 unique lines")

    paragraph_active = [
        context[line]
        for line in sorted(context)
        if context_audit[line]["state"] == "accept"
    ]
    machine_true_positive_lines = {
        line
        for line in screen
        if screen[line]["active"] and bundle_audit[line]["state"] == "accept"
    }
    matched = [row for row in paragraph_active if row["line"] in machine_true_positive_lines]
    missed = [row for row in paragraph_active if row["line"] not in machine_true_positive_lines]
    generated_active = [bundle[line] for line in sorted(machine_true_positive_lines)]
    all_delta = sum(
        score(row, PARAGRAPH_CONDITION, "simple_wordpos")
        - score(row, "baseline", "simple_wordpos")
        for row in paragraph_active
    )
    missed_delta = sum(
        score(row, PARAGRAPH_CONDITION, "simple_wordpos")
        - score(row, "baseline", "simple_wordpos")
        for row in missed
    )
    concentration = 100 * missed_delta / all_delta if all_delta else None

    lines = [
        "# Evolved Prompt v9 Mechanism Diagnosis",
        "",
        "## Main Finding",
        "",
        "The deterministic paragraph result does not show a broad context-completion effect. Its positive aggregate is concentrated in the three context-valid queries that the generated-bundle machine gate missed.",
        "",
        f"- Paragraph manual-active set: `{len(paragraph_active)}` lines `{[row['line'] for row in paragraph_active]}`",
        f"- Generated-gate true positives within that set: `{len(matched)}` lines `{[row['line'] for row in matched]}`",
        f"- Missed paragraph-valid rows: `{len(missed)}` lines `{[row['line'] for row in missed]}`",
        f"- Share of aggregate paragraph-minus-baseline net gain contributed by the missed rows: `{concentration:.1f}%`",
        "",
        "## Subset Effects",
        "",
        "| Subset / treatment | N | Wordpos | Word | Position |",
        "|---|---:|---:|---:|---:|",
    ]
    subset_specs = (
        ("complete paragraph vs baseline, all manual-valid", paragraph_active, PARAGRAPH_CONDITION, "baseline"),
        ("complete paragraph vs baseline, generated-gate true positives", matched, PARAGRAPH_CONDITION, "baseline"),
        ("complete paragraph vs baseline, gate misses", missed, PARAGRAPH_CONDITION, "baseline"),
        ("generated bundle vs baseline, true positives", generated_active, BUNDLE_CONDITION, "baseline"),
        ("generated bundle vs complete paragraph, true positives", generated_active, BUNDLE_CONDITION, PARAGRAPH_CONDITION),
    )
    for label, rows, condition, reference in subset_specs:
        effects = [relative(rows, condition, reference, metric) for metric in METRICS]
        lines.append(
            f"| {label} | {len(rows)} | {fmt(effects[0])} | {fmt(effects[1])} | {fmt(effects[2])} |"
        )
    lines.extend(
        [
            "",
            "## Per-Query Paragraph Effects",
            "",
            "| Line | Gate | Baseline | Paragraph | Absolute change | Query |",
            "|---:|---|---:|---:|---:|---|",
        ]
    )
    for row in paragraph_active:
        baseline = 100 * score(row, "baseline", "simple_wordpos")
        paragraph = 100 * score(row, PARAGRAPH_CONDITION, "simple_wordpos")
        gate = "true_positive" if row["line"] in machine_true_positive_lines else "missed"
        query = row["query"].replace("|", "&#124;")
        lines.append(
            f"| {row['line']} | `{gate}` | {baseline:.3f} | {paragraph:.3f} | {paragraph - baseline:+.3f} pp | {query} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- The eight generated-gate true positives are not a weaker sample of a generally positive mechanism: complete paragraphs are already negative versus baseline on exactly those eight rows.",
            "- The three misses have very low or moderate baseline exposure, especially line 31 at `2.200`, and produce unusually large gains. Selecting them after observing semantic validity and effects would severely overstate generalization.",
            "- Generated bundles also underperform complete paragraphs on their own eight true-positive rows, so shorter context fields do not preserve the observed paragraph behavior.",
            "- v10 may repair execution defects to recover lines 16, 31, and 39 prospectively, but it must be judged on all 18 rows and then on held-out queries. Recovering these known high-gain development cases is not evidence of a general method by itself.",
            "- No first-50 scale-up is justified yet. The next gate requires better machine precision/recall plus a positive strict-gate ITT that is not dominated by these three known rows.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
