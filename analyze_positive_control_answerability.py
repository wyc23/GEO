#!/usr/bin/env python3
"""Audit the positive-control effect by strict-screen target answerability."""

import argparse
import hashlib
import json
import statistics
from pathlib import Path


CONDITIONS = (
    "baseline",
    "query_header",
    "low_relevance_evidence",
    "verified_relevant_evidence",
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--positive-control", default="official_geo_qwen36_positive_control.jsonl"
    )
    parser.add_argument(
        "--strict-screen", default="evolved_v6_official_first100_screen.jsonl"
    )
    parser.add_argument(
        "--output", default="POSITIVE_CONTROL_ANSWERABILITY_AUDIT.md"
    )
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def target_score(row, temperature, condition, metric="simple_wordpos"):
    return row["results"][temperature][condition]["evaluations"][metric][
        "target_score"
    ]


def citation_rate(rows, temperature, condition):
    hits = []
    for row in rows:
        target_idx = int(row["target_index"])
        completions = row["results"][temperature][condition]["evaluations"][
            "simple_word"
        ]["per_completion_scores"]
        hits.extend(scores[target_idx] > 0 for scores in completions)
    return statistics.mean(hits) if hits else 0.0


def aggregate(rows, temperature, condition):
    return statistics.mean(
        target_score(row, temperature, condition) for row in rows
    )


def relative(rows, temperature, condition, reference):
    current = aggregate(rows, temperature, condition)
    baseline = aggregate(rows, temperature, reference)
    return 100 * (current - baseline) / baseline if baseline else 0.0


def compact(text, limit=220):
    value = " ".join((text or "").split())
    return value if len(value) <= limit else value[: limit - 3] + "..."


def render(args, rows):
    groups = {
        "strict-screen active": [row for row in rows if row["strict_screen_active"]],
        "strict-screen inactive": [
            row for row in rows if not row["strict_screen_active"]
        ],
    }
    temperatures = tuple(rows[0]["results"])
    lines = [
        "# Positive-Control Answerability Audit",
        "",
        "## Scope",
        "",
        f"- Positive-control artifact: `{args.positive_control}`",
        f"- Positive-control SHA-256: `{sha256(args.positive_control)}`",
        f"- Strict-screen artifact: `{args.strict_screen}`",
        f"- Strict-screen SHA-256: `{sha256(args.strict_screen)}`",
        f"- Cross-matched queries: `{len(rows)}`",
        f"- Strict-screen active: `{len(groups['strict-screen active'])}/{len(rows)}`",
        f"- Strict-screen inactive: `{len(groups['strict-screen inactive'])}/{len(rows)}`",
        "",
        "The strict-screen label comes from the later v6 query-relevance control: it is active only when Qwen returns a grounded, non-abstaining source span under an explicit-answer prompt. It is a stricter model-based proxy for target answerability, not a human gold label.",
        "",
        "## Results",
        "",
        "| Temperature | Group | N | Baseline wordpos | Verified wordpos | Verified vs baseline | Verified vs low evidence | Baseline cited | Verified cited |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for temperature in temperatures:
        for label, subset in groups.items():
            baseline = 100 * aggregate(subset, temperature, "baseline")
            verified = 100 * aggregate(
                subset, temperature, "verified_relevant_evidence"
            )
            lines.append(
                f"| {temperature} | {label} | {len(subset)} | {baseline:.3f} | "
                f"{verified:.3f} | "
                f"{relative(subset, temperature, 'verified_relevant_evidence', 'baseline'):+.1f}% | "
                f"{relative(subset, temperature, 'verified_relevant_evidence', 'low_relevance_evidence'):+.1f}% | "
                f"{100 * citation_rate(subset, temperature, 'baseline'):.1f}% | "
                f"{100 * citation_rate(subset, temperature, 'verified_relevant_evidence'):.1f}% |"
            )

    lines.extend(
        [
            "",
            "## Condition Detail",
            "",
            "| Temperature | Group | Condition | Absolute wordpos | Target cited |",
            "|---:|---|---|---:|---:|",
        ]
    )
    for temperature in temperatures:
        for label, subset in groups.items():
            for condition in CONDITIONS:
                lines.append(
                    f"| {temperature} | {label} | `{condition}` | "
                    f"{100 * aggregate(subset, temperature, condition):.3f} | "
                    f"{100 * citation_rate(subset, temperature, condition):.1f}% |"
                )

    lines.extend(
        [
            "",
            "## Strict-Screen Inactive Examples",
            "",
            "These examples show why exact-substring validation alone is weaker than explicit-answer validation. A passage can be copied exactly while failing to establish the relation asked by the query.",
            "",
            "| Official line | Query | Positive-control selected passage |",
            "|---:|---|---|",
        ]
    )
    for row in groups["strict-screen inactive"]:
        passage = " | ".join(row["evidence_extraction"]["verified_passages"])
        lines.append(
            f"| {row['line']} | {compact(row['query'], 100)} | "
            f"{compact(passage).replace('|', '&#124;')} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "At temperature 0.5, the verified-evidence treatment is much larger in the strict-screen inactive group than in the active group. The inactive group also starts from substantially lower target visibility. This means the aggregate positive-control gain is not solely evidence that already-answering sources became easier to cite; part of it comes from making low-visibility or weakly related target sources look query-relevant by adding a query assertion and selected passages.",
            "",
            "The result does not invalidate the exposure metric or the positive control. It narrows what that control proves: Qwen and the official evaluator respond to query-focused source prefixes, even when exact-substring grounding does not guarantee that the target source explicitly answers the query. Prompt evolution should therefore report both exposure and strict treatment availability, and should not call substring-only passages verified answers.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    rows = load_jsonl(args.positive_control)
    screen = {
        row["original_line"]: row
        for row in load_jsonl(args.strict_screen)
        if row.get("status") == "ok"
    }
    if not rows:
        raise SystemExit("positive-control artifact is empty")
    for row in rows:
        line = row.get("line")
        if line not in screen:
            raise ValueError(f"positive-control line {line} is absent from strict screen")
        row["strict_screen_active"] = bool(screen[line].get("control_active"))
    Path(args.output).write_text(render(args, rows), encoding="utf-8")
    print(f"wrote {args.output} for {len(rows)} cross-matched queries")


if __name__ == "__main__":
    main()
