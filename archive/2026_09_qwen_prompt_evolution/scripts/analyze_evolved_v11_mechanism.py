#!/usr/bin/env python3
"""Explain the held-out v11 ID-evidence result at query level."""

import argparse
import statistics
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


METRICS = ("simple_wordpos", "simple_word", "simple_pos")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--experiment-jsonl",
        default="evolved_prompt_v11_qwen36_official_heldout20.jsonl",
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V11_HELDOUT20_MECHANISM.md"
    )
    return parser.parse_args()


def score(row, condition, metric="simple_wordpos"):
    return row["results"][condition]["evaluations"][metric]["target_score"]


def relative(rows, condition, reference, metric="simple_wordpos"):
    baseline = statistics.mean(score(row, reference, metric) for row in rows)
    current = statistics.mean(score(row, condition, metric) for row in rows)
    return 100 * (current - baseline) / baseline if baseline else None


def citation_hits(row, condition):
    target = row["target_index"]
    completions = row["results"][condition]["evaluations"]["simple_word"][
        "per_completion_scores"
    ]
    return sum(values[target] > 0 for values in completions), len(completions)


def fmt(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def main():
    args = parse_args()
    rows = load_jsonl(args.experiment_jsonl)
    ok = [row for row in rows if row.get("status") == "ok"]
    if len(ok) != 20:
        raise ValueError(f"expected 20 successful rows, found {len(ok)}")
    active = [
        row
        for row in ok
        if row["results"]["id_evidence_expansion"]["treatment_active"]
    ]
    if len(active) != 11:
        raise ValueError(f"expected 11 active rows, found {len(active)}")

    differences = {
        row["line"]: 100
        * (
            score(row, "id_evidence_expansion")
            - score(row, "baseline")
        )
        for row in active
    }
    positive = sum(value > 0 for value in differences.values())
    negative = sum(value < 0 for value in differences.values())
    baseline_hits = sum(citation_hits(row, "baseline")[0] for row in active)
    evidence_hits = sum(
        citation_hits(row, "id_evidence_expansion")[0] for row in active
    )
    citation_total = sum(citation_hits(row, "baseline")[1] for row in active)
    largest_negative_line = min(differences, key=differences.get)
    without_largest_negative = [
        row for row in active if row["line"] != largest_negative_line
    ]

    lines = [
        "# Evolved Prompt v11 Held-Out Mechanism Diagnosis",
        "",
        "## Finding",
        "",
        "v11 solved the copied-text selection problem, but not the exposure mechanism. Its manually accepted exact evidence usually came from target sources that Qwen3.6 already cited. Repeating those passages above the unchanged full source therefore had little room to increase citation incidence, while five stochastic completions per condition left the exposure-share estimate sensitive to individual rows.",
        "",
        f"- Active true positives: `{len(active)}`; positive/negative wordpos movements: `{positive}/{negative}`",
        f"- Baseline target citation incidence: `{baseline_hits}/{citation_total}` (`{100 * baseline_hits / citation_total:.1f}%`)",
        f"- ID-evidence target citation incidence: `{evidence_hits}/{citation_total}` (`{100 * evidence_hits / citation_total:.1f}%`)",
        f"- Net new target-cited completions: `{evidence_hits - baseline_hits}`",
        f"- Largest negative row: line `{largest_negative_line}`, `{differences[largest_negative_line]:+.1f}` absolute wordpos points",
        f"- Active wordpos without that post-hoc outlier: `{fmt(relative(without_largest_negative, 'id_evidence_expansion', 'baseline'))}`; this sensitivity is diagnostic, not the primary estimate",
        "",
        "## Aggregate Effects",
        "",
        "| Population | Comparison | N | Wordpos | Word | Position |",
        "|---|---|---:|---:|---:|---:|",
    ]
    comparisons = (
        ("all held-out", ok, "ID evidence vs baseline", "id_evidence_expansion", "baseline"),
        ("active true positives", active, "ID evidence vs baseline", "id_evidence_expansion", "baseline"),
        ("active true positives", active, "ID evidence vs query header", "id_evidence_expansion", "query_header"),
        ("active true positives", active, "query header vs baseline", "query_header", "baseline"),
    )
    for population, selected, label, condition, reference in comparisons:
        effects = [relative(selected, condition, reference, metric) for metric in METRICS]
        lines.append(
            f"| {population} | {label} | {len(selected)} | {fmt(effects[0])} | {fmt(effects[1])} | {fmt(effects[2])} |"
        )

    lines.extend(
        [
            "",
            "## Active Queries",
            "",
            "Scores below are absolute target `simple_wordpos` percentages. Citation counts are out of five completions.",
            "",
            "| Line | Rank | Baseline | Header | ID evidence | Evidence minus baseline | Cited B/H/E | Evidence chars | Query |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in active:
        values = {
            condition: 100 * score(row, condition)
            for condition in ("baseline", "query_header", "id_evidence_expansion")
        }
        citations = [
            citation_hits(row, condition)[0]
            for condition in ("baseline", "query_header", "id_evidence_expansion")
        ]
        evidence_chars = sum(
            unit["chars"]
            for unit in row["results"]["id_evidence_expansion"]["evidence_units"]
        )
        lines.append(
            f"| {row['line']} | {row['target_rank']} | {values['baseline']:.1f} | "
            f"{values['query_header']:.1f} | {values['id_evidence_expansion']:.1f} | "
            f"{values['id_evidence_expansion'] - values['baseline']:+.1f} | "
            f"{citations[0]}/{citations[1]}/{citations[2]} | {evidence_chars} | {row['query']} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "1. The screen is no longer the primary failure: held-out manual precision was 91.7%, and all admitted treatments used exact source offsets.",
            "2. Citation incidence was already near its ceiling. Ten of eleven active targets were cited in all five baseline completions; line 58 was the only substantial citation-recall opportunity.",
            "3. The remaining metric is citation share and position, not merely whether the target appears. Duplicating already visible evidence does not consistently displace competing sources.",
            f"4. Line {largest_negative_line} alone moved `{differences[largest_negative_line]:+.1f}` absolute points even though every completion in all three conditions cited the target. This is exposure allocation and sampling variation, not a grounding failure.",
            "5. The primary held-out estimate remains `+0.8%` on active rows with a wide interval. Removing a bad row after seeing results cannot turn v11 into a positive claim.",
            "",
            "## Decision",
            "",
            "Do not scale the v11 full-source expansion. Reuse this now-development set for one mechanism-only v12 replay that replaces the target with the selected exact evidence extract, rather than duplicating evidence above the full source. Reuse all v11 reference answers and make only eleven new answer calls. The predeclared launch gate for a fresh held-out follow-up is: extract-only exceeds baseline by at least 10% wordpos, exceeds v11 expansion by at least 5%, is positive on at least two of three official metrics in both comparisons, and has no request error or terminal length finish.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
