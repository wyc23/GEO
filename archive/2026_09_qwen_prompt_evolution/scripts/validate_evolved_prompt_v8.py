#!/usr/bin/env python3
"""Validate v8 extraction and evaluation artifacts without making API calls."""

import argparse
import json
import math
import tempfile
from pathlib import Path

from run_evolved_prompt_v8_experiment import (
    CONDITIONS,
    EVIDENCE_VERIFIER_SYSTEM_PROMPT,
    LOW_CONTROL_VERIFIER_SYSTEM_PROMPT,
    build_answer_prompt,
    build_condition_sources,
    load_dataset,
    load_jsonl,
    load_prompt_profile,
    parse_passages_strict,
    render_extraction_prompt,
    render_verifier_prompt,
    select_low_relevance_passages,
    sha256_text,
)
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    load_official_modules,
    score_answers,
    sha256_file,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--prompt-file", default="evolved_prompt_v8.md")
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument(
        "--screen-jsonl", default="evolved_v8_official_first50_screen.jsonl"
    )
    parser.add_argument("--experiment-jsonl")
    parser.add_argument("--start-line", type=int, default=1)
    parser.add_argument("--expected-rows", type=int, default=50)
    parser.add_argument(
        "--output", default="EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_VALIDATION.md"
    )
    return parser.parse_args()


class Audit:
    def __init__(self):
        self.checks = []
        self.failures = []

    def check(self, condition, message):
        self.checks.append(message)
        if not condition:
            self.failures.append(message)

    def equal(self, actual, expected, message):
        self.check(actual == expected, f"{message}: got {actual!r}, expected {expected!r}")


def parse_boolean_response(raw, field):
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        return False, None, f"invalid JSON: {exc}"
    valid = (
        isinstance(value, dict)
        and isinstance(value.get(field), bool)
        and isinstance(value.get("reason"), str)
    )
    return (
        valid,
        value.get(field) if valid else None,
        value.get("reason") if valid else "invalid verifier schema",
    )


def validate_attempts(audit, attempts, label, require_attempt=True):
    audit.check(isinstance(attempts, list), f"{label}: attempts is a list")
    if not isinstance(attempts, list):
        return
    if require_attempt:
        audit.check(bool(attempts), f"{label}: at least one API attempt is retained")
    if attempts:
        final_attempt = attempts[-1]
        audit.check(
            final_attempt.get("status_code") == 200,
            f"{label}: final API attempt has HTTP 200",
        )
        audit.check(
            "length" not in (final_attempt.get("finish_reasons") or []),
            f"{label}: final API attempt did not finish by length",
        )


def validate_boolean_verifier(audit, verifier, field, repeats, label):
    judgments = verifier.get("judgments") or []
    audit.equal(len(judgments), repeats, f"{label}: judgment count")
    values = []
    reasons = []
    for index, judgment in enumerate(judgments, 1):
        judgment_label = f"{label} repeat {index}"
        audit.equal(judgment.get("repeat"), index, f"{judgment_label}: repeat index")
        valid, value, reason = parse_boolean_response(
            judgment.get("raw_response"), field
        )
        audit.equal(judgment.get("valid"), valid, f"{judgment_label}: schema")
        audit.equal(judgment.get("value"), value, f"{judgment_label}: value")
        audit.equal(judgment.get("reason"), reason, f"{judgment_label}: reason")
        validate_attempts(audit, judgment.get("attempts"), judgment_label)
        if valid:
            values.append(value)
        reasons.append(judgment.get("reason"))
    consensus = len(values) == repeats and len(set(values)) == 1
    expected_value = values[0] if consensus else None
    audit.equal(verifier.get("valid"), consensus, f"{label}: consensus schema")
    audit.equal(verifier.get("value"), expected_value, f"{label}: consensus value")
    audit.equal(
        verifier.get("reason"), " | ".join(reasons), f"{label}: combined reason"
    )
    return consensus, expected_value


def validate_screen_row(audit, row, line, record, profile, dataset_hash, prompt_hash):
    label = f"screen line {line}"
    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("line"), line, f"{label}: line")
    audit.equal(row.get("query"), record.get("query"), f"{label}: query")
    target_idx = int(record["sugg_idx"])
    source = record["sources"][target_idx].get("cleaned_text", "")
    audit.equal(row.get("target_index"), target_idx, f"{label}: target index")
    audit.equal(row.get("target_rank"), target_idx + 1, f"{label}: target rank")
    audit.equal(
        row.get("target_source_sha256"), sha256_text(source), f"{label}: source hash"
    )
    config = row.get("config") or {}
    verifier_repeats = int(config.get("verifier_repeats", 0))
    audit.check(verifier_repeats >= 1, f"{label}: positive verifier repeat count")
    audit.equal(config.get("dataset_sha256"), dataset_hash, f"{label}: dataset hash")
    audit.equal(config.get("prompt_file_sha256"), prompt_hash, f"{label}: prompt hash")
    audit.equal(config.get("source_field"), "cleaned_text", f"{label}: source field")
    audit.equal(
        config.get("evidence_verifier_system_sha256"),
        sha256_text(EVIDENCE_VERIFIER_SYSTEM_PROMPT),
        f"{label}: evidence verifier hash",
    )
    audit.equal(
        config.get("low_control_verifier_system_sha256"),
        sha256_text(LOW_CONTROL_VERIFIER_SYSTEM_PROMPT),
        f"{label}: low verifier hash",
    )
    expected_prompt = render_extraction_prompt(profile, record["query"], source)
    audit.equal(
        row.get("optimizer_system_prompt"),
        profile["system_prompt"],
        f"{label}: optimizer system prompt",
    )
    audit.equal(row.get("optimizer_prompt"), expected_prompt, f"{label}: optimizer prompt")
    audit.equal(
        row.get("optimizer_prompt_sha256"),
        sha256_text(expected_prompt),
        f"{label}: optimizer prompt hash",
    )
    validate_attempts(audit, row.get("optimizer_attempts"), f"{label} extraction")
    passages, extractor_state, extractor_error = parse_passages_strict(
        row.get("optimizer_raw_response", ""), source, config.get("max_evidence_chars", 1200)
    )
    audit.equal(
        row.get("extractor_classification"),
        extractor_state,
        f"{label}: strict extraction state",
    )
    audit.equal(row.get("passages"), passages, f"{label}: exact passages")
    audit.equal(
        row.get("evidence_chars"), sum(map(len, passages)), f"{label}: evidence chars"
    )

    expected_final_state = extractor_state
    expected_error = extractor_error
    verifier = row.get("evidence_verifier")
    if extractor_state == "active":
        audit.check(isinstance(verifier, dict), f"{label}: evidence verifier retained")
        if isinstance(verifier, dict):
            audit.equal(
                verifier.get("system_prompt"),
                EVIDENCE_VERIFIER_SYSTEM_PROMPT,
                f"{label}: evidence verifier system prompt",
            )
            audit.equal(
                verifier.get("prompt"),
                render_verifier_prompt(record["query"], passages),
                f"{label}: evidence verifier prompt",
            )
            valid, supported = validate_boolean_verifier(
                audit,
                verifier,
                "supported",
                verifier_repeats,
                f"{label} evidence verifier",
            )
            if not valid:
                expected_final_state = "invalid_verifier"
                expected_error = verifier.get("reason")
            elif not supported:
                expected_final_state = "rejected_by_verifier"
                expected_error = verifier.get("reason")
    else:
        audit.equal(verifier, None, f"{label}: no verifier for inactive extraction")
    audit.equal(row.get("classification"), expected_final_state, f"{label}: final state")
    audit.equal(row.get("classification_error"), expected_error, f"{label}: final error")
    audit.equal(row.get("active"), expected_final_state == "active", f"{label}: active")

    expected_low, expected_ratio = select_low_relevance_passages(
        record["query"],
        source,
        passages if expected_final_state == "active" else [],
        config.get("max_evidence_chars", 1200),
    )
    audit.equal(
        row.get("low_relevance_passages"), expected_low, f"{label}: low passages"
    )
    actual_ratio = row.get("low_length_ratio")
    audit.check(
        (actual_ratio is None and expected_ratio is None)
        or (
            isinstance(actual_ratio, (int, float))
            and isinstance(expected_ratio, (int, float))
            and math.isclose(actual_ratio, expected_ratio, abs_tol=1e-12)
        ),
        f"{label}: low length ratio",
    )
    length_matched = bool(
        expected_final_state == "active"
        and expected_low
        and expected_ratio is not None
        and 0.8 <= expected_ratio <= 1.2
    )
    audit.equal(
        row.get("low_length_matched"), length_matched, f"{label}: low length gate"
    )
    low_verifier = row.get("low_control_verifier")
    expected_low_valid = False
    if length_matched:
        audit.check(isinstance(low_verifier, dict), f"{label}: low verifier retained")
        if isinstance(low_verifier, dict):
            audit.equal(
                low_verifier.get("system_prompt"),
                LOW_CONTROL_VERIFIER_SYSTEM_PROMPT,
                f"{label}: low verifier system prompt",
            )
            audit.equal(
                low_verifier.get("prompt"),
                render_verifier_prompt(record["query"], expected_low),
                f"{label}: low verifier prompt",
            )
            valid, answers_question = validate_boolean_verifier(
                audit,
                low_verifier,
                "answers_question",
                verifier_repeats,
                f"{label} low verifier",
            )
            expected_low_valid = bool(valid and not answers_question)
    else:
        audit.equal(low_verifier, None, f"{label}: no low verifier without length gate")
    audit.equal(
        row.get("low_control_valid"), expected_low_valid, f"{label}: low control gate"
    )


def nested_numbers_close(actual, expected):
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            nested_numbers_close(left, right) for left, right in zip(actual, expected)
        )
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
    return actual == expected


def validate_experiment_row(audit, row, line, record, screen, template, utils):
    label = f"experiment line {line}"
    audit.equal(row.get("status"), "ok", f"{label}: status")
    audit.equal(row.get("line"), line, f"{label}: line")
    audit.equal(row.get("query"), record["query"], f"{label}: query")
    audit.equal(row.get("target_index"), int(record["sugg_idx"]), f"{label}: target")
    audit.equal(row.get("screen"), screen, f"{label}: embedded screen")
    results = row.get("results") or {}
    audit.equal(tuple(results), CONDITIONS, f"{label}: condition order")
    payloads = build_condition_sources(record, screen)
    seen_prompts = {}
    for condition in CONDITIONS:
        result = results.get(condition) or {}
        condition_label = f"{label} {condition}"
        payload = payloads[condition]
        expected_prompt = build_answer_prompt(template, record["query"], payload["sources"])
        audit.equal(result.get("condition"), condition, f"{condition_label}: name")
        audit.equal(
            result.get("treatment_active"), payload["active"], f"{condition_label}: active"
        )
        audit.equal(
            result.get("target_prefix"), payload["prefix"], f"{condition_label}: prefix"
        )
        audit.equal(
            result.get("target_source"), payload["target"], f"{condition_label}: target source"
        )
        audit.equal(
            result.get("target_source_sha256"),
            sha256_text(payload["target"]),
            f"{condition_label}: target hash",
        )
        audit.equal(result.get("answer_prompt"), expected_prompt, f"{condition_label}: prompt")
        prompt_hash = sha256_text(expected_prompt)
        audit.equal(
            result.get("answer_prompt_sha256"), prompt_hash, f"{condition_label}: prompt hash"
        )
        answers = result.get("answers") or []
        expected_n = int((row.get("config") or {}).get("num_completions", 0))
        audit.equal(len(answers), expected_n, f"{condition_label}: answer count")
        audit.check(all(isinstance(answer, str) and answer for answer in answers), f"{condition_label}: answers nonempty")
        expected_evaluations = score_answers(
            utils, answers, 5, int(record["sugg_idx"])
        )
        audit.check(
            nested_numbers_close(result.get("evaluations"), expected_evaluations),
            f"{condition_label}: official metrics recompute exactly",
        )
        if prompt_hash in seen_prompts:
            canonical_condition, canonical = seen_prompts[prompt_hash]
            audit.equal(result.get("answer_cache_hit"), True, f"{condition_label}: cache hit")
            audit.equal(
                result.get("answer_cache_from"),
                canonical_condition,
                f"{condition_label}: cache source",
            )
            audit.equal(answers, canonical.get("answers"), f"{condition_label}: cached answers")
            audit.equal(
                result.get("evaluations"),
                canonical.get("evaluations"),
                f"{condition_label}: cached evaluations",
            )
            validate_attempts(
                audit,
                result.get("answer_attempts"),
                f"{condition_label} cached",
                require_attempt=False,
            )
            audit.equal(
                result.get("answer_attempts"), [], f"{condition_label}: no cached API call"
            )
        else:
            audit.equal(result.get("answer_cache_hit"), False, f"{condition_label}: cache miss")
            audit.equal(result.get("answer_cache_from"), None, f"{condition_label}: no cache source")
            validate_attempts(audit, result.get("answer_attempts"), condition_label)
            seen_prompts[prompt_hash] = (condition, result)


def render_report(args, audit, screen_rows, experiment_rows):
    status = "PASS" if not audit.failures else "FAIL"
    active = sum(
        row.get("status") == "ok" and row.get("active") for row in screen_rows
    )
    low_valid = sum(
        row.get("status") == "ok" and row.get("low_control_valid")
        for row in screen_rows
    )
    lines = [
        "# Evolved Prompt v8 Validation",
        "",
        f"**Result: {status}**",
        "",
        f"- Screen rows: `{len(screen_rows)}/{args.expected_rows}`",
        f"- Strict active rows: `{active}`",
        f"- Valid low-relevance controls: `{low_valid}`",
        f"- Experiment rows: `{len(experiment_rows) if experiment_rows is not None else 'not requested'}`",
        f"- Checks executed: `{len(audit.checks)}`",
        f"- Failed checks: `{len(audit.failures)}`",
        "",
        "The validator reconstructs optimizer prompts, strict JSON grounding, both verifier decisions, deterministic target-source transformations, exact answer prompts, prompt-cache reuse, and all three official metrics from saved answers.",
        "",
    ]
    if audit.failures:
        lines.extend(["## Failures", ""])
        for failure in audit.failures[:200]:
            lines.append(f"- {failure}")
        if len(audit.failures) > 200:
            lines.append(f"- ... {len(audit.failures) - 200} additional failures omitted")
        lines.append("")
    return "\n".join(lines)


def main():
    args = parse_args()
    audit = Audit()
    dataset = load_dataset(args.dataset)
    profile = load_prompt_profile(args.prompt_file)
    dataset_hash = sha256_file(args.dataset)
    prompt_hash = sha256_file(args.prompt_file)
    expected_lines = list(range(args.start_line, args.start_line + args.expected_rows))
    screen_rows = load_jsonl(args.screen_jsonl)
    screen_by_line = {row.get("line"): row for row in screen_rows}
    audit.equal(len(screen_rows), args.expected_rows, "screen row count")
    audit.equal(sorted(screen_by_line), expected_lines, "screen line coverage")
    audit.equal(len(screen_by_line), len(screen_rows), "screen lines unique")
    for line in expected_lines:
        row = screen_by_line.get(line)
        if row is None:
            continue
        validate_screen_row(
            audit, row, line, dataset[line - 1], profile, dataset_hash, prompt_hash
        )

    experiment_rows = None
    if args.experiment_jsonl:
        experiment_rows = load_jsonl(args.experiment_jsonl)
        experiment_by_line = {row.get("line"): row for row in experiment_rows}
        audit.equal(len(experiment_rows), args.expected_rows, "experiment row count")
        audit.equal(sorted(experiment_by_line), expected_lines, "experiment line coverage")
        audit.equal(len(experiment_by_line), len(experiment_rows), "experiment lines unique")
        audit.equal(
            (experiment_rows[0].get("config") or {}).get("dataset_sha256")
            if experiment_rows
            else None,
            dataset_hash,
            "experiment dataset hash",
        )
        audit.equal(
            (experiment_rows[0].get("config") or {}).get("prompt_file_sha256")
            if experiment_rows
            else None,
            prompt_hash,
            "experiment prompt hash",
        )
        audit.equal(
            (experiment_rows[0].get("config") or {}).get("screen_jsonl_sha256")
            if experiment_rows
            else None,
            sha256_file(args.screen_jsonl),
            "experiment screen hash",
        )
        with tempfile.TemporaryDirectory(prefix="geo-v8-validation-") as temp_dir:
            _, _, utils, generative_le, _ = load_official_modules(
                args.official_commit, Path(temp_dir) / "cache.json", temp_dir
            )
            for line in expected_lines:
                row = experiment_by_line.get(line)
                screen = screen_by_line.get(line)
                if row is None or screen is None:
                    continue
                validate_experiment_row(
                    audit,
                    row,
                    line,
                    dataset[line - 1],
                    screen,
                    generative_le.query_prompt,
                    utils,
                )

    Path(args.output).write_text(
        render_report(args, audit, screen_rows, experiment_rows), encoding="utf-8"
    )
    print(Path(args.output).read_text(encoding="utf-8"), end="")
    if audit.failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
