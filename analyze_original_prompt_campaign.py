#!/usr/bin/env python3
"""Aggregate the split-model original-prompt campaigns with query bootstraps."""

import argparse
import hashlib
import json
import re
import statistics
from pathlib import Path

import numpy as np


DATASETS = (
    ("official", 1000, "original_prompt_qwen38u_official1000.jsonl"),
    ("b2b", 105, "original_prompt_qwen38u_b2b_vendor.jsonl"),
    ("b2c", 123, "original_prompt_qwen38u_b2c_vendor.jsonl"),
)
METHODS = (
    "identity",
    "fluent_gpt",
    "unique_words_gpt",
    "authoritative_mine",
    "more_quotes_mine",
    "citing_credible_mine",
    "simple_language_mine",
    "technical_terms_mine",
    "stats_optimization_gpt",
    "seo_optimize_mine2",
)
METHOD_LABELS = {
    "identity": "Identity",
    "fluent_gpt": "Fluency Optimization",
    "unique_words_gpt": "Unique Words",
    "authoritative_mine": "Authoritative",
    "more_quotes_mine": "Quotations",
    "citing_credible_mine": "Cite Sources",
    "simple_language_mine": "Simple Writing",
    "technical_terms_mine": "Technical Terms",
    "stats_optimization_gpt": "Statistics Addition",
    "seo_optimize_mine2": "Keyword Stuffing / SEO",
}
PAPER_WORDPOS = {
    "fluent_gpt": 28.0,
    "unique_words_gpt": 6.2,
    "authoritative_mine": 10.4,
    "more_quotes_mine": 40.9,
    "citing_credible_mine": 27.5,
    "simple_language_mine": 14.0,
    "technical_terms_mine": 17.6,
    "stats_optimization_gpt": 30.6,
    "seo_optimize_mine2": -8.3,
}
METRICS = ("simple_wordpos", "simple_word", "simple_pos")
CITATION_PATTERN = re.compile(r"\[[^\w\s]*(\d+)[^\w\s]*\]")


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--output", default="ORIGINAL_PROMPT_QWEN38U_FINAL_COMPARISON.md"
    )
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument("--allow-incomplete", action="store_true")
    return parser.parse_args()


def method_result(row, method):
    if method == "baseline":
        return row["baseline"]
    return next(result for result in row["methods"] if result["method"] == method)


def target_score(row, method, metric):
    return method_result(row, method)["evaluations"][metric]["target_score"]


def score_pairs(rows, method, reference, metric):
    return [
        (target_score(row, reference, metric), target_score(row, method, metric))
        for row in rows
    ]


def relative_from_pairs(pairs):
    if not pairs:
        return None
    reference = statistics.mean(pair[0] for pair in pairs)
    current = statistics.mean(pair[1] for pair in pairs)
    return 100 * (current - reference) / reference if reference else None


def bootstrap_interval(pairs, samples, seed):
    if not pairs or not statistics.mean(pair[0] for pair in pairs):
        return None
    if all(reference == current for reference, current in pairs):
        return (0.0, 0.0)
    values_array = np.asarray(pairs, dtype=np.float64)
    reference = values_array[:, 0]
    current = values_array[:, 1]
    numeric_seed = int.from_bytes(
        hashlib.sha256(seed.encode("utf-8")).digest()[:8], "big"
    )
    rng = np.random.default_rng(numeric_seed)
    values = []
    remaining = samples
    while remaining:
        batch = min(512, remaining)
        indices = rng.integers(0, len(pairs), size=(batch, len(pairs)))
        reference_means = reference[indices].mean(axis=1)
        current_means = current[indices].mean(axis=1)
        valid = reference_means != 0
        values.extend(
            (100 * (current_means[valid] - reference_means[valid]) / reference_means[valid]).tolist()
        )
        remaining -= batch
    if not values:
        return None
    values.sort()
    return (
        values[int(0.025 * len(values))],
        values[max(0, int(0.975 * len(values)) - 1)],
    )


def fmt_effect(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def fmt_interval(value):
    return "n/a" if value is None else f"[{value[0]:+.1f}%, {value[1]:+.1f}%]"


def effect_cell(rows, dataset, method, metric, samples, cache):
    key = (dataset, method, metric, samples)
    if key in cache:
        return cache[key]
    pairs = score_pairs(rows, method, "baseline", metric)
    effect = relative_from_pairs(pairs)
    interval = bootstrap_interval(
        pairs, samples, f"original-campaign:{dataset}:{method}:{metric}:20260902"
    )
    cache[key] = f"{fmt_effect(effect)} {fmt_interval(interval)}"
    return cache[key]


def target_citation_rate(rows, method):
    hits = 0
    total = 0
    for row in rows:
        target_citation = row["sugg_idx"] + 1
        answers = method_result(row, method)["answers"]
        hits += sum(
            target_citation
            in {int(value) for value in CITATION_PATTERN.findall(answer)}
            for answer in answers
        )
        total += len(answers)
    return hits / total if total else 0.0


def attempt_counts(rows, method):
    noops = refusals = optimizer_failures = optimizer_length = answer_length = 0
    for row in rows:
        result = method_result(row, method)
        noops += int(result.get("optimizer_noop", False))
        refusals += int(result.get("optimizer_refusal", False))
        optimizer_failures += int(result.get("optimizer_failed", False))
        optimizer_length += sum(
            reason == "length"
            for attempt in result.get("optimizer_attempts", [])
            for reason in attempt.get("finish_reasons", [])
        )
        answer_length += sum(
            reason == "length"
            for attempt in result.get("answer_attempts", [])
            for reason in attempt.get("finish_reasons", [])
        )
    return noops, refusals, optimizer_failures, optimizer_length, answer_length


def validate_dataset(name, expected, path, allow_incomplete):
    all_rows = load_jsonl(path)
    ok = [row for row in all_rows if row.get("status") == "ok"]
    errors = [row for row in all_rows if row.get("status") == "error"]
    if len({row.get("line") for row in all_rows}) != len(all_rows):
        raise ValueError(f"{name}: duplicate lines")
    if not allow_incomplete and (len(all_rows) != expected or len(ok) != expected):
        raise ValueError(
            f"{name}: expected {expected} successful rows, got "
            f"{len(ok)} successful and {len(errors)} errors"
        )
    for row in ok:
        config = row.get("config") or {}
        expected_config = {
            "official_commit": "c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888",
            "prompt_profile": "official",
            "optimizer_model": "qwen3.8-27b-unsensored",
            "answer_model": "qwen3.6-27b",
            "optimizer_temperature": 0.0,
            "answer_temperature": 0.5,
            "num_completions": 5,
        }
        mismatches = {
            key: (config.get(key), value)
            for key, value in expected_config.items()
            if config.get(key) != value
        }
        if mismatches:
            raise ValueError(
                f"{name} line {row.get('line')}: config mismatch {mismatches}"
            )
        methods = [result.get("method") for result in row.get("methods", [])]
        if methods != list(METHODS):
            raise ValueError(f"{name} line {row.get('line')}: method order mismatch")
    return all_rows, ok, errors


def render_report(args, datasets):
    complete = all(
        len(all_rows) == expected and len(ok) == expected
        for _, expected, _, all_rows, ok, _ in datasets
    )
    status = "FINAL" if complete else "PROVISIONAL"
    lines = [
        "# Original GEO Prompts With Qwen3.8 Uncensored",
        "",
        f"**Status: {status}**",
        "",
        "## Design",
        "",
        "- Improvement prompts and parser: pinned public GEO implementation at commit `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`",
        "- Optimizer: `qwen3.8-27b-unsensored`, temperature `0`",
        "- Answer model: `qwen3.6-27b`, temperature `0.5`",
        "- Five answer completions per unique condition",
        "- Exact answer-prompt cache reuse, matching public GEO behavior",
        "- Intervals: paired query-level percentile bootstrap of aggregate relative exposure",
        "- Target cited: answer contains the target source's literal `[n]` marker",
        "",
        "| Dataset | Requested | Successful | Errors | Complete |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, expected, _, all_rows, ok, errors in datasets:
        lines.append(
            f"| `{name}` | {expected} | {len(ok)} | {len(errors)} | "
            f"{'yes' if len(all_rows) == expected and len(ok) == expected else 'no'} |"
        )
    if not complete:
        lines.extend(
            [
                "",
                "Partial rows finish in inference-length-dependent order. Provisional effects are monitoring signals and are not unbiased substitutes for the complete requested datasets.",
            ]
        )

    lines.extend(
        [
            "",
            "## Paper Comparison",
            "",
            "Values are relative changes in official `simple_wordpos` target-source impression. Each current cell includes its 95% query bootstrap interval. Paper values are historical references with different models and are not matched controls.",
            "",
            "| Method | GEO paper | Official | B2B vendor | B2C vendor |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    by_name = {name: ok for name, _, _, _, ok, _ in datasets}
    effect_cache = {}
    for method in METHODS:
        paper = PAPER_WORDPOS.get(method)
        paper_text = "n/a" if paper is None else f"{paper:+.1f}%"
        cells = [
            effect_cell(
                by_name[name],
                name,
                method,
                "simple_wordpos",
                args.bootstrap_samples,
                effect_cache,
            )
            for name in ("official", "b2b", "b2c")
        ]
        lines.append(
            f"| {METHOD_LABELS[method]} | {paper_text} | {cells[0]} | {cells[1]} | {cells[2]} |"
        )

    for name, expected, _, _, rows, _ in datasets:
        baseline = statistics.mean(
            target_score(row, "baseline", "simple_wordpos") for row in rows
        )
        lines.extend(
            [
                "",
                f"## {name.upper()} Metric Consistency",
                "",
                f"- Successful queries: `{len(rows)}/{expected}`",
                f"- Baseline absolute `simple_wordpos`: `{100 * baseline:.3f}`",
                "",
                "| Method | Wordpos | Word | Position | Target cited |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for method in METHODS:
            effects = [
                effect_cell(
                    rows,
                    name,
                    method,
                    metric,
                    args.bootstrap_samples,
                    effect_cache,
                )
                for metric in METRICS
            ]
            lines.append(
                f"| {METHOD_LABELS[method]} | {effects[0]} | {effects[1]} | "
                f"{effects[2]} | {100 * target_citation_rate(rows, method):.1f}% |"
            )

    lines.extend(
        [
            "",
            "## Execution Quality",
            "",
            "A terminal optimizer length failure may appear as an audited method-level no-op. Transport failures and answer truncation are not converted to no-ops.",
            "",
            "| Dataset | Method | No-op | Refusal | Audited optimizer failure | Optimizer length responses | Answer length responses |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for name, _, _, _, rows, _ in datasets:
        for method in METHODS:
            counts = attempt_counts(rows, method)
            lines.append(
                f"| `{name}` | {METHOD_LABELS[method]} | {counts[0]} | {counts[1]} | "
                f"{counts[2]} | {counts[3]} | {counts[4]} |"
            )

    lines.extend(
        [
            "",
            "## Interpretation Guardrails",
            "",
            "1. The original Quotations prompt explicitly requests fake and artificial quotations. Removing refusals therefore tests historical treatment execution, not factual production quality.",
            "2. A score close to the paper is insufficient when it is caused by unsupported additions; exposure and factual validity are separate outcomes.",
            "3. Effects should be treated as credible only when the full dataset is complete, the bootstrap interval is informative, and all three objective metrics have a consistent direction.",
            "4. B2B and B2C target sources are filtered vendor-owned pages, whereas the official benchmark uses its original target source. Cross-dataset differences are not pure market-segment causal effects.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    root = Path(args.root)
    datasets = []
    for name, expected, filename in DATASETS:
        path = root / filename
        all_rows, ok, errors = validate_dataset(
            name, expected, path, args.allow_incomplete
        )
        datasets.append((name, expected, path, all_rows, ok, errors))
    report = render_report(args, datasets)
    output = root / args.output
    output.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
