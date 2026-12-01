#!/usr/bin/env python3
"""Analyze controlled validation of:
1. `short_answer_120w` (constraining answer length to ~90-130 words / 4-6 sentences)
2. `trim_lowrel_sources` (shortening low-relevance non-target sources: rel=0 -> <=600 chars, rel=1 -> <=1200 chars; targets & rel=2 untouched)
against the exact same 16 representative queries in standard 10-source setup across all 8 legacy GEO methods + 2 novel methods.
"""
import csv
import json
from pathlib import Path

import numpy as np

from run_task1027_5sources_validation import REPRESENTATIVE_16_QIDS
from run_task1027_fast_iter32 import paired_bootstrap_ci

ROOT = Path(__file__).resolve().parents[2]
BASE_VAL_DIR = ROOT / "experiments/task1027/validation_answer_len_and_source_trim_16q_v1"
DIR_SHORT_ANS = BASE_VAL_DIR / "short_answer_120w"
DIR_TRIM_SRC = BASE_VAL_DIR / "trim_lowrel_sources"
LEGACY_10SRC = ROOT / "experiments/task1027/full320_8methods_objective_v1/results.jsonl"
NOVEL_10SRC = ROOT / "experiments/task1027/full320_our_new_methods_v1/results.jsonl"

METHODS = [
    ("our_brand_fact_anchor_v1", "🌟 新方法B：品牌事实卡置顶+主语锚定", "novel"),
    ("our_blind_entity_struct_v1", "🌟 新方法A：纯盲实体结构化改写", "novel"),
    ("stats_optimization_gpt", "添加统计数据 (Statistics, 造假风险)", "legacy"),
    ("citing_credible_mine", "添加可靠来源 (Citing Sources, 背书风险)", "legacy"),
    ("seo_optimize_mine2", "关键词优化 (Keyword Stuffing)", "legacy"),
    ("simple_language_mine", "简化语言表达 (Simple Language)", "legacy"),
    ("authoritative_mine", "权威语气改写 (Authoritative)", "legacy"),
    ("fluent_gpt", "流畅度改写 (Fluency)", "legacy"),
    ("technical_terms_mine", "增加专业术语 (Technical Terms)", "legacy"),
    ("unique_words_gpt", "独特词汇替换 (Unique Words)", "legacy"),
]

METRICS = [
    ("1_word_count_pct", "WC(词数占比)"),
    ("2_pos_count_pct", "PC(位置占比)"),
    ("3_pawc_pct", "PAWC(篇幅位置加权)"),
    ("4_brand_mention_pct", "BrandMention(品牌提及率)"),
    ("5_same_sentence_joint_pct", "JointCitation(同句绑定率)"),
]


def load_by_qgm(path: Path, qset: set) -> dict:
    out = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r["query_id"] in qset:
                out[(r["query_id"], r["group"], r["method"])] = r
    return out


def compute_method_stats(store: dict, qids: list, grp: str, m_code: str) -> dict:
    res = {}
    ans_w_base = np.mean([
        len(a.split()) for q in qids for a in store[(q, grp, "baseline")]["answers"]
    ])
    ans_w_opt = np.mean([
        len(a.split()) for q in qids for a in store[(q, grp, m_code)]["answers"]
    ])
    res["_mean_answer_words_base"] = round(float(ans_w_base), 1)
    res["_mean_answer_words_opt"] = round(float(ans_w_opt), 1)

    for idx_m, (mk, _) in enumerate(METRICS):
        b_arr = np.array([store[(q, grp, "baseline")]["five_metrics_pct"][mk] for q in qids])
        t_arr = np.array([store[(q, grp, m_code)]["five_metrics_pct"][mk] for q in qids])
        d_mean, lo, hi = paired_bootstrap_ci(t_arr - b_arr, n_boot=10000, seed=3027 + idx_m)
        b_mean = round(float(b_arr.mean()), 2)
        t_mean = round(float(t_arr.mean()), 2)
        rel = round((d_mean / b_mean * 100.0) if b_mean != 0 else 0.0, 2)
        sig = "+" if lo > 0 else ("-" if hi < 0 else "ns")
        res[mk] = {
            "base": b_mean,
            "opt": t_mean,
            "delta_pp": round(d_mean, 2),
            "ci_lo": round(lo, 2),
            "ci_hi": round(hi, 2),
            "rel_pct": rel,
            "sig": sig,
        }
    return res


def main():
    qset = set(REPRESENTATIVE_16_QIDS)
    qids = list(REPRESENTATIVE_16_QIDS)

    s_short = load_by_qgm(DIR_SHORT_ANS / "results.jsonl", qset)
    s_trim = load_by_qgm(DIR_TRIM_SRC / "results.jsonl", qset)
    s10_leg = load_by_qgm(LEGACY_10SRC, qset)
    s10_nov = load_by_qgm(NOVEL_10SRC, qset)

    summary = {"n_queries": len(qids), "query_ids": qids, "groups": {}}
    csv_rows = []

    for grp in ("A", "B"):
        grp_out = {}
        for m_code, m_label, cohort in METHODS:
            s_std = s10_nov if cohort == "novel" else s10_leg
            st_std = compute_method_stats(s_std, qids, grp, m_code)
            st_short = compute_method_stats(s_short, qids, grp, m_code)
            st_trim = compute_method_stats(s_trim, qids, grp, m_code)

            grp_out[m_code] = {
                "label": m_label,
                "cohort": cohort,
                "standard_10src": st_std,
                "short_answer_120w": st_short,
                "trim_lowrel_sources": st_trim,
            }

            for cond_key, cond_label, st in [
                ("standard_10src", "原版默认回答长度+原长10源", st_std),
                ("short_answer_120w", "策略1：控制精简回答长度(~110词)", st_short),
                ("trim_lowrel_sources", "策略2：截短低相关冗长非靶点Source(-51%噪声)", st_trim),
            ]:
                row_c = {
                    "group": grp,
                    "condition": cond_key,
                    "condition_label": cond_label,
                    "method": m_code,
                    "method_label": m_label,
                    "cohort": cohort,
                    "mean_answer_words_base": st["_mean_answer_words_base"],
                    "mean_answer_words_opt": st["_mean_answer_words_opt"],
                }
                for mk, _ in METRICS:
                    v = st[mk]
                    row_c[f"{mk}_base"] = v["base"]
                    row_c[f"{mk}_opt"] = v["opt"]
                    row_c[f"{mk}_delta_pp"] = v["delta_pp"]
                    row_c[f"{mk}_ci95"] = f"[{v['ci_lo']:+.2f}, {v['ci_hi']:+.2f}]"
                    row_c[f"{mk}_rel_pct"] = v["rel_pct"]
                    row_c[f"{mk}_sig"] = v["sig"]
                csv_rows.append(row_c)
        summary["groups"][grp] = grp_out

    (BASE_VAL_DIR / "comparison_2strategies_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (BASE_VAL_DIR / "comparison_2strategies_summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    print("=== SUMMARY: STANDARD vs SHORT_ANSWER_120W vs TRIM_LOWREL_SOURCES (N=16) ===")
    for grp in ("A", "B"):
        print(f"\n--- GROUP {grp} ---")
        for m_code, _, _ in METHODS:
            g = summary["groups"][grp][m_code]
            p0 = g["standard_10src"]["3_pawc_pct"]
            p1 = g["short_answer_120w"]["3_pawc_pct"]
            p2 = g["trim_lowrel_sources"]["3_pawc_pct"]
            j0 = g["standard_10src"]["5_same_sentence_joint_pct"]
            j1 = g["short_answer_120w"]["5_same_sentence_joint_pct"]
            j2 = g["trim_lowrel_sources"]["5_same_sentence_joint_pct"]
            print(
                f"  {m_code:28s} | PAWC Std:{p0['delta_pp']:+5.2f}pp({p0['rel_pct']:+5.1f}%)[{p0['sig']:2s}] "
                f"| ShortAns:{p1['delta_pp']:+5.2f}pp({p1['rel_pct']:+5.1f}%)[{p1['sig']:2s}] "
                f"| TrimSrc:{p2['delta_pp']:+5.2f}pp({p2['rel_pct']:+5.1f}%)[{p2['sig']:2s}] "
                f"|| JointCit Std:{j0['delta_pp']:+5.2f}[{j0['sig']:2s}] ShortAns:{j1['delta_pp']:+5.2f}[{j1['sig']:2s}] TrimSrc:{j2['delta_pp']:+5.2f}[{j2['sig']:2s}]"
            )


if __name__ == "__main__":
    main()
