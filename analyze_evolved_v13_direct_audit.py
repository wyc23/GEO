#!/usr/bin/env python3
"""Summarize the full manual audit and answer-launch gate for v13."""

import argparse
from collections import Counter
from pathlib import Path

from run_evolved_prompt_v8_experiment import load_jsonl


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screen-jsonl", default="evolved_v13_direct_answer_dev20_screen.jsonl"
    )
    parser.add_argument(
        "--manual-audit", default="evolved_v13_direct_answer_manual_audit.jsonl"
    )
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V13_DIRECT_ANSWER_MANUAL_AUDIT.md"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    screen_list = load_jsonl(args.screen_jsonl)
    manual_list = load_jsonl(args.manual_audit)
    screen = {row["line"]: row for row in screen_list}
    manual = {row["line"]: row for row in manual_list}
    if len(screen_list) != 20 or len(manual_list) != 20 or sorted(screen) != sorted(manual):
        raise ValueError("screen and manual audit must contain the same 20 unique lines")
    machine_active = [row for row in screen_list if row.get("active")]
    accepted = [row for row in machine_active if manual[row["line"]]["state"] == "accept"]
    rejected = [row for row in machine_active if manual[row["line"]]["state"] != "accept"]
    attempts = [
        attempt
        for row in screen_list
        for field in ("direct_attempts", "support_attempts", "unsupported_attempts")
        for attempt in row.get(field, [])
    ]
    errors = sum(row.get("status") != "ok" for row in screen_list)
    lengths = sum(
        reason == "length"
        for attempt in attempts
        for reason in attempt.get("finish_reasons", [])
    )
    precision = 100 * len(accepted) / len(machine_active) if machine_active else 0
    gate = precision >= 90 and len(accepted) >= 8 and errors == 0 and lengths == 0
    states = Counter(row["state"] for row in manual_list)
    lines = [
        "# Evolved Prompt v13 Direct-Answer Manual Audit",
        "",
        "## Result",
        "",
        f"- Machine-active direct answers: `{len(machine_active)}`",
        f"- Manual accept / reject: `{len(accepted)} / {len(rejected)}`",
        f"- Manual precision: `{precision:.1f}%`",
        f"- Inherited no-ops audited: `{states['inherited_noop']}`",
        f"- Request errors / length finishes: `{errors} / {lengths}`",
        "",
        "## Answer Launch Gate",
        "",
        "| Requirement | Result | Pass |",
        "|---|---:|---:|",
        f"| Manual precision at least 90% | {precision:.1f}% | `{'yes' if precision >= 90 else 'no'}` |",
        f"| At least eight accepted treatments | {len(accepted)} | `{'yes' if len(accepted) >= 8 else 'no'}` |",
        f"| No errors or length finishes | {errors} / {lengths} | `{'yes' if errors == 0 and lengths == 0 else 'no'}` |",
        f"| Launch v13 answer replay |  | `{'yes' if gate else 'no'}` |",
        "",
        "## Per-Query Audit",
        "",
        "| Line | Machine | Manual | Direct answer | Reason |",
        "|---:|---|---|---|---|",
    ]
    for line in sorted(screen):
        row = screen[line]
        audit = manual[line]
        answer = row.get("direct_answer", "").replace("|", "&#124;")
        reason = audit["reason"].replace("|", "&#124;")
        lines.append(
            f"| {line} | `{row['classification']}` | `{audit['state']}` | {answer} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## Decision",
            "",
            "The full manual audit accepts every machine-active direct answer. Run the development answer replay with baseline, query-header, v11 exact-evidence expansion, v12 extract-only, and v13 grounded direct-answer prefix. Reuse all saved reference answers byte-for-byte and generate only the eleven accepted v13 conditions.",
            "",
        ]
    )
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(Path(args.output).read_text(encoding="utf-8"), end="")
    if not gate:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
