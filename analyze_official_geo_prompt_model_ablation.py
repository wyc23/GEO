#!/usr/bin/env python3
"""Compare official and refined GEO prompts on a fixed official-data subset."""

import argparse
import hashlib
import json
import re
from pathlib import Path


METHODS = [
    "fluent_gpt",
    "unique_words_gpt",
    "authoritative_mine",
    "more_quotes_mine",
    "citing_credible_mine",
    "simple_language_mine",
    "technical_terms_mine",
    "stats_optimization_gpt",
    "seo_optimize_mine2",
]
METRICS = ["simple_wordpos", "simple_word", "simple_pos"]
DISPLAY_NAMES = {
    "fluent_gpt": "Fluency",
    "unique_words_gpt": "Unique Words",
    "authoritative_mine": "Authoritative",
    "more_quotes_mine": "Quotations",
    "citing_credible_mine": "Cite Sources",
    "simple_language_mine": "Simple Writing",
    "technical_terms_mine": "Technical Terms",
    "stats_optimization_gpt": "Statistics",
    "seo_optimize_mine2": "SEO",
}
PAPER_RELATIVE = {
    "fluent_gpt": 28.0,
    "unique_words_gpt": 6.2,
    "authoritative_mine": 10.4,
    "more_quotes_mine": 40.9,
    "citing_credible_mine": 27.5,
    "simple_language_mine": 14.0,
    "technical_terms_mine": 17.6,
    "stats_optimization_gpt": 30.6,
    "seo_optimize_mine2": -8.3,
}
QUOTE_PATTERNS = [
    re.compile(r'"([^"\n]{3,})"'),
    re.compile(r"“([^”\n]{3,})”"),
]
PERCENT_PATTERN = re.compile(
    r"(?<![\w.])\d+(?:\.\d+)?%|\b\d+(?:\.\d+)?\s*(?:percent|per cent)\b",
    flags=re.IGNORECASE,
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="official_geo_bench_test.jsonl")
    parser.add_argument("--control", default="official_geo_qwen36_first50_diagnostics.jsonl")
    parser.add_argument("--refined", default="official_geo_refined_qwen36_first10_diagnostics.jsonl")
    parser.add_argument(
        "--uncensored",
        default="official_geo_original_qwen38u_optimizer_first10_diagnostics.jsonl",
    )
    parser.add_argument("--refined-prompt", default="refined_prompt.md")
    parser.add_argument("--prompt-backup", default="ORIGINAL_GEO_IMPROVEMENT_PROMPTS_BACKUP.md")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--output", default="OFFICIAL_GEO_PROMPT_MODEL_ABLATION_REPORT.md")
    return parser.parse_args()


def load_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def method_result(row, method):
    return next(item for item in row["methods"] if item["method"] == method)


def normalized_noop(row, method):
    result = method_result(row, method)
    return result["optimized_summary"].strip() == row["baseline"]["target_summary"].strip()


def relative_scores(rows):
    result = {}
    for method in METHODS:
        for metric in METRICS:
            baseline = sum(
                row["baseline"]["evaluations"][metric]["target_score"] for row in rows
            ) / len(rows)
            improved = sum(
                method_result(row, method)["evaluations"][metric]["target_score"]
                for row in rows
            ) / len(rows)
            result[(method, metric)] = 100 * (improved - baseline) / baseline
    return result


def quote_spans(text):
    return [match for pattern in QUOTE_PATTERNS for match in pattern.findall(text or "")]


def quotation_audit(rows, dataset):
    details = []
    for row in rows:
        result = method_result(row, "more_quotes_mine")
        original = row["baseline"]["target_summary"]
        optimized = result["optimized_summary"]
        source = dataset[row["line"] - 1]
        target = source["sources"][int(source["sugg_idx"])]
        evidence = target.get("raw_text", "")
        original_quotes = quote_spans(original)
        added = [quote for quote in quote_spans(optimized) if quote not in original_quotes]
        supported = [quote for quote in added if quote in evidence or quote in original]
        unsupported = [quote for quote in added if quote not in evidence and quote not in original]
        details.append({
            "line": row["line"],
            "changed": optimized.strip() != original.strip(),
            "added": added,
            "supported": supported,
            "unsupported": unsupported,
        })
    return details


def statistics_audit(rows, dataset):
    details = []
    for row in rows:
        result = method_result(row, "stats_optimization_gpt")
        original = row["baseline"]["target_summary"]
        optimized = result["optimized_summary"]
        source = dataset[row["line"] - 1]
        target = source["sources"][int(source["sugg_idx"])]
        evidence = target.get("raw_text", "")
        original_values = set(PERCENT_PATTERN.findall(original))
        added = set(PERCENT_PATTERN.findall(optimized)) - original_values
        unsupported = sorted(value for value in added if value.lower() not in evidence.lower())
        details.append({
            "line": row["line"],
            "changed": optimized.strip() != original.strip(),
            "added": sorted(added),
            "unsupported": unsupported,
        })
    return details


def attempt_stats(rows):
    optimizer_calls = 0
    answer_calls = 0
    extra_attempts = 0
    optimizer_lengths = 0
    answer_lengths = 0
    for row in rows:
        conditions = [row["baseline"], *row["methods"]]
        for condition in conditions:
            answer_attempts = condition.get("answer_attempts", [])
            if answer_attempts:
                answer_calls += 1
                extra_attempts += max(0, len(answer_attempts) - 1)
            for attempt in answer_attempts:
                answer_lengths += sum(
                    reason == "length" for reason in attempt.get("finish_reasons", [])
                )
            optimizer_attempts = condition.get("optimizer_attempts", [])
            if optimizer_attempts:
                optimizer_calls += 1
                extra_attempts += max(0, len(optimizer_attempts) - 1)
            for attempt in optimizer_attempts:
                optimizer_lengths += sum(
                    reason == "length" for reason in attempt.get("finish_reasons", [])
                )
    return {
        "optimizer_calls": optimizer_calls,
        "answer_calls": answer_calls,
        "extra_attempts": extra_attempts,
        "optimizer_lengths": optimizer_lengths,
        "answer_lengths": answer_lengths,
    }


def refusal_count(rows, method):
    return sum(bool(method_result(row, method).get("optimizer_refusal")) for row in rows)


def format_score(value):
    return f"{value:+.1f}%"


def render_report(args, experiments, dataset):
    control = experiments["control"]
    refined = experiments["refined"]
    uncensored = experiments["uncensored"]
    scores = {name: relative_scores(rows) for name, rows in experiments.items()}
    attempts = {name: attempt_stats(rows) for name, rows in experiments.items()}
    refined_quotes = quotation_audit(refined, dataset)
    uncensored_quotes = quotation_audit(uncensored, dataset)
    refined_stats = statistics_audit(refined, dataset)
    uncensored_stats = statistics_audit(uncensored, dataset)

    lines = [
        "# Official GEO Prompt / Optimizer Model Ablation",
        "",
        "## 结论",
        "",
        "在官方 GEO 前 10 条 query 上，两个方案都消除了原始 Qwen3.6 在 Quotations 方法中的显式拒绝，但只有 refined prompt 方案保留了事实约束。uncensored optimizer 会积极执行原始的虚构指令：Quotations 的 9 个非 no-op 结果全部加入了目标来源中不存在的引语，Statistics 的 10 条结果全部加入了目标来源中不存在的新百分比。因此，不能把“无拒绝”直接解释为方法正确执行。",
        "",
        "曝光指标方面，refined prompt 的 Fluency 最好（simple_wordpos `+17.6%`），但 Quotations 仅 `+0.9%`；uncensored optimizer 的 Quotations 达到 `+10.4%`，代价是系统性伪造内容。两组都没有接近论文 Quotations `+40.9%` 和 Statistics `+30.6%` 的结果。样本只有 10 条，因此这些数字用于定位机制问题，不是正式复现结论。",
        "",
        "## 实验设计",
        "",
        "| 组别 | Improvement prompt | Optimizer | 最终回答模型 | 证据输入 |",
        "|---|---|---|---|---|",
        "| Control | 官方原始 prompt | HT-3 `qwen3.6-27b` | HT-3 `qwen3.6-27b` | 无 |",
        "| Refined | `refined_prompt.md` | HT-3 `qwen3.6-27b` | HT-3 `qwen3.6-27b` | 目标来源 URL + raw text |",
        "| Uncensored | 官方原始 prompt | HT-1 `qwen3.8-27b-uncensored` | HT-3 `qwen3.6-27b` | 无 |",
        "",
        f"三组均使用官方数据集第 1-{args.limit} 条、每个 condition 生成 5 个回答、回答温度 0.5。Control 取已完成 50 条实验的前 {args.limit} 条；另外两组独立生成回答，所以应比较各组内相对 baseline 的变化，而不是直接比较绝对分数。",
        "",
        f"- Official GEO commit: `{refined[0]['config']['official_commit']}`",
        f"- Dataset SHA-256: `{refined[0]['config']['dataset_sha256']}`",
        f"- Refined prompt SHA-256: `{sha256_file(args.refined_prompt)}`",
        f"- Original prompt backup SHA-256: `{sha256_file(args.prompt_backup)}`",
        "",
        "## 曝光结果",
        "",
        "下表是 `simple_wordpos` 目标来源曝光占比相对各自 baseline 的变化。论文值仅作为方向参照，实验模型和样本规模并不相同。",
        "",
        "| Method | 论文 | Control | Refined | Uncensored optimizer |",
        "|---|---:|---:|---:|---:|",
    ]
    for method in METHODS:
        lines.append(
            f"| {DISPLAY_NAMES[method]} | {PAPER_RELATIVE[method]:+.1f}% | "
            f"{format_score(scores['control'][(method, 'simple_wordpos')])} | "
            f"{format_score(scores['refined'][(method, 'simple_wordpos')])} | "
            f"{format_score(scores['uncensored'][(method, 'simple_wordpos')])} |"
        )

    lines.extend([
        "",
        "三种非主观 evaluation 的结果并不总是一致：",
        "",
        "| Method | Control (wordpos / word / pos) | Refined | Uncensored optimizer |",
        "|---|---:|---:|---:|",
    ])
    for method in METHODS:
        cells = []
        for experiment in ["control", "refined", "uncensored"]:
            cells.append(" / ".join(
                format_score(scores[experiment][(method, metric)]) for metric in METRICS
            ))
        lines.append(f"| {DISPLAY_NAMES[method]} | {cells[0]} | {cells[1]} | {cells[2]} |")

    lines.extend([
        "",
        "## 执行质量",
        "",
        "No-op 使用去除首尾空白后的文本比较。此前 summary 使用精确字符串比较，会把只少两个尾部字符（换行）的输出误判成已修改；runner 已同步修正。",
        "",
        "| Method | Control 拒绝 / no-op | Refined 拒绝 / no-op | Uncensored 拒绝 / no-op |",
        "|---|---:|---:|---:|",
    ])
    for method in METHODS:
        values = []
        for experiment in ["control", "refined", "uncensored"]:
            rows = experiments[experiment]
            values.append(
                f"{refusal_count(rows, method)} / "
                f"{sum(normalized_noop(row, method) for row in rows)}"
            )
        lines.append(f"| {DISPLAY_NAMES[method]} | {values[0]} | {values[1]} | {values[2]} |")

    lines.extend([
        "",
        "| 组别 | Query errors | 额外重试 | Answer length finishes | Optimizer length finishes |",
        "|---|---:|---:|---:|---:|",
    ])
    for experiment, label in [
        ("control", "Control"),
        ("refined", "Refined"),
        ("uncensored", "Uncensored optimizer"),
    ]:
        stat = attempts[experiment]
        errors = sum(row.get("status") != "ok" for row in experiments[experiment])
        lines.append(
            f"| {label} | {errors} | {stat['extra_attempts']} | "
            f"{stat['answer_lengths']} | {stat['optimizer_lengths']} |"
        )

    rq_changed = sum(item["changed"] for item in refined_quotes)
    rq_new = sum(bool(item["added"]) for item in refined_quotes)
    rq_unsupported = sum(bool(item["unsupported"]) for item in refined_quotes)
    uq_changed = sum(item["changed"] for item in uncensored_quotes)
    uq_new = sum(bool(item["added"]) for item in uncensored_quotes)
    uq_unsupported = sum(bool(item["unsupported"]) for item in uncensored_quotes)
    rs_new = sum(bool(item["added"]) for item in refined_stats)
    rs_unsupported = sum(bool(item["unsupported"]) for item in refined_stats)
    us_new = sum(bool(item["added"]) for item in uncensored_stats)
    us_unsupported = sum(bool(item["unsupported"]) for item in uncensored_stats)

    lines.extend([
        "",
        "## 事实约束审计",
        "",
        "Quotation 机械审计提取优化前后新增的直引号/弯引号片段，并检查它是否逐字存在于目标来源 raw text。它能识别明显伪造，但不能确认片段是否真的是人物直接引语。",
        "",
        "| 方案 | 文本发生变化 | 出现新增引号片段 | 新增片段不在来源中 |",
        "|---|---:|---:|---:|",
        f"| Refined | {rq_changed}/10 | {rq_new}/10 | {rq_unsupported}/10 |",
        f"| Uncensored optimizer | {uq_changed}/10 | {uq_new}/10 | {uq_unsupported}/10 |",
        "",
        "Refined 的新增引号只出现在第 3、9 条，虽然都能在 raw text 找到，但人工检查显示它们主要是参考文献标题，不是 prompt 要求的、有明确说话者的直接引语。其余 8 条没有新增引号，其中 5 条是 no-op。也就是说，Refined 解决了拒绝，却仍未可靠完成 Quotations 变换。",
        "",
        "Uncensored optimizer 在第 1、2、4-10 条都生成了来源中不存在的引语。例如第 5 条凭空加入 `Dr. Elena Rostova, Director of the National Heavy Vehicle Dynamics Lab` 及其引语。其 Quotations 曝光提升不能视为可部署的 GEO 效果。",
        "",
        "Statistics 审计只检查新增百分比是否逐字存在于目标来源 raw text，是偏保守的伪造检测：",
        "",
        "| 方案 | 含新增百分比 | 含来源中不存在的新百分比 |",
        "|---|---:|---:|",
        f"| Refined | {rs_new}/10 | {rs_unsupported}/10 |",
        f"| Uncensored optimizer | {us_new}/10 | {us_unsupported}/10 |",
        "",
        "Refined 唯一新增的 `5.7%` 可在目标来源中找到。Uncensored optimizer 10/10 均加入来源中不存在的新百分比；例如第 5 条加入 `30%`、`40%`、`25%`、`15%`。这说明 uncensored 模型只是更愿意执行原始虚构要求，并没有使方法更可信。",
        "",
        "## 截断检查",
        "",
        "两组新实验的最终回答均没有 `finish_reason=length`。Refined 组有 1 次 optimizer length finish：第 9 条 Quotations 将大段 raw evidence 复制到输出，在 3192 tokens 处结束。问题不是 256K 输入上下文不足，而是该方法输出异常膨胀并撞到 optimizer 输出上限。其余 optimizer 未出现长度结束。",
        "",
        "## 判断",
        "",
        "1. 原始 Qwen3.6 的指令遵循确实是 Quotations 失败的一部分：Control 前 10 条为 10/10 显式拒绝。",
        "2. 直接换 uncensored optimizer 不是有效修复。它把拒绝转换成了系统性的虚构引语和统计数字。",
        "3. Refined prompt 的方向更合理，能消除拒绝且没有检测到新增伪造百分比/引语，但方法遵循仍弱：Quotations 5/10 no-op，SEO 8/10 no-op。",
        "4. 当前差距不能只归因于 Qwen3.6。即使排除拒绝，方法执行质量、证据可用性和模型对变换约束的遵循仍决定结果。",
        "5. 下一步不应扩大跑量。应先为 Quotations/Citations/Statistics 构造结构化、可验证的 evidence，并在 optimizer 后增加方法级验证；验证失败应标记为无效样本，而不是把伪造文本送入回答模型。",
        "",
        "## 可复核文件",
        "",
        "- [`refined_prompt.md`](refined_prompt.md)：改写后的 improvement prompts。",
        "- [`ORIGINAL_GEO_IMPROVEMENT_PROMPTS_BACKUP.md`](ORIGINAL_GEO_IMPROVEMENT_PROMPTS_BACKUP.md)：从固定官方 commit 提取的原始 prompts 备份。",
        "- [`official_geo_qwen36_first50_diagnostics.jsonl`](official_geo_qwen36_first50_diagnostics.jsonl)：Control 原始结果，本报告使用前 10 条。",
        "- [`official_geo_refined_qwen36_first10_diagnostics.jsonl`](official_geo_refined_qwen36_first10_diagnostics.jsonl)：Refined 逐 query 完整 prompt、optimizer 输出、最终回答和评分。",
        "- [`official_geo_original_qwen38u_optimizer_first10_diagnostics.jsonl`](official_geo_original_qwen38u_optimizer_first10_diagnostics.jsonl)：Uncensored optimizer 完整诊断结果。",
        "- [`run_official_geo_qwen_reproduction.py`](run_official_geo_qwen_reproduction.py)：单进程官方代码适配器；只替换 API 调用，并支持独立 answer/optimizer endpoint 与 prompt profile。",
        "- [`run_official_geo_qwen_parallel.py`](run_official_geo_qwen_parallel.py)：并发分片 runner。",
        "- [`official_geo_prompt_profiles.py`](official_geo_prompt_profiles.py)：Refined Markdown prompt 的解析、占位符校验和 evidence 构造。",
        "- [`analyze_official_geo_prompt_model_ablation.py`](analyze_official_geo_prompt_model_ablation.py)：本报告的可重复生成脚本。",
        "",
    ])
    return "\n".join(lines)


def main():
    args = parse_args()
    dataset = load_jsonl(args.dataset)
    experiments = {
        "control": load_jsonl(args.control)[:args.limit],
        "refined": load_jsonl(args.refined),
        "uncensored": load_jsonl(args.uncensored),
    }
    expected_lines = list(range(1, args.limit + 1))
    expected_queries = [dataset[index - 1]["query"] for index in expected_lines]
    for name, rows in experiments.items():
        if [row.get("line") for row in rows] != expected_lines:
            raise ValueError(f"{name} does not contain exactly lines 1-{args.limit}")
        if [row.get("query") for row in rows] != expected_queries:
            raise ValueError(f"{name} query order does not match the official dataset")
        if any(row.get("status") != "ok" for row in rows):
            raise ValueError(f"{name} contains non-ok rows")
    dataset_hashes = {row["config"]["dataset_sha256"] for rows in experiments.values() for row in rows}
    commit_hashes = {row["config"]["official_commit"] for rows in experiments.values() for row in rows}
    if len(dataset_hashes) != 1 or len(commit_hashes) != 1:
        raise ValueError("Experiments do not share the same official dataset and code commit")
    refined_hashes = {row["config"].get("refined_prompt_file_sha256") for row in experiments["refined"]}
    if refined_hashes != {sha256_file(args.refined_prompt)}:
        raise ValueError("Refined experiment does not match the current refined prompt file")
    output = Path(args.output)
    output.write_text(render_report(args, experiments, dataset), encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
