#!/usr/bin/env python3
"""Analyze v8 effects against the manual semantic audit of machine-active rows."""

import argparse
import random
import statistics
from pathlib import Path

from run_evolved_prompt_v8_experiment import CONDITIONS, METRICS, load_jsonl


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--experiment-jsonl",
        default="evolved_prompt_v8_qwen36_official_first50.jsonl",
    )
    parser.add_argument(
        "--audit-jsonl",
        default="evolved_v8_official_first50_manual_audit.jsonl",
    )
    parser.add_argument(
        "--output",
        default="EVOLVED_PROMPT_V8_MANUAL_AUDIT_EFFECTS.md",
    )
    parser.add_argument("--expected-rows", type=int, default=50)
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    return parser.parse_args()


def target_score(row, condition, metric):
    return row["results"][condition]["evaluations"][metric]["target_score"]


def relative_from_pairs(pairs):
    if not pairs:
        return None
    reference = statistics.mean(pair[0] for pair in pairs)
    current = statistics.mean(pair[1] for pair in pairs)
    return 100 * (current - reference) / reference if reference else None


def condition_pairs(rows, condition, reference, metric):
    return [
        (target_score(row, reference, metric), target_score(row, condition, metric))
        for row in rows
    ]


def strict_itt_pairs(rows, accepted_lines, condition, reference, metric):
    pairs = []
    for row in rows:
        reference_score = target_score(row, reference, metric)
        current_score = (
            target_score(row, condition, metric)
            if row["line"] in accepted_lines
            else target_score(row, "baseline", metric)
        )
        pairs.append((reference_score, current_score))
    return pairs


def bootstrap_interval(pairs, samples, seed):
    if not pairs or not statistics.mean(pair[0] for pair in pairs):
        return None
    rng = random.Random(seed)
    values = []
    for _ in range(samples):
        selected = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        value = relative_from_pairs(selected)
        if value is not None:
            values.append(value)
    if not values:
        return None
    values.sort()
    return (
        values[int(0.025 * len(values))],
        values[max(0, int(0.975 * len(values)) - 1)],
    )


def fmt(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def fmt_interval(value):
    return "n/a" if value is None else f"[{value[0]:+.1f}%, {value[1]:+.1f}%]"


def citation_rate(rows, condition):
    hits = 0
    total = 0
    for row in rows:
        target_index = row["target_index"]
        scores = row["results"][condition]["evaluations"]["simple_word"][
            "per_completion_scores"
        ]
        hits += sum(completion[target_index] > 0 for completion in scores)
        total += len(scores)
    return hits / total if total else None


def comparison_rows(population, rows, samples):
    comparisons = [
        ("v8 expanded vs baseline", "v8_expanded_evidence", "baseline"),
        ("v8 expanded vs query header", "v8_expanded_evidence", "query_header"),
        ("v8 expanded vs v7 movement", "v8_expanded_evidence", "v7_promoted_evidence"),
        ("v7 movement vs baseline", "v7_promoted_evidence", "baseline"),
        ("query header vs baseline", "query_header", "baseline"),
    ]
    rendered = []
    for label, condition, reference in comparisons:
        pairs = condition_pairs(rows, condition, reference, "simple_wordpos")
        rendered.append(
            (
                population,
                label,
                len(rows),
                fmt(relative_from_pairs(pairs)),
                fmt_interval(
                    bootstrap_interval(
                        pairs,
                        samples,
                        f"v8-manual:{population}:{condition}:{reference}",
                    )
                ),
            )
        )
    return rendered


def validate_inputs(rows, audit_rows, expected_rows):
    if len(rows) != expected_rows:
        raise ValueError(f"expected {expected_rows} successful experiment rows, got {len(rows)}")
    if len({row["line"] for row in rows}) != len(rows):
        raise ValueError("duplicate experiment lines")
    labels = {row["line"]: row for row in audit_rows}
    if len(labels) != len(audit_rows):
        raise ValueError("duplicate manual audit lines")
    active_lines = {row["line"] for row in rows if row["screen"].get("active")}
    if set(labels) != active_lines:
        raise ValueError(
            "manual labels must cover exactly the machine-active lines: "
            f"missing={sorted(active_lines - set(labels))}, "
            f"extra={sorted(set(labels) - active_lines)}"
        )
    invalid_states = {row.get("state") for row in audit_rows} - {
        "accept",
        "reject_strict",
    }
    if invalid_states:
        raise ValueError(f"invalid manual audit states: {sorted(invalid_states)}")
    for row in rows:
        if set(row["results"]) != set(CONDITIONS):
            raise ValueError(f"line {row['line']} has incomplete conditions")
    return labels


def render_report(args, rows, labels):
    accepted_lines = {
        line for line, label in labels.items() if label["state"] == "accept"
    }
    rejected_lines = set(labels) - accepted_lines
    machine_active = [row for row in rows if row["line"] in labels]
    accepted = [row for row in rows if row["line"] in accepted_lines]
    rejected = [row for row in rows if row["line"] in rejected_lines]
    controlled = [row for row in accepted if row["screen"].get("low_control_valid")]

    lines = [
        "# Evolved Prompt v8 Manual-Audit Effect Analysis",
        "",
        "## Scope",
        "",
        f"- Experiment rows: `{len(rows)}/{args.expected_rows}`",
        f"- Machine-active rows: `{len(machine_active)}`",
        f"- Manually accepted active rows: `{len(accepted)}`",
        f"- Strictly rejected machine-active rows: `{len(rejected)}`",
        f"- Accepted rows with valid low-relevance controls: `{len(controlled)}`",
        f"- Manual labels: `{args.audit_jsonl}`",
        "- The manual audit is post-hoc and is reported as sensitivity analysis, not as a replacement for the preregistered machine-gated ITT result.",
        "",
        "## Active-Group Effects",
        "",
        "| Population | Comparison | N | Relative change | 95% query bootstrap interval |",
        "|---|---|---:|---:|---:|",
    ]
    rendered = []
    for population, subset in [
        ("Machine active", machine_active),
        ("Manual accept", accepted),
        ("Manual reject", rejected),
    ]:
        rendered.extend(comparison_rows(population, subset, args.bootstrap_samples))
    for population, label, count, effect, interval in rendered:
        lines.append(f"| {population} | {label} | {count} | {effect} | {interval} |")

    low_pairs = condition_pairs(
        controlled,
        "v8_expanded_evidence",
        "low_relevance_evidence",
        "simple_wordpos",
    )
    low_interval = bootstrap_interval(
        low_pairs,
        args.bootstrap_samples,
        "v8-manual:accepted:v8:low",
    )
    lines.extend(
        [
            "",
            "## Accepted Low-Relevance Control",
            "",
            "| Comparison | N | Relative change | 95% query bootstrap interval |",
            "|---|---:|---:|---:|",
            f"| v8 expanded vs low evidence | {len(controlled)} | {fmt(relative_from_pairs(low_pairs))} | {fmt_interval(low_interval)} |",
            "",
            "## Strict-Gate ITT Sensitivity",
            "",
            "For this sensitivity analysis, v7/v8/low conditions on every row not manually accepted are replaced by that row's saved baseline score, exactly modeling an audited no-op. The actual generated answers remain unchanged in the primary artifact.",
            "",
            "| Condition | Metric | Relative vs baseline | 95% query bootstrap interval |",
            "|---|---|---:|---:|",
        ]
    )
    for condition in (
        "low_relevance_evidence",
        "v7_promoted_evidence",
        "v8_expanded_evidence",
    ):
        for metric in METRICS:
            pairs = strict_itt_pairs(rows, accepted_lines, condition, "baseline", metric)
            interval = bootstrap_interval(
                pairs,
                args.bootstrap_samples,
                f"v8-manual:strict-itt:{condition}:{metric}",
            )
            lines.append(
                f"| `{condition}` | `{metric}` | {fmt(relative_from_pairs(pairs))} | {fmt_interval(interval)} |"
            )

    lines.extend(
        [
            "",
            "## Absolute Exposure And Citation",
            "",
            "| Population | Condition | Wordpos absolute | Target cited |",
            "|---|---|---:|---:|",
        ]
    )
    for population, subset in [
        ("Manual accept", accepted),
        ("Manual reject", rejected),
    ]:
        for condition in CONDITIONS:
            absolute = (
                statistics.mean(
                    target_score(row, condition, "simple_wordpos") for row in subset
                )
                if subset
                else None
            )
            cited = citation_rate(subset, condition)
            absolute_text = "n/a" if absolute is None else f"{100 * absolute:.3f}"
            cited_text = "n/a" if cited is None else f"{100 * cited:.1f}%"
            lines.append(
                f"| {population} | `{condition}` | {absolute_text} | {cited_text} |"
            )

    lines.extend(
        [
            "",
            "The main diagnostic is whether the v8 effect is larger on manually accepted evidence than on semantic false positives and whether it exceeds query-header, v7 movement, and length-matched low-evidence controls. A gain concentrated in rejected rows would indicate query-signaling rather than supported answer evidence.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    rows = [row for row in load_jsonl(args.experiment_jsonl) if row.get("status") == "ok"]
    audit_rows = load_jsonl(args.audit_jsonl)
    labels = validate_inputs(rows, audit_rows, args.expected_rows)
    report = render_report(args, rows, labels)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
