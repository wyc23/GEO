#!/usr/bin/env python3
"""Validate structural and execution invariants in split-model GEO artifacts."""

import argparse
import json
from pathlib import Path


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
METRICS = ("simple_wordpos", "simple_word", "simple_pos")
OPTIMIZER_ABSTENTION = (
    "# Query Evidence\n\n"
    "The supplied source does not explicitly answer this query."
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jsonl", required=True)
    parser.add_argument("--expected-rows", type=int, required=True)
    parser.add_argument(
        "--expected-sources",
        required=True,
        help="Expected source count per row, or 'variable' to validate row-local counts",
    )
    parser.add_argument("--prompt-profile", required=True)
    parser.add_argument("--optimizer-model", required=True)
    parser.add_argument("--answer-model", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--include-retrieval-control", action="store_true")
    parser.add_argument("--methods")
    parser.add_argument(
        "--optimizer-failure-mode",
        choices=("error", "no_op"),
        default="error",
    )
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def method_map(row):
    return {item.get("method"): item for item in row.get("methods", [])}


def main():
    args = parse_args()
    if args.expected_sources == "variable":
        fixed_source_count = None
    else:
        try:
            fixed_source_count = int(args.expected_sources)
        except ValueError as exc:
            raise SystemExit("--expected-sources must be a positive integer or 'variable'") from exc
        if fixed_source_count < 1:
            raise SystemExit("--expected-sources must be a positive integer or 'variable'")
    rows = load_jsonl(args.jsonl)
    selected_methods = set(METHODS[1:])
    if args.methods:
        selected_methods = {
            method.strip() for method in args.methods.split(",") if method.strip()
        }
        unknown = selected_methods - set(METHODS[1:])
        if unknown:
            raise SystemExit(f"Unknown methods in --methods: {sorted(unknown)}")
    expected_methods = ["identity"]
    if args.include_retrieval_control:
        expected_methods.append("query_relevance_control")
    expected_methods.extend(
        method for method in METHODS[1:] if method in selected_methods
    )
    expected_methods = tuple(expected_methods)
    errors = []
    warnings = []
    line_numbers = [row.get("line") for row in rows]
    if len(line_numbers) != len(set(line_numbers)):
        errors.append("duplicate query lines")
    if len(rows) > args.expected_rows:
        errors.append(f"row count {len(rows)} exceeds expected {args.expected_rows}")
    if not args.allow_partial and len(rows) != args.expected_rows:
        errors.append(f"row count {len(rows)} != expected {args.expected_rows}")
    if args.allow_partial and len(rows) != args.expected_rows:
        warnings.append(f"partial artifact: {len(rows)}/{args.expected_rows} rows")

    retry_attempts = 0
    optimizer_lengths = 0
    answer_lengths = 0
    terminal_optimizer_lengths = 0
    terminal_answer_lengths = 0
    optimizer_failures = 0
    noops = {method: 0 for method in expected_methods}
    refusals = {method: 0 for method in expected_methods}
    failures = {method: 0 for method in expected_methods}
    dataset_hashes = set()
    commit_hashes = set()
    prompt_hashes = set()
    replay_hashes = set()
    for row in rows:
        line = row.get("line")
        prefix = f"line {line}"
        if row.get("status") != "ok":
            errors.append(f"{prefix}: status={row.get('status')!r}: {row.get('error')}")
            continue
        config = row.get("config") or {}
        dataset_hashes.add(config.get("dataset_sha256"))
        commit_hashes.add(config.get("official_commit"))
        prompt_hashes.add(config.get("prompt_file_sha256"))
        replay_hashes.add(config.get("optimizer_replay_sha256"))
        if config.get("prompt_profile") != args.prompt_profile:
            errors.append(f"{prefix}: unexpected prompt profile")
        if config.get("optimizer_model") != args.optimizer_model:
            errors.append(f"{prefix}: unexpected optimizer model")
        if config.get("answer_model") != args.answer_model:
            errors.append(f"{prefix}: unexpected answer model")
        completions = int(config.get("num_completions", 0))
        if completions < 1:
            errors.append(f"{prefix}: invalid completion count")
            continue
        row_source_count = row.get("num_sources")
        if not isinstance(row_source_count, int) or row_source_count < 1:
            errors.append(f"{prefix}: invalid source count {row_source_count!r}")
            continue
        if fixed_source_count is not None and row_source_count != fixed_source_count:
            errors.append(f"{prefix}: expected {fixed_source_count} sources")
        target_idx = row.get("sugg_idx")
        if not isinstance(target_idx, int) or not 0 <= target_idx < row_source_count:
            errors.append(f"{prefix}: invalid target index {target_idx!r}")
        if row.get("target_citation") != target_idx + 1:
            errors.append(f"{prefix}: target citation/index mismatch")
        if len(row.get("source_lengths", [])) != row_source_count:
            errors.append(f"{prefix}: source length vector mismatch")
        replay_enabled = bool(config.get("optimizer_replay_jsonl"))
        expected_optimizer_calls = 0 if replay_enabled else len(expected_methods) - 1
        if row.get("optimizer_api_calls") != expected_optimizer_calls:
            errors.append(
                f"{prefix}: optimizer_api_calls != {expected_optimizer_calls}"
            )
        methods = method_map(row)
        if tuple(item.get("method") for item in row.get("methods", [])) != expected_methods:
            errors.append(f"{prefix}: method order/set mismatch")
            continue
        baseline = row.get("baseline") or {}
        conditions = [("baseline", baseline), *methods.items()]
        answer_prompts = {}
        for name, condition in conditions:
            answers = condition.get("answers", [])
            if len(answers) != completions:
                errors.append(
                    f"{prefix} {name}: {len(answers)} answers != {completions}"
                )
            for metric in METRICS:
                evaluation = (condition.get("evaluations") or {}).get(metric) or {}
                scores = evaluation.get("per_completion_scores", [])
                if len(scores) != completions or any(
                    len(values) != row_source_count for values in scores
                ):
                    errors.append(f"{prefix} {name} {metric}: score shape mismatch")
            answer_attempts = condition.get("answer_attempts", [])
            answer_prompt = condition.get("answer_prompt")
            if not answer_prompt:
                errors.append(f"{prefix} {name}: missing answer prompt")
            elif answer_prompt in answer_prompts:
                cached_name, cached_condition = answer_prompts[answer_prompt]
                if answer_attempts:
                    errors.append(
                        f"{prefix} {name}: duplicate answer prompt made another API call"
                    )
                if condition.get("answers") != cached_condition.get("answers"):
                    errors.append(
                        f"{prefix} {name}: answers differ from cached {cached_name}"
                    )
                current_scores = {
                    metric: (condition.get("evaluations") or {}).get(metric, {}).get(
                        "per_completion_scores"
                    )
                    for metric in METRICS
                }
                cached_scores = {
                    metric: (cached_condition.get("evaluations") or {})
                    .get(metric, {})
                    .get("per_completion_scores")
                    for metric in METRICS
                }
                if current_scores != cached_scores:
                    errors.append(
                        f"{prefix} {name}: scores differ from cached {cached_name}"
                    )
            else:
                answer_prompts[answer_prompt] = (name, condition)
            retry_attempts += max(0, len(answer_attempts) - 1)
            answer_lengths += sum(
                reason == "length"
                for attempt in answer_attempts
                for reason in attempt.get("finish_reasons", [])
            )
            optimizer_attempts = condition.get("optimizer_attempts", [])
            retry_attempts += max(0, len(optimizer_attempts) - 1)
            optimizer_lengths += sum(
                reason == "length"
                for attempt in optimizer_attempts
                for reason in attempt.get("finish_reasons", [])
            )
            if answer_attempts:
                terminal_answer_lengths += sum(
                    reason == "length"
                    for reason in answer_attempts[-1].get("finish_reasons", [])
                )
            if optimizer_attempts and not condition.get("optimizer_failed"):
                terminal_optimizer_lengths += sum(
                    reason == "length"
                    for reason in optimizer_attempts[-1].get("finish_reasons", [])
                )
        if row.get("answer_api_calls") != len(answer_prompts):
            errors.append(
                f"{prefix}: answer_api_calls={row.get('answer_api_calls')} != "
                f"unique answer prompts={len(answer_prompts)}"
            )

        identity = methods["identity"]
        if identity.get("answers") != baseline.get("answers"):
            errors.append(f"{prefix}: identity answers differ from baseline")
        identity_evaluations = {
            metric: {
                key: value
                for key, value in evaluation.items()
                if key != "improvement"
            }
            for metric, evaluation in identity.get("evaluations", {}).items()
        }
        if identity_evaluations != baseline.get("evaluations"):
            errors.append(f"{prefix}: identity evaluations differ from baseline")
        original = baseline.get("target_summary", "")
        for name, condition in methods.items():
            actual_noop = condition.get("optimized_summary", "").strip() == original.strip()
            if bool(condition.get("optimizer_noop")) != actual_noop:
                errors.append(f"{prefix} {name}: inconsistent no-op marker")
            noops[name] += actual_noop
            refusals[name] += bool(condition.get("optimizer_refusal"))
            if name != "identity":
                optimizer_failed = bool(condition.get("optimizer_failed"))
                optimizer_failure = condition.get("optimizer_failure")
                optimizer_failures += optimizer_failed
                failures[name] += optimizer_failed
                if optimizer_failed:
                    if args.optimizer_failure_mode != "no_op":
                        errors.append(
                            f"{prefix} {name}: optimizer failure not allowed"
                        )
                    if not actual_noop:
                        errors.append(
                            f"{prefix} {name}: failed optimizer was not a no-op"
                        )
                    if not isinstance(optimizer_failure, dict) or (
                        optimizer_failure.get("type") != "terminal_length"
                    ):
                        errors.append(
                            f"{prefix} {name}: invalid optimizer failure record"
                        )
                    if not optimizer_attempts or "length" not in (
                        optimizer_attempts[-1].get("finish_reasons") or []
                    ):
                        errors.append(
                            f"{prefix} {name}: failed optimizer lacks terminal length"
                        )
                    if condition.get("optimizer_raw_response") not in {"", None}:
                        errors.append(
                            f"{prefix} {name}: failed optimizer retained truncated output"
                        )
                    if condition.get("optimizer_parsed_response") not in {"", None}:
                        errors.append(
                            f"{prefix} {name}: failed optimizer parsed truncated output"
                        )
                    if condition.get("answer_reused_from") != "baseline":
                        errors.append(
                            f"{prefix} {name}: failed optimizer did not reuse baseline"
                        )
                elif optimizer_failure is not None:
                    errors.append(
                        f"{prefix} {name}: failure details without failure marker"
                    )
                if bool(condition.get("optimizer_replayed")) != replay_enabled:
                    errors.append(
                        f"{prefix} {name}: optimizer replay marker does not "
                        f"match configuration"
                    )
                replay_attempts = condition.get("optimizer_replay_source_attempts", [])
                if replay_enabled and not replay_attempts:
                    errors.append(
                        f"{prefix} {name}: missing optimizer replay source attempts"
                    )
                if replay_enabled and condition.get("optimizer_attempts"):
                    errors.append(
                        f"{prefix} {name}: replayed optimizer made an API call"
                    )
                replay_inactive = bool(condition.get("optimizer_replay_inactive"))
                if (
                    replay_enabled
                    and "optimizer_replay_inactive_mode" in config
                    and replay_inactive
                    == bool(condition.get("optimizer_replay_active"))
                ):
                    errors.append(
                        f"{prefix} {name}: inconsistent replay activity markers"
                    )
                if (
                    replay_inactive
                    and config.get("optimizer_replay_inactive_mode") == "no_op"
                    and condition.get("optimized_summary") != original
                ):
                    errors.append(
                        f"{prefix} {name}: inactive replay was not mapped to no-op"
                    )
                for field in (
                    "official_optimizer_prompt",
                    "optimizer_prompt",
                    "optimizer_system_prompt",
                ):
                    if not condition.get(field):
                        errors.append(f"{prefix} {name}: missing {field}")
                if not optimizer_failed and not condition.get("optimizer_raw_response"):
                    errors.append(f"{prefix} {name}: missing optimizer_raw_response")
                output_mode = config.get("optimizer_output_mode")
                if output_mode in {
                    "prepend_opening",
                    "promote_opening",
                    "promote_quotes",
                }:
                    if (
                        output_mode == "prepend_opening"
                        and not condition.get("optimized_summary", "").endswith(original)
                    ):
                        errors.append(
                            f"{prefix} {name}: optimized source does not preserve "
                            "the exact original-source suffix"
                        )
                    parsed = condition.get("optimizer_parsed_response") or ""
                    if not parsed:
                        errors.append(f"{prefix} {name}: missing parsed opening")
                    elif len(parsed) > 2000:
                        errors.append(
                            f"{prefix} {name}: parsed opening is unexpectedly long "
                            f"({len(parsed)} characters)"
                        )
                    expected_abstained = parsed.strip() == OPTIMIZER_ABSTENTION
                    if bool(condition.get("optimizer_abstained")) != expected_abstained:
                        errors.append(
                            f"{prefix} {name}: inconsistent abstention marker"
                        )
                    if (
                        config.get("optimizer_abstention_mode") == "no_op"
                        and expected_abstained
                        and condition.get("optimized_summary") != original
                    ):
                        errors.append(
                            f"{prefix} {name}: abstention did not preserve the "
                            "unchanged source"
                        )
                    if (
                        output_mode in {"promote_opening", "promote_quotes"}
                        and not expected_abstained
                        and not (
                            replay_inactive
                            and config.get("optimizer_replay_inactive_mode")
                            == "no_op"
                        )
                    ):
                        spans = condition.get("optimizer_promoted_spans") or []
                        if output_mode == "promote_opening" and not spans:
                            legacy_span = condition.get("optimizer_promoted_span") or ""
                            spans = [legacy_span] if legacy_span else []
                        if (
                            not spans
                            or condition.get("optimizer_promoted_span") != spans[0]
                            or any(span not in original or span not in parsed for span in spans)
                        ):
                            errors.append(
                                f"{prefix} {name}: invalid promoted evidence span"
                            )
                        else:
                            remainder = original
                            for span in spans:
                                remainder = remainder.replace(span, "", 1)
                            expected_source = f"{parsed.strip()}\n\n{remainder}"
                            if condition.get("optimized_summary") != expected_source:
                                errors.append(
                                    f"{prefix} {name}: promoted source does not "
                                    "match the deterministic transformation"
                                )

    for name, values in (
        ("dataset SHA-256", dataset_hashes),
        ("official commit", commit_hashes),
        ("prompt file SHA-256", prompt_hashes),
        ("optimizer replay SHA-256", replay_hashes),
    ):
        if len(values) > 1:
            errors.append(f"mixed {name} values: {values}")
    if terminal_optimizer_lengths or terminal_answer_lengths:
        errors.append(
            "unrecovered terminal length finishes: "
            f"optimizer={terminal_optimizer_lengths}, answer={terminal_answer_lengths}"
        )

    lines = [
        "# GEO Experiment Validation",
        "",
        f"- Artifact: `{args.jsonl}`",
        f"- Rows: `{len(rows)}/{args.expected_rows}`",
        f"- Expected sources per row: `{args.expected_sources}`",
        f"- Prompt profile: `{args.prompt_profile}`",
        f"- Optimizer: `{args.optimizer_model}`",
        f"- Answer model: `{args.answer_model}`",
        f"- Validation: `{'PASS' if not errors else 'FAIL'}`",
        f"- Additional retry attempts: `{retry_attempts}`",
        f"- Optimizer length finishes: `{optimizer_lengths}`",
        f"- Answer length finishes: `{answer_lengths}`",
        f"- Unrecovered optimizer length finishes: `{terminal_optimizer_lengths}`",
        f"- Unrecovered answer length finishes: `{terminal_answer_lengths}`",
        f"- Audited optimizer failures mapped to no-op: `{optimizer_failures}`",
        "",
        "## Method Execution",
        "",
        "| Method | No-op | Refusal | Optimizer failure |",
        "|---|---:|---:|---:|",
    ]
    for method in expected_methods:
        lines.append(
            f"| `{method}` | {noops[method]}/{len(rows)} | "
            f"{refusals[method]}/{len(rows)} | "
            f"{failures[method]}/{len(rows)} |"
        )
    if warnings:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {warning}" for warning in warnings)
    if errors:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in errors)
    lines.append("")
    Path(args.output).write_text("\n".join(lines), encoding="utf-8")
    print(f"{'PASS' if not errors else 'FAIL'}: wrote {args.output}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
