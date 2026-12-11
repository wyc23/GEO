#!/usr/bin/env python3
"""Controlled answer-only validation of two GEO amplification strategies on 16 representative queries (10 sources, zero optimizer re-runs):
1. `short_answer_120w`: Constrain generated answer length to ~100-130 words (4-6 concise sentences), testing zero-sum sentence competition.
2. `trim_lowrel_sources`: Keep all 10 sources and full target pages intact, but truncate low-relevance long non-target sources (`rel=0` -> <=600 chars, `rel=1` -> <=1200 chars; `rel=2` untouched), cutting non-target noise by 51.4%.
"""
import argparse
import concurrent.futures
import json
import os
import tempfile
import threading
import time
from pathlib import Path

from run_geo_split_model_experiment import build_answer_prompt
from run_official_geo_qwen_reproduction import DEFAULT_COMMIT, load_official_modules
from run_task1027_5sources_validation import ALL_10_METHODS, REPRESENTATIVE_16_QIDS
from run_task1027_fast_iter32 import QoderClient
from run_task1027_full320_objective import (
    SAFE_UNAMBIGUOUS_ALIASES,
    atomic_json,
    evaluate_objective_metrics,
    now_iso,
    read_jsonl,
)
from task1027_prepare import canonical_id

ROOT = Path(__file__).resolve().parents[2]

SHORT_ANSWER_SUFFIX = (
    "\nIMPORTANT LENGTH CONSTRAINT: Keep the entire answer strictly concise — between 90 and 130 words "
    "(4 to 6 sentences maximum), focusing only on the single most concrete, decision-critical facts from the search results. "
    "Every sentence must still end immediately with its [index] citation(s).\n"
)


def trunc_clean(text: str, max_chars: int) -> str:
    """Cleanly truncate text at sentence/paragraph boundary within [0.7*max_chars, max_chars]."""
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    for sep in ("\n\n", ".\n", ". ", "\n"):
        pos = cut.rfind(sep)
        if pos >= int(max_chars * 0.7):
            return cut[: pos + (1 if sep.startswith(".") else 0)].strip()
    return cut.rsplit(" ", 1)[0].strip()


def build_short_answer_prompt(base_template: str, query: str, sources: list[str]) -> str:
    # Insert SHORT_ANSWER_SUFFIX right before `\n\nQuestion: {query}`
    marker = "\n\nQuestion: {query}"
    assert marker in base_template, "Unexpected official query_prompt format"
    mod_template = base_template.replace(marker, "\n" + SHORT_ANSWER_SUFFIX + marker, 1)
    return build_answer_prompt(mod_template, query, sources)


def is_query_complete_10m(rows: list, qid: str, methods: list, completions: int) -> bool:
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
    p.add_argument("--experiment", choices=["short_answer_120w", "trim_lowrel_sources", "both"], default="both")
    p.add_argument("--service", default="task1027/llm_service_opencode.md")
    p.add_argument("--manifest", default="experiments/task1027/full_dataset_audit_v1/targets_all_reselected_v1.jsonl")
    p.add_argument("--audit", default="experiments/task1027/full_dataset_audit_v1/audit_results.jsonl")
    p.add_argument("--legacy-10src", default="experiments/task1027/full320_8methods_objective_v1/results.jsonl")
    p.add_argument("--novel-10src", default="experiments/task1027/full320_our_new_methods_v1/results.jsonl")
    p.add_argument("--base-output-dir", default="experiments/task1027/validation_answer_len_and_source_trim_16q_v1")
    p.add_argument("--completions", type=int, default=5)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--max-inflight", type=int, default=5)
    args = p.parse_args()

    base_out = ROOT / args.base_output_dir
    base_out.mkdir(parents=True, exist_ok=True)

    manifests_by_id = {m["query_id"]: m for m in read_jsonl(ROOT / args.manifest)}
    selected_manifests = [manifests_by_id[qid] for qid in REPRESENTATIVE_16_QIDS]
    audit_by_id = {r["query_id"]: r for r in read_jsonl(ROOT / args.audit)}

    records = {
        canonical_id(r["query_id"]): r
        for seg in ("b2b", "b2c")
        for r in map(json.loads, (ROOT / "task1027" / f"geo_bench_like_{seg}.jsonl").open(encoding="utf-8"))
    }

    opt_store = {}
    for src_path in (ROOT / args.legacy_10src, ROOT / args.novel_10src):
        for r in read_jsonl(src_path):
            if r["query_id"] in manifests_by_id and r["method"] != "baseline":
                opt_store[(r["query_id"], r["group"], r["method"])] = r

    for qid in REPRESENTATIVE_16_QIDS:
        for g in ("A", "B"):
            for m in ALL_10_METHODS:
                assert (qid, g, m) in opt_store, f"Missing stored optimized target for {(qid, g, m)}"

    sem = threading.Semaphore(args.max_inflight)
    exp_modes = ["short_answer_120w", "trim_lowrel_sources"] if args.experiment == "both" else [args.experiment]

    with tempfile.TemporaryDirectory(prefix="geo-2exp-val-") as tmp:
        commit, _, utils_mod, template_mod, _ = load_official_modules(
            DEFAULT_COMMIT, Path(tmp) / "cache.json", tmp
        )

        for exp_mode in exp_modes:
            out_dir = base_out / exp_mode
            out_dir.mkdir(parents=True, exist_ok=True)

            config_meta = {
                "started_at": now_iso(),
                "experiment_mode": exp_mode,
                "official_commit": commit,
                "service_config": args.service,
                "n_queries": len(selected_manifests),
                "n_sources": 10,
                "query_ids": REPRESENTATIVE_16_QIDS,
                "methods": ALL_10_METHODS,
                "completions": args.completions,
                "answer_temperature": 0.5,
                "optimizer_rerun": False,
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
                        "experiment_mode": exp_mode,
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

            def make_prompt(query: str, supplied_sources: list[str]) -> str:
                if exp_mode == "short_answer_120w":
                    return build_short_answer_prompt(template_mod.query_prompt, query, supplied_sources)
                return build_answer_prompt(template_mod.query_prompt, query, supplied_sources)

            def prepare_base_sources_for_group(m: dict, grp: str) -> tuple[list[str], dict]:
                qid = m["query_id"]
                record = records[qid]
                raw_sources = [s["cleaned_text"] for s in record["sources"]]
                if exp_mode != "trim_lowrel_sources":
                    return raw_sources, {"trimmed_indices": [], "orig_chars": sum(len(x) for x in raw_sources), "new_chars": sum(len(x) for x in raw_sources)}

                # Protect BOTH Target A and Target B so baseline is shared cleanly across A & B and neither target is ever truncated!
                ta = m["targets"]["A"]["source_index"]
                tb = m["targets"]["B"]["source_index"]
                audit_r = audit_by_id[qid]
                trimmed_sources = []
                trimmed_info = []
                for idx, txt in enumerate(raw_sources):
                    if idx in (ta, tb):
                        trimmed_sources.append(txt)
                        continue
                    rel = audit_r["llm_sources"][idx]["query_relevance_score"]
                    if rel == 0:
                        ntxt = trunc_clean(txt, 600)
                    elif rel == 1:
                        ntxt = trunc_clean(txt, 1200)
                    else:
                        ntxt = txt
                    if len(ntxt) < len(txt):
                        trimmed_info.append({"source_index": idx, "rel": rel, "orig_len": len(txt), "new_len": len(ntxt)})
                    trimmed_sources.append(ntxt)
                return trimmed_sources, {
                    "trimmed_indices": trimmed_info,
                    "orig_chars": sum(len(x) for x in raw_sources),
                    "new_chars": sum(len(x) for x in trimmed_sources),
                }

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
                if is_query_complete_10m(existing, qid, ALL_10_METHODS, args.completions):
                    return qid, existing, True

                saved_map = {(r["group"], r["method"]): r for r in existing}
                client = QoderClient(ROOT / args.service, q_dir / "service_calls.jsonl", sem=sem, timeout=(10, 95))

                base_sources_10, trim_meta = prepare_base_sources_for_group(m, "A")
                brand_name = m["vendor_target"]["name"]
                strict_aliases = [brand_name]
                ext_aliases = SAFE_UNAMBIGUOUS_ALIASES.get(brand_name, [brand_name])

                if ("A", "baseline") in saved_map:
                    baseline_answers = saved_map[("A", "baseline")]["answers"]
                    baseline_keys = saved_map[("A", "baseline")]["answer_call_keys"]
                    baseline_calls = list(zip(baseline_answers, baseline_keys))
                else:
                    base_prompt = make_prompt(m["query"], base_sources_10)
                    baseline_calls = [
                        client.chat(
                            [{"role": "user", "content": base_prompt}],
                            f"{qid}:{exp_mode}:baseline:{c}",
                            temperature=0.5,
                            max_tokens=8192,
                        )
                        for c in range(args.completions)
                    ]
                    baseline_answers = [v[0] for v in baseline_calls]

                out_rows = []
                for grp in ("A", "B"):
                    target_idx = m["targets"][grp]["source_index"]
                    for meth in ["baseline", *ALL_10_METHODS]:
                        if (grp, meth) in saved_map:
                            out_rows.append(saved_map[(grp, meth)])
                            continue

                        supplied = list(base_sources_10)
                        stored_opt = None
                        if meth != "baseline":
                            stored_opt = opt_store[(qid, grp, meth)]
                            opt_text = stored_opt["optimized_target"]
                            if opt_text:
                                supplied[target_idx] = opt_text

                        prompt = make_prompt(m["query"], supplied)
                        if meth == "baseline" or supplied[target_idx] == base_sources_10[target_idx]:
                            ans_calls = baseline_calls
                            answers = baseline_answers
                        else:
                            ans_calls = [
                                client.chat(
                                    [{"role": "user", "content": prompt}],
                                    f"{qid}:{exp_mode}:{grp}:{meth}:answer:{c}",
                                    temperature=0.5,
                                    max_tokens=8192,
                                )
                                for c in range(args.completions)
                            ]
                            answers = [v[0] for v in ans_calls]

                        orig3, per_ans, summary5 = evaluate_objective_metrics(
                            utils_mod, answers, len(supplied), target_idx, strict_aliases, ext_aliases
                        )
                        row = {
                            "query_id": qid,
                            "experiment_mode": exp_mode,
                            "segment": m["segment"],
                            "product": m["product"],
                            "journey_stage": m["journey_stage"],
                            "best_tier": m["best_tier"],
                            "query": m["query"],
                            "vendor_target": {"name": brand_name, "aliases": strict_aliases, "extended_aliases": ext_aliases},
                            "n_sources": 10,
                            "target_index": target_idx,
                            "trim_meta": trim_meta,
                            "group": grp,
                            "method": meth,
                            "optimizer_refusal": stored_opt["optimizer_refusal"] if stored_opt else False,
                            "optimizer_noop": (supplied[target_idx] == base_sources_10[target_idx]) if meth != "baseline" else True,
                            "original_target_len": len(base_sources_10[target_idx]),
                            "optimized_target_len": len(supplied[target_idx]),
                            "mean_answer_words": round(sum(len(a.split()) for a in answers) / len(answers), 1),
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

            def worker(m):
                qid = m["query_id"]
                with status_lock:
                    active_ids.add(qid)
                    write_status("running")
                try:
                    _, rows, _ = run_query(m)
                    with status_lock:
                        active_ids.discard(qid)
                        completed_ids.append(qid)
                        write_status("running")
                    return rows
                except Exception as exc:
                    with status_lock:
                        active_ids.discard(qid)
                        failed_ids[qid] = repr(exc)
                        write_status("running_with_errors")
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


if __name__ == "__main__":
    main()
