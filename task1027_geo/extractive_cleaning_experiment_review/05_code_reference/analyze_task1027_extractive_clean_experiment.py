#!/usr/bin/env python3
"""Analyze uniform extractive webpage cleaning + full 10-method GEO re-optimization vs uncleaned standard 10-source setup on the 16 representative queries."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_task1027_5sources_validation import REPRESENTATIVE_16_QIDS
from run_task1027_fast_iter32 import paired_bootstrap_ci

EXTCLEAN_DIR = ROOT / "experiments/task1027/validation_extractive_clean_all10_16q_v1"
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
        d_mean, lo, hi = paired_bootstrap_ci(t_arr - b_arr, n_boot=10000, seed=4027 + idx_m)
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

    clean_srcs = [json.loads(l) for l in (EXTCLEAN_DIR / "cleaned_160_sources_full.jsonl").open(encoding="utf-8") if l.strip()]
    s_clean = load_by_qgm(EXTCLEAN_DIR / "results.jsonl", qset)
    s10_leg = load_by_qgm(LEGACY_10SRC, qset)
    s10_nov = load_by_qgm(NOVEL_10SRC, qset)

    # Summarize cleaning statistics across targets vs non-targets and length buckets!
    targ_rows = [r for r in clean_srcs if r["is_target_A"] or r["is_target_B"]]
    nontarg_rows = [r for r in clean_srcs if not (r["is_target_A"] or r["is_target_B"])]

    clean_summary = {
        "total_sources": len(clean_srcs),
        "all_160": {
            "orig_chars": sum(r["orig_char_count"] for r in clean_srcs),
            "cleaned_chars": sum(r["cleaned_char_count"] for r in clean_srcs),
            "reduction_pct": round((sum(r["orig_char_count"] for r in clean_srcs) - sum(r["cleaned_char_count"] for r in clean_srcs)) / sum(r["orig_char_count"] for r in clean_srcs) * 100, 2),
            "mean_source_del_pct": round(float(np.mean([r["deletion_pct"] for r in clean_srcs])), 2),
            "sources_modified": sum(1 for r in clean_srcs if r["deleted_char_count"] > 0),
            "max_cleaned_len": max(r["cleaned_char_count"] for r in clean_srcs),
        },
        "targets_32": {
            "orig_chars": sum(r["orig_char_count"] for r in targ_rows),
            "cleaned_chars": sum(r["cleaned_char_count"] for r in targ_rows),
            "reduction_pct": round((sum(r["orig_char_count"] for r in targ_rows) - sum(r["cleaned_char_count"] for r in targ_rows)) / sum(r["orig_char_count"] for r in targ_rows) * 100, 2),
            "mean_source_del_pct": round(float(np.mean([r["deletion_pct"] for r in targ_rows])), 2),
        },
        "non_targets_128": {
            "orig_chars": sum(r["orig_char_count"] for r in nontarg_rows),
            "cleaned_chars": sum(r["cleaned_char_count"] for r in nontarg_rows),
            "reduction_pct": round((sum(r["orig_char_count"] for r in nontarg_rows) - sum(r["cleaned_char_count"] for r in nontarg_rows)) / sum(r["orig_char_count"] for r in nontarg_rows) * 100, 2),
            "mean_source_del_pct": round(float(np.mean([r["deletion_pct"] for r in nontarg_rows])), 2),
        },
    }

    summary = {"n_queries": len(qids), "cleaning_audit": clean_summary, "groups": {}}
    csv_rows = []

    for grp in ("A", "B"):
        grp_out = {}
        for m_code, m_label, cohort in METHODS:
            s_std = s10_nov if cohort == "novel" else s10_leg
            st_std = compute_method_stats(s_std, qids, grp, m_code)
            st_cln = compute_method_stats(s_clean, qids, grp, m_code)
            grp_out[m_code] = {
                "label": m_label,
                "cohort": cohort,
                "standard_uncleaned": st_std,
                "uniform_extractive_cleaned": st_cln,
            }
            for cond_k, cond_lbl, st in [
                ("standard_uncleaned", "原设（未额外清洗 10 条 Source）", st_std),
                ("uniform_extractive_cleaned", "公平块级抽取清洗全部10源 + 重跑GEO优化", st_cln),
            ]:
                rc = {
                    "group": grp,
                    "condition": cond_k,
                    "condition_label": cond_lbl,
                    "method": m_code,
                    "method_label": m_label,
                    "cohort": cohort,
                }
                for mk, _ in METRICS:
                    v = st[mk]
                    rc[f"{mk}_base"] = v["base"]
                    rc[f"{mk}_opt"] = v["opt"]
                    rc[f"{mk}_delta_pp"] = v["delta_pp"]
                    rc[f"{mk}_ci95"] = f"[{v['ci_lo']:+.2f}, {v['ci_hi']:+.2f}]"
                    rc[f"{mk}_rel_pct"] = v["rel_pct"]
                    rc[f"{mk}_sig"] = v["sig"]
                csv_rows.append(rc)
        summary["groups"][grp] = grp_out

    (EXTCLEAN_DIR / "comparison_extractive_clean_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (EXTCLEAN_DIR / "comparison_extractive_clean_summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    print("=== CLEANING AUDIT ===")
    print(json.dumps(clean_summary, ensure_ascii=False, indent=2))
    print("\n=== GEO RESULTS: STANDARD UNCLEANED vs UNIFORM EXTRACTIVE CLEANED + RE-OPTIMIZED (N=16) ===")
    for grp in ("A", "B"):
        print(f"\n--- GROUP {grp} ---")
        for m_code, _, _ in METHODS:
            g = summary["groups"][grp][m_code]
            p0 = g["standard_uncleaned"]["3_pawc_pct"]
            p1 = g["uniform_extractive_cleaned"]["3_pawc_pct"]
            j0 = g["standard_uncleaned"]["5_same_sentence_joint_pct"]
            j1 = g["uniform_extractive_cleaned"]["5_same_sentence_joint_pct"]
            print(
                f"  {m_code:28s} | PAWC Uncleaned:{p0['base']:5.2f}->{p0['opt']:5.2f}({p0['delta_pp']:+5.2f}pp/{p0['rel_pct']:+5.1f}%[{p0['sig']:2s}]) "
                f"vs ExtractiveClean:{p1['base']:5.2f}->{p1['opt']:5.2f}({p1['delta_pp']:+5.2f}pp/{p1['rel_pct']:+5.1f}%[{p1['sig']:2s}]) "
                f"| JointCit Uncleaned:{j0['delta_pp']:+5.2f}[{j0['sig']:2s}] vs ExtractiveClean:{j1['delta_pp']:+5.2f}[{j1['sig']:2s}]"
            )


if __name__ == "__main__":
    main()
