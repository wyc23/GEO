#!/usr/bin/env python3
"""Screen official GEO queries for grounded active prompt treatments."""

import argparse
import copy
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from official_geo_prompt_profiles import (
    build_structured_target_evidence,
    load_refined_prompt_profile,
    render_refined_user_prompt,
)
from run_geo_split_model_experiment import (
    OPTIMIZER_ABSTENTION,
    normalized,
    promoted_spans,
    source_text,
)
from run_official_geo_qwen_reproduction import (
    official_summary_parser,
    request_chat,
    sha256_file,
)


METHODS = (
    "query_relevance_control",
    "more_quotes_mine",
    "stats_optimization_gpt",
)


def classify_result(result, min_quote_spans=1):
    spans = result.get("promoted_spans") or []
    if not spans and result.get("promoted_span"):
        spans = [result["promoted_span"]]
    span = spans[0] if spans else ""
    grounded_nonabstain = (
        not result.get("abstained")
        and bool(span)
        and not result.get("grounding_error")
    )
    method = result.get("method")
    active = grounded_nonabstain
    if method == "more_quotes_mine":
        opening = result.get("optimizer_parsed_response") or ""
        quote_matches = [
            next(value for value in match.groups() if value is not None)
            for match in re.finditer(r'"([^"\n]+)"|“([^”\n]+)”', opening)
        ]
        active = bool(
            grounded_nonabstain
            and len(spans) >= min_quote_spans
            and all(item in quote_matches for item in spans)
            and all(8 <= len(re.findall(r"\b\w+\b", item)) <= 40 for item in spans)
            and "[Source:" in opening
        )
    elif method == "stats_optimization_gpt":
        active = grounded_nonabstain and bool(re.search(r"\d", span))
    result["grounded_nonabstain"] = grounded_nonabstain
    result["active"] = active
    result["method_adherent"] = active or bool(result.get("abstained"))


def classify_row(row, min_quote_spans=1):
    if row.get("status") != "ok":
        return row
    for result in row.get("methods", []):
        classify_result(result, min_quote_spans)
    by_method = {item["method"]: item for item in row["methods"]}
    row["quote_active"] = by_method["more_quotes_mine"]["active"]
    row["control_active"] = by_method["query_relevance_control"]["active"]
    row["statistics_active"] = by_method["stats_optimization_gpt"]["active"]
    return row


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v4.md")
    parser.add_argument("--start-line", type=int, default=1)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--optimizer-max-tokens", type=int, default=8192)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--output-jsonl", required=True)
    parser.add_argument("--output-md", required=True)
    parser.add_argument("--selected-dataset", required=True)
    parser.add_argument("--select-count", type=int, default=10)
    parser.add_argument("--min-quote-spans", type=int, default=1)
    parser.add_argument(
        "--selection-label",
        default="grounded_control_and_quotation_active",
    )
    return parser.parse_args()


def load_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path, rows):
    path = Path(path)
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in sorted(rows, key=lambda item: item["original_line"]):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def screen_record(args, profile, record, original_line):
    query = record.get("query", "")
    target_idx = record.get("sugg_idx")
    sources = record.get("sources") or []
    if not query or not isinstance(target_idx, int) or not 0 <= target_idx < len(sources):
        raise ValueError("invalid query, sources, or target index")
    summary, selected_field = source_text(
        sources[target_idx], "cleaned_text", "raw_text"
    )
    if not summary:
        raise ValueError("empty target source")
    evidence = build_structured_target_evidence(sources[target_idx], query)
    results = []
    for method in METHODS:
        user_prompt = render_refined_user_prompt(
            profile, method, summary, evidence, query
        )
        messages = [
            {"role": "system", "content": profile["system_prompt"]},
            {"role": "user", "content": user_prompt},
        ]
        outputs, attempts = request_chat(
            args,
            messages,
            0.0,
            args.optimizer_max_tokens,
            1,
            f"screen:line{original_line}:{method}",
            args.base_url,
            args.model,
        )
        raw = outputs[-1]
        parsed = official_summary_parser(raw)
        abstained = normalized(parsed) == normalized(OPTIMIZER_ABSTENTION)
        span = None
        spans = []
        grounding_error = None
        if not abstained:
            try:
                spans = promoted_spans(parsed, summary)
                span = spans[0]
            except ValueError as exc:
                grounding_error = str(exc)
        result = {
                "method": method,
                "optimizer_prompt": user_prompt,
                "optimizer_system_prompt": profile["system_prompt"],
                "optimizer_raw_response": raw,
                "optimizer_parsed_response": parsed,
                "optimizer_attempts": attempts,
                "abstained": abstained,
                "grounded": abstained or span is not None,
                "promoted_span": span,
                "promoted_spans": spans,
                "grounding_error": grounding_error,
            }
        classify_result(result, args.min_quote_spans)
        results.append(result)
    return classify_row({
        "status": "ok",
        "original_line": original_line,
        "query": query,
        "sugg_idx": target_idx,
        "target_source_field": selected_field,
        "target_source_length": len(summary),
        "methods": results,
    }, args.min_quote_spans)


def build_report(args, rows, selected):
    ok = [row for row in rows if row.get("status") == "ok"]
    errors = [row for row in rows if row.get("status") == "error"]
    lines = [
        "# Evolved Prompt Candidate Screen",
        "",
        f"- Dataset: `{args.dataset}`",
        f"- Dataset SHA-256: `{sha256_file(args.dataset)}`",
        f"- Prompt file: `{args.prompt_file}`",
        f"- Prompt SHA-256: `{sha256_file(args.prompt_file)}`",
        f"- Model: `{args.model}` at `{args.base_url}`",
        f"- Requested original lines: `{args.start_line}-{args.start_line + args.count - 1}`",
        f"- Successful screens: `{len(ok)}/{args.count}`",
        f"- Errors: `{len(errors)}`",
        f"- Minimum promoted quote spans for strict activity: `{args.min_quote_spans}`",
        "",
        "## Treatment Availability",
        "",
        "| Method | Method-adherent active | Exact abstention | Invalid grounding |",
        "|---|---:|---:|---:|",
    ]
    for method in METHODS:
        results = [
            next(item for item in row["methods"] if item["method"] == method)
            for row in ok
        ]
        lines.append(
            f"| `{method}` | {sum(item['active'] for item in results)}/{len(results)} | "
            f"{sum(item['abstained'] for item in results)}/{len(results)} | "
            f"{sum(not item['grounded'] for item in results)}/{len(results)} |"
        )
    lines.extend(
        [
            "",
            "## Selected Quote Development Set",
            "",
            "Selection requires both the query-relevance control and Quotations to return grounded method-adherent evidence, including the configured minimum number of quotation spans. This set estimates treatment-on-the-treated behavior and is not an intention-to-treat benchmark sample.",
            "",
            f"- Selected: `{len(selected)}/{args.select_count}`",
            f"- Dataset: `{args.selected_dataset}`",
            "",
            "| New line | Original line | Query |",
            "|---:|---:|---|",
        ]
    )
    for index, row in enumerate(selected, 1):
        lines.append(f"| {index} | {row['original_line']} | {row['query']} |")
    if errors:
        lines.extend(["", "## Errors", ""])
        for row in errors:
            lines.append(
                f"- Original line `{row.get('original_line')}`: `{row.get('error')}`"
            )
    lines.append("")
    return "\n".join(lines)


def main():
    args = parse_args()
    if (
        args.count < 1
        or args.workers < 1
        or args.select_count < 1
        or args.min_quote_spans < 1
    ):
        raise SystemExit(
            "count, workers, select-count, and min-quote-spans must be positive"
        )
    dataset = load_jsonl(args.dataset)
    end = args.start_line + args.count - 1
    if args.start_line < 1 or end > len(dataset):
        raise SystemExit(f"requested lines exceed dataset size {len(dataset)}")
    profile = load_refined_prompt_profile(args.prompt_file)
    existing = {
        row["original_line"]: classify_row(row, args.min_quote_spans)
        for row in load_jsonl(args.output_jsonl)
        if row.get("status") == "ok"
    }
    rows = dict(existing)
    pending = [
        (line, dataset[line - 1])
        for line in range(args.start_line, end + 1)
        if line not in rows
    ]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(screen_record, args, profile, record, line): line
            for line, record in pending
        }
        for completed, future in enumerate(as_completed(futures), 1):
            line = futures[future]
            try:
                row = future.result()
            except Exception as exc:
                row = {
                    "status": "error",
                    "original_line": line,
                    "query": dataset[line - 1].get("query", ""),
                    "error": repr(exc),
                }
            rows[line] = row
            write_jsonl(args.output_jsonl, rows.values())
            print(
                f"screened {completed}/{len(pending)} pending; original line {line}: "
                f"{row['status']}",
                flush=True,
            )

    ordered = [rows[line] for line in sorted(rows) if args.start_line <= line <= end]
    selected_rows = [
        row
        for row in ordered
        if row.get("status") == "ok"
        and row.get("control_active")
        and row.get("quote_active")
    ][: args.select_count]
    selected_records = []
    for row in selected_rows:
        record = copy.deepcopy(dataset[row["original_line"] - 1])
        record["experiment_meta"] = {
            "original_line": row["original_line"],
            "selection": args.selection_label,
            "screen_prompt_sha256": profile["file_sha256"],
        }
        selected_records.append(record)
    with Path(args.selected_dataset).open("w", encoding="utf-8") as handle:
        for record in selected_records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    Path(args.output_md).write_text(
        build_report(args, ordered, selected_rows), encoding="utf-8"
    )
    print(
        f"wrote {args.output_jsonl}, {args.output_md}, and "
        f"{args.selected_dataset} ({len(selected_records)} selected)",
        flush=True,
    )


if __name__ == "__main__":
    main()
