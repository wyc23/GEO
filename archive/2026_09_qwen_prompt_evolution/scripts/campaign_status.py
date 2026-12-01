#!/usr/bin/env python3
"""Write a concise status report for the three original-prompt experiments."""

import json
import statistics
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path


CAMPAIGNS = (
    ("official", 1000, "original_prompt_qwen38u_official1000"),
    ("b2b", 105, "original_prompt_qwen38u_b2b_vendor"),
    ("b2c", 123, "original_prompt_qwen38u_b2c_vendor"),
)
PILOTS = (
    ("evolved_v1_rejected", 1, "evolved_prompt_v1_qwen36_official_first10"),
    ("evolved_v2_rejected", 1, "evolved_prompt_v2_qwen36_official_first3"),
    ("evolved_v4_rejected", 3, "evolved_prompt_v4_qwen36_official_first3"),
    ("evolved_v5", 3, "evolved_prompt_v5_qwen36_official_first3"),
    ("evolved_v6", 3, "evolved_prompt_v6_qwen36_official_first3"),
    (
        "evolved_v6_strict_fresh",
        10,
        "evolved_prompt_v6_qwen36_quote_strict_active_dev10",
    ),
    (
        "evolved_v6_strict_replay",
        10,
        "evolved_prompt_v6_qwen36_quote_strict_replay_dev10",
    ),
    (
        "evolved_v7_multi_quote_replay",
        10,
        "evolved_prompt_v7_qwen36_quote_multi_replay_dev10",
    ),
    (
        "evolved_v7_official_first50_itt",
        50,
        "evolved_prompt_v7_qwen36_official_first50_itt",
    ),
    (
        "evolved_v8_official_first50_screen",
        50,
        "evolved_v8_official_first50_screen",
    ),
    (
        "evolved_v8_official_first50_itt",
        50,
        "evolved_prompt_v8_qwen36_official_first50",
    ),
    (
        "evolved_v9_context_dev18",
        18,
        "evolved_prompt_v9_qwen36_context_dev18",
    ),
    (
        "evolved_v9_generated_bundle_screen",
        18,
        "evolved_v9_generated_bundle_dev18_screen",
    ),
    (
        "evolved_v9_generated_bundle_answers",
        18,
        "evolved_prompt_v9_qwen36_generated_bundle_dev18",
    ),
    (
        "evolved_v10_generated_bundle_screen",
        18,
        "evolved_v10_generated_bundle_dev18_screen",
    ),
    (
        "evolved_v11_id_selection_heldout20",
        20,
        "evolved_v11_ids_official_heldout20_screen",
    ),
    (
        "evolved_v11_id_selection_answers",
        20,
        "evolved_prompt_v11_qwen36_official_heldout20",
    ),
    (
        "evolved_v12_exact_extract_dev20",
        20,
        "evolved_prompt_v12_qwen36_extract_dev20",
    ),
    (
        "evolved_v13_direct_answer_screen",
        20,
        "evolved_v13_direct_answer_dev20_screen",
    ),
    (
        "evolved_v13_direct_answer_replay",
        20,
        "evolved_prompt_v13_qwen36_direct_dev20",
    ),
    (
        "evolved_v14_contrastive_dev10_screen",
        10,
        "evolved_v14_contrastive_official_dev10_screen",
    ),
    (
        "evolved_v15_graded_utility_dev20_screen",
        20,
        "evolved_v15_utility_official_dev20_screen",
    ),
    (
        "evolved_v16_answerable_target_dev50_screen",
        50,
        "evolved_v16_answerable_official_dev50_screen",
    ),
    (
        "evolved_v17_query_contract_dev50_screen",
        50,
        "evolved_v17_contract_official_dev50_screen",
    ),
    (
        "evolved_v18_grouped_contract_dev50_screen",
        50,
        "evolved_v18_grouped_official_dev50_screen",
    ),
    (
        "evolved_v19_requirement_contract_dev50_screen",
        50,
        "evolved_v19_requirement_official_dev50_screen",
    ),
    (
        "evolved_v20_resilient_requirement_dev50_screen",
        50,
        "evolved_v20_resilient_official_dev50_screen",
    ),
    (
        "evolved_v21_action_requirement_dev50_screen",
        50,
        "evolved_v21_action_official_dev50_screen",
    ),
    (
        "evolved_v22_calibrated_official_fresh50_screen",
        50,
        "evolved_v22_calibrated_official_fresh50_screen",
    ),
)


def load_rows(path):
    if not path.exists():
        return []
    try:
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except (OSError, json.JSONDecodeError):
        return []


def tmux_windows():
    result = subprocess.run(
        ["tmux", "list-windows", "-t", "geo-original", "-F", "#{window_name}"],
        text=True,
        capture_output=True,
    )
    return result.stdout.splitlines() if result.returncode == 0 else []


def method_result(row, method):
    if method == "baseline":
        return row.get("baseline")
    return next(
        (result for result in row.get("methods", []) if result.get("method") == method),
        None,
    )


def aggregate_wordpos(rows, method):
    scores = []
    for row in rows:
        result = method_result(row, method)
        try:
            scores.append(result["evaluations"]["simple_wordpos"]["target_score"])
        except (KeyError, TypeError):
            return None
    return statistics.mean(scores) if scores else None


def relative_wordpos(rows, method):
    baseline = aggregate_wordpos(rows, "baseline")
    current = aggregate_wordpos(rows, method)
    if baseline is None or current is None or not baseline:
        return None
    return 100 * (current - baseline) / baseline


def format_effect(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def main():
    windows = tmux_windows()
    lines = [
        "# Original Prompt Campaign Status",
        "",
        f"- Updated: `{datetime.now().astimezone().isoformat(timespec='seconds')}`",
        f"- tmux windows: `{', '.join(windows) if windows else 'not running'}`",
        "- Optimizer: `qwen3.8-27b-unsensored` on HT-3 port 8001",
        "- Answer model: `qwen3.6-27b` on HT-3 port 8000",
        "- Active query workers: official `24`, B2B `8`, B2C `8`",
        "- Active output budgets: optimizer `8192`, answer `4096`; length responses retry with doubled budgets up to `32768`",
        "- Earlier successful rows generated with optimizer budget `4096` are retained only because every optimizer call ended with `finish_reason=stop`; none was truncated",
        "- Terminal optimizer length failures are retained as audited method-level no-ops; transport failures and answer truncation remain fatal",
        "- Identical answer prompts reuse the first response batch, matching the official GEO cache",
        "",
        "| Dataset | Rows | OK | Error | Progress | Latest completed line |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    all_complete = True
    campaign_rows = {}
    for name, expected, stem in CAMPAIGNS:
        rows = load_rows(Path(f"{stem}.jsonl"))
        campaign_rows[name] = [row for row in rows if row.get("status") == "ok"]
        ok = sum(row.get("status") == "ok" for row in rows)
        errors = sum(row.get("status") == "error" for row in rows)
        latest = max((row.get("line", 0) for row in rows), default=0)
        lines.append(
            f"| `{name}` | {len(rows)}/{expected} | {ok} | {errors} | "
            f"{100 * len(rows) / expected:.1f}% | {latest} |"
        )
        all_complete &= len(rows) == expected and ok == expected
    lines.extend(
        [
            "",
            f"Campaign complete: `{'yes' if all_complete else 'no'}`.",
            "",
            "## Provisional Original-Prompt Effects",
            "",
            "Completion order depends on inference length, so these partial estimates are monitoring signals rather than unbiased benchmark results.",
            "",
            "| Dataset | Successful N | Baseline absolute | Fluency | Quotations | Statistics |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for name, _, _ in CAMPAIGNS:
        rows = campaign_rows[name]
        baseline = aggregate_wordpos(rows, "baseline")
        baseline_text = "n/a" if baseline is None else f"{100 * baseline:.3f}"
        lines.append(
            f"| `{name}` | {len(rows)} | {baseline_text} | "
            f"{format_effect(relative_wordpos(rows, 'fluent_gpt'))} | "
            f"{format_effect(relative_wordpos(rows, 'more_quotes_mine'))} | "
            f"{format_effect(relative_wordpos(rows, 'stats_optimization_gpt'))} |"
        )
    lines.extend(
        [
            "",
            "## Prompt Evolution Pilots",
            "",
            "| Pilot | Rows | OK | Error | Progress |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for name, expected, stem in PILOTS:
        rows = load_rows(Path(f"{stem}.jsonl"))
        ok = sum(row.get("status") == "ok" for row in rows)
        errors = sum(row.get("status") == "error" for row in rows)
        lines.append(
            f"| `{name}` | {len(rows)}/{expected} | {ok} | {errors} | "
            f"{100 * len(rows) / expected:.1f}% |"
        )
    v8_screen = load_rows(Path("evolved_v8_official_first50_screen.jsonl"))
    v8_ok = [row for row in v8_screen if row.get("status") == "ok"]
    if v8_ok:
        states = Counter(row.get("classification") for row in v8_ok)
        manual = load_rows(Path("evolved_v8_official_first50_manual_audit.jsonl"))
        manual_states = Counter(row.get("state") for row in manual)
        lines.extend(
            [
                "",
                "## v8 Screen Gate",
                "",
                f"- Strict active: `{sum(row.get('active', False) for row in v8_ok)}/{len(v8_ok)}`",
                f"- Exact abstention: `{states['abstained']}/{len(v8_ok)}`",
                f"- Rejected by unanimous evidence verifier: `{states['rejected_by_verifier']}/{len(v8_ok)}`",
                f"- Verifier disagreement/invalid: `{states['invalid_verifier']}/{len(v8_ok)}`",
                f"- JSON/schema/constraint/grounding invalid: `{sum(count for state, count in states.items() if state and state.startswith('invalid_') and state != 'invalid_verifier')}/{len(v8_ok)}`",
                f"- Valid similar-length negative controls: `{sum(row.get('low_control_valid', False) for row in v8_ok)}/{len(v8_ok)}`",
                f"- Manual semantic accept among machine-active: `{manual_states['accept']}/{len(manual)}`",
                f"- Manual strict reject among machine-active: `{manual_states['reject_strict']}/{len(manual)}`",
            ]
        )
    v9_rows = load_rows(Path("evolved_prompt_v9_qwen36_context_dev18.jsonl"))
    v9_ok = [row for row in v9_rows if row.get("status") == "ok"]
    if v9_ok:
        treatments = [
            row.get("results", {}).get("paragraph_context_expansion", {})
            for row in v9_ok
        ]
        v9_states = Counter(result.get("manual_state") for result in treatments)
        lines.extend(
            [
                "",
                "## v9 Context Replay",
                "",
                f"- Completed: `{len(v9_ok)}/18`",
                f"- Active paragraph treatments: `{sum(result.get('treatment_active', False) for result in treatments)}`",
                f"- Strict rejects completed: `{v9_states['reject_strict']}`",
                f"- Paragraph-unavailable completed: `{v9_states['unavailable']}`",
                f"- Reused v8 answer batches: `{sum(result.get('answer_cache_hit', False) for result in treatments)}`",
                f"- New Qwen3.6 answer batches completed: `{sum(not result.get('answer_cache_hit', False) for result in treatments)}`",
            ]
        )
    v9_screen = load_rows(Path("evolved_v9_generated_bundle_dev18_screen.jsonl"))
    v9_screen_ok = [row for row in v9_screen if row.get("status") == "ok"]
    if v9_screen_ok:
        states = Counter(row.get("classification") for row in v9_screen_ok)
        lines.extend(
            [
                "",
                "## v9 Generated-Bundle Screen",
                "",
                f"- Completed: `{len(v9_screen_ok)}/18`",
                f"- Machine-active bundles: `{states['active']}`",
                f"- Exact abstentions: `{states['abstained']}`",
                f"- Deterministic invalid outputs: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
                f"- Rejected by semantic auditors: `{sum(count for state, count in states.items() if state and state.startswith('rejected_'))}`",
                "- No answer-model calls are made in this phase.",
            ]
        )
    v9_bundle = load_rows(Path("evolved_prompt_v9_qwen36_generated_bundle_dev18.jsonl"))
    v9_bundle_ok = [row for row in v9_bundle if row.get("status") == "ok"]
    if v9_bundle_ok:
        results = [
            row.get("results", {}).get("generated_bundle_expansion", {})
            for row in v9_bundle_ok
        ]
        lines.extend(
            [
                "",
                "## v9 Generated-Bundle Answers",
                "",
                f"- Completed: `{len(v9_bundle_ok)}/18`",
                f"- Active manually accepted treatments completed: `{sum(result.get('treatment_active', False) for result in results)}`",
                f"- Exact reference cache reuse: `{sum(result.get('answer_cache_hit', False) for result in results)}`",
                f"- New Qwen3.6 answer batches completed: `{sum(not result.get('answer_cache_hit', False) for result in results)}`",
            ]
        )
    v10_screen = load_rows(Path("evolved_v10_generated_bundle_dev18_screen.jsonl"))
    v10_screen_ok = [row for row in v10_screen if row.get("status") == "ok"]
    if v10_screen_ok:
        states = Counter(row.get("classification") for row in v10_screen_ok)
        lines.extend(
            [
                "",
                "## v10 Generated-Bundle Screen",
                "",
                f"- Completed: `{len(v10_screen_ok)}/18`",
                f"- Machine-active bundles: `{states['active']}`",
                f"- Exact abstentions: `{states['abstained']}`",
                f"- Deterministic invalid outputs: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
                f"- Rejected by semantic auditors: `{sum(count for state, count in states.items() if state and state.startswith('rejected_'))}`",
                "- No answer-model calls are made in this phase.",
            ]
        )
    v11_screen = load_rows(Path("evolved_v11_ids_official_heldout20_screen.jsonl"))
    v11_screen_ok = [row for row in v11_screen if row.get("status") == "ok"]
    if v11_screen_ok:
        states = Counter(row.get("classification") for row in v11_screen_ok)
        lines.extend(
            [
                "",
                "## v11 Held-Out ID-Selection Screen",
                "",
                f"- Completed: `{len(v11_screen_ok)}/20`",
                f"- Machine-active bundles: `{states['active']}`",
                f"- Exact abstentions: `{states['abstained']}`",
                f"- Deterministic invalid outputs: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
                f"- Rejected by semantic auditors: `{sum(count for state, count in states.items() if state and state.startswith('rejected_'))}`",
                "- No answer-model calls are made in this phase.",
            ]
        )
    v11_answers = load_rows(Path("evolved_prompt_v11_qwen36_official_heldout20.jsonl"))
    v11_answer_ok = [row for row in v11_answers if row.get("status") == "ok"]
    if v11_answer_ok:
        evidence_results = [
            row.get("results", {}).get("id_evidence_expansion", {})
            for row in v11_answer_ok
        ]
        all_results = [
            result
            for row in v11_answer_ok
            for result in row.get("results", {}).values()
        ]
        lines.extend(
            [
                "",
                "## v11 Held-Out ID-Selection Answers",
                "",
                f"- Completed: `{len(v11_answer_ok)}/20`",
                f"- Active manually accepted evidence treatments completed: `{sum(result.get('treatment_active', False) for result in evidence_results)}`",
                f"- New Qwen3.6 answer batches completed: `{sum(not result.get('answer_cache_hit', False) for result in all_results)}`",
                f"- Exact prompt-cache reuses: `{sum(result.get('answer_cache_hit', False) for result in all_results)}`",
            ]
        )
    v12_rows = load_rows(Path("evolved_prompt_v12_qwen36_extract_dev20.jsonl"))
    v12_ok = [row for row in v12_rows if row.get("status") == "ok"]
    if v12_ok:
        extracts = [
            row.get("results", {}).get("id_evidence_extract", {}) for row in v12_ok
        ]
        lines.extend(
            [
                "",
                "## v12 Exact-Evidence Extract Replay",
                "",
                f"- Completed: `{len(v12_ok)}/20`",
                f"- Active exact extracts completed: `{sum(result.get('treatment_active', False) for result in extracts)}`",
                f"- New Qwen3.6 answer batches completed: `{sum(not result.get('answer_cache_hit', False) for result in extracts)}`",
                f"- Exact baseline reuses: `{sum(result.get('answer_cache_hit', False) for result in extracts)}`",
            ]
        )
    v13_screen = load_rows(Path("evolved_v13_direct_answer_dev20_screen.jsonl"))
    v13_screen_ok = [row for row in v13_screen if row.get("status") == "ok"]
    if v13_screen_ok:
        lines.extend(
            [
                "",
                "## v13 Grounded Direct-Answer Screen",
                "",
                f"- Completed: `{len(v13_screen_ok)}/20`",
                f"- Eligible v11 manual true positives: `{sum(row.get('eligible', False) for row in v13_screen_ok)}`",
                f"- Machine-active direct answers: `{sum(row.get('active', False) for row in v13_screen_ok)}`",
                f"- Inherited no-ops: `{sum(row.get('classification') == 'inherited_noop' for row in v13_screen_ok)}`",
            ]
        )
    v13_answers = load_rows(Path("evolved_prompt_v13_qwen36_direct_dev20.jsonl"))
    v13_answer_ok = [row for row in v13_answers if row.get("status") == "ok"]
    if v13_answer_ok:
        direct = [
            row.get("results", {}).get("grounded_direct_answer_prefix", {})
            for row in v13_answer_ok
        ]
        lines.extend(
            [
                "",
                "## v13 Grounded Direct-Answer Replay",
                "",
                f"- Completed: `{len(v13_answer_ok)}/20`",
                f"- Active direct-answer prefixes completed: `{sum(result.get('treatment_active', False) for result in direct)}`",
                f"- New Qwen3.6 answer batches completed: `{sum(not result.get('answer_cache_hit', False) for result in direct)}`",
                f"- Exact baseline reuses: `{sum(result.get('answer_cache_hit', False) for result in direct)}`",
            ]
        )
    v14_screen = load_rows(Path("evolved_v14_contrastive_official_dev10_screen.jsonl"))
    v14_screen_ok = [row for row in v14_screen if row.get("status") == "ok"]
    if v14_screen_ok:
        states = Counter(row.get("classification") for row in v14_screen_ok)
        manual = load_rows(Path("evolved_v14_contrastive_manual_audit.jsonl"))
        lines.extend(
            [
                "",
                "## v14 Contrastive Unique-Evidence Screen",
                "",
                f"- Completed: `{len(v14_screen_ok)}/10`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v14_screen_ok)}`",
                f"- Manually confirmed unique treatments: `{sum(row.get('unique_evidence', False) for row in manual)}`",
                f"- Invalid schema outputs: `{states['invalid_schema']}`",
                "- Development gate failed; reserved official lines 81-100 remain untouched.",
            ]
        )
    v15_screen = load_rows(Path("evolved_v15_utility_official_dev20_screen.jsonl"))
    v15_screen_ok = [row for row in v15_screen if row.get("status") == "ok"]
    if v15_screen_ok:
        states = Counter(row.get("classification") for row in v15_screen_ok)
        manual = load_rows(Path("evolved_v15_utility_manual_audit.jsonl"))
        lines.extend(
            [
                "",
                "## v15 Graded Contrastive-Utility Screen",
                "",
                f"- Completed: `{len(v15_screen_ok)}/20`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v15_screen_ok)}`",
                f"- Manually confirmed stronger targets: `{sum(row.get('stronger', False) for row in manual)}`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
                f"- Format repairs used: `{sum(row.get('format_repair_used', False) for row in v15_screen_ok)}`",
                "- Selector gate failed; reserved official lines 121-150 remain untouched.",
            ]
        )
    v16_screen = load_rows(Path("evolved_v16_answerable_official_dev50_screen.jsonl"))
    v16_screen_ok = [row for row in v16_screen if row.get("status") == "ok"]
    if v16_screen_ok:
        states = Counter(row.get("classification") for row in v16_screen_ok)
        manual = load_rows(
            Path("evolved_v16_answerable_official_dev50_manual_audit.jsonl")
        )
        by_line = {row.get("line"): row for row in manual}
        active = {row["line"] for row in v16_screen_ok if row.get("active")}
        answerable = {
            line for line, row in by_line.items() if row.get("target_answerable")
        }
        complete = {
            line for line, row in by_line.items() if row.get("selection_complete")
        }
        valid = active & answerable & complete
        precision = len(valid) / len(active) if active else 0.0
        recall = len(valid) / len(answerable) if answerable else 0.0
        lines.extend(
            [
                "",
                "## v16 Answerable-Target Screen",
                "",
                f"- Completed: `{len(v16_screen_ok)}/50`",
                f"- Machine-active treatments: `{len(active)}`",
                f"- Manually answerable targets: `{len(answerable)}`",
                f"- Valid active selections: `{len(valid)}`",
                f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
                "- Frozen selector gate failed; no v16 answer-model calls were made.",
            ]
        )
    v17_screen = load_rows(Path("evolved_v17_contract_official_dev50_screen.jsonl"))
    v17_screen_ok = [row for row in v17_screen if row.get("status") == "ok"]
    if v17_screen_ok:
        states = Counter(row.get("classification") for row in v17_screen_ok)
        manual = load_rows(
            Path("evolved_v17_contract_official_dev50_manual_audit.jsonl")
        )
        by_line = {row.get("line"): row for row in manual}
        active = {row["line"] for row in v17_screen_ok if row.get("active")}
        answerable = {
            line for line, row in by_line.items() if row.get("target_answerable")
        }
        complete = {
            line for line, row in by_line.items() if row.get("selection_complete")
        }
        valid = active & answerable & complete
        precision = len(valid) / len(active) if active else 0.0
        recall = len(valid) / len(answerable) if answerable else 0.0
        lines.extend(
            [
                "",
                "## v17 Query-Contract Screen",
                "",
                f"- Completed: `{len(v17_screen_ok)}/50`",
                f"- Machine-active treatments: `{len(active)}`",
                f"- Manually answerable targets: `{len(answerable)}`",
                f"- Valid active selections: `{len(valid)}`",
                f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
                "- Frozen selector gate failed; no v17 answer-model calls were made.",
            ]
        )
    v18_screen = load_rows(Path("evolved_v18_grouped_official_dev50_screen.jsonl"))
    v18_screen_ok = [row for row in v18_screen if row.get("status") == "ok"]
    if v18_screen_ok:
        states = Counter(row.get("classification") for row in v18_screen_ok)
        manual = load_rows(
            Path("evolved_v18_grouped_official_dev50_manual_audit.jsonl")
        )
        lines.extend(
            [
                "",
                "## v18 Grouped-Contract Screen",
                "",
                f"- Completed: `{len(v18_screen_ok)}/50`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v18_screen_ok)}`",
                f"- Selection compaction repairs used: `{sum(row.get('selection_repair_used', False) for row in v18_screen_ok)}`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
            ]
        )
        if len(manual) == 50:
            by_line = {row.get("line"): row for row in manual}
            active = {row["line"] for row in v18_screen_ok if row.get("active")}
            answerable = {
                line for line, row in by_line.items() if row.get("target_answerable")
            }
            complete = {
                line for line, row in by_line.items() if row.get("selection_complete")
            }
            valid = active & answerable & complete
            precision = len(valid) / len(active) if active else 0.0
            recall = len(valid) / len(answerable) if answerable else 0.0
            lines.extend(
                [
                    f"- Manually answerable targets: `{len(answerable)}`",
                    f"- Valid active selections: `{len(valid)}`",
                    f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                ]
            )
        else:
            lines.append("- Complete manual audit pending; no answer-model calls are permitted.")
    v19_screen = load_rows(Path("evolved_v19_requirement_official_dev50_screen.jsonl"))
    v19_screen_ok = [row for row in v19_screen if row.get("status") == "ok"]
    if v19_screen:
        states = Counter(row.get("classification") for row in v19_screen_ok)
        manual = load_rows(
            Path("evolved_v19_requirement_official_dev50_manual_audit.jsonl")
        )
        lines.extend(
            [
                "",
                "## v19 Requirement-Contract Screen",
                "",
                f"- Completed: `{len(v19_screen)}/50`; successful: `{len(v19_screen_ok)}`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v19_screen_ok)}`",
                f"- Selection compaction repairs used: `{sum(row.get('selection_repair_used', False) for row in v19_screen_ok)}`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
            ]
        )
        if len(manual) == 50:
            by_line = {row.get("line"): row for row in manual}
            active = {row["line"] for row in v19_screen_ok if row.get("active")}
            answerable = {
                line for line, row in by_line.items() if row.get("target_answerable")
            }
            complete = {
                line for line, row in by_line.items() if row.get("selection_complete")
            }
            valid = active & answerable & complete
            precision = len(valid) / len(active) if active else 0.0
            recall = len(valid) / len(answerable) if answerable else 0.0
            lines.extend(
                [
                    f"- Manually answerable targets: `{len(answerable)}`",
                    f"- Valid active selections: `{len(valid)}`",
                    f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                ]
            )
        else:
            lines.append("- Complete manual audit pending; no answer-model calls are permitted.")
    v20_screen = load_rows(Path("evolved_v20_resilient_official_dev50_screen.jsonl"))
    v20_screen_ok = [row for row in v20_screen if row.get("status") == "ok"]
    if v20_screen:
        states = Counter(row.get("classification") for row in v20_screen_ok)
        manual = load_rows(
            Path("evolved_v20_resilient_official_dev50_manual_audit.jsonl")
        )
        lines.extend(
            [
                "",
                "## v20 Resilient Requirement-Coverage Screen",
                "",
                f"- Completed: `{len(v20_screen)}/50`; successful: `{len(v20_screen_ok)}`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v20_screen_ok)}`",
                f"- Selections using compaction: `{sum(row.get('selection_repair_used', False) for row in v20_screen_ok)}`",
                f"- Total compaction rounds: `{sum(row.get('selection_repair_rounds', 0) for row in v20_screen_ok)}`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
            ]
        )
        if len(manual) == 50:
            by_line = {row.get("line"): row for row in manual}
            active = {row["line"] for row in v20_screen_ok if row.get("active")}
            answerable = {
                line for line, row in by_line.items() if row.get("target_answerable")
            }
            complete = {
                line for line, row in by_line.items() if row.get("selection_complete")
            }
            valid = active & answerable & complete
            precision = len(valid) / len(active) if active else 0.0
            recall = len(valid) / len(answerable) if answerable else 0.0
            lines.extend(
                [
                    f"- Manually answerable targets: `{len(answerable)}`",
                    f"- Valid active selections: `{len(valid)}`",
                    f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                ]
            )
        else:
            lines.append("- Complete manual audit pending; no answer-model calls are permitted.")
    v21_screen = load_rows(Path("evolved_v21_action_official_dev50_screen.jsonl"))
    v21_screen_ok = [row for row in v21_screen if row.get("status") == "ok"]
    if v21_screen:
        states = Counter(row.get("classification") for row in v21_screen_ok)
        manual = load_rows(
            Path("evolved_v21_action_official_dev50_manual_audit.jsonl")
        )
        lines.extend(
            [
                "",
                "## v21 Action-Aware Requirement-Coverage Screen",
                "",
                f"- Completed: `{len(v21_screen)}/50`; successful: `{len(v21_screen_ok)}`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v21_screen_ok)}`",
                f"- Selections using compaction: `{sum(row.get('selection_repair_used', False) for row in v21_screen_ok)}`",
                f"- Total compaction rounds: `{sum(row.get('selection_repair_rounds', 0) for row in v21_screen_ok)}`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
            ]
        )
        if len(manual) == 50:
            by_line = {row.get("line"): row for row in manual}
            active = {row["line"] for row in v21_screen_ok if row.get("active")}
            answerable = {
                line for line, row in by_line.items() if row.get("target_answerable")
            }
            complete = {
                line for line, row in by_line.items() if row.get("selection_complete")
            }
            valid = active & answerable & complete
            precision = len(valid) / len(active) if active else 0.0
            recall = len(valid) / len(answerable) if answerable else 0.0
            lines.extend(
                [
                    f"- Manually answerable targets: `{len(answerable)}`",
                    f"- Valid active selections: `{len(valid)}`",
                    f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                    "- Frozen gate failed; no v21 answer-model calls were made.",
                ]
            )
        else:
            lines.append("- Complete manual audit pending; no answer-model calls are permitted.")
    v22_screen = load_rows(Path("evolved_v22_calibrated_official_fresh50_screen.jsonl"))
    v22_screen_ok = [row for row in v22_screen if row.get("status") == "ok"]
    if v22_screen:
        states = Counter(row.get("classification") for row in v22_screen_ok)
        manual = load_rows(
            Path("evolved_v22_calibrated_official_fresh50_manual_audit.jsonl")
        )
        lines.extend(
            [
                "",
                "## v22 Calibrated Implicit-Request Fresh Screen",
                "",
                f"- Completed: `{len(v22_screen)}/50`; successful: `{len(v22_screen_ok)}`",
                f"- Machine-active treatments: `{sum(row.get('active', False) for row in v22_screen_ok)}`",
                f"- Selections using compaction: `{sum(row.get('selection_repair_used', False) for row in v22_screen_ok)}`",
                f"- Total compaction rounds: `{sum(row.get('selection_repair_rounds', 0) for row in v22_screen_ok)}`",
                f"- Final constraint failures: `{sum(count for state, count in states.items() if state and state.startswith('invalid_'))}`",
            ]
        )
        if len(manual) == 50:
            by_line = {row.get("line"): row for row in manual}
            active = {row["line"] for row in v22_screen_ok if row.get("active")}
            answerable = {
                line for line, row in by_line.items() if row.get("target_answerable")
            }
            complete = {
                line for line, row in by_line.items() if row.get("selection_complete")
            }
            valid = active & answerable & complete
            precision = len(valid) / len(active) if active else 0.0
            recall = len(valid) / len(answerable) if answerable else 0.0
            lines.extend(
                [
                    f"- Manually answerable targets: `{len(answerable)}`",
                    f"- Valid active selections: `{len(valid)}`",
                    f"- Manual precision / recall: `{100 * precision:.1f}% / {100 * recall:.1f}%`",
                ]
            )
        else:
            lines.append("- Complete manual audit pending; no answer-model calls are permitted.")
    lines.extend(
        [
            "",
            "",
            "Shard logs and resumable state are under `.geo_runs/`.",
        ]
    )
    output = Path("ORIGINAL_PROMPT_CAMPAIGN_STATUS.md")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(output.read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
