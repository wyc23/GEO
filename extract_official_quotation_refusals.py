#!/usr/bin/env python3
"""Extract exact official-GEO quotation prompts and refusal responses."""

import argparse
import ast
import hashlib
import json
import subprocess
from pathlib import Path


DEFAULT_COMMIT = "c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="official_geo_qwen36_first50_diagnostics.jsonl",
    )
    parser.add_argument(
        "--output",
        default="official_geo_qwen36_first50_quotation_refusals.md",
    )
    parser.add_argument(
        "--example-output",
        default="official_geo_qwen36_quotation_refusal_line5.md",
    )
    parser.add_argument("--example-line", type=int, default=5)
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    return parser.parse_args()


def official_system_prompt(commit):
    source = subprocess.run(
        ["git", "show", f"{commit}:src/geo_functions.py"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    tree = ast.parse(source)
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(
            isinstance(target, ast.Name) and target.id == "COMMON_SYSTEM_PROMPT"
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise RuntimeError("COMMON_SYSTEM_PROMPT not found in official geo_functions.py")


def fenced(text):
    longest = 0
    current = 0
    for character in text:
        if character == "`":
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    fence = "`" * max(4, longest + 1)
    return f"{fence}text\n{text}\n{fence}"


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def render(cases, system_prompt, title):
    lines = [
        f"# {title}",
        "",
        f"- Refusal cases: {len(cases)}",
        f"- System prompt SHA-256: `{sha256(system_prompt)}`",
        "- User prompts and responses below are copied verbatim from the diagnostics JSONL.",
        "",
        "## System Prompt",
        "",
        fenced(system_prompt),
    ]
    for case in cases:
        lines.extend([
            "",
            f"## Line {case['line']}",
            "",
            f"- Query: {case['query']}",
            f"- User prompt SHA-256: `{sha256(case['prompt'])}`",
            f"- Raw response SHA-256: `{sha256(case['response'])}`",
            f"- User prompt characters: {len(case['prompt'])}",
            f"- Raw response characters: {len(case['response'])}",
            "",
            "### User Prompt",
            "",
            fenced(case["prompt"]),
            "",
            "### Raw LLM Response",
            "",
            fenced(case["response"]),
        ])
    return "\n".join(lines) + "\n"


def main():
    args = parse_args()
    rows = [
        json.loads(line)
        for line in Path(args.input).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    cases = []
    for row in rows:
        condition = next(
            method for method in row["methods"]
            if method["method"] == "more_quotes_mine"
        )
        if condition.get("optimizer_refusal"):
            cases.append({
                "line": row["line"],
                "query": row["query"],
                "prompt": condition["optimizer_prompt"],
                "response": condition["optimizer_raw_response"],
            })
    if len(cases) != 41:
        raise RuntimeError(f"Expected 41 quotation refusals, found {len(cases)}")

    system_prompt = official_system_prompt(args.official_commit)
    Path(args.output).write_text(
        render(cases, system_prompt, "Official GEO Quotation Refusals (First 50)"),
        encoding="utf-8",
    )
    example = [case for case in cases if case["line"] == args.example_line]
    if len(example) != 1:
        raise RuntimeError(f"Expected one refusal for line {args.example_line}")
    Path(args.example_output).write_text(
        render(example, system_prompt, f"Official GEO Quotation Refusal: Line {args.example_line}"),
        encoding="utf-8",
    )
    print(f"Wrote {args.output} ({len(cases)} cases)")
    print(f"Wrote {args.example_output}")


if __name__ == "__main__":
    main()
