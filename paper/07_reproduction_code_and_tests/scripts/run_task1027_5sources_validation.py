#!/usr/bin/env python3
"""Controlled 5-source vs 10-source validation experiment on 32 representative queries across all 8 legacy GEO methods + 2 novel methods."""
import argparse
import concurrent.futures
import csv
import json
import os
import tempfile
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from geo_brand_metrics import collateral_brand_audit
from run_geo_split_model_experiment import build_answer_prompt
from run_official_geo_qwen_reproduction import DEFAULT_COMMIT, load_official_modules
from run_task1027_fast_iter32 import QoderClient, paired_bootstrap_ci
from run_task1027_full320_objective import (
    DEFAULT_8_METHODS,
    SAFE_UNAMBIGUOUS_ALIASES,
    _NLTK_LOCK,
    atomic_json,
    evaluate_objective_metrics,
    now_iso,
    read_jsonl,
)
from task1027_prepare import canonical_id, digest

ROOT = Path(__file__).resolve().parents[2]

# 16 representative queries stratified across all 8 (segment × journey_stage) cells & quality tiers (5 Tier1, 7 Tier2, 4 Tier3/4)
# matching the full 320-query baseline & 8-method delta vector!
REPRESENTATIVE_16_QIDS = [
    "B2B:3", "B2B:32", "B2B:73", "B2B:79", "B2B:85", "B2B:104", "B2B:137", "B2B:147",
    "B2C:17", "B2C:58", "B2C:100", "B2C:122", "B2C:134", "B2C:135", "B2C:141", "B2C:142",
]
REPRESENTATIVE_32_QIDS = REPRESENTATIVE_16_QIDS

NOVEL_2_METHODS = [
    "our_blind_entity_struct_v1",
    "our_brand_fact_anchor_v1",
]

ALL_10_METHODS = [*DEFAULT_8_METHODS, *NOVEL_2_METHODS]


def select_5_uniform_sources(manifest: dict, record: dict) -> list[int]:
    """Select 5 source indices (0..9) keeping Target A & Target B while preserving uniform position & category balance."""
    idx_a = manifest["targets"]["A"]["source_index"]
    idx_b = manifest["targets"]["B"]["source_index"]
    chosen = {idx_a, idx_b}
    buckets = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9)]
    empty_buckets = [bk for bk in buckets if bk[0] not in chosen and bk[1] not in chosen]
    if len(empty_buckets) == 4:
        dbl_b = idx_a // 2
        empty_buckets.sort(key=lambda bk: abs((bk[0] // 2) - dbl_b), reverse=True)
        empty_buckets = empty_buckets[:3]
    for b0, b1 in empty_buckets:
        cur_a_cnt = sum(
            1 for i in chosen if record["sources"][i]["category"] in {"official_product_page", "merchant_listing"}
        )
        c0_is_a = record["sources"][b0]["category"] in {"official_product_page", "merchant_listing"}
        c1_is_a = record["sources"][b1]["category"] in {"official_product_page", "merchant_listing"}
        if cur_a_cnt < 3 and c1_is_a and not c0_is_a:
            chosen.add(b1)
        elif cur_a_cnt >= 3 and not c1_is_a and c0_is_a:
            chosen.add(b1)
        else:
            chosen.add(b0)
    res = sorted(chosen)
    assert len(res) == 5 and idx_a in res and idx_b in res
    return res


def is_query_complete_5src(rows: list, qid: str, methods: list, completions: int) -> bool:
    expected = {(g, m) for g in ("A", "B") for m in ["baseline", *methods]}
    got = {(r["group"], r["method"]): r for r in rows if r.get("method") in {"baseline", *methods}}
    if set(got.keys()) != expected:
        return False
    return all(
        r.get("query_id") == qid
        and len(r.get("answers", [])) == completions
        and len(r.get("objective_evaluations", [])) == completions
        for r in got.values()
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--service", default="task1027/llm_service_opencode.md")
    p.add_argument("--manifest", default="experiments/task1027/full_dataset_audit_v1/targets_all_reselected_v1.jsonl")
    p.add_argument("--legacy-10src", default="experiments/task1027/full320_8methods_objective_v1/results.jsonl")
    p.add_argument("--novel-10src", default="experiments/task1027/full320_our_new_methods_v1/results.jsonl")
    p.add_argument("--output-dir", default="experiments/task1027/validation_5sources_vs_10sources_32q_v1")
    p.add_argument("--completions", type=int, default=5)
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--max-inflight", type=int, default=5)
    args = p.parse_args()

    out_dir = ROOT / args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    manifests_by_id = {m["query_id"]: m for m in read_jsonl(ROOT / args.manifest)}
    selected_manifests = [manifests_by_id[qid] for qid in REPRESENTATIVE_32_QIDS]

    records = {
        canonical_id(r["query_id"]): r
        for seg in ("b2b", "b2c")
        for r in map(json.loads, (ROOT / "task1027" / f"geo_bench_like_{seg}.jsonl").open(encoding="utf-8"))
    }

    # Load exact optimized_target texts from our 10-source runs so optimizer output is 100% controlled!
    opt_store = {}
    for src_path in (ROOT / args.legacy_10src, ROOT / args.novel_10src):
        for r in read_jsonl(src_path):
            if r["query_id"] in manifests_by_id and r["method"] != "baseline":
                opt_store[(r["query_id"], r["group"], r["method"])] = r

    for qid in REPRESENTATIVE_32_QIDS:
        for g in ("A", "B"):
            for m in ALL_10_METHODS:
                assert (qid, g, m) in opt_store, f"Missing stored optimized target for {(qid, g, m)}"

    sem = threading.Semaphore(args.max_inflight)

    with tempfile.TemporaryDirectory(prefix="geo-5src-val-") as tmp:
        commit, _, utils_mod, template_mod, _ = load_official_modules(
            DEFAULT_COMMIT, Path(tmp) / "cache.json", tmp
        )

        config_meta = {
            "started_at": now_iso(),
            "official_commit": commit,
            "service_config": args.service,
            "n_queries": len(selected_manifests),
            "n_sources_tested": 5,
            "n_sources_reference": 10,
            "query_ids": REPRESENTATIVE_32_QIDS,
            "methods": ALL_10_METHODS,
            "completions": args.completions,
            "answer_temperature": 0.5,
            "design": "Exact replay of 10-source optimized_target texts inside 5-source context (Target A + Target B + 3 position/category-balanced competitors)",
        }
        atomic_json(out_dir / "run_config.json", config_meta)

        status_lock = threading.Lock()
        completed_ids = []
        failed_ids = {}
        active_ids = set()
        t0 = time.monotonic()

        def write_status(phase="running"):
            elapsed = time.monotonic() - t0
            rate = len(completed_ids) / (elapsed / 60.0) if elapsed > 5 and completed_ids else None
            rem = len(selected_manifests) - len(completed_ids) - len(failed_ids)
            eta = round(rem / rate, 1) if rate and rate > 0 else None
            atomic_json(
                out_dir / "status.json",
                {
                    "phase": phase,
                    "pid": os.getpid(),
                    "started_at": config_meta["started_at"],
                    "updated_at": now_iso(),
                    "total_queries": len(selected_manifests),
                    "completed_count": len(completed_ids),
                    "failed_count": len(failed_ids),
                    "active_count": len(active_ids),
                    "active_queries": sorted(active_ids),
                    "elapsed_minutes": round(elapsed / 60.0, 2),
                    "queries_per_minute": round(rate, 2) if rate else None,
                    "eta_minutes": eta,
                    "failed": failed_ids,
                },
            )

        def batch_chat(client: QoderClient, prompt: str, purpose_prefix: str, n_comp: int):
            return [
                client.chat(
                    [{"role": "user", "content": prompt}],
                    f"{purpose_prefix}:{c}",
                    temperature=0.5,
                    max_tokens=8192,
                )
                for c in range(n_comp)
            ]

        def run_query(m: dict):
            qid = m["query_id"]
            q_dir = out_dir / "queries" / qid.replace(":", "_")
            q_dir.mkdir(parents=True, exist_ok=True)
            res_path = q_dir / "results.jsonl"

            existing = [
                r for r in read_jsonl(res_path)
                if r.get("method") in {"baseline", *ALL_10_METHODS}
                and len(r.get("answers", [])) == args.completions
            ]
            if is_query_complete_5src(existing, qid, ALL_10_METHODS, args.completions):
                return qid, existing, True

            saved_map = {(r["group"], r["method"]): r for r in existing}
            client = QoderClient(ROOT / args.service, q_dir / "service_calls.jsonl", sem=sem, timeout=(10, 95))
            record = records[qid]
            chosen_orig_indices = select_5_uniform_sources(m, record)
            sources_5 = [record["sources"][i]["cleaned_text"] for i in chosen_orig_indices]

            brand_name = m["vendor_target"]["name"]
            strict_aliases = [brand_name]
            ext_aliases = SAFE_UNAMBIGUOUS_ALIASES.get(brand_name, [brand_name])

            if ("A", "baseline") in saved_map:
                baseline_answers = saved_map[("A", "baseline")]["answers"]
                baseline_keys = saved_map[("A", "baseline")]["answer_call_keys"]
                baseline_calls = list(zip(baseline_answers, baseline_keys))
            else:
                base_prompt = build_answer_prompt(template_mod.query_prompt, m["query"], sources_5)
                baseline_calls = batch_chat(client, base_prompt, f"{qid}:5src:baseline", args.completions)
                baseline_answers = [v[0] for v in baseline_calls]

            out_rows = []
            for grp in ("A", "B"):
                orig_target_idx = m["targets"][grp]["source_index"]
                new_target_idx = chosen_orig_indices.index(orig_target_idx)

                for meth in ["baseline", *ALL_10_METHODS]:
                    if (grp, meth) in saved_map:
                        out_rows.append(saved_map[(grp, meth)])
                        continue

                    supplied = list(sources_5)
                    stored_opt = None
                    if meth != "baseline":
                        stored_opt = opt_store[(qid, grp, meth)]
                        opt_text = stored_opt["optimized_target"]
                        if opt_text:
                            supplied[new_target_idx] = opt_text

                    prompt = build_answer_prompt(template_mod.query_prompt, m["query"], supplied)
                    if meth == "baseline" or supplied[new_target_idx] == sources_5[new_target_idx]:
                        ans_calls = baseline_calls
                        answers = baseline_answers
                    else:
                        ans_calls = batch_chat(client, prompt, f"{qid}:5src:{grp}:{meth}:answer", args.completions)
                        answers = [v[0] for v in ans_calls]

                    orig3, per_ans, summary5 = evaluate_objective_metrics(
                        utils_mod, answers, len(sources_5), new_target_idx, strict_aliases, ext_aliases
                    )
                    row = {
                        "query_id": qid,
                        "segment": m["segment"],
                        "product": m["product"],
                        "journey_stage": m["journey_stage"],
                        "best_tier": m["best_tier"],
                        "query": m["query"],
                        "vendor_target": {"name": brand_name, "aliases": strict_aliases, "extended_aliases": ext_aliases},
                        "n_sources": 5,
                        "chosen_orig_indices": chosen_orig_indices,
                        "orig_target_index_in_10": orig_target_idx,
                        "target_index_in_5": new_target_idx,
                        "group": grp,
                        "method": meth,
                        "optimizer_refusal": stored_opt["optimizer_refusal"] if stored_opt else False,
                        "optimizer_noop": (supplied[new_target_idx] == sources_5[new_target_idx]) if meth != "baseline" else True,
                        "original_target_len": len(sources_5[new_target_idx]),
                        "optimized_target_len": len(supplied[new_target_idx]),
                        "optimized_target": supplied[new_target_idx] if meth != "baseline" else None,
                        "answers": answers,
                        "answer_call_keys": [v[1] for v in ans_calls],
                        "evaluations": orig3,
                        "objective_evaluations": per_ans,
                        "five_metrics_pct": summary5,
                    }
                    out_rows.append(row)
                    tmp_f = res_path.with_suffix(".jsonl.tmp")
                    tmp_f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out_rows), encoding="utf-8")
                    tmp_f.replace(res_path)

            return qid, out_rows, False

        write_status("starting")
        print(f"[{now_iso()}] Starting 5-source vs 10-source validation on {len(selected_manifests)} queries...", flush=True)

        def worker(m):
            qid = m["query_id"]
            with status_lock:
                active_ids.add(qid)
                write_status("running")
            try:
                _, rows, skipped = run_query(m)
                with status_lock:
                    active_ids.discard(qid)
                    completed_ids.append(qid)
                    write_status("running")
                print(f"[{now_iso()}] DONE {len(completed_ids)}/{len(selected_manifests)} {qid} (skipped={skipped})", flush=True)
                return rows
            except Exception as exc:
                with status_lock:
                    active_ids.discard(qid)
                    failed_ids[qid] = repr(exc)
                    write_status("running_with_errors")
                print(f"[{now_iso()}] ERROR {qid}: {exc!r}", flush=True)
                return None

        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(worker, selected_manifests))

        merged = []
        for m in selected_manifests:
            rp = out_dir / "queries" / m["query_id"].replace(":", "_") / "results.jsonl"
            if rp.exists():
                merged.extend(read_jsonl(rp))
        (out_dir / "results.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged), encoding="utf-8"
        )
        write_status("complete" if not failed_ids else "complete_with_errors")
        print(
            f"[{now_iso()}] Finished: completed={len(completed_ids)}/{len(selected_manifests)}, failed={len(failed_ids)}, rows={len(merged)}",
            flush=True,
        )


if __name__ == "__main__":
    main()
