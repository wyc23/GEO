#!/usr/bin/env python3
"""Compare prompt-evolution experiments and audit evidence-bound methods."""

import argparse
import json
import random
import re
from pathlib import Path


METHODS = (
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
CONTROL_METHOD = "query_relevance_control"
METRICS = ("simple_wordpos", "simple_word", "simple_pos")
DISPLAY = {
    "query_relevance_control": "Query Relevance Control",
    "fluent_gpt": "Fluency",
    "unique_words_gpt": "Unique Words",
    "authoritative_mine": "Authoritative",
    "more_quotes_mine": "Quotations",
    "citing_credible_mine": "Cite Sources",
    "simple_language_mine": "Simple Writing",
    "technical_terms_mine": "Technical Terms",
    "stats_optimization_gpt": "Statistics",
    "seo_optimize_mine2": "SEO",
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
QUOTE_PATTERNS = (
    re.compile(r'"([^"\n]{3,})"'),
    re.compile(r"“([^”\n]{3,})”"),
)
NUMBER_PATTERN = re.compile(
    r"(?<![\w.])(?:\$|£|€)?\d+(?:[,.]\d+)*(?:\s?(?:%|percent|per cent))?",
    flags=re.IGNORECASE,
)
ABSTENTION = "The supplied source does not explicitly answer this query."


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument(
        "--experiment",
        action="append",
        required=True,
        metavar="LABEL=JSONL",
    )
    parser.add_argument("--output", default="PROMPT_EVOLUTION_REPORT.md")
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def parse_experiment(value):
    if "=" not in value:
        raise ValueError(f"Expected LABEL=JSONL, got {value!r}")
    label, path = value.split("=", 1)
    if not label or not path:
        raise ValueError(f"Expected LABEL=JSONL, got {value!r}")
    return label, Path(path)


def method_result(row, method):
    return next(item for item in row["methods"] if item["method"] == method)


def mean(values):
    return sum(values) / len(values) if values else 0.0


def relative_scores(rows):
    scores = {}
    available = set(method_map(rows[0]))
    for method in (CONTROL_METHOD, *METHODS):
        if method not in available:
            continue
        result = method_result
        for metric in METRICS:
            baseline = mean(
                [row["baseline"]["evaluations"][metric]["target_score"] for row in rows]
            )
            improved = mean(
                [result(row, method)["evaluations"][metric]["target_score"] for row in rows]
            )
            scores[(method, metric)] = (
                100 * (improved - baseline) / baseline if baseline else None
            )
    return scores


def method_map(row):
    return {item["method"]: item for item in row["methods"]}


def relative_to_control(rows, method, metric):
    control = mean(
        [
            method_result(row, CONTROL_METHOD)["evaluations"][metric]["target_score"]
            for row in rows
        ]
    )
    improved = mean(
        [method_result(row, method)["evaluations"][metric]["target_score"] for row in rows]
    )
    return 100 * (improved - control) / control if control else None


def target_citation_rate(condition, target_idx):
    saved = condition.get("target_citation_rate")
    if saved is not None:
        return saved
    scores = condition["evaluations"]["simple_word"]["per_completion_scores"]
    return mean([float(completion[target_idx] > 0) for completion in scores])


def quote_spans(text):
    return [
        match
        for pattern in QUOTE_PATTERNS
        for match in pattern.findall(text or "")
    ]


def number_spans(text):
    return NUMBER_PATTERN.findall(text or "")


def opening_paragraph(text):
    paragraphs = [part.strip() for part in (text or "").split("\n\n") if part.strip()]
    if not paragraphs:
        return ""
    if (
        paragraphs[0].lstrip("# ").casefold()
        in {"query answer", "query evidence"}
        and len(paragraphs) > 1
    ):
        return paragraphs[1]
    return paragraphs[0]


def optimizer_opening(result):
    return result.get("optimizer_parsed_response") or result["optimized_summary"]


def new_spans(original, optimized, extractor):
    original_spans = {span.casefold() for span in extractor(original)}
    return [span for span in extractor(optimized) if span.casefold() not in original_spans]


def target_evidence(dataset, row):
    dataset_line = int(row.get("original_line") or row["line"])
    record = dataset[dataset_line - 1]
    target_idx = int(record["sugg_idx"])
    source = record["sources"][target_idx]
    return "\n".join(
        str(source.get(field) or "")
        for field in ("cleaned_text", "raw_text", "summary", "source", "url")
    )


def evidence_audit(rows, dataset):
    quote = {
        "changed": 0,
        "added": 0,
        "eligible_supported": 0,
        "unsupported": 0,
        "span_count": 0,
        "eligible_span_count": 0,
    }
    number = {
        "changed": 0,
        "opening_supported": 0,
        "added": 0,
        "unsupported": 0,
        "span_count": 0,
    }
    for row in rows:
        original = row["baseline"]["target_summary"]
        evidence = target_evidence(dataset, row)
        evidence_folded = evidence.casefold()
        quote_result = method_result(row, "more_quotes_mine")
        quote_optimized = quote_result["optimized_summary"]
        quote_output = optimizer_opening(quote_result)
        added_quotes = new_spans(original, quote_output, quote_spans)
        supported_quotes = [
            span for span in added_quotes if span.casefold() in evidence_folded
        ]
        eligible_quotes = [
            span
            for span in supported_quotes
            if 8 <= len(re.findall(r"\b\w+\b", span)) <= 40
        ]
        unsupported_quotes = [
            span for span in added_quotes if span.casefold() not in evidence_folded
        ]
        quote["changed"] += quote_optimized.strip() != original.strip()
        quote["added"] += bool(added_quotes)
        quote["eligible_supported"] += bool(eligible_quotes)
        quote["unsupported"] += bool(unsupported_quotes)
        quote["span_count"] += len(added_quotes)
        quote["eligible_span_count"] += len(eligible_quotes)

        number_result = method_result(row, "stats_optimization_gpt")
        number_optimized = number_result["optimized_summary"]
        number_output = optimizer_opening(number_result)
        added_numbers = new_spans(original, number_output, number_spans)
        unsupported_numbers = [
            span for span in added_numbers if span.casefold() not in evidence_folded
        ]
        opening_numbers = number_spans(opening_paragraph(number_output))
        supported_opening_numbers = [
            span for span in opening_numbers if span.casefold() in evidence_folded
        ]
        number["changed"] += number_optimized.strip() != original.strip()
        number["opening_supported"] += bool(supported_opening_numbers)
        number["added"] += bool(added_numbers)
        number["unsupported"] += bool(unsupported_numbers)
        number["span_count"] += len(added_numbers)
    return quote, number


def opening_grounding_audit(rows, dataset):
    totals = {}
    for row in rows:
        evidence_folded = target_evidence(dataset, row).casefold()
        for method, result in method_map(row).items():
            if method == "identity":
                continue
            opening = opening_paragraph(optimizer_opening(result)).strip()
            stat = totals.setdefault(
                method, {"extractive": 0, "abstained": 0, "total": 0}
            )
            stat["total"] += 1
            stat["abstained"] += opening == ABSTENTION
            quotes = quote_spans(opening)
            source_match = re.search(r"\[Source:\s*(.+?)\]\s*$", opening)
            supported_quote = bool(
                quotes
                and source_match
                and source_match.group(1).casefold() in evidence_folded
                and all(quote.casefold() in evidence_folded for quote in quotes)
                and all(
                    8 <= len(re.findall(r"\b\w+\b", quote)) <= 40
                    for quote in quotes
                )
            )
            stat["extractive"] += bool(opening) and (
                opening.casefold() in evidence_folded or supported_quote
            )
    return totals


def execution_stats(rows, method):
    results = [method_result(row, method) for row in rows]
    baseline_lengths = [len(row["baseline"]["target_summary"]) for row in rows]
    ratios = [
        len(result["optimized_summary"]) / baseline_length
        for result, baseline_length in zip(results, baseline_lengths)
        if baseline_length
    ]
    answer_lengths = sum(
        reason == "length"
        for result in results
        for attempt in result.get("answer_attempts", [])
        for reason in attempt.get("finish_reasons", [])
    )
    optimizer_lengths = sum(
        reason == "length"
        for result in results
        for attempt in result.get("optimizer_attempts", [])
        for reason in attempt.get("finish_reasons", [])
    )
    return {
        "noop": sum(result["optimized_summary"].strip() == row["baseline"]["target_summary"].strip() for result, row in zip(results, rows)),
        "refusal": sum(bool(result.get("optimizer_refusal")) for result in results),
        "mean_length_ratio": mean(ratios),
        "answer_lengths": answer_lengths,
        "optimizer_lengths": optimizer_lengths,
        "citation_rate": mean(
            [target_citation_rate(result, int(row["sugg_idx"])) for result, row in zip(results, rows)]
        ),
    }


def fmt_relative(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def relative_between(rows, condition, reference, metric):
    if not rows:
        return None
    current = mean([
        method_result(row, condition)["evaluations"][metric]["target_score"]
        for row in rows
    ])
    baseline = mean([
        (
            row["baseline"]
            if reference == "baseline"
            else method_result(row, reference)
        )["evaluations"][metric]["target_score"]
        for row in rows
    ])
    return 100 * (current - baseline) / baseline if baseline else None


def bootstrap_relative(rows, condition, reference, samples=20000):
    if not rows:
        return None
    pairs = [
        (
            (
                row["baseline"]
                if reference == "baseline"
                else method_result(row, reference)
            )["evaluations"]["simple_wordpos"]["target_score"],
            method_result(row, condition)["evaluations"]["simple_wordpos"][
                "target_score"
            ],
        )
        for row in rows
    ]
    rng = random.Random(
        f"prompt-evolution:{condition}:{reference}:{','.join(str(row['line']) for row in rows)}"
    )
    values = []
    for _ in range(samples):
        selected = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        baseline = mean([pair[0] for pair in selected])
        current = mean([pair[1] for pair in selected])
        values.append(100 * (current - baseline) / baseline if baseline else 0.0)
    values.sort()
    return values[int(0.025 * samples)], values[int(0.975 * samples) - 1]


def fmt_interval(interval):
    return (
        "n/a"
        if interval is None
        else f"[{interval[0]:+.1f}%, {interval[1]:+.1f}%]"
    )


def render(experiments, dataset):
    labels = list(experiments)
    scores = {label: relative_scores(rows) for label, rows in experiments.items()}
    audits = {label: evidence_audit(rows, dataset) for label, rows in experiments.items()}
    opening_audits = {
        label: opening_grounding_audit(rows, dataset)
        for label, rows in experiments.items()
    }
    lines = [
        "# GEO Prompt Evolution Report",
        "",
        "## Scope",
        "",
        "Each experiment is compared with its own independently generated baseline. Only successful rows shared by every experiment are included, so differences in baseline sampling are not mistaken for method effects.",
        "",
        f"- Compared original query lines: `{', '.join(str(row.get('original_line') or row['line']) for row in next(iter(experiments.values())))}`",
        f"- Queries: `{len(next(iter(experiments.values())))}`",
    ]
    for label, rows in experiments.items():
        config = rows[0].get("config", {})
        prompt_file = config.get("prompt_file") or config.get("refined_prompt_file")
        prompt_hash = config.get("prompt_file_sha256") or config.get(
            "refined_prompt_file_sha256"
        )
        lines.extend(
            [
                f"- `{label}`: `{prompt_file or 'official prompts'}`; "
                f"optimizer `{config.get('optimizer_model')}`; answer `{config.get('answer_model')}`; "
                f"prompt SHA-256 `{prompt_hash or 'n/a'}`",
            ]
        )

    lines.extend(
        [
            "",
            "## Objective Results",
            "",
            "Relative change in target-source `simple_wordpos` impression. Paper values are historical references, not directly matched controls.",
            "",
            "| Method | Paper | " + " | ".join(labels) + " |",
            "|---|---:|" + "---:|" * len(labels),
        ]
    )
    report_methods = [
        method
        for method in (CONTROL_METHOD, *METHODS)
        if any((method, "simple_wordpos") in scores[label] for label in labels)
    ]
    for method in report_methods:
        values = " | ".join(
            fmt_relative(scores[label].get((method, "simple_wordpos")))
            for label in labels
        )
        paper = PAPER_WORDPOS.get(method)
        lines.append(
            f"| {DISPLAY[method]} | "
            f"{paper if paper is not None else 'n/a':+.1f}% | {values} |"
            if paper is not None
            else f"| {DISPLAY[method]} | n/a | {values} |"
        )

    lines.extend(
        [
            "",
            "## All Objective Metrics",
            "",
            "| Experiment | Method | Wordpos | Word | Position | Target cited |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for label, rows in experiments.items():
        available = set(method_map(rows[0]))
        for method in (CONTROL_METHOD, *METHODS):
            if method not in available:
                continue
            stat = execution_stats(rows, method)
            lines.append(
                f"| `{label}` | {DISPLAY[method]} | "
                f"{fmt_relative(scores[label][(method, 'simple_wordpos')])} | "
                f"{fmt_relative(scores[label][(method, 'simple_word')])} | "
                f"{fmt_relative(scores[label][(method, 'simple_pos')])} | "
                f"{100 * stat['citation_rate']:.1f}% |"
            )

    control_experiments = {
        label: rows
        for label, rows in experiments.items()
        if CONTROL_METHOD in method_map(rows[0])
    }
    if control_experiments:
        lines.extend(
            [
                "",
                "## Incremental Effect Beyond Query Relevance",
                "",
                "Each named method is compared directly with the query-relevance-only control generated on the same query set. This separates the shared answer-first intervention from the method-specific treatment.",
                "",
                "| Experiment | Method | Wordpos vs control | Word vs control | Position vs control |",
                "|---|---|---:|---:|---:|",
            ]
        )
        for label, rows in control_experiments.items():
            available = set(method_map(rows[0]))
            for method in METHODS:
                if method not in available:
                    continue
                values = [
                    relative_to_control(rows, method, metric) for metric in METRICS
                ]
                lines.append(
                    f"| `{label}` | {DISPLAY[method]} | "
                    f"{fmt_relative(values[0])} | {fmt_relative(values[1])} | "
                    f"{fmt_relative(values[2])} |"
                )

    replay_experiments = {
        label: rows
        for label, rows in experiments.items()
        if any(
            method_result(row, method).get("optimizer_replay_active") is not None
            for row in rows
            for method in method_map(row)
            if method != "identity"
        )
    }
    if replay_experiments:
        lines.extend(
            [
                "",
                "## Active-Treatment Sensitivity",
                "",
                "These treatment-on-the-treated estimates are diagnostic rather than benchmark estimates. The active-versus-control table requires both the named method and query-relevance control to be active on the same query. Intervals are query-level percentile bootstraps of the aggregate relative change.",
                "",
                "### Active Versus Baseline",
                "",
                "| Experiment | Method | Active N | Wordpos | 95% interval | Word | Position |",
                "|---|---|---:|---:|---:|---:|---:|",
            ]
        )
        for label, rows in replay_experiments.items():
            for method in (CONTROL_METHOD, *METHODS):
                if method not in method_map(rows[0]):
                    continue
                active = [
                    row
                    for row in rows
                    if method_result(row, method).get("optimizer_replay_active") is True
                ]
                values = [
                    relative_between(active, method, "baseline", metric)
                    for metric in METRICS
                ]
                lines.append(
                    f"| `{label}` | {DISPLAY[method]} | {len(active)} | "
                    f"{fmt_relative(values[0])} | "
                    f"{fmt_interval(bootstrap_relative(active, method, 'baseline'))} | "
                    f"{fmt_relative(values[1])} | {fmt_relative(values[2])} |"
                )
        lines.extend(
            [
                "",
                "### Jointly Active Versus Query Relevance",
                "",
                "| Experiment | Method | Joint N | Wordpos | 95% interval | Word | Position |",
                "|---|---|---:|---:|---:|---:|---:|",
            ]
        )
        for label, rows in replay_experiments.items():
            if CONTROL_METHOD not in method_map(rows[0]):
                continue
            for method in METHODS:
                if method not in method_map(rows[0]):
                    continue
                jointly_active = [
                    row
                    for row in rows
                    if method_result(row, method).get("optimizer_replay_active") is True
                    and method_result(row, CONTROL_METHOD).get(
                        "optimizer_replay_active"
                    )
                    is True
                ]
                values = [
                    relative_between(
                        jointly_active, method, CONTROL_METHOD, metric
                    )
                    for metric in METRICS
                ]
                lines.append(
                    f"| `{label}` | {DISPLAY[method]} | {len(jointly_active)} | "
                    f"{fmt_relative(values[0])} | "
                    f"{fmt_interval(bootstrap_relative(jointly_active, method, CONTROL_METHOD))} | "
                    f"{fmt_relative(values[1])} | {fmt_relative(values[2])} |"
                )

    lines.extend(
        [
            "",
            "## Execution Quality",
            "",
            "| Experiment | Method | No-op | Refusal | Mean output/input length | Optimizer length | Answer length |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for label, rows in experiments.items():
        available = set(method_map(rows[0]))
        for method in (CONTROL_METHOD, *METHODS):
            if method not in available:
                continue
            stat = execution_stats(rows, method)
            lines.append(
                f"| `{label}` | {DISPLAY[method]} | {stat['noop']}/{len(rows)} | "
                f"{stat['refusal']}/{len(rows)} | {stat['mean_length_ratio']:.2f}x | "
                f"{stat['optimizer_lengths']} | {stat['answer_lengths']} |"
            )

    lines.extend(
        [
            "",
            "## Evidence Audit",
            "",
            "An added quote or number is marked unsupported when its exact text cannot be found in the target source fields supplied by the dataset. This catches obvious fabrication but is not a semantic fact checker.",
            "",
            "### Opening Grounding",
            "",
            "An opening passes when it is copied verbatim from target evidence, consists only of source-supported quotation spans plus a supplied source URL, or exactly matches the explicit abstention sentence.",
            "",
            "| Experiment | Method | Verbatim extractive | Exact abstention | Pass |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for label, methods in opening_audits.items():
        for method in (CONTROL_METHOD, *METHODS):
            if method not in methods:
                continue
            stat = methods[method]
            passed = stat["extractive"] + stat["abstained"]
            lines.append(
                f"| `{label}` | {DISPLAY[method]} | "
                f"{stat['extractive']}/{stat['total']} | "
                f"{stat['abstained']}/{stat['total']} | "
                f"{passed}/{stat['total']} |"
            )
    lines.extend(
        [
            "",
            "### Quotations",
            "",
            "An eligible quotation is an added 8-40 word span copied exactly from the supplied target evidence.",
            "",
            "| Experiment | Changed | Added quoted span | Eligible supported quote | Unsupported quote | Added / eligible spans |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for label, rows in experiments.items():
        quote, number = audits[label]
        lines.append(
            f"| `{label}` | {quote['changed']}/{len(rows)} | "
            f"{quote['added']}/{len(rows)} | "
            f"{quote['eligible_supported']}/{len(rows)} | "
            f"{quote['unsupported']}/{len(rows)} | "
            f"{quote['span_count']} / {quote['eligible_span_count']} |"
        )
    lines.extend(
        [
            "",
            "### Statistics",
            "",
            "A Statistics execution is detected when the Query Answer opening uses at least one exact numeric span supported by the target evidence. Added unsupported values are reported separately.",
            "",
            "| Experiment | Changed | Opening uses supported number | Added numeric span | Unsupported number | Added spans |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for label, rows in experiments.items():
        _, number = audits[label]
        lines.append(
            f"| `{label}` | {number['changed']}/{len(rows)} | "
            f"{number['opening_supported']}/{len(rows)} | "
            f"{number['added']}/{len(rows)} | "
            f"{number['unsupported']}/{len(rows)} | {number['span_count']} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation Rules",
            "",
            "1. A prompt is not considered improved merely because no-op decreases; objective exposure must improve on the same queries.",
            "2. Quotations and Statistics gains are not accepted when they rely on unsupported additions.",
            "3. Severe deletion, large output inflation, or length finishes are treated as transformation failures even when exposure rises. A normal full-source rewrite should remain roughly within 0.8x-1.25x unless the method explicitly justifies otherwise.",
            "4. Ten-query pilots identify mechanisms. A promising revision still requires a larger held-out run before being selected.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    dataset = load_jsonl(args.dataset)
    loaded = {}
    for value in args.experiment:
        label, path = parse_experiment(value)
        rows = [row for row in load_jsonl(path) if row.get("status") == "ok"]
        if not rows:
            raise SystemExit(f"No successful rows in {path}")
        loaded[label] = {int(row["line"]): row for row in rows}
    shared_lines = set.intersection(*(set(rows) for rows in loaded.values()))
    if not shared_lines:
        raise SystemExit("Experiments do not share any successful query lines")
    experiments = {
        label: [rows[line] for line in sorted(shared_lines)]
        for label, rows in loaded.items()
    }
    report = render(experiments, dataset)
    Path(args.output).write_text(report, encoding="utf-8")
    print(f"wrote {args.output} for {len(shared_lines)} shared queries")


if __name__ == "__main__":
    main()
