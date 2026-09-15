#!/usr/bin/env python3
"""Build a vendor-targeted GEO dataset with complete, normalized source text."""

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--vendor-results", required=True)
    parser.add_argument("--output-jsonl", required=True)
    parser.add_argument("--output-md", required=True)
    parser.add_argument("--vendor-seed", type=int, default=42)
    parser.add_argument("--source-field", default="cleaned_text")
    parser.add_argument("--fallback-source-field", default="raw_text")
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_text(source, primary, fallback):
    for field in (primary, fallback, "summary", "source"):
        value = source.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip(), field
    return "", None


def load_vendor_indices(path):
    indices = defaultdict(set)
    rows = load_jsonl(path)
    for row in rows:
        if row.get("is_vendor_owned_product") is not True:
            continue
        query = (row.get("query") or "").strip()
        rank = row.get("source_rank")
        if query and isinstance(rank, int) and rank > 0:
            indices[query].add(rank - 1)
    return {query: sorted(values) for query, values in indices.items()}, rows


def main():
    args = parse_args()
    dataset = load_jsonl(args.dataset)
    vendor_by_query, vendor_rows = load_vendor_indices(args.vendor_results)
    output = []
    skipped = []
    fallback_counts = Counter()
    selected_rank_counts = Counter()

    for original_line, record in enumerate(dataset, start=1):
        query = (record.get("query") or "").strip()
        raw_sources = record.get("sources") or []
        vendor_indices = [
            index
            for index in vendor_by_query.get(query, [])
            if 0 <= index < len(raw_sources)
        ]
        normalized_sources = []
        empty_indices = []
        for index, source in enumerate(raw_sources):
            text, selected_field = source_text(
                source, args.source_field, args.fallback_source_field
            )
            if not text:
                empty_indices.append(index)
            normalized = dict(source)
            normalized["cleaned_text"] = text
            normalized["experiment_text_field"] = selected_field
            normalized_sources.append(normalized)
            fallback_counts[selected_field or "missing"] += 1

        reasons = []
        if not query:
            reasons.append("empty_query")
        if not raw_sources:
            reasons.append("no_sources")
        if empty_indices:
            reasons.append(f"empty_sources:{empty_indices}")
        if not vendor_indices:
            reasons.append("no_vendor_linked_source")
        if reasons:
            skipped.append(
                {
                    "original_line": original_line,
                    "query": query,
                    "reasons": reasons,
                    "vendor_indices": vendor_indices,
                }
            )
            continue

        target_idx = random.Random(args.vendor_seed + original_line).choice(vendor_indices)
        selected_rank_counts[target_idx + 1] += 1
        normalized_record = dict(record)
        normalized_record.update(
            {
                "query": query,
                "sources": normalized_sources,
                "sugg_idx": target_idx,
                "experiment_meta": {
                    "original_line": original_line,
                    "original_sugg_idx": record.get("sugg_idx"),
                    "vendor_indices": vendor_indices,
                    "vendor_seed": args.vendor_seed,
                    "source_field": args.source_field,
                    "fallback_source_field": args.fallback_source_field,
                },
            }
        )
        output.append(normalized_record)

    output_path = Path(args.output_jsonl)
    with output_path.open("w", encoding="utf-8") as handle:
        for record in output:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    skipped_reasons = Counter(
        reason for row in skipped for reason in row["reasons"]
    )
    lines = [
        "# Vendor GEO Experiment Dataset",
        "",
        f"- Input dataset: `{args.dataset}`",
        f"- Input SHA-256: `{sha256_file(args.dataset)}`",
        f"- Vendor labels: `{args.vendor_results}`",
        f"- Vendor-label SHA-256: `{sha256_file(args.vendor_results)}`",
        f"- Input queries: `{len(dataset)}`",
        f"- Vendor-label rows: `{len(vendor_rows)}`",
        f"- Eligible output queries: `{len(output)}`",
        f"- Skipped queries: `{len(skipped)}`",
        f"- Vendor target seed: `{args.vendor_seed}`",
        "",
        "## Source Text Selection",
        "",
        "The first nonempty stripped value is selected from the primary field, fallback field, `summary`, and `source`. The selected text is written to `cleaned_text`; no character truncation is applied.",
        "",
        "| Selected field | Sources |",
        "|---|---:|",
    ]
    for field, count in sorted(fallback_counts.items()):
        lines.append(f"| `{field}` | {count} |")
    lines.extend(
        [
            "",
            "## Selected Vendor Target Rank",
            "",
            "| Rank | Queries |",
            "|---:|---:|",
        ]
    )
    for rank, count in sorted(selected_rank_counts.items()):
        lines.append(f"| {rank} | {count} |")
    lines.extend(
        [
            "",
            "## Skips",
            "",
            "| Reason | Queries |",
            "|---|---:|",
        ]
    )
    for reason, count in sorted(skipped_reasons.items()):
        lines.append(f"| `{reason}` | {count} |")
    if skipped:
        lines.extend(["", "Skipped original lines:", ""])
        lines.append(
            ", ".join(
                f"{row['original_line']} ({'; '.join(row['reasons'])})"
                for row in skipped
            )
        )
    Path(args.output_md).write_text("\n".join(lines) + "\n", encoding="utf-8")

    assert all(
        record["sources"][record["sugg_idx"]]["cleaned_text"].strip()
        for record in output
    )
    assert all(
        all(source["cleaned_text"].strip() for source in record["sources"])
        for record in output
    )
    print(
        f"wrote {len(output)} eligible queries to {output_path}; "
        f"skipped {len(skipped)}"
    )


if __name__ == "__main__":
    main()
