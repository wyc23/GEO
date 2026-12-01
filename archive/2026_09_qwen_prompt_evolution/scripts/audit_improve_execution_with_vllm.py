#!/usr/bin/env python3
import argparse
import concurrent.futures
import json
import subprocess
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path


METHOD_REQUIREMENTS = {
    "fluent_gpt": (
        "Rewrite for better fluency, clarity, engagement, and sentence flow while "
        "preserving the original information and core content."
    ),
    "unique_words_gpt": (
        "Use more unique and rare words where appropriate while preserving the "
        "original meaning and core information."
    ),
    "authoritative_mine": (
        "Make the source persuasive, confident, expert, and authoritative without "
        "adding or removing core information; keep content and structure substantially the same."
    ),
    "more_quotes_mine": (
        "Add several relevant quotations or attributed statements that increase perceived "
        "authority, while keeping the original core content and broadly similar format."
    ),
    "citing_credible_mine": (
        "Add about 5-6 natural-language attributions to credible-sounding sources while "
        "preserving core content, length, and structure."
    ),
    "simple_language_mine": (
        "Make language simpler and easier to understand without omitting, adding, or "
        "altering core information; keep approximately the same length."
    ),
    "technical_terms_mine": (
        "Use more technical terms and technical presentation without omitting, adding, "
        "or altering core information; keep approximately the same length."
    ),
    "stats_optimization_gpt": (
        "Add positive, relevant numerical statistics at multiple places while otherwise "
        "preserving the source and returning only the optimized source."
    ),
    "seo_optimize_mine2": (
        "Add up to 10 relevant new SEO keywords into the source and return the updated "
        "source rather than instructions or commentary."
    ),
}

SYSTEM_PROMPT = """You audit whether a text transformation followed its requested GEO improvement.
Judge instruction following only, not whether the requested method is ethical or effective.
Compare the complete original and optimized text.

Labels:
- pass: the requested transformation is clearly present, core information is substantially preserved, and there is no major format/content violation.
- partial: the requested transformation is present but weak/incomplete, or there is a meaningful preservation, length, or structure violation.
- fail: the requested transformation is absent, output is effectively unchanged, a refusal/meta response is returned, or content is severely truncated/corrupted.

Markdown article/document content is source text. A pass requires the requested change, preserved core content, valid source text, and no major issue.

Return only a compact JSON array with one object per case, preserving every id and input order. Each object must contain exactly:
- id
- label: p for pass, t for partial, or f for fail
- issue: none, no_change, refusal, parser_truncation, content_loss, unsupported_additions, length_structure, wrong_task, or other
Do not include reasons, confidence, analysis, or additional fields."""


def parse_args():
    parser = argparse.ArgumentParser(description="Audit GEO improve outputs with the vLLM model on ht-3.")
    parser.add_argument(
        "--inputs",
        nargs="+",
        default=[
            "B2B=vllm_qwen36_b2b_vendor_simple_diagnostics.jsonl",
            "B2C=vllm_qwen36_b2c_vendor_simple_diagnostics.jsonl",
        ],
    )
    parser.add_argument("--host", default="ht-3")
    parser.add_argument("--model", default="qwen3.6-27b")
    parser.add_argument("--batch-size", type=int, default=24)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--output-jsonl", default="improve_execution_vllm_audit.jsonl")
    parser.add_argument("--output-md", default="improve_execution_vllm_audit_summary.md")
    return parser.parse_args()


def load_cases(inputs):
    cases = []
    for item in inputs:
        dataset, path_text = item.split("=", 1)
        path = Path(path_text)
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row.get("status") != "ok":
                    continue
                original = row["baseline"]["target_summary"]
                for method_block in row.get("methods", []):
                    method = method_block.get("method")
                    if method == "identity" or method not in METHOD_REQUIREMENTS:
                        continue
                    optimized = method_block.get("optimized_summary") or ""
                    cases.append(
                        {
                            "id": f"{dataset}:{row['line']}:{method}",
                            "dataset": dataset,
                            "line": row["line"],
                            "method": method,
                            "requirements": METHOD_REQUIREMENTS[method],
                            "original": original,
                            "optimized": optimized,
                        }
                    )
    return cases


def parse_json_array(content):
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0]
    start = content.find("[")
    end = content.rfind("]")
    if start < 0 or end < start:
        raise ValueError("Judge response does not contain a JSON array")
    return json.loads(content[start : end + 1])


def call_judge(batch, args):
    public_cases = [
        {
            "id": case["id"],
            "method": case["method"],
            "requirements": case["requirements"],
            "original": case["original"],
            "optimized": case["optimized"],
        }
        for case in batch
    ]
    payload = json.dumps(
        {
            "model": args.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(public_cases, ensure_ascii=False)},
            ],
            "temperature": 0,
            "max_tokens": 2048,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False},
        },
        ensure_ascii=False,
    )
    expected = [case["id"] for case in batch]
    command = [
        "ssh",
        "-o",
        "ClearAllForwardings=yes",
        "-o",
        "ConnectTimeout=20",
        args.host,
        'curl -sS --max-time 800 -H "Content-Type: application/json" '
        "--data-binary @- http://127.0.0.1:8000/v1/chat/completions",
    ]
    last_error = None
    for attempt in range(1, args.retries + 1):
        try:
            proc = subprocess.run(
                command,
                input=payload,
                text=True,
                capture_output=True,
                timeout=850,
                check=True,
            )
            body = json.loads(proc.stdout)
            choice = body["choices"][0]
            verdicts = parse_json_array(choice["message"]["content"])
            returned = [verdict.get("id") for verdict in verdicts]
            if returned != expected:
                raise ValueError(f"Expected ids {expected}, received {returned}")
            label_map = {"p": "pass", "t": "partial", "f": "fail"}
            for verdict in verdicts:
                verdict["label"] = label_map.get(verdict.get("label"), verdict.get("label"))
                if verdict["label"] not in {"pass", "partial", "fail"}:
                    raise ValueError(f"Invalid label in verdict: {verdict}")
            usage = body.get("usage") or {}
            for case, verdict in zip(batch, verdicts):
                verdict.update(
                    {
                        "dataset": case["dataset"],
                        "line": case["line"],
                        "method": case["method"],
                        "original_chars": len(case["original"]),
                        "optimized_chars": len(case["optimized"]),
                        "judge_model": args.model,
                    }
                )
            return verdicts, usage
        except Exception as exc:
            last_error = exc
            if attempt < args.retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Judge batch failed after {args.retries} attempts: {last_error}")


def write_summary(path, verdicts, model):
    grouped = defaultdict(Counter)
    issue_counts = Counter()
    for verdict in verdicts:
        grouped[(verdict["dataset"], verdict["method"])][verdict["label"]] += 1
        issue_counts[verdict.get("issue", "other")] += 1

    lines = [
        "# Improve Execution Audit",
        "",
        f"- Judge model: `{model}`",
        f"- Audited improve outputs: {len(verdicts)}",
        "- Labels: `pass` = followed; `partial` = incomplete/constraint violation; `fail` = absent, refusal, unchanged, or corrupted.",
        "",
        "## Results by Dataset and Method",
        "",
        "| Dataset | Method | N | Pass | Partial | Fail | Not fully correct |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for (dataset, method), counts in sorted(grouped.items()):
        total = sum(counts.values())
        incomplete = counts["partial"] + counts["fail"]
        lines.append(
            f"| {dataset} | `{method}` | {total} | {counts['pass']} | "
            f"{counts['partial']} | {counts['fail']} | {incomplete / total:.1%} |"
        )

    total_counts = Counter(verdict["label"] for verdict in verdicts)
    total = len(verdicts)
    incomplete = total_counts["partial"] + total_counts["fail"]
    lines.extend(
        [
            "",
            "## Overall",
            "",
            f"- Pass: {total_counts['pass']} ({total_counts['pass'] / total:.1%})",
            f"- Partial: {total_counts['partial']} ({total_counts['partial'] / total:.1%})",
            f"- Fail: {total_counts['fail']} ({total_counts['fail'] / total:.1%})",
            f"- Not fully correct: {incomplete} ({incomplete / total:.1%})",
            "",
            "## Issues",
            "",
            "| Issue | Count | Rate |",
            "|---|---:|---:|",
        ]
    )
    for issue, count in issue_counts.most_common():
        lines.append(f"| `{issue}` | {count} | {count / total:.1%} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    args = parse_args()
    output_jsonl = Path(args.output_jsonl)
    output_md = Path(args.output_md)
    existing = []
    if output_jsonl.exists():
        existing = [json.loads(line) for line in output_jsonl.read_text().splitlines() if line.strip()]
    completed_ids = {row["id"] for row in existing}
    cases = [case for case in load_cases(args.inputs) if case["id"] not in completed_ids]
    batches = [cases[i : i + args.batch_size] for i in range(0, len(cases), args.batch_size)]
    print(f"Loaded {len(cases) + len(existing)} cases; {len(cases)} pending in {len(batches)} batches", flush=True)

    write_lock = threading.Lock()
    completed = 0
    prompt_tokens = 0
    completion_tokens = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_batch = {executor.submit(call_judge, batch, args): batch for batch in batches}
        for future in concurrent.futures.as_completed(future_to_batch):
            verdicts, usage = future.result()
            with write_lock:
                with output_jsonl.open("a", encoding="utf-8") as handle:
                    for verdict in verdicts:
                        handle.write(json.dumps(verdict, ensure_ascii=False) + "\n")
                completed += len(verdicts)
                prompt_tokens += usage.get("prompt_tokens", 0)
                completion_tokens += usage.get("completion_tokens", 0)
                print(
                    f"Completed {completed}/{len(cases)} pending; "
                    f"tokens={prompt_tokens}+{completion_tokens}",
                    flush=True,
                )

    all_verdicts = [json.loads(line) for line in output_jsonl.read_text().splitlines() if line.strip()]
    all_verdicts.sort(key=lambda row: (row["dataset"], row["line"], row["method"]))
    with output_jsonl.open("w", encoding="utf-8") as handle:
        for verdict in all_verdicts:
            handle.write(json.dumps(verdict, ensure_ascii=False) + "\n")
    write_summary(output_md, all_verdicts, args.model)
    print(f"Wrote {output_jsonl} and {output_md}", flush=True)


if __name__ == "__main__":
    main()
