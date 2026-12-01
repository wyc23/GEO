#!/usr/bin/env python3
"""Unified 320-query statistical analysis comparing our 2 novel GEO methods against all 8 legacy GEO methods."""
import csv
import json
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NEW_DIR = ROOT / "experiments/task1027/full320_our_new_methods_v1"
OLD_DIR = ROOT / "experiments/task1027/full320_8methods_objective_v1"
OUT_DIR = ROOT / "experiments/task1027/full320_unified_10methods_analysis_v1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NEW_METHODS = [
    ("our_brand_fact_anchor_v1", "🌟 新方法B：品牌事实卡置顶+主语锚定 (Our Brand-Fact Anchor)"),
    ("our_blind_entity_struct_v1", "🌟 新方法A：纯盲实体结构化改写 (Our Blind Entity-Struct)"),
]

OLD_METHODS = [
    ("stats_optimization_gpt", "添加统计数据 (Statistics, 造假风险)"),
    ("citing_credible_mine", "添加可靠来源 (Citing Sources, 背书风险)"),
    ("seo_optimize_mine2", "关键词优化 (Keyword Stuffing)"),
    ("simple_language_mine", "简化语言表达 (Simple Language)"),
    ("authoritative_mine", "权威语气改写 (Authoritative)"),
    ("fluent_gpt", "流畅度改写 (Fluency)"),
    ("technical_terms_mine", "增加专业术语 (Technical Terms)"),
    ("unique_words_gpt", "独特词汇替换 (Unique Words)"),
]

FIVE_METRICS = [
    ("1_word_count_pct", "WC(词数占比)"),
    ("2_pos_count_pct", "PC(位置占比)"),
    ("3_pawc_pct", "PAWC(篇幅位置加权)"),
    ("4_brand_mention_pct", "BrandMention(品牌提及率)"),
    ("5_same_sentence_joint_pct", "JointCitation(同句绑定率)"),
]


def paired_bootstrap_ci(deltas: np.ndarray, n_boot: int = 10000, seed: int = 1027) -> tuple[float, float, float]:
    mean_val = float(np.mean(deltas))
    rng = np.random.default_rng(seed)
    n = len(deltas)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_means = deltas[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return round(mean_val, 3), round(float(lo), 3), round(float(hi), 3)


def main():
    new_rows = [json.loads(l) for l in (NEW_DIR / "results.jsonl").open(encoding="utf-8") if l.strip()]
    old_rows = [json.loads(l) for l in (OLD_DIR / "results.jsonl").open(encoding="utf-8") if l.strip()]
    assert len(new_rows) == 1920, f"Expected 1920 rows in new_rows, got {len(new_rows)}"
    assert len(old_rows) == 5760, f"Expected 5760 rows in old_rows, got {len(old_rows)}"

    records = {
        f"{seg.upper()}:{int(json.loads(l)['query_id'].split(':')[1])}": json.loads(l)
        for seg in ("b2b", "b2c")
        for l in (ROOT / f"task1027/geo_bench_like_{seg}.jsonl").open(encoding="utf-8")
        if l.strip()
    }

    new_by_qgm = {(r["query_id"], r["group"], r["method"]): r for r in new_rows}
    old_by_qgm = {(r["query_id"], r["group"], r["method"]): r for r in old_rows}

    q_meta = {}
    for r in new_rows:
        qid = r["query_id"]
        if qid not in q_meta:
            q_meta[qid] = {
                "query_id": qid,
                "segment": r["segment"],
                "product": r["product"],
                "journey_stage": r["journey_stage"],
                "best_tier": r["best_tier"],
                "brand": r["vendor_target"]["name"],
            }
    all_qids = sorted(q_meta.keys(), key=lambda x: (x.split(":")[0], int(x.split(":")[1])))
    assert len(all_qids) == 320

    # 1. Execution & Safety Audit on our 2 new methods across all 640 optimizations each!
    pct_pat = re.compile(r"\b\d+(?:\.\d+)?%")
    strict_meta = re.compile(r"^(here is|here's|below is|sure,|certainly|#+\s*revised source|\*\*revised source)", re.I)

    exec_audit_new = {}
    for m_code, _ in NEW_METHODS:
        sub = [new_by_qgm[(q, g, m_code)] for q in all_qids for g in ("A", "B")]
        refusals = sum(1 for r in sub if r["optimizer_refusal"])
        noops = sum(1 for r in sub if r["optimizer_noop"])
        len_ratios = [r["optimized_target_len"] / max(1, r["original_target_len"]) for r in sub]
        meta_cnt = sum(1 for r in sub if strict_meta.match((r["optimized_target"] or "").lstrip()))
        new_pct_cnt = 0
        orig_b = opt_b = 0
        for r in sub:
            orig_t = records[r["query_id"]]["sources"][r["target"]["source_index"]]["cleaned_text"]
            opt_t = r["optimized_target"] or ""
            if set(pct_pat.findall(opt_t)) - set(pct_pat.findall(orig_t)):
                new_pct_cnt += 1
            bname = r["vendor_target"]["name"]
            pb = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(bname) + r"(?![A-Za-z0-9_])", re.I)
            orig_b += len(pb.findall(orig_t))
            opt_b += len(pb.findall(opt_t))
        exec_audit_new[m_code] = {
            "total": len(sub),
            "refusals": refusals,
            "noops": noops,
            "median_len_ratio": round(float(np.median(len_ratios)), 3),
            "wrapper_chatter_cnt": meta_cnt,
            "new_pct_pages": new_pct_cnt,
            "new_pct_rate": round(new_pct_cnt / len(sub) * 100, 2),
            "orig_brand_occurrences": orig_b,
            "opt_brand_occurrences": opt_b,
            "brand_occurrences_change_pct": round((opt_b - orig_b) / max(1, orig_b) * 100, 1),
        }

    print("=== 1. EXECUTION AUDIT OF OUR 2 NOVEL METHODS (640 optimizations each) ===")
    for k, v in exec_audit_new.items():
        print(f"  {k:28s}: {v}")

    subsets = [
        ("ALL_320_ITT", "全库无过滤总集 (N=320)", all_qids),
        ("CLEAN_240_T1_T2", "双边高质量可用集 Tier1+Tier2 (N=240)", [q for q in all_qids if q_meta[q]["best_tier"] in {"Tier1_Gold_Strict", "Tier2_Acceptable_Borderline"}]),
        ("GOLD_96_T1", "双边完美黄金集 Tier1 (N=96)", [q for q in all_qids if q_meta[q]["best_tier"] == "Tier1_Gold_Strict"]),
        ("B2B_160", "企业采购 B2B 全集 (N=160)", [q for q in all_qids if q_meta[q]["segment"] == "B2B"]),
        ("B2C_160", "个人消费 B2C 全集 (N=160)", [q for q in all_qids if q_meta[q]["segment"] == "B2C"]),
    ]

    unified_summary = {"new_methods_execution_audit": exec_audit_new, "subsets": {}}
    csv_rows = []

    for sub_key, sub_label, qlist in subsets:
        n_q = len(qlist)
        sub_out = {"label": sub_label, "n_queries": n_q, "groups": {}}
        for grp in ("A", "B"):
            grp_methods = {}
            # Evaluate our 2 new methods against their exact same-run paired baseline,
            # and all 8 legacy methods against their exact same-run paired baseline!
            all_10 = [(mc, ml, new_by_qgm, "new_run") for mc, ml in NEW_METHODS] + [
                (mc, ml, old_by_qgm, "legacy_run") for mc, ml in OLD_METHODS
            ]
            for m_code, m_label, store, cohort in all_10:
                m_stats = {"cohort": cohort, "label": m_label, "metrics": {}}
                row_csv = {
                    "subset": sub_key,
                    "subset_label": sub_label,
                    "n_queries": n_q,
                    "group": grp,
                    "method": m_code,
                    "method_label": m_label,
                }
                for idx_m, (mk, _) in enumerate(FIVE_METRICS):
                    b_arr = np.array([store[(q, grp, "baseline")]["five_metrics_pct"][mk] for q in qlist])
                    t_arr = np.array([store[(q, grp, m_code)]["five_metrics_pct"][mk] for q in qlist])
                    d_mean, lo, hi = paired_bootstrap_ci(t_arr - b_arr, n_boot=10000, seed=1027 + idx_m)
                    b_mean = round(float(b_arr.mean()), 2)
                    t_mean = round(float(t_arr.mean()), 2)
                    rel = round((d_mean / b_mean * 100.0) if b_mean != 0 else 0.0, 2)
                    sig = "+" if lo > 0 else ("-" if hi < 0 else "ns")
                    m_stats["metrics"][mk] = {
                        "baseline_mean": b_mean,
                        "method_mean": t_mean,
                        "delta_pp": d_mean,
                        "ci95_low": lo,
                        "ci95_high": hi,
                        "rel_pct": rel,
                        "sig_95": sig,
                    }
                    row_csv[f"{mk}_baseline_pct"] = b_mean
                    row_csv[f"{mk}_improved_pct"] = t_mean
                    row_csv[f"{mk}_abs_delta_pp"] = d_mean
                    row_csv[f"{mk}_rel_change_pct"] = rel
                    row_csv[f"{mk}_abs_ci95"] = f"[{lo:+.2f}, {hi:+.2f}]"
                    row_csv[f"{mk}_sig95"] = sig
                grp_methods[m_code] = m_stats
                csv_rows.append(row_csv)
            sub_out["groups"][grp] = grp_methods
        unified_summary["subsets"][sub_key] = sub_out

    (OUT_DIR / "unified_10methods_summary.json").write_text(json.dumps(unified_summary, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT_DIR / "unified_320_10methods_5metrics_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    for sub_key in ("ALL_320_ITT", "CLEAN_240_T1_T2", "GOLD_96_T1", "B2B_160", "B2C_160"):
        sd = unified_summary["subsets"][sub_key]
        print(f"\n==================== {sd['label']} ====================")
        for grp in ("A", "B"):
            print(f"--- Group {grp} ---")
            for m_code, _ in NEW_METHODS + OLD_METHODS[:2] + [("simple_language_mine", ""), ("unique_words_gpt", "")]:
                ms = sd["groups"][grp][m_code]["metrics"]
                parts = []
                for mk, ml in FIVE_METRICS:
                    o = ms[mk]
                    parts.append(f"{ml.split('(')[0]}: {o['baseline_mean']:.2f}->{o['method_mean']:.2f} ({o['delta_pp']:+.2f}pp / {o['rel_pct']:+.1f}% [{o['sig_95']}])")
                print(f"  {m_code:28s} | " + " | ".join(parts))


if __name__ == "__main__":
    main()
