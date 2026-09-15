#!/usr/bin/env python3
"""Merge and analyze the 50-query refined-prompt official GEO experiment."""

import argparse
import hashlib
import json
import math
import random
from pathlib import Path

from analyze_official_geo_prompt_model_ablation import (
    DISPLAY_NAMES,
    METHODS,
    PAPER_RELATIVE,
    attempt_stats,
    method_result,
    normalized_noop,
    quotation_audit,
    refusal_count,
    relative_scores,
    statistics_audit,
)


METRIC = "simple_wordpos"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--control", default="official_geo_qwen36_first50_diagnostics.jsonl")
    parser.add_argument(
        "--refined-part1",
        default="official_geo_refined_qwen36_first10_diagnostics.jsonl",
    )
    parser.add_argument(
        "--refined-part2",
        default="official_geo_refined_qwen36_lines11_50_diagnostics.jsonl",
    )
    parser.add_argument("--refined-prompt", default="refined_prompt.md")
    parser.add_argument(
        "--output-jsonl",
        default="official_geo_refined_qwen36_first50_diagnostics.jsonl",
    )
    parser.add_argument(
        "--output-md",
        default="OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md",
    )
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=20260902)
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def merge_refined(part1, part2):
    by_line = {}
    for source, rows in (("part1", part1), ("part2", part2)):
        for row in rows:
            line = row.get("line")
            if line in by_line:
                raise ValueError(f"duplicate refined line {line} in {source}")
            by_line[line] = row
    return [by_line[line] for line in sorted(by_line)]


def validate(rows, dataset, name, expected_lines):
    lines = [row.get("line") for row in rows]
    if lines != expected_lines:
        raise ValueError(f"{name} lines are {lines}, expected {expected_lines}")
    if any(row.get("status") != "ok" for row in rows):
        raise ValueError(f"{name} contains non-ok rows")
    queries = [dataset[line - 1]["query"] for line in expected_lines]
    if [row.get("query") for row in rows] != queries:
        raise ValueError(f"{name} query order does not match the dataset")


def write_jsonl_atomic(path, rows):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(path)


def percentile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def paired_effect(rows, method):
    baseline = sum(row["baseline"]["evaluations"][METRIC]["target_score"] for row in rows)
    improved = sum(
        method_result(row, method)["evaluations"][METRIC]["target_score"] for row in rows
    )
    return 100 * (improved - baseline) / baseline


def bootstrap_interval(rows, method, samples, seed):
    rng = random.Random(seed)
    effects = []
    for _ in range(samples):
        sample = [rows[rng.randrange(len(rows))] for _ in rows]
        baseline = sum(
            row["baseline"]["evaluations"][METRIC]["target_score"] for row in sample
        )
        if baseline:
            effects.append(paired_effect(sample, method))
    return percentile(effects, 0.025), percentile(effects, 0.975)


def length_details(rows):
    details = []
    for row in rows:
        for condition in [row["baseline"], *row["methods"]]:
            method = condition["method"]
            for stage in ("answer", "optimizer"):
                for attempt_number, attempt in enumerate(
                    condition.get(f"{stage}_attempts", []), start=1
                ):
                    count = sum(
                        reason == "length" for reason in attempt.get("finish_reasons", [])
                    )
                    if count:
                        details.append((row["line"], method, stage, attempt_number, count))
    return details


def render_report(args, dataset, control, refined):
    control_scores = relative_scores(control)
    refined_scores = relative_scores(refined)
    intervals = {
        method: bootstrap_interval(refined, method, args.bootstrap_samples, args.seed + index)
        for index, method in enumerate(METHODS)
    }
    quotes = quotation_audit(refined, dataset)
    statistics = statistics_audit(refined, dataset)
    attempts = attempt_stats(refined)
    lengths = length_details(refined)
    prompt_hash = sha256_file(args.refined_prompt)
    configs = [row["config"] for row in refined]
    optimizer_limits = sorted({config["optimizer_max_tokens"] for config in configs})
    answer_limits = sorted({config["answer_max_tokens"] for config in configs})

    quote_changed = sum(item["changed"] for item in quotes)
    quote_added = sum(bool(item["added"]) for item in quotes)
    quote_unsupported = sum(bool(item["unsupported"]) for item in quotes)
    stats_added = sum(bool(item["added"]) for item in statistics)
    stats_unsupported = sum(bool(item["unsupported"]) for item in statistics)

    strongest = max(METHODS, key=lambda method: refined_scores[(method, METRIC)])
    weakest = min(METHODS, key=lambda method: refined_scores[(method, METRIC)])

    lines = [
        "# Refined Prompt + Qwen3.6: Official GEO First-50",
        "",
        "## 结论",
        "",
        f"在官方 GEO 前 50 条上，`refined_prompt.md` 的最佳方法是 "
        f"{DISPLAY_NAMES[strongest]}（`{refined_scores[(strongest, METRIC)]:+.1f}%`），"
        f"最弱的是 {DISPLAY_NAMES[weakest]}（`{refined_scores[(weakest, METRIC)]:+.1f}%`）。"
        "以下结果是每种方法相对本组独立 baseline 的变化，不能把不同实验的绝对分数直接相减。",
        "",
        "Refined prompt 消除了原始 Qwen3.6 在 Quotations 上的集中拒绝，但执行失败仍需通过 no-op、"
        "证据支持和 bootstrap 区间共同判断。50 条样本比先前 10 条 pilot 稳定，但仍不是完整 1000 条复现。",
        "",
        "## 实验设置与完整性",
        "",
        "- 数据：官方 GEO test 第 1-50 条。",
        f"- Official GEO commit：`{configs[0]['official_commit']}`。",
        f"- Dataset SHA-256：`{configs[0]['dataset_sha256']}`。",
        f"- Refined prompt SHA-256：`{prompt_hash}`。",
        "- Optimizer / answer model：HT-3 `qwen3.6-27b`。",
        f"- 每个 condition 回答数：`{configs[0]['num_completions']}`。",
        f"- Answer max tokens：`{answer_limits}`；optimizer max tokens：`{optimizer_limits}`。",
        f"- 完成：`{len(refined)}/50` query，错误 `0`；保存 `50 x 11 x 5 = 2750` 个回答。",
        f"- 额外 API 重试：`{attempts['extra_attempts']}`；answer length finishes："
        f"`{attempts['answer_lengths']}`；optimizer length finishes：`{attempts['optimizer_lengths']}`。",
        "",
        "前 10 条使用 optimizer 上限 3192，新增 11-50 条使用 8192；后者用于避免先前发现的异常长优化输出被截断。"
        "两批的 prompt、模型、数据、回答上限和采样配置相同。",
        "",
        "## 曝光结果",
        "",
        "主指标为 `simple_wordpos`。区间是按 query 成对重采样后，对聚合相对变化计算的 95% percentile bootstrap CI。",
        "",
        "| Method | 论文 | 原 prompt + Qwen3.6 | Refined + Qwen3.6 | 95% CI | Refined 拒绝 / no-op |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for method in METHODS:
        lower, upper = intervals[method]
        lines.append(
            f"| {DISPLAY_NAMES[method]} | {PAPER_RELATIVE[method]:+.1f}% | "
            f"{control_scores[(method, METRIC)]:+.1f}% | "
            f"{refined_scores[(method, METRIC)]:+.1f}% | "
            f"[{lower:+.1f}%, {upper:+.1f}%] | "
            f"{refusal_count(refined, method)} / "
            f"{sum(normalized_noop(row, method) for row in refined)} |"
        )

    lines.extend([
        "",
        "三种非主观指标：",
        "",
        "| Method | simple_wordpos | simple_word | simple_pos |",
        "|---|---:|---:|---:|",
    ])
    for method in METHODS:
        lines.append(
            f"| {DISPLAY_NAMES[method]} | "
            f"{refined_scores[(method, 'simple_wordpos')]:+.1f}% | "
            f"{refined_scores[(method, 'simple_word')]:+.1f}% | "
            f"{refined_scores[(method, 'simple_pos')]:+.1f}% |"
        )

    lines.extend([
        "",
        "## 事实约束机械审计",
        "",
        "Quotation 审计检查新增引号片段是否逐字存在于目标来源 raw text；Statistics 审计检查新增百分比是否存在。"
        "这只能检出明显的无依据新增，不能代替完整事实核查。",
        "",
        "| 检查 | 数量 |",
        "|---|---:|",
        f"| Quotations 文本发生变化 | {quote_changed}/50 |",
        f"| Quotations 出现新增引号片段 | {quote_added}/50 |",
        f"| Quotations 新增片段不在来源中 | {quote_unsupported}/50 |",
        f"| Statistics 出现新增百分比 | {stats_added}/50 |",
        f"| Statistics 新增百分比不在来源中 | {stats_unsupported}/50 |",
        "",
        "## 截断明细",
        "",
    ])
    if lengths:
        lines.extend([
            "| Line | Method | Stage | Attempt | Length finishes |",
            "|---:|---|---|---:|---:|",
        ])
        for line, method, stage, attempt, count in lengths:
            lines.append(f"| {line} | {method} | {stage} | {attempt} | {count} |")
    else:
        lines.append("未出现 `finish_reason=length`。")

    lines.extend([
        "",
        "## 可复核文件",
        "",
        f"- [`{Path(args.output_jsonl).name}`]({Path(args.output_jsonl).name})：合并后的 50 条完整 prompts、输出、回答和评分。",
        f"- [`{Path(args.refined_part1).name}`]({Path(args.refined_part1).name})：原先第 1-10 条。",
        f"- [`{Path(args.refined_part2).name}`]({Path(args.refined_part2).name})：本次新增第 11-50 条。",
        "- [`refined_prompt.md`](refined_prompt.md)：本实验实际使用的 prompts。",
        "- [`run_official_geo_qwen_reproduction.py`](run_official_geo_qwen_reproduction.py)：单进程实验实现。",
        "- [`run_official_geo_qwen_parallel.py`](run_official_geo_qwen_parallel.py)：并发分片 runner。",
        "- [`analyze_official_geo_refined_first50.py`](analyze_official_geo_refined_first50.py)：合并、校验和本报告生成脚本。",
        "",
    ])
    return "\n".join(lines)


def main():
    args = parse_args()
    dataset = load_jsonl(args.dataset)
    control = load_jsonl(args.control)
    refined = merge_refined(load_jsonl(args.refined_part1), load_jsonl(args.refined_part2))
    expected_lines = list(range(1, 51))
    validate(control, dataset, "control", expected_lines)
    validate(refined, dataset, "refined", expected_lines)

    dataset_hashes = {row["config"]["dataset_sha256"] for row in control + refined}
    commit_hashes = {row["config"]["official_commit"] for row in control + refined}
    refined_hashes = {
        row["config"].get("refined_prompt_file_sha256") for row in refined
    }
    if len(dataset_hashes) != 1 or len(commit_hashes) != 1:
        raise ValueError("control and refined runs do not share dataset/code provenance")
    if refined_hashes != {sha256_file(args.refined_prompt)}:
        raise ValueError("refined rows do not match the current prompt file")

    write_jsonl_atomic(args.output_jsonl, refined)
    report = render_report(args, dataset, control, refined)
    Path(args.output_md).write_text(report, encoding="utf-8")
    print(f"Wrote {args.output_jsonl}")
    print(f"Wrote {args.output_md}")


if __name__ == "__main__":
    main()
