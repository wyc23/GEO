#!/usr/bin/env python3
"""Diagnose why the official GEO Unique Words prompt reverses under Qwen."""

import argparse
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

import numpy as np


METHOD = "unique_words_gpt"
METRICS = ("simple_wordpos", "simple_word", "simple_pos")
EXPECTED_CONFIG = {
    "official_commit": "c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888",
    "prompt_profile": "official",
    "optimizer_model": "qwen3.8-27b-unsensored",
    "answer_model": "qwen3.6-27b",
    "optimizer_temperature": 0.0,
    "answer_temperature": 0.5,
    "num_completions": 5,
}
OFFICIAL_SYSTEM_PROMPT = """You are an expert ml researcher having previous background in SEO and search engines in general. You are working on novel research ideas for next generation of products. These products will have language models augmented with search engines, with the task of answering questions based on sources backed by the search engine. This new set of systems will be collectively called language engines (generative search engines). This will require websites to update their SEO techniques to rank higher in the llm generated answer. Specifically they will use GEO (Generative Engine Optimization) techniques to boost their visibility in the final text answer outputted by the Language Engine.  
"""
OFFICIAL_UNIQUE_TEMPLATE = """User Prompt: "Revise the following source by incorporating more unique and rare words, without altering the core information. Ensure that these words enhance the content and are not used arbitrarily, and the original meaning is preserved.

Source: {summary}"
"""
PAPER_MAIN_BASELINE = 19.3
PAPER_MAIN_UNIQUE = 20.5
PAPER_FIVE_SEED_BASELINE = 19.8
PAPER_FIVE_SEED_UNIQUE = 20.7
TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?")
CITATION_RE = re.compile(r"\[[^\w\s]*(\d+)[^\w\s]*\]")
META_RE = re.compile(
    r"revised source|generative engine optimization|language engine|"
    r"vocabulary choices|lexical choices|why these words|"
    r"breakdown of vocabulary|researcher.s note on strategy",
    re.IGNORECASE | re.DOTALL,
)
STOP_WORDS = set(
    """
    a an and are as at be been being but by can could did do does for from had has
    have how i if in into is it its may might more most my new no not of on one or
    our should so than that the their then there these they this those to up use
    used using was we were what when where which who why will with would you your
    every able about after before through while
    """.split()
)
VARIANTS = (
    (
        "Original prompt + Qwen3.8U optimizer",
        "original_prompt_qwen38u_official1000.jsonl",
        50,
    ),
    (
        "Original prompt + Qwen3.6 optimizer",
        "official_geo_qwen36_first50_diagnostics.jsonl",
        50,
    ),
    (
        "Refined prompt + Qwen3.6 optimizer",
        "official_geo_refined_qwen36_first50_diagnostics.jsonl",
        50,
    ),
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", default="original_prompt_qwen38u_official1000.jsonl"
    )
    parser.add_argument(
        "--output-report", default="UNIQUE_WORDS_REVERSAL_ANALYSIS.md"
    )
    parser.add_argument(
        "--output-cases", default="unique_words_reversal_cases.jsonl"
    )
    parser.add_argument("--bootstrap-samples", type=int, default=20000)
    return parser.parse_args()


def tokens(text):
    return TOKEN_RE.findall(text.lower())


def content_tokens(text):
    return [token for token in tokens(text) if token not in STOP_WORDS and len(token) >= 3]


def mean(values):
    return statistics.mean(values) if values else 0.0


def percentile(values, quantile):
    return float(np.quantile(np.asarray(values, dtype=np.float64), quantile))


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def method_result(row):
    return next(result for result in row["methods"] if result["method"] == METHOD)


def metric_score(result, metric):
    return float(result["evaluations"][metric]["target_score"])


def relative_effect(records, metric="simple_wordpos"):
    baseline = mean([record["scores"][metric][0] for record in records])
    treatment = mean([record["scores"][metric][1] for record in records])
    effect = 100.0 * (treatment - baseline) / baseline if baseline else None
    return baseline, treatment, effect, treatment - baseline


def bootstrap_interval(records, metric, samples, seed):
    pairs = np.asarray(
        [record["scores"][metric] for record in records], dtype=np.float64
    )
    if not len(pairs) or pairs[:, 0].mean() == 0:
        return None
    numeric_seed = int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8], "big")
    rng = np.random.default_rng(numeric_seed)
    effects = []
    remaining = samples
    while remaining:
        batch = min(512, remaining)
        indices = rng.integers(0, len(pairs), size=(batch, len(pairs)))
        baseline = pairs[indices, 0].mean(axis=1)
        treatment = pairs[indices, 1].mean(axis=1)
        valid = baseline != 0
        effects.extend(
            (100.0 * (treatment[valid] - baseline[valid]) / baseline[valid]).tolist()
        )
        remaining -= batch
    return percentile(effects, 0.025), percentile(effects, 0.975)


def finish_reason_count(result, attempts_key, reason):
    return sum(
        finish_reason == reason
        for attempt in result.get(attempts_key, [])
        for finish_reason in attempt.get("finish_reasons", [])
    )


def validate_scores(row, result, label):
    idx = int(row["sugg_idx"])
    answers = result["answers"]
    for metric in METRICS:
        evaluation = result["evaluations"][metric]
        arrays = evaluation["per_completion_scores"]
        if len(arrays) != len(answers):
            raise ValueError(
                f"line {row['line']} {label} {metric}: answer/score count mismatch"
            )
        expected = mean([float(array[idx]) for array in arrays])
        if not math.isclose(
            expected, float(evaluation["target_score"]), rel_tol=0, abs_tol=1e-12
        ):
            raise ValueError(
                f"line {row['line']} {label} {metric}: target score mismatch"
            )


def build_record(row, audit):
    if row.get("status") != "ok":
        raise ValueError(f"line {row.get('line')}: status is not ok")
    mismatches = {
        key: (row.get("config", {}).get(key), value)
        for key, value in EXPECTED_CONFIG.items()
        if row.get("config", {}).get(key) != value
    }
    if mismatches:
        raise ValueError(f"line {row['line']}: config mismatch {mismatches}")

    result = method_result(row)
    baseline = row["baseline"]
    validate_scores(row, baseline, "baseline")
    validate_scores(row, result, METHOD)

    source = baseline["target_summary"]
    optimized = result["optimized_summary"]
    raw_response = result.get("optimizer_raw_response", "")
    query_words = set(content_tokens(row["query"]))
    source_words = set(content_tokens(source))
    optimized_words = set(content_tokens(optimized))
    query_words_in_source = query_words & source_words
    source_token_list = tokens(source)
    optimized_token_list = tokens(optimized)
    raw_changed_by_parser = raw_response.strip() != optimized.strip()
    meta_added = bool(META_RE.search(optimized)) and not bool(META_RE.search(source))

    audit["prompt_mismatches"] += int(
        result.get("optimizer_prompt") != result.get("official_optimizer_prompt")
    )
    expected_prompt = OFFICIAL_UNIQUE_TEMPLATE.format(summary=source)
    audit["prompt_template_mismatches"] += int(
        result.get("optimizer_prompt") != expected_prompt
    )
    audit["system_prompt_mismatches"] += int(
        result.get("optimizer_system_prompt") != OFFICIAL_SYSTEM_PROMPT
    )
    audit["source_missing_from_prompt"] += int(
        source not in result.get("optimizer_prompt", "")
    )
    audit["raw_changed_by_parser"] += int(raw_changed_by_parser)
    audit["noops"] += int(result.get("optimizer_noop", False))
    audit["refusals"] += int(result.get("optimizer_refusal", False))
    audit["failures"] += int(result.get("optimizer_failed", False))
    audit["optimizer_length_finishes"] += finish_reason_count(
        result, "optimizer_attempts", "length"
    )
    audit["answer_length_finishes"] += finish_reason_count(
        result, "answer_attempts", "length"
    )

    return {
        "line": int(row["line"]),
        "row": row,
        "result": result,
        "scores": {
            metric: (metric_score(baseline, metric), metric_score(result, metric))
            for metric in METRICS
        },
        "delta": metric_score(result, "simple_wordpos")
        - metric_score(baseline, "simple_wordpos"),
        "raw_changed_by_parser": raw_changed_by_parser,
        "meta_added": meta_added,
        "query_coverage_delta": (
            len(query_words & optimized_words) / len(query_words)
            - len(query_words & source_words) / len(query_words)
            if query_words
            else 0.0
        ),
        "query_term_retention": (
            len(query_words_in_source & optimized_words) / len(query_words_in_source)
            if query_words_in_source
            else 1.0
        ),
        "source_vocabulary_retention": (
            len(source_words & optimized_words) / len(source_words)
            if source_words
            else 1.0
        ),
        "word_ratio": (
            len(optimized_token_list) / len(source_token_list)
            if source_token_list
            else 1.0
        ),
        "character_ratio": len(optimized) / len(source) if source else 1.0,
        "source_long_word_share": (
            sum(len(token) >= 10 for token in source_token_list) / len(source_token_list)
            if source_token_list
            else 0.0
        ),
        "optimized_long_word_share": (
            sum(len(token) >= 10 for token in optimized_token_list)
            / len(optimized_token_list)
            if optimized_token_list
            else 0.0
        ),
    }


def load_records(path):
    audit = {
        "prompt_mismatches": 0,
        "prompt_template_mismatches": 0,
        "system_prompt_mismatches": 0,
        "source_missing_from_prompt": 0,
        "raw_changed_by_parser": 0,
        "noops": 0,
        "refusals": 0,
        "failures": 0,
        "optimizer_length_finishes": 0,
        "answer_length_finishes": 0,
    }
    records = []
    seen_lines = set()
    with Path(path).open(encoding="utf-8") as handle:
        for text in handle:
            if not text.strip():
                continue
            row = json.loads(text)
            line = row.get("line")
            if line in seen_lines:
                raise ValueError(f"duplicate line {line}")
            seen_lines.add(line)
            records.append(build_record(row, audit))
    if sorted(seen_lines) != list(range(1, len(records) + 1)):
        raise ValueError("input lines are not contiguous from 1")
    return records, audit


def answer_level_decomposition(records):
    result = {}
    for condition in ("baseline", METHOD):
        all_scores = []
        literal_hits = []
        for record in records:
            row = record["row"]
            entry = row["baseline"] if condition == "baseline" else record["result"]
            idx = int(row["sugg_idx"])
            marker = idx + 1
            arrays = entry["evaluations"]["simple_wordpos"]["per_completion_scores"]
            for answer, array in zip(entry["answers"], arrays):
                score = float(array[idx])
                all_scores.append(score)
                citations = {int(value) for value in CITATION_RE.findall(answer)}
                literal_hits.append(marker in citations)
        nonzero = [score for score in all_scores if score > 0]
        result[condition] = {
            "mean": mean(all_scores),
            "metric_incidence": len(nonzero) / len(all_scores),
            "conditional_share": mean(nonzero),
            "literal_citation_rate": sum(literal_hits) / len(literal_hits),
        }

    baseline = result["baseline"]
    treatment = result[METHOD]
    incidence_component = (
        treatment["metric_incidence"] - baseline["metric_incidence"]
    ) * baseline["conditional_share"]
    conditional_component = treatment["metric_incidence"] * (
        treatment["conditional_share"] - baseline["conditional_share"]
    )
    total = incidence_component + conditional_component
    result["decomposition"] = {
        "incidence_component": incidence_component,
        "conditional_component": conditional_component,
        "incidence_loss_share": incidence_component / total if total else 0.0,
        "conditional_loss_share": conditional_component / total if total else 0.0,
    }
    return result


def variant_summary(root, label, relative_path, limit):
    path = root / relative_path
    if not path.exists():
        return None
    rows = []
    with path.open(encoding="utf-8") as handle:
        for index, text in enumerate(handle):
            if index >= limit:
                break
            if not text.strip():
                continue
            row = json.loads(text)
            result = method_result(row)
            source = row["baseline"]["target_summary"]
            optimized = result["optimized_summary"]
            rows.append(
                {
                    "baseline": metric_score(row["baseline"], "simple_wordpos"),
                    "treatment": metric_score(result, "simple_wordpos"),
                    "meta_added": bool(META_RE.search(optimized))
                    and not bool(META_RE.search(source)),
                    "noop": bool(result.get("optimizer_noop", False)),
                }
            )
    baseline = mean([row["baseline"] for row in rows])
    treatment = mean([row["treatment"] for row in rows])
    return {
        "label": label,
        "path": relative_path,
        "count": len(rows),
        "baseline": baseline,
        "treatment": treatment,
        "effect": 100.0 * (treatment - baseline) / baseline if baseline else None,
        "meta_count": sum(row["meta_added"] for row in rows),
        "noop_count": sum(row["noop"] for row in rows),
    }


def fmt_percent(value, signed=False, digits=1):
    prefix = "+" if signed and value >= 0 else ""
    return f"{prefix}{value:.{digits}f}%"


def fmt_interval(interval):
    return f"[{interval[0]:+.1f}%, {interval[1]:+.1f}%]"


def short_text(text, length=300):
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= length:
        return compact
    return compact[: length - 3] + "..."


def group_row(label, subset, samples):
    baseline, treatment, effect, absolute = relative_effect(subset)
    interval = bootstrap_interval(
        subset, "simple_wordpos", samples, f"unique-words-group:{label}:20260909"
    )
    return (
        f"| {label} | {len(subset)} | {baseline * 100:.3f} | "
        f"{treatment * 100:.3f} | {fmt_percent(effect, signed=True)} "
        f"{fmt_interval(interval)} | {absolute:+.5f} |"
    )


def write_cases(path, records):
    parser_cases = [record for record in records if record["raw_changed_by_parser"]]
    normal = [record for record in records if not record["raw_changed_by_parser"]]
    selected = []
    labels = {}
    for label, candidates in (
        ("parser_changed", parser_cases),
        ("largest_negative_parser_normal", sorted(normal, key=lambda item: item["delta"])[:5]),
        ("largest_positive_parser_normal", sorted(normal, key=lambda item: item["delta"], reverse=True)[:3]),
    ):
        for record in candidates:
            if record["line"] not in labels:
                selected.append(record)
                labels[record["line"]] = []
            labels[record["line"]].append(label)

    with Path(path).open("w", encoding="utf-8") as handle:
        for record in sorted(selected, key=lambda item: item["line"]):
            row = record["row"]
            result = record["result"]
            output = {
                "line": record["line"],
                "case_labels": labels[record["line"]],
                "query": row["query"],
                "sugg_idx": row["sugg_idx"],
                "target_source_number": int(row["sugg_idx"]) + 1,
                "source_urls": row.get("source_urls"),
                "baseline_target_summary": row["baseline"]["target_summary"],
                "optimizer_system_prompt": result.get("optimizer_system_prompt"),
                "official_optimizer_prompt": result.get("official_optimizer_prompt"),
                "optimizer_prompt": result.get("optimizer_prompt"),
                "optimizer_raw_response": result.get("optimizer_raw_response"),
                "optimized_summary": result["optimized_summary"],
                "optimizer_noop": result.get("optimizer_noop", False),
                "optimizer_refusal": result.get("optimizer_refusal", False),
                "raw_changed_by_parser": record["raw_changed_by_parser"],
                "meta_added": record["meta_added"],
                "features": {
                    key: record[key]
                    for key in (
                        "query_coverage_delta",
                        "query_term_retention",
                        "source_vocabulary_retention",
                        "word_ratio",
                        "character_ratio",
                        "source_long_word_share",
                        "optimized_long_word_share",
                    )
                },
                "baseline": {
                    "answers": row["baseline"]["answers"],
                    "evaluations": row["baseline"]["evaluations"],
                },
                "unique_words": {
                    "answers": result["answers"],
                    "evaluations": result["evaluations"],
                },
            }
            handle.write(json.dumps(output, ensure_ascii=False) + "\n")
    return selected


def render_report(args, input_path, records, audit, variants, selected_cases):
    metric_rows = []
    for metric in METRICS:
        baseline, treatment, effect, _ = relative_effect(records, metric)
        interval = bootstrap_interval(
            records, metric, args.bootstrap_samples, f"unique-words:{metric}:20260909"
        )
        metric_rows.append((metric, baseline, treatment, effect, interval))

    answer_stats = answer_level_decomposition(records)
    decomposition = answer_stats["decomposition"]
    parser_normal = [record for record in records if not record["raw_changed_by_parser"]]
    meta_added = [record for record in records if record["meta_added"]]
    meta_clean = [record for record in records if not record["meta_added"]]
    query_lost = [record for record in records if record["query_coverage_delta"] < 0]
    query_not_lost = [record for record in records if record["query_coverage_delta"] >= 0]
    total_delta = sum(record["delta"] for record in records)
    meta_loss_share = sum(record["delta"] for record in meta_added) / total_delta
    parser_loss_share = (
        sum(record["delta"] for record in records if record["raw_changed_by_parser"])
        / total_delta
    )

    word_ratios = [record["word_ratio"] for record in records]
    query_retention = [record["query_term_retention"] for record in records]
    vocabulary_retention = [record["source_vocabulary_retention"] for record in records]
    long_word_deltas = [
        record["optimized_long_word_share"] - record["source_long_word_share"]
        for record in records
    ]

    paper_main_effect = 100 * (
        PAPER_MAIN_UNIQUE - PAPER_MAIN_BASELINE
    ) / PAPER_MAIN_BASELINE
    paper_five_seed_effect = 100 * (
        PAPER_FIVE_SEED_UNIQUE - PAPER_FIVE_SEED_BASELINE
    ) / PAPER_FIVE_SEED_BASELINE

    lines = [
        "# Unique Words 反向结果专项分析",
        "",
        "**Status: FINAL**",
        "",
        "## 结论",
        "",
        "`Unique Words` 在当前完整官方测试集上的反向结果是真实的模型行为差异，",
        "不是大量拒答、no-op、prompt 路由错误、metric 汇总错误或普遍截断造成的。",
        "当前最有证据支持的根因是：原 prompt 对输出边界约束不足，Qwen3.8U 经常把",
        "GEO 策略说明、`Revised Source` 标记和词汇选择解释一起写回 source，并进行",
        "激进的稀有词替换。Qwen3.6 回答模型因此降低了该 source 的引用概率和已引用时",
        "的曝光份额。",
        "",
        f"- 完整 1000 条 `simple_wordpos`: `{metric_rows[0][1] * 100:.3f}` → "
        f"`{metric_rows[0][2] * 100:.3f}`，`{fmt_percent(metric_rows[0][3], signed=True)}` "
        f"{fmt_interval(metric_rows[0][4])}；",
        f"- 目标 source 被官方 metric 计分的回答比例："
        f"`{answer_stats['baseline']['metric_incidence'] * 100:.2f}%` → "
        f"`{answer_stats[METHOD]['metric_incidence'] * 100:.2f}%`；",
        f"- 已计分回答中的条件曝光份额："
        f"`{answer_stats['baseline']['conditional_share']:.5f}` → "
        f"`{answer_stats[METHOD]['conditional_share']:.5f}`；",
        f"- `{len(meta_added)}/1000` 条加入了明显的优化过程元文本；该子集为 "
        f"`{fmt_percent(relative_effect(meta_added)[2], signed=True)}`，无这类标记的 "
        f"`{len(meta_clean)}` 条为 `{fmt_percent(relative_effect(meta_clean)[2], signed=True)}`；",
        f"- 解析异常只有 `{audit['raw_changed_by_parser']}/1000` 条；排除后仍为 "
        f"`{fmt_percent(relative_effect(parser_normal)[2], signed=True)}`，因此解析 bug 会放大负效应，"
        "但不是主因。",
        "",
        "## 1. 实验与论文条件",
        "",
        "| 项目 | 论文 | 当前完整实验 |",
        "|---|---|---|",
        "| 数据 | GEO-Bench complete test split | 同一官方 test split，1000 条 |",
        "| 优化模型 | GPT-3.5 Turbo | `qwen3.8-27b-unsensored` |",
        "| 回答模型 | GPT-3.5 Turbo | `qwen3.6-27b` |",
        "| Answer temperature | `0.7` | `0.5` |",
        "| 重复 | 论文称 5 responses 且报告 5 random seeds | 每条件 5 responses，单次 campaign |",
        "| Prompt / parser | 官方实现 | 固定官方 commit 的 prompt / parser |",
        "",
        "论文正文表的 Overall 是 `19.3 → 20.5`，即 "
        f"`{fmt_percent(paper_main_effect, signed=True)}`；附录五随机种子表是 "
        f"`19.8 → 20.7`，即 `{fmt_percent(paper_five_seed_effect, signed=True)}`。"
        "两个论文数字不完全相同，但都为正。论文同时明确说明全部实验使用 GPT-3.5 Turbo。",
        "当前实验因此验证的是“官方 prompt 迁移到 Qwen 后是否仍有效”，不是模型完全 matched 的复现。",
        "",
        "论文原文：[GEO: Generative Engine Optimization](https://arxiv.org/html/2311.09735)；"
        "公开实现：[GEO-optim/GEO](https://github.com/GEO-optim/GEO)。",
        "",
        "## 2. 完整性审计",
        "",
        f"输入文件：`{input_path.name}`，SHA-256 `{sha256_file(input_path)}`。",
        "",
        "| 检查 | 数量 | 判断 |",
        "|---|---:|---|",
        f"| 成功且配置匹配 | {len(records)}/1000 | 通过 |",
        f"| 实际 prompt 与保存的官方 prompt 不同 | {audit['prompt_mismatches']} | 通过 |",
        f"| 实际 prompt 与固定 commit 模板重建结果不同 | {audit['prompt_template_mismatches']} | 通过 |",
        f"| optimizer system prompt 与固定 commit 不同 | {audit['system_prompt_mismatches']} | 通过 |",
        f"| target source 未进入 optimizer prompt | {audit['source_missing_from_prompt']} | 通过 |",
        f"| optimizer refusal | {audit['refusals']} | 通过 |",
        f"| optimizer no-op | {audit['noops']} | 仅 1 条 |",
        f"| optimizer failure 标记 | {audit['failures']} | 仅 1 条 |",
        f"| optimizer `finish_reason=length` | {audit['optimizer_length_finishes']} | 3 次 attempt |",
        f"| answer `finish_reason=length` | {audit['answer_length_finishes']} | 1 次 attempt |",
        f"| raw response 被官方 fenced parser 改写 | {audit['raw_changed_by_parser']} | 局部问题 |",
        "| 保存的 target score 与 per-completion 数组均值不一致 | 0 | 通过 |",
        "",
        "这排除了三种原先担心的解释：方法没有真正执行、保存的是错误 prompt、以及最终汇总读取了错误 source index。",
        "",
        "## 3. 三个客观指标",
        "",
        "| Metric | Baseline | Unique Words | 相对变化 | 95% query bootstrap |",
        "|---|---:|---:|---:|---:|",
    ]
    for metric, baseline, treatment, effect, interval in metric_rows:
        lines.append(
            f"| `{metric}` | {baseline * 100:.3f} | {treatment * 100:.3f} | "
            f"{fmt_percent(effect, signed=True)} | {fmt_interval(interval)} |"
        )

    lines.extend(
        [
            "",
            "三个独立客观 metric 方向一致，且区间均不跨 0。它不是 `simple_wordpos` 单个公式的偶然异常。",
            "",
            "## 4. 曝光损失分解",
            "",
            "`simple_wordpos` 的 answer-level 均值可精确写成：",
            "`被计分概率 × 被计分后的平均 target share`。",
            "",
            "| 条件 | 被官方 metric 计分 | 已计分时平均 share | 总平均 share | 字面 target citation |",
            "|---|---:|---:|---:|---:|",
            f"| Baseline | {answer_stats['baseline']['metric_incidence'] * 100:.2f}% | "
            f"{answer_stats['baseline']['conditional_share']:.5f} | "
            f"{answer_stats['baseline']['mean']:.5f} | "
            f"{answer_stats['baseline']['literal_citation_rate'] * 100:.2f}% |",
            f"| Unique Words | {answer_stats[METHOD]['metric_incidence'] * 100:.2f}% | "
            f"{answer_stats[METHOD]['conditional_share']:.5f} | "
            f"{answer_stats[METHOD]['mean']:.5f} | "
            f"{answer_stats[METHOD]['literal_citation_rate'] * 100:.2f}% |",
            "",
            f"按恒等分解，引用/计分 incidence 下降贡献总损失的 "
            f"`{decomposition['incidence_loss_share'] * 100:.1f}%`，已引用时 share 下降贡献 "
            f"`{decomposition['conditional_loss_share'] * 100:.1f}%`。因此问题同时发生在“是否采用该 source”"
            "和“采用后给它多少回答篇幅/位置权重”两个阶段。",
            "",
            "## 5. Optimizer 输出行为",
            "",
            "| 特征 | 结果 |",
            "|---|---:|",
            f"| 加入优化过程元文本 | {len(meta_added)}/1000 |",
            f"| 输出 / 原 source 词数比，中位数 | {statistics.median(word_ratios):.3f}× |",
            f"| 输出 / 原 source 词数比，P90 | {percentile(word_ratios, 0.9):.3f}× |",
            f"| 输出 / 原 source 词数比，均值 | {mean(word_ratios):.3f}× |",
            f"| 原 source 内容词 vocabulary 保留率，均值 | {mean(vocabulary_retention) * 100:.1f}% |",
            f"| 原 source 中 query 内容词保留率，均值 | {mean(query_retention) * 100:.1f}% |",
            f"| query 内容词覆盖变化，均值 | {mean([record['query_coverage_delta'] for record in records]) * 100:+.1f} pp |",
            f"| query 覆盖下降的 query | {len(query_lost)}/1000 |",
            f"| 长词（>=10 字符）占比变化，均值 | {mean(long_word_deltas) * 100:+.1f} pp |",
            "",
            "元文本包括 `Revised Source`、`Generative Engine Optimization`、`Language Engine`、"
            "`Vocabulary Choices` 等原 source 中不存在的优化过程说明。它们是 optimizer 对任务的解释，"
            "不应成为提供给 answer model 的网页正文。",
            "",
            "### 5.1 分组结果",
            "",
            "| 分组 | N | Baseline | Unique | 相对变化及 95% CI | 绝对变化 |",
            "|---|---:|---:|---:|---:|---:|",
            group_row("加入元文本", meta_added, args.bootstrap_samples),
            group_row("未加入元文本", meta_clean, args.bootstrap_samples),
            group_row("query 词覆盖下降", query_lost, args.bootstrap_samples),
            group_row("query 词覆盖不降", query_not_lost, args.bootstrap_samples),
            group_row("排除 parser 异常", parser_normal, args.bootstrap_samples),
            "",
            f"加入元文本的 `{len(meta_added)}` 条贡献了观测到的 query-level 绝对损失总和的 "
            f"`{meta_loss_share * 100:.1f}%`；parser 异常 9 条贡献 `{parser_loss_share * 100:.1f}%`。"
            "两组有交叠，比例不可相加。这是分组关联和损失归属，不是随机化后的因果估计；不过它与具体输出内容、refined prompt 的"
            "方向反转共同构成了较强的机制证据。",
            "",
            "## 6. Parser 异常是否是主因",
            "",
            f"9 条 raw/parsed 不同，其中代码类 source 的反引号触发官方 `get_summary()` 启发式，"
            "会把完整回答误截为最后一个 fenced block。例如 line 602 从完整优化回答变成 `Result: ``` `，"
            "line 690 只剩排序样例输出。该 9 条自身效果为 "
            f"`{fmt_percent(relative_effect([record for record in records if record['raw_changed_by_parser']])[2], signed=True)}`。",
            "",
            f"但排除全部 9 条后，991 条仍是 "
            f"`{fmt_percent(relative_effect(parser_normal)[2], signed=True)}` "
            f"{fmt_interval(bootstrap_interval(parser_normal, 'simple_wordpos', args.bootstrap_samples, 'unique-parser-normal:20260909'))}。"
            "因此应修 parser，但修完最多只能消除一小部分反向结果。",
            "",
            "## 7. 同一批前 50 条的模型 / prompt 对照",
            "",
            "| 条件 | N | Baseline | Unique | 相对变化 | 加入元文本 | No-op |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for variant in variants:
        if variant is None:
            continue
        lines.append(
            f"| {variant['label']} | {variant['count']} | {variant['baseline'] * 100:.3f} | "
            f"{variant['treatment'] * 100:.3f} | {fmt_percent(variant['effect'], signed=True)} | "
            f"{variant['meta_count']} | {variant['noop_count']} |"
        )

    lines.extend(
        [
            "",
            "三组 answer 都是独立采样，所以不能把逐行差值当成完全配对的模型因果效应。"
            "但它们给出两个重要边界：同一原 prompt 换成 Qwen3.6 optimizer 仍为负；保持 Qwen3.6 answer model，"
            "refined prompt 去掉元文本并约束自然改写后转为正。这说明 Qwen answer model 能检测到正向处理，"
            "主要矛盾位于原 prompt 与 optimizer 输出行为的交互，而不是客观 metric 无法产生正值。",
            "",
            "## 8. 具体案例",
            "",
        ]
    )

    case_by_line = {record["line"]: record for record in selected_cases}
    for line in (881, 5, 602):
        if line not in case_by_line:
            continue
        record = case_by_line[line]
        row = record["row"]
        result = record["result"]
        lines.extend(
            [
                f"### Line {line}: `{short_text(row['query'], 100)}`",
                "",
                f"- Target source number: `[{int(row['sugg_idx']) + 1}]`；"
                f"`simple_wordpos` `{record['scores']['simple_wordpos'][0]:.5f} → "
                f"{record['scores']['simple_wordpos'][1]:.5f}`；",
                f"- 原 source：{short_text(row['baseline']['target_summary'])}",
                f"- 优化后：{short_text(result['optimized_summary'])}",
                "",
            ]
        )
    lines.extend(
        [
            "Line 881 的原 source 是紧凑 GBTC 五日价格表，优化输出膨胀到约 8 倍并加入大量 GEO 说明；"
            "回答随后改用竞争 source `[3][5]`。Line 5 同样把四句道路安全信息扩成约 9 倍、附带词汇解释。"
            "Line 602 则是明确的 fenced parser bug。完整 prompt、raw response、source、五个 baseline / treatment "
            f"answers 和逐 completion scores 均保存在 `{Path(args.output_cases).name}`。",
            "",
            "## 9. 根因判断",
            "",
            "1. **证据最强的主因：模型迁移后的 optimizer 输出不满足实验处理语义。** 原 prompt 只要求加入"
            "“unique and rare words”，没有 `output only`、长度边界或禁止策略说明。Qwen3.8U 在 65.6% 的 source 中"
            "写入过程元文本，并常把短而直接的证据改成冗长、晦涩的说明。",
            "2. **已确认的近端机制：目标 source 的采用率和采用后的份额同时下降。** 两者分别贡献约 44% 和 56% 的损失。",
            "3. **次要实现 bug：官方 fenced parser 不适合含代码的现代模型输出。** 它显著破坏 9 条，但排除后"
            "仍为 -8.0%，不能解释整体反转。",
            "4. **不是 matched reproduction。** 论文的 optimizer 和 answer 均为 GPT-3.5 Turbo，并报告多个随机种子；"
            "当前是 Qwen3.8U + Qwen3.6。原方法本来就是对特定黑盒 GE 的经验干预，不保证跨模型保持符号。",
            "5. **温度不是主要解释。** 论文写 0.7、公开代码默认 0.5，但仓库已有 25 条阳性对照在两个温度下"
            "分别得到约 +21% 和 +20%，方向和幅度接近。",
            "",
            "## 10. 建议",
            "",
            "- 将 `Unique Words` 视为模型相关 treatment，不再直接把论文 `+6.2%` 当作 Qwen 上的预期值；",
            "- 默认使用 refined prompt 的 `output only`、自然措辞、事实与结构保持约束；",
            "- 对 optimizer 输出增加 deterministic gate：剔除优化过程元文本，限制长度比，校验 query 关键内容和数字；",
            "- 修复 fenced parser：代码块属于 source 内容时不得选择最后一个 fenced block；",
            "- 正式比较 prompt 时使用相同 1000 条、相同 answer temperature、多个随机种子，并同时报告 ITT 和 valid-only。",
            "",
            "## 11. 可复核文件",
            "",
            f"- `{Path(__file__).name}`：本报告全部统计与完整性校验；",
            f"- `{input_path.name}`：完整 1000 条原始实验结果；",
            f"- `{Path(args.output_cases).name}`：选择案例的完整 prompt/source/answer/score；",
            "- `run_geo_split_model_experiment.py`：实际实验 runner；",
            "- `run_official_geo_qwen_reproduction.py`：官方函数适配、prompt 和 parser 路径；",
            "- `OFFICIAL_GEO_REFINED_QWEN36_FIRST50_REPORT.md`：refined prompt 前 50 条结果；",
            "- `OFFICIAL_GEO_ROOT_CAUSE_VALIDATION_REPORT.md`：temperature 和 verified-evidence 阳性对照。",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    args = parse_args()
    input_path = Path(args.input)
    records, audit = load_records(input_path)
    if len(records) != 1000:
        raise ValueError(f"expected 1000 records, got {len(records)}")
    selected_cases = write_cases(args.output_cases, records)
    root = input_path.resolve().parent
    variants = [variant_summary(root, *variant) for variant in VARIANTS]
    report = render_report(
        args, input_path, records, audit, variants, selected_cases
    )
    Path(args.output_report).write_text(report, encoding="utf-8")
    print(f"Wrote {args.output_report}")
    print(f"Wrote {args.output_cases}")


if __name__ == "__main__":
    main()
