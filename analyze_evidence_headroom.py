#!/usr/bin/env python3
"""Diagnose evidence-treatment effects by baseline target-citation headroom."""

import argparse
import json
from pathlib import Path

import numpy as np


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--v8-results", default="evolved_prompt_v8_qwen36_official_first50.jsonl"
    )
    parser.add_argument(
        "--v8-audit", default="evolved_v8_official_first50_manual_audit.jsonl"
    )
    parser.add_argument(
        "--v11-results", default="evolved_prompt_v11_qwen36_official_heldout20.jsonl"
    )
    parser.add_argument(
        "--output", default="EVIDENCE_HEADROOM_MECHANISM_REPORT.md"
    )
    return parser.parse_args()


def load_jsonl(path):
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def score(result, metric="simple_wordpos"):
    return result["evaluations"][metric]["target_score"]


def cited_count(row, result):
    target = row["target_index"]
    values = result["evaluations"]["simple_wordpos"]["per_completion_scores"]
    return sum(completion[target] > 0 for completion in values)


def relative(rows, treatment, reference="baseline", metric="simple_wordpos"):
    numerator = sum(score(row[treatment], metric) for row in rows)
    denominator = sum(score(row[reference], metric) for row in rows)
    return 100 * (numerator - denominator) / denominator if denominator else None


def bootstrap(rows, treatment, reference="baseline", metric="simple_wordpos"):
    if not rows:
        return None
    rng = np.random.default_rng(20260902)
    effects = []
    for _ in range(20000):
        sample = [rows[index] for index in rng.integers(0, len(rows), len(rows))]
        effect = relative(sample, treatment, reference, metric)
        if effect is not None:
            effects.append(effect)
    return tuple(np.percentile(effects, [2.5, 97.5])) if effects else None


def format_effect(rows, treatment, reference="baseline", metric="simple_wordpos"):
    effect = relative(rows, treatment, reference, metric)
    interval = bootstrap(rows, treatment, reference, metric)
    if effect is None or interval is None:
        return "n/a", "n/a"
    return f"{effect:+.1f}%", f"[{interval[0]:+.1f}%, {interval[1]:+.1f}%]"


def normalize_v8(results, audit):
    accepted = {row["line"] for row in audit if row["state"] == "accept"}
    rows = []
    for row in results:
        if row["line"] not in accepted:
            continue
        baseline = row["results"]["baseline"]
        rows.append(
            {
                "experiment": "v8",
                "line": row["line"],
                "rank": row["target_rank"],
                "query": row["query"],
                "baseline_cited": cited_count(row, baseline),
                "baseline": baseline,
                "header": row["results"]["query_header"],
                "movement": row["results"]["v7_promoted_evidence"],
                "duplication": row["results"]["v8_expanded_evidence"],
            }
        )
    return rows


def normalize_v11(results):
    rows = []
    for row in results:
        treatment = row["results"]["id_evidence_expansion"]
        if not treatment["treatment_active"]:
            continue
        baseline = row["results"]["baseline"]
        rows.append(
            {
                "experiment": "v11",
                "line": row["line"],
                "rank": row["target_rank"],
                "query": row["query"],
                "baseline_cited": cited_count(row, baseline),
                "baseline": baseline,
                "header": row["results"]["query_header"],
                "duplication": treatment,
            }
        )
    return rows


def main():
    args = parse_args()
    rows8 = normalize_v8(load_jsonl(args.v8_results), load_jsonl(args.v8_audit))
    rows11 = normalize_v11(load_jsonl(args.v11_results))
    all_rows = rows8 + rows11
    cohorts = {
        "headroom (baseline cited 0-4/5)": [row for row in all_rows if row["baseline_cited"] < 5],
        "saturated (baseline cited 5/5)": [row for row in all_rows if row["baseline_cited"] == 5],
    }
    lines = [
        "# Evidence Treatment: Baseline Citation Headroom Diagnosis",
        "",
        "## Scope",
        "",
        f"- v8 manually accepted answer-bearing targets: `{len(rows8)}`",
        f"- v11 manually accepted machine-active targets: `{len(rows11)}`",
        f"- Combined diagnostic rows: `{len(all_rows)}`",
        "- Headroom is defined before treatment from the five saved baseline completions: fewer than five target-cited answers versus five of five.",
        "- This split was chosen after observing prior results. It is a mechanism diagnosis, not a confirmatory treatment estimate.",
        "",
        "## Duplication Effect By Baseline Headroom",
        "",
        "| Experiment | Cohort | N | Wordpos vs baseline | 95% query bootstrap interval | Word | Position |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, rows in (
        ("v8", rows8),
        ("v11", rows11),
        ("combined", all_rows),
    ):
        for cohort, _ in cohorts.items():
            selected = [
                row
                for row in rows
                if (row["baseline_cited"] < 5) == cohort.startswith("headroom")
            ]
            wordpos, interval = format_effect(selected, "duplication")
            word, _ = format_effect(selected, "duplication", metric="simple_word")
            position, _ = format_effect(selected, "duplication", metric="simple_pos")
            lines.append(
                f"| `{name}` | {cohort} | {len(selected)} | {wordpos} | {interval} | {word} | {position} |"
            )
    lines.extend(
        [
            "",
            "## v8 Movement Control",
            "",
            "Only v8 saved a same-evidence movement condition. It moves exact evidence to the opening and removes its original occurrence, whereas duplication keeps the original occurrence.",
            "",
            "| Cohort | N | Movement vs baseline | Duplication vs baseline | Duplication vs movement |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for cohort in cohorts:
        selected = [
            row
            for row in rows8
            if (row["baseline_cited"] < 5) == cohort.startswith("headroom")
        ]
        movement, _ = format_effect(selected, "movement")
        duplication, _ = format_effect(selected, "duplication")
        incremental, _ = format_effect(selected, "duplication", "movement")
        lines.append(
            f"| {cohort} | {len(selected)} | {movement} | {duplication} | {incremental} |"
        )
    lines.extend(
        [
            "",
            "## Per-Query Evidence",
            "",
            "| Experiment | Line | Rank | Baseline cited | Baseline | Duplication | Delta points | Query |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in sorted(all_rows, key=lambda item: (item["experiment"], item["line"])):
        baseline = 100 * score(row["baseline"])
        duplication = 100 * score(row["duplication"])
        query = row["query"].replace("|", "&#124;")
        lines.append(
            f"| `{row['experiment']}` | {row['line']} | {row['rank']} | {row['baseline_cited']}/5 | "
            f"{baseline:.1f} | {duplication:.1f} | {duplication - baseline:+.1f} | {query} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The combined point estimate is sharply larger in the four rows with baseline citation headroom than in the seventeen saturated rows. This is consistent with the mechanism that answer-first duplication mainly helps a target enter answers that otherwise omit it; it does not reliably reallocate citation share once the target is already cited in every completion.",
            "",
            "The evidence remains weak for three reasons. The headroom split is post-hoc, the low-headroom cohort has only four queries, and v8 line 31 is an underspecified `which of the following` query with a near-zero baseline. The wide bootstrap intervals preserve that uncertainty. v16 must therefore predeclare the same split on fresh queries, treat every manually valid answer-bearing target identically, and report both all-screen ITT and answerable-target effects rather than selecting only favorable headroom rows.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
