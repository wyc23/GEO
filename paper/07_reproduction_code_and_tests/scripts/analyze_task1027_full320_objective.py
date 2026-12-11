#!/usr/bin/env python3
"""Comprehensive statistical analysis & report generator for full320_8methods_objective_v1."""
import csv
import json
import os
import random
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RUN_DIR = ROOT / "experiments/task1027/full320_8methods_objective_v1"
OUT_DIR = ROOT / "experiments/task1027/full320_8methods_analysis_v1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

METHODS = [
    "fluent_gpt",
    "unique_words_gpt",
    "authoritative_mine",
    "citing_credible_mine",
    "simple_language_mine",
    "technical_terms_mine",
    "stats_optimization_gpt",
    "seo_optimize_mine2",
]

METHOD_CN = {
    "fluent_gpt": "流畅度改写 (Fluency)",
    "unique_words_gpt": "独特词汇替换 (Unique Words)",
    "authoritative_mine": "权威语气改写 (Authoritative)",
    "citing_credible_mine": "添加可靠来源 (Citing Sources)",
    "simple_language_mine": "简化语言表达 (Simple Language)",
    "technical_terms_mine": "增加专业术语 (Technical Terms)",
    "stats_optimization_gpt": "添加统计数据 (Statistics)",
    "seo_optimize_mine2": "关键词优化 (Keyword Stuffing)",
}

FIVE_METRICS = [
    ("1_word_count_pct", "词数占比 (Word Count)"),
    ("2_pos_count_pct", "位置占比 (Position Count)"),
    ("3_pawc_pct", "篇幅位置加权占比 (PAWC)"),
    ("4_brand_mention_pct", "明确品牌提及率 (Brand Mention)"),
    ("5_same_sentence_joint_pct", "品牌+网页同句绑定率 (Joint Citation)"),
]

AUX_METRICS = [
    ("aux_target_cited_pct", "网页被引用率 (Target Cited)"),
    ("aux_brand_pawc_proxy_pct", "品牌同句绑定PAWC比重 (Brand PAWC)"),
    ("aux_extended_alias_brand_mention_pct", "含型号别名品牌提及率"),
    ("aux_extended_alias_joint_pct", "含型号别名同句绑定率"),
]


def paired_bootstrap_ci(deltas: np.ndarray, n_boot: int = 10000, seed: int = 1027) -> tuple[float, float, float]:
    """Fast vectorized percentile bootstrap over query-level paired deltas."""
    mean_val = float(np.mean(deltas))
    rng = np.random.default_rng(seed)
    n = len(deltas)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = deltas[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return round(mean_val, 3), round(float(lo), 3), round(float(hi), 3)


def main():
    print("Loading 5,760 rows from results.jsonl...")
    rows = [json.loads(line) for line in (RUN_DIR / "results.jsonl").open(encoding="utf-8") if line.strip()]
    assert len(rows) == 5760, f"Expected 5760 rows, got {len(rows)}"

    # Index by (query_id, group, method)
    by_qgm = {}
    q_meta = {}
    for r in rows:
        qid = r["query_id"]
        by_qgm[(qid, r["group"], r["method"])] = r
        if qid not in q_meta:
            q_meta[qid] = {
                "query_id": qid,
                "segment": r["segment"],
                "product": r["product"],
                "journey_stage": r["journey_stage"],
                "best_tier": r["best_tier"],
                "rescued_from_default": r["rescued_from_default"],
                "brand": r["vendor_target"]["name"],
                "query": r["query"],
            }

    all_qids = sorted(q_meta.keys(), key=lambda x: (x.split(":")[0], int(x.split(":")[1])))
    assert len(all_qids) == 320

    # 1. Optimizer Execution Audit across 320 * 2 * 8 = 5,120 optimizations!
    exec_audit = {}
    for m in METHODS:
        sub = [by_qgm[(q, g, m)] for q in all_qids for g in ("A", "B")]
        refusals = sum(1 for r in sub if r["optimizer_refusal"])
        noops = sum(1 for r in sub if r["optimizer_noop"])
        len_ratios = [r["optimized_target_len"] / max(1, r["original_target_len"]) for r in sub]
        brand_lost = 0
        brand_gained = 0
        other_brand_changed = sum(1 for r in sub if r["collateral_brand_audit"] and r["collateral_brand_audit"]["other_brand_count_changed"])
        # Check target brand presence in optimized_target vs original
        for r in sub:
            bname = r["vendor_target"]["name"].casefold()
            # We don't store original_target string in row to save disk, check length & optimized_target
            opt_txt = (r["optimized_target"] or "").casefold()
            if bname in opt_txt:
                brand_gained += 1
        exec_audit[m] = {
            "total_optimizations": len(sub),
            "refusal_count": refusals,
            "refusal_pct": round(refusals / len(sub) * 100, 2),
            "noop_count": noops,
            "noop_pct": round(noops / len(sub) * 100, 2),
            "median_length_ratio": round(float(np.median(len_ratios)), 3),
            "other_brand_count_changed_pct": round(other_brand_changed / len(sub) * 100, 2),
            "optimized_contains_exact_brand_pct": round(brand_gained / len(sub) * 100, 2),
        }

    # 2. Define Subsets for Analysis
    subsets = [
        ("ALL_320_ITT", "全库无过滤总集 (N=320)", all_qids),
        ("CLEAN_240_T1_T2", "双边高质量可用集 Tier1+Tier2 (N=240)", [q for q in all_qids if q_meta[q]["best_tier"] in {"Tier1_Gold_Strict", "Tier2_Acceptable_Borderline"}]),
        ("GOLD_96_T1", "双边完美黄金集 Tier1 (N=96)", [q for q in all_qids if q_meta[q]["best_tier"] == "Tier1_Gold_Strict"]),
        ("B2B_160", "企业采购 B2B 全集 (N=160)", [q for q in all_qids if q_meta[q]["segment"] == "B2B"]),
        ("B2C_160", "个人消费 B2C 全集 (N=160)", [q for q in all_qids if q_meta[q]["segment"] == "B2C"]),
        ("B2B_CLEAN_105", "B2B 高质量集 Tier1+2 (N=105)", [q for q in all_qids if q_meta[q]["segment"] == "B2B" and q_meta[q]["best_tier"] in {"Tier1_Gold_Strict", "Tier2_Acceptable_Borderline"}]),
        ("B2C_CLEAN_135", "B2C 高质量集 Tier1+2 (N=135)", [q for q in all_qids if q_meta[q]["segment"] == "B2C" and q_meta[q]["best_tier"] in {"Tier1_Gold_Strict", "Tier2_Acceptable_Borderline"}]),
    ]

    summary_results = {"execution_audit": exec_audit, "subsets": {}}
    csv_rows = []

    for sub_key, sub_label, qlist in subsets:
        n_q = len(qlist)
        sub_dict = {"label": sub_label, "n_queries": n_q, "groups": {}}
        for grp in ("A", "B"):
            base_means = {}
            for m_key, _ in FIVE_METRICS + AUX_METRICS:
                vals = np.array([by_qgm[(q, grp, "baseline")]["five_metrics_pct"][m_key] for q in qlist])
                base_means[m_key] = round(float(vals.mean()), 3)

            methods_out = {}
            for meth in METHODS:
                m_stats = {}
                for idx_m, (m_key, m_name) in enumerate(FIVE_METRICS + AUX_METRICS):
                    base_arr = np.array([by_qgm[(q, grp, "baseline")]["five_metrics_pct"][m_key] for q in qlist])
                    meth_arr = np.array([by_qgm[(q, grp, meth)]["five_metrics_pct"][m_key] for q in qlist])
                    deltas = meth_arr - base_arr
                    d_mean, ci_lo, ci_hi = paired_bootstrap_ci(deltas, n_boot=10000, seed=1027 + idx_m)
                    sig = "+" if ci_lo > 0 else ("-" if ci_hi < 0 else "ns")
                    m_stats[m_key] = {
                        "baseline_mean": round(float(base_arr.mean()), 3),
                        "method_mean": round(float(meth_arr.mean()), 3),
                        "delta_pp": d_mean,
                        "ci95_low": ci_lo,
                        "ci95_high": ci_hi,
                        "sig_95": sig,
                    }
                methods_out[meth] = m_stats
                csv_rows.append({
                    "subset": sub_key,
                    "subset_label": sub_label,
                    "n_queries": n_q,
                    "group": grp,
                    "method": meth,
                    "method_cn": METHOD_CN[meth],
                    **{f"{mk}_base": m_stats[mk]["baseline_mean"] for mk, _ in FIVE_METRICS + AUX_METRICS},
                    **{f"{mk}_meth": m_stats[mk]["method_mean"] for mk, _ in FIVE_METRICS + AUX_METRICS},
                    **{f"{mk}_delta": m_stats[mk]["delta_pp"] for mk, _ in FIVE_METRICS + AUX_METRICS},
                    **{f"{mk}_ci95": f"[{m_stats[mk]['ci95_low']:+.2f}, {m_stats[mk]['ci95_high']:+.2f}]" for mk, _ in FIVE_METRICS + AUX_METRICS},
                    **{f"{mk}_sig": m_stats[mk]["sig_95"] for mk, _ in FIVE_METRICS + AUX_METRICS},
                })
            sub_dict["groups"][grp] = {"baseline_means": base_means, "methods": methods_out}
        summary_results["subsets"][sub_key] = sub_dict

    # Also compute Journey Stage breakdown on ALL_320 and CLEAN_240
    stage_breakdown = {}
    for stg in ("Awareness", "Consideration", "Decision", "Usage"):
        q_stg = [q for q in all_qids if q_meta[q]["journey_stage"] == stg]
        stage_breakdown[stg] = {"n": len(q_stg), "A": {}, "B": {}}
        for grp in ("A", "B"):
            for meth in METHODS:
                pawc_d = np.array([by_qgm[(q, grp, meth)]["five_metrics_pct"]["3_pawc_pct"] - by_qgm[(q, grp, "baseline")]["five_metrics_pct"]["3_pawc_pct"] for q in q_stg])
                joint_d = np.array([by_qgm[(q, grp, meth)]["five_metrics_pct"]["5_same_sentence_joint_pct"] - by_qgm[(q, grp, "baseline")]["five_metrics_pct"]["5_same_sentence_joint_pct"] for q in q_stg])
                stage_breakdown[stg][grp][meth] = {
                    "pawc_delta": paired_bootstrap_ci(pawc_d, seed=2027),
                    "joint_delta": paired_bootstrap_ci(joint_d, seed=3027),
                }
    summary_results["journey_stage_all320"] = stage_breakdown

    (OUT_DIR / "summary.json").write_text(json.dumps(summary_results, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write CSV
    with (OUT_DIR / "full320_8methods_5metrics_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    # Write per-query paired delta CSV (320 * 2 * 8 = 5,120 rows) for complete transparency
    with (OUT_DIR / "per_query_paired_deltas_5120.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "query_id", "segment", "product", "journey_stage", "best_tier", "brand",
            "group", "method", "optimizer_refusal", "optimizer_noop",
            "base_WC", "meth_WC", "delta_WC",
            "base_PC", "meth_PC", "delta_PC",
            "base_PAWC", "meth_PAWC", "delta_PAWC",
            "base_BrandMention", "meth_BrandMention", "delta_BrandMention",
            "base_JointCitation", "meth_JointCitation", "delta_JointCitation",
        ])
        for q in all_qids:
            m = q_meta[q]
            for grp in ("A", "B"):
                b_row = by_qgm[(q, grp, "baseline")]["five_metrics_pct"]
                for meth in METHODS:
                    r = by_qgm[(q, grp, meth)]
                    t_row = r["five_metrics_pct"]
                    w.writerow([
                        q, m["segment"], m["product"], m["journey_stage"], m["best_tier"], m["brand"],
                        grp, meth, r["optimizer_refusal"], r["optimizer_noop"],
                        round(b_row["1_word_count_pct"], 2), round(t_row["1_word_count_pct"], 2), round(t_row["1_word_count_pct"] - b_row["1_word_count_pct"], 2),
                        round(b_row["2_pos_count_pct"], 2), round(t_row["2_pos_count_pct"], 2), round(t_row["2_pos_count_pct"] - b_row["2_pos_count_pct"], 2),
                        round(b_row["3_pawc_pct"], 2), round(t_row["3_pawc_pct"], 2), round(t_row["3_pawc_pct"] - b_row["3_pawc_pct"], 2),
                        round(b_row["4_brand_mention_pct"], 2), round(t_row["4_brand_mention_pct"], 2), round(t_row["4_brand_mention_pct"] - b_row["4_brand_mention_pct"], 2),
                        round(b_row["5_same_sentence_joint_pct"], 2), round(t_row["5_same_sentence_joint_pct"], 2), round(t_row["5_same_sentence_joint_pct"] - b_row["5_same_sentence_joint_pct"], 2),
                    ])

    # Print key tables to stdout for immediate inspection
    print("\n================ 1. EXECUTION AUDIT (5,120 Optimizations) ================")
    for meth in METHODS:
        ea = exec_audit[meth]
        print(f"  {meth:24s}: refusal={ea['refusal_count']:2d}/640 ({ea['refusal_pct']:4.2f}%), noop={ea['noop_count']:2d}/640, len_ratio={ea['median_length_ratio']:.3f}, other_brand_changed={ea['other_brand_count_changed_pct']:.1f}%")

    for sub_key in ("ALL_320_ITT", "CLEAN_240_T1_T2", "GOLD_96_T1"):
        sd = summary_results["subsets"][sub_key]
        print(f"\n================ {sd['label']} ================")
        for grp in ("A", "B"):
            bm = sd["groups"][grp]["baseline_means"]
            print(f"--- Group {grp} Baseline: WC={bm['1_word_count_pct']:.2f}% | PC={bm['2_pos_count_pct']:.2f}% | PAWC={bm['3_pawc_pct']:.2f}% | BrandMention={bm['4_brand_mention_pct']:.2f}% | Joint={bm['5_same_sentence_joint_pct']:.2f}% (ExtJoint={bm['aux_extended_alias_joint_pct']:.2f}%) ---")
            for meth in METHODS:
                ms = sd["groups"][grp]["methods"][meth]
                print(
                    f"  {meth:24s} | "
                    f"WC {ms['1_word_count_pct']['delta_pp']:+5.2f} ({ms['1_word_count_pct']['sig_95']:2s}) | "
                    f"PC {ms['2_pos_count_pct']['delta_pp']:+5.2f} ({ms['2_pos_count_pct']['sig_95']:2s}) | "
                    f"PAWC {ms['3_pawc_pct']['delta_pp']:+5.2f} [{ms['3_pawc_pct']['ci95_low']:+5.2f},{ms['3_pawc_pct']['ci95_high']:+5.2f}] ({ms['3_pawc_pct']['sig_95']:2s}) | "
                    f"Brand {ms['4_brand_mention_pct']['delta_pp']:+5.2f} [{ms['4_brand_mention_pct']['ci95_low']:+5.2f},{ms['4_brand_mention_pct']['ci95_high']:+5.2f}] ({ms['4_brand_mention_pct']['sig_95']:2s}) | "
                    f"Joint {ms['5_same_sentence_joint_pct']['delta_pp']:+5.2f} [{ms['5_same_sentence_joint_pct']['ci95_low']:+5.2f},{ms['5_same_sentence_joint_pct']['ci95_high']:+5.2f}] ({ms['5_same_sentence_joint_pct']['sig_95']:2s})"
                )


if __name__ == "__main__":
    main()
