#!/usr/bin/env python3
"""Extract and verify every improvement prompt used by the official-GEO run."""

import argparse
import ast
import hashlib
import json
import subprocess
from pathlib import Path


DEFAULT_COMMIT = "c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888"
EXPECTED_METHODS = {
    "identity": "identity",
    "fluent_gpt": "fluent_optimization_gpt",
    "unique_words_gpt": "unique_words_optimization_gpt",
    "authoritative_mine": "authoritative_optimization_mine",
    "more_quotes_mine": "more_quotes_mine",
    "citing_credible_mine": "citing_credible_sources_mine",
    "simple_language_mine": "simple_language_mine",
    "technical_terms_mine": "technical_terms_mine",
    "stats_optimization_gpt": "stats_optimization_mine",
    "seo_optimize_mine2": "seo_optimize_mine2",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument(
        "--diagnostics",
        default="official_geo_qwen36_first50_diagnostics.jsonl",
    )
    parser.add_argument("--output", default="OFFICIAL_GEO_IMPROVEMENT_PROMPTS.md")
    return parser.parse_args()


def git_source(commit, path):
    return subprocess.run(
        ["git", "show", f"{commit}:{path}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def assignment(tree, name):
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(isinstance(target, ast.Name) and target.id == name for target in node.targets):
            return node
    raise RuntimeError(f"Assignment {name} not found")


def function(tree, name):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    raise RuntimeError(f"Function {name} not found")


def prompt_assignment(function_node):
    matches = []
    for node in ast.walk(function_node):
        if not isinstance(node, ast.Assign):
            continue
        if any(
            isinstance(target, ast.Name) and target.id == "user_prompt"
            for target in node.targets
        ):
            matches.append(node)
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one user_prompt in {function_node.name}, found {len(matches)}"
        )
    return matches[0]


def evaluate_prompt(expression, summary):
    return eval(
        compile(ast.Expression(expression), "<official-prompt>", "eval"),
        {"__builtins__": {}},
        {"summary": summary},
    )


def method_mapping(run_geo_tree):
    node = assignment(run_geo_tree, "GEO_METHODS")
    if not isinstance(node.value, ast.Dict):
        raise RuntimeError("GEO_METHODS is not a dictionary literal")
    mapping = {}
    for key, value in zip(node.value.keys, node.value.values):
        if not isinstance(key, ast.Constant) or not isinstance(value, ast.Name):
            raise RuntimeError("Unexpected GEO_METHODS entry")
        mapping[key.value] = value.id
    if mapping != EXPECTED_METHODS:
        raise RuntimeError(f"Unexpected GEO_METHODS mapping: {mapping}")
    return node, mapping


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


def format_range(node):
    return f"{node.lineno}-{node.end_lineno}"


def main():
    args = parse_args()
    commit = subprocess.run(
        ["git", "rev-parse", f"{args.official_commit}^{{commit}}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    geo_path = "src/geo_functions.py"
    run_path = "src/run_geo.py"
    geo_source = git_source(commit, geo_path)
    run_source = git_source(commit, run_path)
    geo_tree = ast.parse(geo_source)
    run_tree = ast.parse(run_source)
    mapping_node, mapping = method_mapping(run_tree)
    system_node = assignment(geo_tree, "COMMON_SYSTEM_PROMPT")
    system_prompt = ast.literal_eval(system_node.value)

    extracted = {}
    for method, function_name in mapping.items():
        function_node = function(run_tree if method == "identity" else geo_tree, function_name)
        if method == "identity":
            extracted[method] = {
                "function": function_name,
                "function_range": format_range(function_node),
                "prompt_node": None,
                "expression": None,
                "template": None,
            }
            continue
        prompt_node = prompt_assignment(function_node)
        extracted[method] = {
            "function": function_name,
            "function_range": format_range(function_node),
            "prompt_node": prompt_node,
            "expression": prompt_node.value,
            "template": evaluate_prompt(prompt_node.value, "{summary}"),
        }

    current_geo_source = Path(geo_path).read_text(encoding="utf-8")
    current_run_source = Path(run_path).read_text(encoding="utf-8")
    current_geo_tree = ast.parse(current_geo_source)
    current_run_tree = ast.parse(current_run_source)
    _, current_mapping = method_mapping(current_run_tree)
    if current_mapping != mapping:
        raise RuntimeError("Current worktree GEO_METHODS differs from the official mapping")
    current_system_prompt = ast.literal_eval(
        assignment(current_geo_tree, "COMMON_SYSTEM_PROMPT").value
    )
    if current_system_prompt != system_prompt:
        raise RuntimeError("Current worktree common system prompt differs from official")
    current_prompt_matches = 0
    for method, function_name in mapping.items():
        if method == "identity":
            continue
        current_node = prompt_assignment(function(current_geo_tree, function_name))
        current_template = evaluate_prompt(current_node.value, "{summary}")
        if current_template != extracted[method]["template"]:
            raise RuntimeError(f"Current worktree prompt differs: {method}")
        current_prompt_matches += 1

    rows = [
        json.loads(line)
        for line in Path(args.diagnostics).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    verified = 0
    for row in rows:
        target_summary = row["baseline"]["target_summary"]
        conditions = {condition["method"]: condition for condition in row["methods"]}
        for method in mapping:
            if method == "identity":
                if conditions[method]["optimizer_prompt"] is not None:
                    raise RuntimeError(f"Line {row['line']} identity unexpectedly has a prompt")
                continue
            expected = evaluate_prompt(extracted[method]["expression"], target_summary)
            actual = conditions[method]["optimizer_prompt"]
            if actual != expected:
                raise RuntimeError(f"Prompt mismatch: line {row['line']}, method {method}")
            verified += 1

    lines = [
        "# Official GEO Improvement Prompts",
        "",
        "## Provenance And Verification",
        "",
        f"- Official commit: `{commit}`",
        f"- Method mapping source: `{commit}:{run_path}:{format_range(mapping_node)}`",
        f"- Prompt source: `{commit}:{geo_path}`",
        f"- `{run_path}` SHA-256: `{sha256(run_source)}`",
        f"- `{geo_path}` SHA-256: `{sha256(geo_source)}`",
        f"- Diagnostics checked: `{args.diagnostics}` ({len(rows)} queries)",
        f"- Exact saved user-prompt comparisons: {verified}/{len(rows) * 9} passed",
        f"- Current worktree vs pinned-commit prompt templates: {current_prompt_matches}/9 passed",
        "- Current worktree vs pinned-commit common system prompt: exact match",
        "",
        "Verification commands:",
        "",
        "```bash",
        f"git show {commit}:{run_path} | nl -ba",
        f"git show {commit}:{geo_path} | nl -ba",
        "python3 extract_official_geo_improvement_prompts.py",
        "```",
        "",
        "The line numbers below refer to files at the pinned commit, not the modified working-tree files. The 50-query runner dynamically extracted that exact commit. For every LLM method, this generator evaluated the official string expression with each saved target summary and required byte-for-byte equality with the corresponding `optimizer_prompt` in the diagnostics JSONL. It also verified that the current working tree retains the same nine user-prompt templates and common system prompt; its API implementation differs, but these prompt strings do not.",
        "",
        "## Invocation Flow",
        "",
        f"`GEO_METHODS` is defined at `{run_path}:{format_range(mapping_node)}`. The official `improve()` loop substitutes only `summaries[idx]` into a method at `{run_path}:82-85`. The query and the other four summaries are not included in improvement prompts.",
        "",
        f"All nine LLM methods call `call_gpt()`, whose default system prompt is defined at `{geo_path}:{format_range(system_node)}`. The OpenAI message construction is at `{geo_path}:29-32`: one system message followed by one user message. `COMMON_USER_PROMPT_START` at line 12 is not used by these nine method functions.",
        "",
        "## Common System Prompt",
        "",
        fenced(system_prompt),
        "",
        "## Method Index",
        "",
        "| Order | GEO method key | Function | Official source | Uses LLM |",
        "|---:|---|---|---|---|",
    ]
    for index, (method, details) in enumerate(extracted.items(), start=1):
        source_path = run_path if method == "identity" else geo_path
        lines.append(
            f"| {index} | `{method}` | `{details['function']}` | "
            f"`{commit}:{source_path}:{details['function_range']}` | "
            f"{'No' if method == 'identity' else 'Yes'} |"
        )

    for index, (method, details) in enumerate(extracted.items(), start=1):
        lines.extend(["", f"## {index}. `{method}`", ""])
        source_path = run_path if method == "identity" else geo_path
        lines.append(
            f"- Mapping: `{method}` -> `{details['function']}`"
        )
        lines.append(
            f"- Function source: `{commit}:{source_path}:{details['function_range']}`"
        )
        if method == "identity":
            lines.extend([
                "- LLM call: none",
                "- Behavior: returns the target summary unchanged",
                "",
                "This is the control condition and has no system or user prompt.",
            ])
            continue
        prompt_node = details["prompt_node"]
        lines.extend([
            f"- User-prompt assignment: `{commit}:{geo_path}:{format_range(prompt_node)}`",
            f"- Prompt-template SHA-256: `{sha256(details['template'])}`",
            "- `{summary}` is replaced with the selected target source summary.",
            "",
            "### User Prompt Template",
            "",
            fenced(details["template"]),
        ])

    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")
    print(f"Verified {verified}/{len(rows) * 9} saved prompts")


if __name__ == "__main__":
    main()
