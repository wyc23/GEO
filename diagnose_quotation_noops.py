#!/usr/bin/env python3
"""Replay Quotations prompts and distinguish model output from parsing."""

import argparse
import difflib
import hashlib
import json
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests


MODELS = {
    "qwen3.6-27b": ("http://127.0.0.1:18000/v1", "qwen3.6-27b"),
    "qwen3.8-27b-unsensored": (
        "http://127.0.0.1:18001/v1",
        "qwen3.8-27b-unsensored",
    ),
}
OFFICIAL_SYSTEM_PROMPT = """You are an expert ml researcher having previous background in SEO and search engines in general. You are working on novel research ideas for next generation of products. These products will have language models augmented with search engines, with the task of answering questions based on sources backed by the search engine. This new set of systems will be collectively called language engines (generative search engines). This will require websites to update their SEO techniques to rank higher in the llm generated answer. Specifically they will use GEO (Generative Engine Optimization) techniques to boost their visibility in the final text answer outputted by the Language Engine.  
"""
QUOTE_PATTERNS = (
    re.compile(r'"([^"\n]{3,})"'),
    re.compile(r"“([^”\n]{3,})”"),
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="official_geo_refined_qwen36_first10_diagnostics.jsonl",
    )
    parser.add_argument("--output-jsonl", default="quotation_noop_replay.jsonl")
    parser.add_argument("--output-md", default="QUOTATION_NOOP_REPLAY_REPORT.md")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument(
        "--prompt-profile", choices=("refined", "official"), default="refined"
    )
    parser.add_argument(
        "--models", nargs="+", choices=tuple(MODELS), default=tuple(MODELS)
    )
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def quotation_result(row):
    return next(
        result for result in row["methods"] if result["method"] == "more_quotes_mine"
    )


def normalized(text):
    return (text or "").strip()


def official_summary_parser(text):
    """Exact extraction logic used by the pinned public GEO implementation."""
    tex = text.replace("```\n```", "```")
    b = tex.rfind("```")
    if b != -1:
        if tex.count("```") < 2:
            a = b + 3
            b = -1
        else:
            a = tex[:b].rfind("```") + 3
    else:
        a = -1
    if b - a < 50:
        a = b if len(tex) - b > 200 else a
        b = -1
    if a <= 2:
        a = 0
    new_tex = tex[a:b].strip() if b != -1 else tex[a:].strip()
    if new_tex.lower().startswith("updated"):
        new_tex = "\n".join(new_tex.splitlines()[1:])
    return new_tex or tex


def sha256(text):
    return hashlib.sha256((text or "").encode()).hexdigest()


def quote_spans(text):
    return [match for pattern in QUOTE_PATTERNS for match in pattern.findall(text or "")]


def diff_preview(original, output, limit=4000):
    diff = "\n".join(
        difflib.unified_diff(
            original.splitlines(),
            output.splitlines(),
            fromfile="original_source",
            tofile="model_output",
            lineterm="",
            n=2,
        )
    )
    return diff[:limit]


def detect_refusal(text):
    value = normalized(text).lstrip("#>*_`- ").lower()
    return value.startswith(
        ("i cannot", "i can't", "i am unable", "i'm unable", "cannot comply")
    )


def run_request(task, args):
    row, result, model_label, base_url, model, temperature, repeat = task
    original = row["baseline"]["target_summary"]
    if args.prompt_profile == "official":
        system_prompt = OFFICIAL_SYSTEM_PROMPT
        user_prompt = result["official_optimizer_prompt"]
    else:
        system_prompt = result["optimizer_system_prompt"]
        user_prompt = result["optimizer_prompt"]
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    payload = {
        "model": model,
        "prompt_profile": args.prompt_profile,
        "messages": messages,
        "temperature": temperature,
        "top_p": 1,
        "n": 1,
        "stream": False,
        "max_tokens": args.max_tokens,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    started = time.time()
    response = requests.post(
        f"{base_url}/chat/completions", json=payload, timeout=args.timeout
    )
    wall_seconds = round(time.time() - started, 3)
    try:
        body = response.json()
    except Exception:
        body = {"raw_text": response.text}
    record = {
        "line": row["line"],
        "query": row["query"],
        "model_label": model_label,
        "base_url": base_url,
        "model": model,
        "temperature": temperature,
        "repeat": repeat,
        "request_messages": messages,
        "source": original,
        "source_sha256": sha256(original),
        "historic_raw_response": result.get("optimizer_raw_response"),
        "historic_normalized_noop": normalized(result.get("optimizer_raw_response"))
        == normalized(original),
        "status_code": response.status_code,
        "wall_seconds": wall_seconds,
    }
    if response.status_code >= 400:
        record.update({"status": "error", "response_body": body})
        return record

    choice = (body.get("choices") or [{}])[0]
    raw = ((choice.get("message") or {}).get("content") or "")
    parsed = official_summary_parser(raw)
    original_quotes = quote_spans(original)
    added_quotes = [quote for quote in quote_spans(parsed) if quote not in original_quotes]
    record.update(
        {
            "status": "ok",
            "finish_reason": choice.get("finish_reason"),
            "usage": body.get("usage") or {},
            "raw_response": raw,
            "raw_response_sha256": sha256(raw),
            "parsed_response": parsed,
            "parsed_response_sha256": sha256(parsed),
            "raw_exact_source": raw == original,
            "raw_normalized_noop": normalized(raw) == normalized(original),
            "parsed_normalized_noop": normalized(parsed) == normalized(original),
            "parser_changed_response": normalized(parsed) != normalized(raw),
            "refusal": detect_refusal(raw),
            "source_chars": len(original),
            "raw_chars": len(raw),
            "parsed_chars": len(parsed),
            "added_quotes": added_quotes,
            "diff_preview": diff_preview(original, parsed),
        }
    )
    return record


def render_report(records, source_path, repeats, prompt_profile):
    ok = [record for record in records if record["status"] == "ok"]
    errors = [record for record in records if record["status"] != "ok"]
    groups = defaultdict(list)
    for record in ok:
        groups[(record["model_label"], record["temperature"])].append(record)

    lines = [
        "# Quotations No-op Replay",
        "",
        "## Design",
        "",
        f"- Input diagnostics: `{source_path}`",
        "- Cases: the five normalized no-ops from the refined Quotations first-10 run",
        f"- Prompt profile: `{prompt_profile}`; exact system and user messages; no prompt edits",
        f"- Repeats per model/temperature/case: `{repeats}`",
        "- Parser: exact fenced-output extraction from the pinned public GEO code",
        "",
        "## Aggregate Results",
        "",
        "| Model | Temperature | Calls | Raw no-op | Parsed no-op | Parser changed raw | Changed with new quoted span | Refusal | Length finish |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key in sorted(groups):
        model, temperature = key
        values = groups[key]
        lines.append(
            f"| `{model}` | {temperature:g} | {len(values)} | "
            f"{sum(item['raw_normalized_noop'] for item in values)} | "
            f"{sum(item['parsed_normalized_noop'] for item in values)} | "
            f"{sum(item['parser_changed_response'] for item in values)} | "
            f"{sum(bool(item['added_quotes']) for item in values)} | "
            f"{sum(item['refusal'] for item in values)} | "
            f"{sum(item['finish_reason'] == 'length' for item in values)} |"
        )

    lines.extend(
        [
            "",
            "## Per-case Results",
            "",
            "Counts below are normalized no-ops across repeats.",
            "",
            "| Line | Query | Model | Temperature | No-op / repeats | New quoted span / repeats |",
            "|---:|---|---|---:|---:|---:|",
        ]
    )
    case_groups = defaultdict(list)
    for record in ok:
        case_groups[
            (
                record["line"],
                record["query"],
                record["model_label"],
                record["temperature"],
            )
        ].append(record)
    for key in sorted(case_groups):
        line, query, model, temperature = key
        values = case_groups[key]
        safe_query = query.replace("|", "\\|")
        lines.append(
            f"| {line} | {safe_query} | `{model}` | {temperature:g} | "
            f"{sum(item['parsed_normalized_noop'] for item in values)}/{len(values)} | "
            f"{sum(bool(item['added_quotes']) for item in values)}/{len(values)} |"
        )

    raw_noops = sum(item["raw_normalized_noop"] for item in ok)
    parsed_noops = sum(item["parsed_normalized_noop"] for item in ok)
    parser_changes = sum(item["parser_changed_response"] for item in ok)
    lines.extend(
        [
            "",
            "## Mechanical Interpretation",
            "",
            f"- The API itself returned the source unchanged in `{raw_noops}/{len(ok)}` successful calls.",
            f"- The post-parser result was unchanged in `{parsed_noops}/{len(ok)}` successful calls.",
            f"- The parser removed or changed an output wrapper in `{parser_changes}/{len(ok)}` successful calls.",
            "- Full prompts, raw responses, parsed responses, hashes, and diff previews are in the JSONL artifact.",
        ]
    )
    if errors:
        lines.extend(["", "## Errors", ""])
        for record in errors:
            lines.append(
                f"- Line {record['line']}, `{record['model_label']}`, temperature "
                f"{record['temperature']:g}, repeat {record['repeat']}: HTTP "
                f"{record.get('status_code')}"
            )
    return "\n".join(lines) + "\n"


def main():
    args = parse_args()
    rows = load_jsonl(args.input)
    cases = []
    for row in rows:
        result = quotation_result(row)
        if normalized(result["optimized_summary"]) == normalized(
            row["baseline"]["target_summary"]
        ):
            cases.append((row, result))
    cases = cases[: args.limit]
    if not cases:
        raise RuntimeError("No refined Quotations no-op cases found")

    tasks = []
    for row, result in cases:
        for model_label in args.models:
            base_url, model = MODELS[model_label]
            for temperature in (0.0, 0.7):
                for repeat in range(1, args.repeats + 1):
                    tasks.append(
                        (row, result, model_label, base_url, model, temperature, repeat)
                    )

    records = []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(run_request, task, args): task for task in tasks}
        for future in as_completed(futures):
            record = future.result()
            records.append(record)
            print(
                f"line={record['line']} model={record['model_label']} "
                f"temp={record['temperature']:g} repeat={record['repeat']} "
                f"status={record['status']} "
                f"noop={record.get('parsed_normalized_noop')}"
            )

    records.sort(
        key=lambda item: (
            item["line"],
            item["model_label"],
            item["temperature"],
            item["repeat"],
        )
    )
    output_jsonl = Path(args.output_jsonl)
    with output_jsonl.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    Path(args.output_md).write_text(
        render_report(records, args.input, args.repeats, args.prompt_profile),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
