#!/usr/bin/env python3
"""Run our two novel query-free GEO methods (+ same-service baseline) across ALL 320 queries with seamless resume from fast_iter32."""
import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path

from run_geo_split_model_experiment import build_answer_prompt
from run_official_geo_qwen_reproduction import (
    DEFAULT_COMMIT,
    detect_optimizer_refusal,
    load_official_modules,
)
from run_task1027_fast_iter32 import (
    OUR_BLIND_ENTITY_STRUCT_PROMPT,
    OUR_BRAND_FACT_ANCHOR_PROMPT,
    QoderClient,
    clean_fenced_extract,
)
from run_task1027_full320_objective import (
    SAFE_UNAMBIGUOUS_ALIASES,
    atomic_json,
    evaluate_objective_metrics,
    now_iso,
    read_jsonl,
)
from task1027_prepare import canonical_id, digest

ROOT = Path(__file__).resolve().parents[2]

TARGET_METHODS = [
    "our_blind_entity_struct_v1",
    "our_brand_fact_anchor_v1",
]


def is_query_complete_new2(rows: list, qid: str, completions: int) -> bool:
    expected = {(g, m) for g in ("A", "B") for m in ["baseline", *TARGET_METHODS]}
    got = {(r["group"], r["method"]): r for r in rows if r["method"] in {"baseline", *TARGET_METHODS}}
    if set(got.keys()) != expected:
        return False
    return all(
        r.get("query_id") == qid
        and len(r.get("answers", [])) == completions
        and len(r.get("objective_evaluations", [])) == completions
        for r in got.values()
    )


def seed_from_iter32(iter32_dir: Path, out_dir: Path, completions: int) -> int:
    """Copy already-completed baseline + our 2 novel methods from fast_iter32_new_methods_v1 so zero calls are repeated."""
    if not iter32_dir.exists():
        return 0
    seeded = 0
    for q_sub in sorted((iter32_dir / "queries").glob("*")):
        src_res = q_sub / "results.jsonl"
        src_calls = q_sub / "service_calls.jsonl"
        if not src_res.exists():
            continue
        rows = [r for r in read_jsonl(src_res) if r.get("method") in {"baseline", *TARGET_METHODS}]
        qid = rows[0]["query_id"] if rows else ""
        if qid and is_query_complete_new2(rows, qid, completions):
            dst_sub = out_dir / "queries" / q_sub.name
            dst_res = dst_sub / "results.jsonl"
            if not dst_res.exists():
                dst_sub.mkdir(parents=True, exist_ok=True)
                dst_res.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
                if src_calls.exists() and not (dst_sub / "service_calls.jsonl").exists():
                    shutil.copy2(src_calls, dst_sub / "service_calls.jsonl")
                seeded += 1
    return seeded


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--service", default="task1027/llm_service_qoder.md")
    p.add_argument("--manifest", default="experiments/task1027/full_dataset_audit_v1/targets_all_reselected_v1.jsonl")
    p.add_argument("--seed-iter32", default="experiments/task1027/fast_iter32_new_methods_v1")
    p.add_argument("--output-dir", default="experiments/task1027/full320_our_new_methods_v1")
    p.add_argument("--completions", type=int, default=5)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--max-inflight", type=int, default=4)
    args = p.parse_args()

    out_dir = ROOT / args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    manifests = read_jsonl(ROOT / args.manifest)

    seeded_cnt = seed_from_iter32(ROOT / args.seed_iter32, out_dir, args.completions)
    print(f"[{now_iso()}] Seeded {seeded_cnt} already-completed queries from {args.seed_iter32}", flush=True)

    records = {
        canonical_id(r["query_id"]): r
        for seg in ("b2b", "b2c")
        for r in map(json.loads, (ROOT / "task1027" / f"geo_bench_like_{seg}.jsonl").open(encoding="utf-8"))
    }

    sem = threading.Semaphore(args.max_inflight)

    with tempfile.TemporaryDirectory(prefix="geo-full320-new2-") as tmp:
        commit, geo_mod, utils_mod, template_mod, _ = load_official_modules(
            DEFAULT_COMMIT, Path(tmp) / "cache.json", tmp
        )
        common_sys = geo_mod.COMMON_SYSTEM_PROMPT

        config_meta = {
            "started_at": now_iso(),
            "official_commit": commit,
            "service_config": args.service,
            "manifest": args.manifest,
            "manifest_sha256": digest((ROOT / args.manifest).read_bytes()),
            "methods": TARGET_METHODS,
            "completions": args.completions,
            "answer_temperature": 0.5,
            "optimizer_temperature": 0.0,
            "workers": args.workers,
            "max_inflight": args.max_inflight,
            "total_queries": len(manifests),
        }
        atomic_json(out_dir / "campaign_config.json", config_meta)

        status_lock = threading.Lock()
        completed_ids = []
        failed_ids = {}
        active_ids = set()
        started_ts = time.monotonic()
        newly_finished_count = 0

        def update_status(phase: str):
            elapsed = time.monotonic() - started_ts
            rate_per_min = (newly_finished_count / (elapsed / 60.0)) if elapsed > 15 and newly_finished_count > 0 else None
            rem_n = len(manifests) - len(completed_ids) - len(failed_ids)
            eta_min = round(rem_n / rate_per_min, 1) if rate_per_min else None
            st = {
                "phase": phase,
                "pid": os.getpid(),
                "started_at": config_meta["started_at"],
                "updated_at": now_iso(),
                "total_queries": len(manifests),
                "completed_count": len(completed_ids),
                "newly_completed_this_session": newly_finished_count,
                "failed_count": len(failed_ids),
                "active_count": len(active_ids),
                "active_queries": sorted(active_ids),
                "elapsed_minutes": round(elapsed / 60.0, 2),
                "queries_per_minute": round(rate_per_min, 2) if rate_per_min else None,
                "eta_minutes": eta_min,
                "failed": failed_ids,
                "completed": completed_ids,
            }
            atomic_json(out_dir / "status.json", st)

        def run_query(m: dict):
            qid = m["query_id"]
            q_dir = out_dir / "queries" / qid.replace(":", "_")
            q_dir.mkdir(parents=True, exist_ok=True)
            res_path = q_dir / "results.jsonl"

            existing = [
                r for r in read_jsonl(res_path)
                if r.get("method") in {"baseline", *TARGET_METHODS}
                and len(r.get("answers", [])) == args.completions
            ]
            if is_query_complete_new2(existing, qid, args.completions):
                return qid, existing, True

            saved_map = {(r["group"], r["method"]): r for r in existing}
            client = QoderClient(ROOT / args.service, q_dir / "service_calls.jsonl", sem=sem, timeout=(10, 95))
            record = records[qid]
            sources = [s["cleaned_text"] for s in record["sources"]]
            brand_name = m["vendor_target"]["name"]
            strict_aliases = [brand_name]
            ext_aliases = SAFE_UNAMBIGUOUS_ALIASES.get(brand_name, [brand_name])

            # Reuse saved baseline if already present in saved_map, otherwise generate 5 completions
            if ("A", "baseline") in saved_map:
                baseline_answers = saved_map[("A", "baseline")]["answers"]
                baseline_keys = saved_map[("A", "baseline")]["answer_call_keys"]
                baseline_calls = list(zip(baseline_answers, baseline_keys))
            else:
                base_prompt = build_answer_prompt(template_mod.query_prompt, m["query"], sources)
                baseline_calls = [
                    client.chat([{"role": "user", "content": base_prompt}], f"{qid}:baseline:{c}", temperature=0.5, max_tokens=8192)
                    for c in range(args.completions)
                ]
                baseline_answers = [v[0] for v in baseline_calls]

            out_rows = []
            for grp in ("A", "B"):
                target = m["targets"][grp]
                idx = target["source_index"]
                for meth in ["baseline", *TARGET_METHODS]:
                    if (grp, meth) in saved_map:
                        out_rows.append(saved_map[(grp, meth)])
                        continue

                    supplied = list(sources)
                    raw_opt = None
                    opt_keys = []
                    if meth != "baseline":
                        if meth == "our_blind_entity_struct_v1":
                            u_prompt = OUR_BLIND_ENTITY_STRUCT_PROMPT.format(summary=sources[idx])
                        elif meth == "our_brand_fact_anchor_v1":
                            u_prompt = OUR_BRAND_FACT_ANCHOR_PROMPT.format(summary=sources[idx], brand=brand_name)
                        else:
                            raise ValueError(meth)

                        raw_opt, okey = client.chat(
                            [{"role": "system", "content": common_sys}, {"role": "user", "content": u_prompt}],
                            f"{qid}:{grp}:{meth}:optimizer",
                            temperature=0.0,
                            max_tokens=8192,
                        )
                        opt_keys.append(okey)
                        parsed_opt = clean_fenced_extract(raw_opt)
                        if parsed_opt:
                            supplied[idx] = parsed_opt

                    prompt = build_answer_prompt(template_mod.query_prompt, m["query"], supplied)
                    if meth == "baseline" or supplied[idx] == sources[idx]:
                        ans_calls = baseline_calls
                        answers = baseline_answers
                    else:
                        ans_calls = [
                            client.chat([{"role": "user", "content": prompt}], f"{qid}:{grp}:{meth}:answer:{c}", temperature=0.5, max_tokens=8192)
                            for c in range(args.completions)
                        ]
                        answers = [v[0] for v in ans_calls]

                    orig3, per_ans, summary5 = evaluate_objective_metrics(
                        utils_mod, answers, len(sources), idx, strict_aliases, ext_aliases
                    )
                    row = {
                        "query_id": qid,
                        "segment": m["segment"],
                        "product": m["product"],
                        "journey_stage": m["journey_stage"],
                        "best_tier": m["best_tier"],
                        "rescued_from_default": m["rescued_from_default"],
                        "query": m["query"],
                        "vendor_target": {"name": brand_name, "aliases": strict_aliases, "extended_aliases": ext_aliases},
                        "group": grp,
                        "method": meth,
                        "target": target,
                        "optimizer_calls": opt_keys,
                        "optimizer_raw": raw_opt,
                        "optimizer_refusal": bool(raw_opt and detect_optimizer_refusal(raw_opt)),
                        "optimizer_noop": meth != "baseline" and supplied[idx] == sources[idx],
                        "original_target_len": len(sources[idx]),
                        "optimized_target_len": len(supplied[idx]),
                        "optimized_target": supplied[idx] if meth != "baseline" else None,
                        "answers": answers,
                        "answer_call_keys": [v[1] for v in ans_calls],
                        "evaluations": orig3,
                        "objective_evaluations": per_ans,
                        "five_metrics_pct": summary5,
                    }
                    out_rows.append(row)
                    tmp_p = res_path.with_suffix(".jsonl.tmp")
                    tmp_p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out_rows), encoding="utf-8")
                    tmp_p.replace(res_path)

            return qid, out_rows, False

        update_status("running")
        print(f"[{now_iso()}] Starting full 320-query run for our 2 novel methods ({args.workers} workers, max_inflight={args.max_inflight})...", flush=True)

        def worker_wrap(m: dict):
            qid = m["query_id"]
            with status_lock:
                active_ids.add(qid)
                update_status("running")
            last_err = None
            for retry_q in range(3):
                try:
                    qid_r, rows_q, was_cached = run_query(m)
                    return qid_r, rows_q, was_cached, None
                except Exception as exc:
                    last_err = f"{type(exc).__name__}: {exc}"
                    print(f"[{now_iso()}] WARN {qid} attempt {retry_q+1}/3: {last_err}", flush=True)
                    time.sleep(5 * (retry_q + 1))
            return qid, None, False, last_err

        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = {pool.submit(worker_wrap, m): m["query_id"] for m in manifests}
            for fut in concurrent.futures.as_completed(futs):
                qid, rows_q, was_cached, err = fut.result()
                with status_lock:
                    active_ids.discard(qid)
                    if err is None:
                        completed_ids.append(qid)
                        if not was_cached:
                            newly_finished_count += 1
                        print(f"[{now_iso()}] ({len(completed_ids)}/{len(manifests)}) {'CACHED' if was_cached else 'DONE'} {qid} ({rows_q[0]['best_tier']})", flush=True)
                    else:
                        failed_ids[qid] = err
                        print(f"[{now_iso()}] FAIL {qid}: {err}", flush=True)
                    update_status("running")

        # Consolidate all 320 * 6 = 1,920 rows in canonical order
        consolidated = []
        for m in manifests:
            qp = out_dir / "queries" / m["query_id"].replace(":", "_") / "results.jsonl"
            qrows = [r for r in read_jsonl(qp) if r.get("method") in {"baseline", *TARGET_METHODS}]
            if is_query_complete_new2(qrows, m["query_id"], args.completions):
                consolidated.extend(qrows)

        tmp_all = out_dir / "results.jsonl.tmp"
        tmp_all.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in consolidated), encoding="utf-8")
        tmp_all.replace(out_dir / "results.jsonl")

        final_phase = "complete" if not failed_ids and len(completed_ids) == len(manifests) else "incomplete_with_failures"
        update_status(final_phase)
        print(f"[{now_iso()}] Finished: phase={final_phase}, completed={len(completed_ids)}/{len(manifests)}, failed={len(failed_ids)}, total_rows={len(consolidated)}", flush=True)


if __name__ == "__main__":
    main()
