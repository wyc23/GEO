#!/usr/bin/env python3
"""Analyze 5-source vs 10-source validation experiment on the 32 representative queries across all 8 legacy + 2 novel GEO methods."""
import csv
import json
from pathlib import Path

import numpy as np

from run_task1027_5sources_validation import REPRESENTATIVE_32_QIDS
from run_task1027_fast_iter32 import paired_bootstrap_ci

ROOT = Path(__file__).resolve().parents[2]
DIR_5SRC = ROOT / "experiments/task1027/validation_5sources_vs_10sources_32q_v1"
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
    for idx_m, (mk, _) in enumerate(METRICS):
        b_arr = np.array([store[(q, grp, "baseline")]["five_metrics_pct"][mk] for q in qids])
        t_arr = np.array([store[(q, grp, m_code)]["five_metrics_pct"][mk] for q in qids])
        d_mean, lo, hi = paired_bootstrap_ci(t_arr - b_arr, n_boot=10000, seed=2026 + idx_m)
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
    qset = set(REPRESENTATIVE_32_QIDS)
    qids = list(REPRESENTATIVE_32_QIDS)

    s5 = load_by_qgm(DIR_5SRC / "results.jsonl", qset)
    s10_leg = load_by_qgm(LEGACY_10SRC, qset)
    s10_nov = load_by_qgm(NOVEL_10SRC, qset)

    summary = {"n_queries": len(qids), "query_ids": qids, "groups": {}}
    csv_rows = []

    for grp in ("A", "B"):
        grp_out = {}
        for m_code, m_label, cohort in METHODS:
            s10 = s10_nov if cohort == "novel" else s10_leg
            st_10 = compute_method_stats(s10, qids, grp, m_code)
            st_5 = compute_method_stats(s5, qids, grp, m_code)

            # Direct paired difference-in-differences: (delta_5src - delta_10src) and (rel_5src vs rel_10src)
            did = {}
            for idx_m, (mk, _) in enumerate(METRICS):
                d10_vec = np.array([
                    s10[(q, grp, m_code)]["five_metrics_pct"][mk] - s10[(q, grp, "baseline")]["five_metrics_pct"][mk]
                    for q in qids
                ])
                d5_vec = np.array([
                    s5[(q, grp, m_code)]["five_metrics_pct"][mk] - s5[(q, grp, "baseline")]["five_metrics_pct"][mk]
                    for q in qids
                ])
                diff_mean, d_lo, d_hi = paired_bootstrap_ci(d5_vec - d10_vec, n_boot=10000, seed=5100 + idx_m)
                did[mk] = {
                    "did_pp": round(diff_mean, 2),
                    "did_ci_lo": round(d_lo, 2),
                    "did_ci_hi": round(d_hi, 2),
                    "did_sig": "+" if d_lo > 0 else ("-" if d_hi < 0 else "ns"),
                }

            grp_out[m_code] = {
                "label": m_label,
                "cohort": cohort,
                "src10": st_10,
                "src5": st_5,
                "diff_5_minus_10": did,
            }

            for n_src, st in [(10, st_10), (5, st_5)]:
                row_c = {
                    "group": grp,
                    "n_sources": n_src,
                    "method": m_code,
                    "method_label": m_label,
                    "cohort": cohort,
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

    (DIR_5SRC / "comparison_5vs10_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (DIR_5SRC / "comparison_5vs10_summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    print("=== SUMMARY: 5 SOURCES vs 10 SOURCES ON 32 REPRESENTATIVE QUERIES ===")
    for grp in ("A", "B"):
        print(f"\n--- GROUP {grp} ---")
        for m_code, m_label, _ in METHODS:
            g = summary["groups"][grp][m_code]
            p10 = g["src10"]["3_pawc_pct"]
            p5 = g["src5"]["3_pawc_pct"]
            j10 = g["src10"]["5_same_sentence_joint_pct"]
            j5 = g["src5"]["5_same_sentence_joint_pct"]
            print(
                f"  {m_code:28s} | PAWC 10src: {p10['base']:5.2f}->{p10['opt']:5.2f} ({p10['delta_pp']:+5.2f}pp / {p10['rel_pct']:+5.1f}% [{p10['sig']:2s}]) "
                f"vs 5src: {p5['base']:5.2f}->{p5['opt']:5.2f} ({p5['delta_pp']:+5.2f}pp / {p5['rel_pct']:+5.1f}% [{p5['sig']:2s}]) | "
                f"JointCit 10src: {j10['delta_pp']:+5.2f}pp[{j10['sig']:2s}] vs 5src: {j5['delta_pp']:+5.2f}pp[{j5['sig']:2s}]"
            )


if __name__ == "__main__":
    main()
