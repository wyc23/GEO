#!/usr/bin/env python3
"""Run GEO methods with separate optimizer/answer models on arbitrary source counts."""

import argparse
import copy
import hashlib
import json
import re
import tempfile
import time
from collections import defaultdict
from pathlib import Path

from official_geo_prompt_profiles import (
    build_structured_target_evidence,
    build_target_verified_evidence,
    load_refined_prompt_profile,
    render_refined_user_prompt,
)
from run_official_geo_qwen_reproduction import (
    ChatRequestError,
    DEFAULT_COMMIT,
    detect_optimizer_refusal,
    load_official_modules,
    official_summary_parser,
    request_chat,
    score_answers,
    sha256_file,
)


METRICS = ("simple_wordpos", "simple_word", "simple_pos")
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
OPTIMIZER_ABSTENTION = (
    "# Query Evidence\n\n"
    "The supplied source does not explicitly answer this query."
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--official-commit", default=DEFAULT_COMMIT)
    parser.add_argument("--answer-base-url", default="http://127.0.0.1:18000/v1")
    parser.add_argument("--answer-model", default="qwen3.6-27b")
    parser.add_argument("--optimizer-base-url", default="http://127.0.0.1:18001/v1")
    parser.add_argument("--optimizer-model", default="qwen3.8-27b-unsensored")
    parser.add_argument(
        "--prompt-profile", choices=("official", "refined"), default="official"
    )
    parser.add_argument("--prompt-file", default="refined_prompt.md")
    parser.add_argument(
        "--verified-evidence-mode",
        choices=("none", "target_raw", "target_structured"),
        default="target_raw",
    )
    parser.add_argument("--include-retrieval-control", action="store_true")
    parser.add_argument(
        "--methods",
        help="Comma-separated subset of the nine LLM improvement methods",
    )
    parser.add_argument(
        "--optimizer-output-mode",
        choices=(
            "full_source",
            "prepend_opening",
            "promote_opening",
            "promote_quotes",
        ),
        default="full_source",
    )
    parser.add_argument(
        "--optimizer-abstention-mode",
        choices=("keep_output", "no_op"),
        default="keep_output",
    )
    parser.add_argument(
        "--optimizer-replay-jsonl",
        help=(
            "Reuse screened optimizer responses keyed by original_line and method; "
            "the rendered prompts must match byte-for-byte"
        ),
    )
    parser.add_argument(
        "--optimizer-replay-inactive-mode",
        choices=("keep", "no_op"),
        default="keep",
        help="How to handle replay records whose screening active flag is false",
    )
    parser.add_argument("--source-field", default="cleaned_text")
    parser.add_argument("--fallback-source-field", default="raw_text")
    parser.add_argument("--start-line", type=int, default=1)
    parser.add_argument("--end-line", type=int)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output-jsonl", required=True)
    parser.add_argument("--output-md", required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--answer-temperature", type=float, default=0.5)
    parser.add_argument("--answer-max-tokens", type=int, default=4096)
    parser.add_argument("--optimizer-temperature", type=float, default=0.0)
    parser.add_argument("--optimizer-max-tokens", type=int, default=4096)
    parser.add_argument("--adaptive-max-tokens", type=int, default=32768)
    parser.add_argument(
        "--optimizer-failure-mode",
        choices=("error", "no_op"),
        default="error",
        help=(
            "Map a terminal optimizer length failure to an audited source no-op; "
            "all other optimizer failures remain fatal"
        ),
    )
    parser.add_argument("--num-completions", type=int, default=5)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=600)
    return parser.parse_args()


def sha256_text(text):
    return hashlib.sha256((text or "").encode()).hexdigest()


def load_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_optimizer_replay(path):
    if not path:
        return {}
    replay = {}
    for row in load_jsonl(path):
        if row.get("status") != "ok":
            continue
        original_line = row.get("original_line")
        if not isinstance(original_line, int):
            raise ValueError(f"replay row has invalid original_line: {original_line!r}")
        if original_line in replay:
            raise ValueError(f"duplicate replay original_line: {original_line}")
        methods = {}
        for item in row.get("methods") or []:
            method = item.get("method")
            if not method or method in methods:
                raise ValueError(
                    f"invalid or duplicate replay method at original line "
                    f"{original_line}: {method!r}"
                )
            methods[method] = item
        replay[original_line] = methods
    return replay


def write_jsonl(path, rows):
    rows = sorted(rows, key=lambda row: row.get("line", 0))
    temporary = Path(f"{path}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def source_text(source, primary, fallback):
    for field in (primary, fallback, "summary", "source"):
        value = source.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip(), field
    return "", None


def build_answer_prompt(template, query, sources):
    source_text_value = "\n\n".join(
        f"### Source {index + 1}:\n{source}\n\n\n"
        for index, source in enumerate(sources)
    )
    return template.format(query=query, source_text=source_text_value)


def target_citation_rate(answers, target_idx):
    target_citation = target_idx + 1
    hits = 0
    for answer in answers:
        citations = {
            int(re.findall(r"\d+", citation)[0])
            for citation in re.findall(r"\[[^\w\s]*\d+[^\w\s]*\]", answer)
        }
        hits += target_citation in citations
    return hits / len(answers) if answers else 0.0


def normalized(text):
    return (text or "").strip()


def opening_body(text):
    paragraphs = [part.strip() for part in (text or "").split("\n\n") if part.strip()]
    if (
        len(paragraphs) > 1
        and paragraphs[0].lstrip("# ").casefold() == "query evidence"
    ):
        return paragraphs[1]
    return paragraphs[0] if paragraphs else ""


def promoted_spans(opening, source):
    body = opening_body(opening)
    quoted = [
        next(value for value in match.groups() if value is not None)
        for match in re.finditer(r'"([^"\n]+)"|“([^”\n]+)”', body)
    ]
    candidates = quoted or [body]
    result = []
    for candidate in candidates:
        if candidate not in source:
            raise ValueError(
                "grounded opening contains a span absent from the target source"
            )
        if candidate not in result:
            result.append(candidate)
    if not result:
        raise ValueError("grounded opening does not contain an exact target-source span")
    return result


def promoted_span(opening, source):
    return promoted_spans(opening, source)[0]


def endpoint_transport_failure(exc):
    message = repr(exc)
    return any(
        marker in message
        for marker in (
            "Connection refused",
            "Failed to establish a new connection",
            "Remote end closed connection",
            "Max retries exceeded",
        )
    )


def terminal_length(attempts):
    return bool(attempts) and any(
        reason == "length" for reason in attempts[-1].get("finish_reasons", [])
    )


def mean(values):
    if not hasattr(values, "__len__"):
        values = list(values)
    return sum(values) / len(values)


def summarize(rows, config):
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    error_rows = [row for row in rows if row.get("status") == "error"]
    lines = [
        "# Split-model GEO Experiment",
        "",
        f"- Dataset: `{config['dataset']}`",
        f"- Dataset SHA-256: `{config['dataset_sha256']}`",
        f"- Official code commit: `{config['official_commit']}`",
        f"- Prompt profile: `{config['prompt_profile']}`",
        f"- Optimizer: `{config['optimizer_model']}` at `{config['optimizer_base_url']}`",
        f"- Answer model: `{config['answer_model']}` at `{config['answer_base_url']}`",
        f"- Answer completions per condition: `{config['num_completions']}`",
        f"- Completed queries: `{len(ok_rows)}`",
        f"- Error queries: `{len(error_rows)}`",
        "",
        "## Objective Metrics",
        "",
        "Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.",
        "Target cited is the fraction of answers containing the target source's literal `[n]` marker.",
        "",
        "| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    method_names = tuple(config.get("methods") or METHODS)
    for method in ("baseline", *method_names):
        for metric in METRICS:
            baseline_values = [
                row["baseline"]["evaluations"][metric]["target_score"]
                for row in ok_rows
            ]
            if method == "baseline":
                values = baseline_values
                citation_rates = [
                    target_citation_rate(row["baseline"]["answers"], row["sugg_idx"])
                    for row in ok_rows
                ]
            else:
                values = [
                    next(item for item in row["methods"] if item["method"] == method)[
                        "evaluations"
                    ][metric]["target_score"]
                    for row in ok_rows
                ]
                citation_rates = []
                for row in ok_rows:
                    condition = next(
                        item for item in row["methods"] if item["method"] == method
                    )
                    citation_rates.append(
                        target_citation_rate(condition["answers"], row["sugg_idx"])
                    )
            if not values:
                continue
            baseline_mean = mean(baseline_values)
            value_mean = mean(values)
            relative = (
                100 * (value_mean - baseline_mean) / baseline_mean
                if baseline_mean
                else None
            )
            relative_text = f"{relative:+.1f}%" if relative is not None else "n/a"
            positive_rate = mean(
                float(value > baseline)
                for value, baseline in zip(values, baseline_values)
            )
            lines.append(
                f"| `{method}` | `{metric}` | {len(values)} | "
                f"{100 * value_mean:.3f} | {relative_text} | "
                f"{positive_rate:.3f} | {100 * mean(citation_rates):.1f}% |"
            )

    lines.extend(
        [
            "",
            "## Execution Quality",
            "",
            "| Method | No-op | Refusal | Optimizer failure | Optimizer length finish | Answer length finish |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for method in method_names:
        blocks = [
            next(item for item in row["methods"] if item["method"] == method)
            for row in ok_rows
        ]
        lines.append(
            f"| `{method}` | {sum(block['optimizer_noop'] for block in blocks)} | "
            f"{sum(block['optimizer_refusal'] for block in blocks)} | "
            f"{sum(block.get('optimizer_failed', False) for block in blocks)} | "
            f"{sum(reason == 'length' for block in blocks for attempt in block['optimizer_attempts'] for reason in attempt.get('finish_reasons', []))} | "
            f"{sum(reason == 'length' for block in blocks for attempt in block['answer_attempts'] for reason in attempt.get('finish_reasons', []))} |"
        )
    if error_rows:
        lines.extend(["", "## Errors", ""])
        for row in error_rows:
            lines.append(f"- Line {row['line']}: `{row.get('error')}`")
    return "\n".join(lines) + "\n"


def main():
    args = parse_args()
    dataset_path = Path(args.dataset)
    output_jsonl = Path(args.output_jsonl)
    output_md = Path(args.output_md)
    prompt_profile = (
        load_refined_prompt_profile(args.prompt_file)
        if args.prompt_profile == "refined"
        else None
    )
    optimizer_replay = load_optimizer_replay(args.optimizer_replay_jsonl)
    if args.include_retrieval_control and (
        not prompt_profile
        or "query_relevance_control" not in prompt_profile["user_prompts"]
    ):
        raise SystemExit(
            "--include-retrieval-control requires a prompt profile defining "
            "query_relevance_control"
        )
    selected_methods = set(METHODS[1:])
    if args.methods:
        selected_methods = {
            method.strip() for method in args.methods.split(",") if method.strip()
        }
        unknown = selected_methods - set(METHODS[1:])
        if unknown:
            raise SystemExit(f"Unknown methods in --methods: {sorted(unknown)}")
        if not selected_methods:
            raise SystemExit("--methods must select at least one LLM method")
    experiment_methods = ["identity"]
    if args.include_retrieval_control:
        experiment_methods.append("query_relevance_control")
    experiment_methods.extend(
        method for method in METHODS[1:] if method in selected_methods
    )
    experiment_methods = tuple(experiment_methods)
    config = {
        "dataset": str(dataset_path),
        "dataset_sha256": sha256_file(dataset_path),
        "official_commit": args.official_commit,
        "prompt_profile": args.prompt_profile,
        "prompt_file": args.prompt_file if prompt_profile else None,
        "prompt_file_sha256": (
            prompt_profile["file_sha256"] if prompt_profile else None
        ),
        "verified_evidence_mode": (
            args.verified_evidence_mode if prompt_profile else None
        ),
        "answer_base_url": args.answer_base_url,
        "answer_model": args.answer_model,
        "optimizer_base_url": args.optimizer_base_url,
        "optimizer_model": args.optimizer_model,
        "answer_temperature": args.answer_temperature,
        "answer_max_tokens": args.answer_max_tokens,
        "optimizer_temperature": args.optimizer_temperature,
        "optimizer_max_tokens": args.optimizer_max_tokens,
        "adaptive_max_tokens": args.adaptive_max_tokens,
        "optimizer_failure_mode": args.optimizer_failure_mode,
        "num_completions": args.num_completions,
        "methods": list(experiment_methods),
        "optimizer_output_mode": args.optimizer_output_mode,
        "optimizer_abstention_mode": args.optimizer_abstention_mode,
        "optimizer_replay_jsonl": args.optimizer_replay_jsonl,
        "optimizer_replay_sha256": (
            sha256_file(args.optimizer_replay_jsonl)
            if args.optimizer_replay_jsonl
            else None
        ),
        "optimizer_replay_inactive_mode": args.optimizer_replay_inactive_mode,
        "source_field": args.source_field,
        "fallback_source_field": args.fallback_source_field,
    }

    rows = load_jsonl(output_jsonl) if args.resume else []
    if args.resume:
        rows = [row for row in rows if row.get("status") == "ok"]
        write_jsonl(output_jsonl, rows)
    else:
        output_jsonl.write_text("", encoding="utf-8")
    completed_lines = {row["line"] for row in rows}

    with tempfile.TemporaryDirectory(prefix="geo-split-model-") as temp_dir:
        cache_path = Path(temp_dir) / "global_cache.json"
        _, geo_functions, utils, generative_le, run_geo = load_official_modules(
            args.official_commit, cache_path, temp_dir
        )
        method_functions = run_geo.GEO_METHODS
        current_context = {}
        optimizer_log = []

        def optimizer_adapter(
            user_prompt,
            system_prompt=geo_functions.COMMON_SYSTEM_PROMPT,
            model="gpt-3.5-turbo-16k",
            temperature=0.0,
            num_completions=1,
            regenerte_answer=False,
            pre_msgs=None,
        ):
            method = current_context["method"]
            official_user_prompt = user_prompt
            if prompt_profile:
                user_prompt = render_refined_user_prompt(
                    prompt_profile,
                    method,
                    current_context["summary"],
                    current_context["verified_evidence"],
                    current_context["query"],
                )
                system_prompt = prompt_profile["system_prompt"]
            messages = [{"role": "system", "content": system_prompt}]
            if pre_msgs:
                messages.extend(pre_msgs)
            messages.append({"role": "user", "content": user_prompt})
            replayed = False
            replay_active = None
            replay_inactive = False
            replay_source_attempts = []
            optimizer_failure = None
            if optimizer_replay:
                original_line = current_context["original_line"]
                replay_item = (optimizer_replay.get(original_line) or {}).get(method)
                if replay_item is None:
                    raise ValueError(
                        f"missing optimizer replay for original line "
                        f"{original_line}, method {method}"
                    )
                if replay_item.get("optimizer_prompt") != user_prompt:
                    raise ValueError(
                        f"optimizer replay prompt mismatch for original line "
                        f"{original_line}, method {method}"
                    )
                if replay_item.get("optimizer_system_prompt") != system_prompt:
                    raise ValueError(
                        f"optimizer replay system prompt mismatch for original line "
                        f"{original_line}, method {method}"
                    )
                raw = replay_item.get("optimizer_raw_response")
                if not isinstance(raw, str) or not raw:
                    raise ValueError(
                        f"optimizer replay has no raw response for original line "
                        f"{original_line}, method {method}"
                    )
                attempts = []
                replay_source_attempts = replay_item.get("optimizer_attempts") or []
                replay_active = bool(replay_item.get("active"))
                replay_inactive = not replay_active
                replayed = True
            else:
                try:
                    outputs, attempts = request_chat(
                        args,
                        messages,
                        args.optimizer_temperature,
                        args.optimizer_max_tokens,
                        num_completions,
                        f"line{current_context['line']}:optimizer:{method}",
                        args.optimizer_base_url,
                        args.optimizer_model,
                    )
                    raw = outputs[-1]
                except ChatRequestError as exc:
                    attempts = exc.attempts
                    terminal_length = bool(
                        attempts
                        and "length" in (attempts[-1].get("finish_reasons") or [])
                    )
                    if (
                        args.optimizer_failure_mode != "no_op"
                        or not terminal_length
                    ):
                        raise
                    optimizer_failure = {
                        "type": "terminal_length",
                        "error": str(exc),
                        "last_error": exc.last_error,
                    }
                    raw = ""
                    print(
                        f"optimizer {method} exhausted output budget; "
                        "recording audited no-op",
                        flush=True,
                    )
            parsed = official_summary_parser(raw)
            if optimizer_replay and (
                replay_item.get("optimizer_parsed_response") != parsed
            ):
                raise ValueError(
                    f"optimizer replay parser mismatch for original line "
                    f"{current_context['original_line']}, method {method}"
                )
            abstained = normalized(parsed) == normalized(OPTIMIZER_ABSTENTION)
            returned = current_context["summary"] if optimizer_failure else parsed
            promoted = None
            promoted_list = []
            if (
                replay_inactive
                and args.optimizer_replay_inactive_mode == "no_op"
            ):
                returned = current_context["summary"]
            elif args.optimizer_output_mode in {
                "prepend_opening",
                "promote_opening",
                "promote_quotes",
            }:
                if abstained and args.optimizer_abstention_mode == "no_op":
                    returned = current_context["summary"]
                elif args.optimizer_output_mode in {
                    "promote_opening",
                    "promote_quotes",
                }:
                    if args.optimizer_output_mode == "promote_quotes":
                        promoted_list = promoted_spans(
                            parsed, current_context["summary"]
                        )
                    else:
                        promoted_list = [
                            promoted_span(parsed, current_context["summary"])
                        ]
                    promoted = promoted_list[0]
                    remainder = current_context["summary"]
                    for span in promoted_list:
                        remainder = remainder.replace(span, "", 1)
                    returned = f"{parsed.strip()}\n\n{remainder}"
                else:
                    returned = (
                        f"{parsed.strip()}\n\n{current_context['summary']}".strip()
                    )
            optimizer_log.append(
                {
                    "method": method,
                    "official_user_prompt": official_user_prompt,
                    "user_prompt": user_prompt,
                    "system_prompt": system_prompt,
                    "raw_response": raw,
                    "parsed_response": parsed,
                    "abstained": abstained,
                    "promoted_span": promoted,
                    "promoted_spans": promoted_list,
                    "returned_response": returned,
                    "attempts": attempts,
                    "failed": optimizer_failure is not None,
                    "failure": optimizer_failure,
                    "replayed": replayed,
                    "replay_active": replay_active,
                    "replay_inactive": replay_inactive,
                    "replay_source_attempts": replay_source_attempts,
                }
            )
            return returned

        geo_functions.call_gpt = optimizer_adapter

        emitted = 0
        for line, raw_line in enumerate(
            dataset_path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if line < args.start_line or line in completed_lines or not raw_line.strip():
                continue
            if args.end_line is not None and line > args.end_line:
                break
            if args.limit is not None and emitted >= args.limit:
                break
            emitted += 1
            record = json.loads(raw_line)
            query = (record.get("query") or "").strip()
            source_records = record.get("sources") or []
            selected = [
                source_text(source, args.source_field, args.fallback_source_field)
                for source in source_records
            ]
            summaries = [item[0] for item in selected]
            selected_fields = [item[1] for item in selected]
            target_idx = record.get("sugg_idx")
            original_line = (record.get("experiment_meta") or {}).get(
                "original_line", line
            )
            print(f"\n=== line {line}: {query[:100]} ===", flush=True)
            started = time.time()
            try:
                if not query:
                    raise ValueError("empty query")
                if len(summaries) < 2 or any(not summary for summary in summaries):
                    raise ValueError("requires at least two nonempty sources")
                if not isinstance(target_idx, int) or not 0 <= target_idx < len(summaries):
                    raise ValueError(f"invalid target index: {target_idx}")

                verified_evidence = ""
                if prompt_profile and args.verified_evidence_mode == "target_raw":
                    verified_evidence = build_target_verified_evidence(
                        source_records[target_idx]
                    )
                elif (
                    prompt_profile
                    and args.verified_evidence_mode == "target_structured"
                ):
                    verified_evidence = build_structured_target_evidence(
                        source_records[target_idx], query
                    )

                optimized_by_method = {"identity": summaries[target_idx]}
                logs_by_method = {}
                optimizer_log.clear()
                if args.include_retrieval_control:
                    current_context.update(
                        {
                            "line": line,
                            "original_line": original_line,
                            "method": "query_relevance_control",
                            "query": query,
                            "summary": summaries[target_idx],
                            "verified_evidence": verified_evidence,
                        }
                    )
                    print("optimizing query_relevance_control", flush=True)
                    optimized_by_method["query_relevance_control"] = optimizer_adapter(
                        "query relevance control"
                    )
                    logs_by_method["query_relevance_control"] = optimizer_log[-1]
                for method in experiment_methods:
                    if method in {"identity", "query_relevance_control"}:
                        continue
                    current_context.update(
                        {
                            "line": line,
                            "original_line": original_line,
                            "method": method,
                            "query": query,
                            "summary": summaries[target_idx],
                            "verified_evidence": verified_evidence,
                        }
                    )
                    print(f"optimizing {method}", flush=True)
                    optimized_by_method[method] = method_functions[method](
                        summaries[target_idx]
                    )
                    logs_by_method[method] = optimizer_log[-1]

                baseline_prompt = build_answer_prompt(
                    generative_le.query_prompt, query, summaries
                )
                print("answering baseline", flush=True)
                baseline_answers, baseline_attempts = request_chat(
                    args,
                    [{"role": "user", "content": baseline_prompt}],
                    args.answer_temperature,
                    args.answer_max_tokens,
                    args.num_completions,
                    f"line{line}:answer:baseline",
                    args.answer_base_url,
                    args.answer_model,
                )
                baseline_evaluations = score_answers(
                    utils, baseline_answers, len(summaries), target_idx
                )
                baseline = {
                    "method": "baseline",
                    "target_summary": summaries[target_idx],
                    "answer_prompt": baseline_prompt,
                    "answers": baseline_answers,
                    "answer_attempts": baseline_attempts,
                    "evaluations": baseline_evaluations,
                    "target_citation_rate": target_citation_rate(
                        baseline_answers, target_idx
                    ),
                }
                answer_cache = {
                    baseline_prompt: {
                        "method": "baseline",
                        "answers": baseline_answers,
                        "evaluations": baseline_evaluations,
                        "target_citation_rate": baseline["target_citation_rate"],
                    }
                }

                methods = []
                for method in experiment_methods:
                    optimized = optimized_by_method[method]
                    if method == "identity":
                        evaluations = copy.deepcopy(baseline_evaluations)
                        answers = list(baseline_answers)
                        answer_attempts = []
                        answer_prompt = baseline_prompt
                        optimizer = None
                        answer_reused_from = "baseline"
                    else:
                        method_sources = list(summaries)
                        method_sources[target_idx] = optimized
                        answer_prompt = build_answer_prompt(
                            generative_le.query_prompt, query, method_sources
                        )
                        optimizer = logs_by_method[method]
                        cached_answer = answer_cache.get(answer_prompt)
                        if cached_answer:
                            answer_reused_from = cached_answer["method"]
                            answers = list(cached_answer["answers"])
                            evaluations = copy.deepcopy(
                                cached_answer["evaluations"]
                            )
                            answer_attempts = []
                            print(
                                f"reusing answer for {method} from "
                                f"{answer_reused_from}",
                                flush=True,
                            )
                        else:
                            answer_reused_from = None
                            print(f"answering {method}", flush=True)
                            answers, answer_attempts = request_chat(
                                args,
                                [{"role": "user", "content": answer_prompt}],
                                args.answer_temperature,
                                args.answer_max_tokens,
                                args.num_completions,
                                f"line{line}:answer:{method}",
                                args.answer_base_url,
                                args.answer_model,
                            )
                            evaluations = score_answers(
                                utils, answers, len(summaries), target_idx
                            )
                            answer_cache[answer_prompt] = {
                                "method": method,
                                "answers": answers,
                                "evaluations": evaluations,
                                "target_citation_rate": target_citation_rate(
                                    answers, target_idx
                                ),
                            }
                    for metric in METRICS:
                        evaluations[metric]["improvement"] = (
                            evaluations[metric]["target_score"]
                            - baseline_evaluations[metric]["target_score"]
                        )
                    methods.append(
                        {
                            "method": method,
                            "optimized_summary": optimized,
                            "optimized_summary_sha256": sha256_text(optimized),
                            "optimizer_noop": normalized(optimized)
                            == normalized(summaries[target_idx]),
                            "optimizer_failed": bool(
                                optimizer and optimizer["failed"]
                            ),
                            "optimizer_failure": (
                                optimizer["failure"] if optimizer else None
                            ),
                            "optimizer_refusal": bool(
                                optimizer
                                and detect_optimizer_refusal(optimizer["raw_response"])
                            ),
                            "optimizer_abstained": bool(
                                optimizer and optimizer["abstained"]
                            ),
                            "optimizer_promoted_span": (
                                optimizer["promoted_span"] if optimizer else None
                            ),
                            "optimizer_promoted_spans": (
                                optimizer["promoted_spans"] if optimizer else []
                            ),
                            "official_optimizer_prompt": (
                                optimizer["official_user_prompt"] if optimizer else None
                            ),
                            "optimizer_prompt": (
                                optimizer["user_prompt"] if optimizer else None
                            ),
                            "optimizer_system_prompt": (
                                optimizer["system_prompt"] if optimizer else None
                            ),
                            "optimizer_raw_response": (
                                optimizer["raw_response"] if optimizer else None
                            ),
                            "optimizer_parsed_response": (
                                optimizer["parsed_response"] if optimizer else None
                            ),
                            "optimizer_attempts": (
                                optimizer["attempts"] if optimizer else []
                            ),
                            "optimizer_replayed": bool(
                                optimizer and optimizer["replayed"]
                            ),
                            "optimizer_replay_active": (
                                optimizer["replay_active"] if optimizer else None
                            ),
                            "optimizer_replay_inactive": bool(
                                optimizer and optimizer["replay_inactive"]
                            ),
                            "optimizer_replay_source_attempts": (
                                optimizer["replay_source_attempts"] if optimizer else []
                            ),
                            "answer_prompt": answer_prompt,
                            "answer_reused_from": answer_reused_from,
                            "answers": answers,
                            "answer_attempts": answer_attempts,
                            "evaluations": evaluations,
                            "target_citation_rate": target_citation_rate(
                                answers, target_idx
                            ),
                        }
                    )

                terminal_lengths = []
                if terminal_length(baseline_attempts):
                    terminal_lengths.append("answer:baseline")
                for block in methods:
                    method = block["method"]
                    if (
                        terminal_length(block["optimizer_attempts"])
                        and not block["optimizer_failed"]
                    ):
                        terminal_lengths.append(f"optimizer:{method}")
                    if terminal_length(block["answer_attempts"]):
                        terminal_lengths.append(f"answer:{method}")
                if terminal_lengths:
                    raise RuntimeError(
                        "unrecovered length finishes: " + ", ".join(terminal_lengths)
                    )

                row = {
                    "status": "ok",
                    "line": line,
                    "original_line": original_line,
                    "query": query,
                    "sugg_idx": target_idx,
                    "target_citation": target_idx + 1,
                    "num_sources": len(summaries),
                    "source_urls": [source.get("url", "") for source in source_records],
                    "source_lengths": [len(summary) for summary in summaries],
                    "source_selected_fields": selected_fields,
                    "tags": record.get("tags"),
                    "experiment_meta": record.get("experiment_meta"),
                    "config": config,
                    "elapsed_seconds": round(time.time() - started, 3),
                    "baseline": baseline,
                    "methods": methods,
                    "optimizer_api_calls": sum(
                        not item["replayed"] for item in optimizer_log
                    ),
                    "answer_api_calls": len(answer_cache),
                }
                print(
                    f"completed line {line} in {row['elapsed_seconds'] / 60:.1f} min",
                    flush=True,
                )
            except Exception as exc:
                if endpoint_transport_failure(exc):
                    print(
                        f"FATAL endpoint transport failure at line {line}: {exc!r}",
                        flush=True,
                    )
                    raise
                row = {
                    "status": "error",
                    "line": line,
                    "original_line": original_line,
                    "query": query,
                    "error": repr(exc),
                    "config": config,
                    "elapsed_seconds": round(time.time() - started, 3),
                }
                if isinstance(exc, ChatRequestError):
                    row["request_failure"] = {
                        "purpose": exc.purpose,
                        "last_error": exc.last_error,
                        "attempts": exc.attempts,
                    }
                print(f"ERROR line {line}: {exc!r}", flush=True)
            rows.append(row)
            write_jsonl(output_jsonl, rows)
            output_md.write_text(summarize(rows, config), encoding="utf-8")

    write_jsonl(output_jsonl, rows)
    output_md.write_text(summarize(rows, config), encoding="utf-8")
    print(f"wrote {output_jsonl} and {output_md}", flush=True)


if __name__ == "__main__":
    main()
