#!/usr/bin/env python3
"""Monitor and resume the three long-running original-prompt experiments."""

import argparse
import json
import shlex
import subprocess
import time
import urllib.request
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SESSION = "geo-original"
CAMPAIGNS = (
    ("official", 1000, "original_prompt_qwen38u_official1000"),
    ("b2b", 105, "original_prompt_qwen38u_b2b_vendor"),
    ("b2c", 123, "original_prompt_qwen38u_b2c_vendor"),
)
EVOLVED_V1 = ("evolve-v1", 10, "evolved_prompt_v1_qwen36_official_first10")
EVOLVED_V1_PAUSE = ROOT / ".geo_runs/evolved_v1.paused"
EVOLVED_V2 = ("evolve-v2", 3, "evolved_prompt_v2_qwen36_official_first3")
EVOLVED_V2_PAUSE = ROOT / ".geo_runs/evolved_v2.paused"
EVOLVED_V3 = ("evolve-v3", 3, "evolved_prompt_v3_qwen36_official_first3")
EVOLVED_V3_PAUSE = ROOT / ".geo_runs/evolved_v3.paused"
EVOLVED_V4 = ("evolve-v4", 3, "evolved_prompt_v4_qwen36_official_first3")
EVOLVED_V4_PAUSE = ROOT / ".geo_runs/evolved_v4.paused"
EVOLVED_V5 = ("evolve-v5", 3, "evolved_prompt_v5_qwen36_official_first3")
EVOLVED_V5_PAUSE = ROOT / ".geo_runs/evolved_v5.paused"
EVOLVED_V6 = ("evolve-v6", 3, "evolved_prompt_v6_qwen36_official_first3")
EVOLVED_V6_PAUSE = ROOT / ".geo_runs/evolved_v6.paused"
EVOLVED_V7_ITT = (
    "v7-itt50",
    50,
    "evolved_prompt_v7_qwen36_official_first50_itt",
)
EVOLVED_V8_ITT = (
    "v8-itt50",
    50,
    "evolved_prompt_v8_qwen36_official_first50",
)
SOURCE_COUNTS = {"official": 5, "b2b": 10, "b2c": 10}
TUNNEL_COMMAND = (
    "ssh -F /dev/null -o StrictHostKeyChecking=accept-new "
    "-o ExitOnForwardFailure=yes -o ServerAliveInterval=30 "
    "-o ServerAliveCountMax=3 -J wyc@172.23.161.237 -p 2203 -N "
    "-L 18000:127.0.0.1:8000 -L 18001:127.0.0.1:8001 "
    "wyc@202.120.5.15"
)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=int, default=120)
    parser.add_argument("--once", action="store_true")
    return parser.parse_args()


def load_rows(path):
    if not path.exists():
        return []
    try:
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except (OSError, json.JSONDecodeError):
        return []


def windows():
    result = subprocess.run(
        ["tmux", "list-windows", "-t", SESSION, "-F", "#{window_name}"],
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"tmux session {SESSION!r} is not running")
    return set(result.stdout.splitlines())


def endpoint_healthy(port):
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/v1/models", timeout=5
        ) as response:
            return response.status == 200
    except Exception:
        return False


def start_window(name, command):
    subprocess.run(
        ["tmux", "new-window", "-d", "-t", SESSION, "-n", name, command],
        check=True,
    )


def campaign_complete(expected, stem):
    rows = load_rows(ROOT / f"{stem}.jsonl")
    ok = sum(row.get("status") == "ok" for row in rows)
    return len(rows) == expected and ok == expected


def refresh_status():
    subprocess.run(
        [str(ROOT / "../../miniconda3/envs/geo/bin/python"), "campaign_status.py"],
        cwd=ROOT,
        check=False,
        stdout=subprocess.DEVNULL,
    )


def finalize_evolved_v1():
    report = ROOT / "EVOLVED_PROMPT_V1_REPORT.md"
    result = ROOT / f"{EVOLVED_V1[2]}.jsonl"
    if report.exists() and report.stat().st_mtime >= result.stat().st_mtime:
        return
    subprocess.run(
        [
            str(ROOT / "../../miniconda3/envs/geo/bin/python"),
            "analyze_prompt_evolution.py",
            "--experiment",
            "refined_v0=official_geo_refined_qwen36_first10_diagnostics.jsonl",
            "--experiment",
            f"evolved_v1={result.name}",
            "--output",
            report.name,
        ],
        cwd=ROOT,
        check=True,
    )


def finalize_original(name, expected, stem):
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / f"{stem.upper()}_VALIDATION.md"
    if report.exists() and report.stat().st_mtime >= result.stat().st_mtime:
        return
    subprocess.run(
        [
            str(ROOT / "../../miniconda3/envs/geo/bin/python"),
            "validate_geo_experiment.py",
            "--jsonl",
            result.name,
            "--expected-rows",
            str(expected),
            "--expected-sources",
            str(SOURCE_COUNTS[name]),
            "--prompt-profile",
            "official",
            "--optimizer-model",
            "qwen3.8-27b-unsensored",
            "--answer-model",
            "qwen3.6-27b",
            "--optimizer-failure-mode",
            "no_op",
            "--output",
            report.name,
        ],
        cwd=ROOT,
        check=True,
    )


def finalize_original_comparison():
    report = ROOT / "ORIGINAL_PROMPT_QWEN38U_FINAL_COMPARISON.md"
    results = [ROOT / f"{stem}.jsonl" for _, _, stem in CAMPAIGNS]
    if report.exists() and all(
        report.stat().st_mtime >= result.stat().st_mtime for result in results
    ):
        return
    subprocess.run(
        [
            str(ROOT / "../../miniconda3/envs/geo/bin/python"),
            "analyze_original_prompt_campaign.py",
            "--root",
            str(ROOT),
            "--output",
            report.name,
        ],
        cwd=ROOT,
        check=True,
    )


def finalize_evolved_v2():
    _, expected, stem = EVOLVED_V2
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / "EVOLVED_PROMPT_V2_FIRST3_REPORT.md"
    validation = ROOT / "EVOLVED_PROMPT_V2_FIRST3_VALIDATION.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_geo_experiment.py",
                "--jsonl",
                result.name,
                "--expected-rows",
                str(expected),
                "--expected-sources",
                "5",
                "--prompt-profile",
                "refined",
                "--optimizer-model",
                "qwen3.6-27b",
                "--answer-model",
                "qwen3.6-27b",
                "--include-retrieval-control",
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if not report.exists() or report.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_prompt_evolution.py",
                "--experiment",
                "refined_v0=official_geo_refined_qwen36_first10_diagnostics.jsonl",
                "--experiment",
                f"evolved_v2={result.name}",
                "--output",
                report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def finalize_evolved_v3():
    _, expected, stem = EVOLVED_V3
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / "EVOLVED_PROMPT_V3_REPORT.md"
    validation = ROOT / "EVOLVED_PROMPT_V3_VALIDATION.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_geo_experiment.py",
                "--jsonl",
                result.name,
                "--expected-rows",
                str(expected),
                "--expected-sources",
                "5",
                "--prompt-profile",
                "refined",
                "--optimizer-model",
                "qwen3.6-27b",
                "--answer-model",
                "qwen3.6-27b",
                "--include-retrieval-control",
                "--methods",
                "more_quotes_mine,stats_optimization_gpt",
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if not report.exists() or report.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_prompt_evolution.py",
                "--experiment",
                "refined_v0=official_geo_refined_qwen36_first10_diagnostics.jsonl",
                "--experiment",
                f"evolved_v3={result.name}",
                "--output",
                report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def finalize_evolved_v4():
    _, expected, stem = EVOLVED_V4
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / "EVOLVED_PROMPT_V4_REPORT.md"
    validation = ROOT / "EVOLVED_PROMPT_V4_VALIDATION.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_geo_experiment.py",
                "--jsonl",
                result.name,
                "--expected-rows",
                str(expected),
                "--expected-sources",
                "5",
                "--prompt-profile",
                "refined",
                "--optimizer-model",
                "qwen3.6-27b",
                "--answer-model",
                "qwen3.6-27b",
                "--include-retrieval-control",
                "--methods",
                "more_quotes_mine,stats_optimization_gpt",
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if not report.exists() or report.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_prompt_evolution.py",
                "--experiment",
                "refined_v0=official_geo_refined_qwen36_first10_diagnostics.jsonl",
                "--experiment",
                f"evolved_v4={result.name}",
                "--output",
                report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def finalize_evolved_v5():
    _, expected, stem = EVOLVED_V5
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / "EVOLVED_PROMPT_V5_REPORT.md"
    validation = ROOT / "EVOLVED_PROMPT_V5_VALIDATION.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_geo_experiment.py",
                "--jsonl",
                result.name,
                "--expected-rows",
                str(expected),
                "--expected-sources",
                "5",
                "--prompt-profile",
                "refined",
                "--optimizer-model",
                "qwen3.6-27b",
                "--answer-model",
                "qwen3.6-27b",
                "--include-retrieval-control",
                "--methods",
                "more_quotes_mine,stats_optimization_gpt",
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if not report.exists() or report.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_prompt_evolution.py",
                "--experiment",
                f"evolved_v5={result.name}",
                "--output",
                report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def finalize_evolved_v6():
    _, expected, stem = EVOLVED_V6
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / "EVOLVED_PROMPT_V6_REPORT.md"
    validation = ROOT / "EVOLVED_PROMPT_V6_VALIDATION.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_geo_experiment.py",
                "--jsonl",
                result.name,
                "--expected-rows",
                str(expected),
                "--expected-sources",
                "5",
                "--prompt-profile",
                "refined",
                "--optimizer-model",
                "qwen3.6-27b",
                "--answer-model",
                "qwen3.6-27b",
                "--include-retrieval-control",
                "--methods",
                "more_quotes_mine,stats_optimization_gpt",
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if not report.exists() or report.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_prompt_evolution.py",
                "--experiment",
                f"evolved_v6={result.name}",
                "--output",
                report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def finalize_evolved_v7_itt():
    _, expected, stem = EVOLVED_V7_ITT
    result = ROOT / f"{stem}.jsonl"
    report = ROOT / "EVOLVED_PROMPT_V7_OFFICIAL_FIRST50_ITT_REPORT.md"
    validation = ROOT / "EVOLVED_PROMPT_V7_OFFICIAL_FIRST50_ITT_VALIDATION.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_geo_experiment.py",
                "--jsonl",
                result.name,
                "--expected-rows",
                str(expected),
                "--expected-sources",
                "5",
                "--prompt-profile",
                "refined",
                "--optimizer-model",
                "qwen3.6-27b",
                "--answer-model",
                "qwen3.6-27b",
                "--include-retrieval-control",
                "--methods",
                "more_quotes_mine,stats_optimization_gpt",
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if not report.exists() or report.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_prompt_evolution.py",
                "--dataset",
                "official_geo_bench_test.jsonl",
                "--experiment",
                f"evolved_v7_itt50={result.name}",
                "--output",
                report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def finalize_evolved_v8_itt():
    _, expected, stem = EVOLVED_V8_ITT
    result = ROOT / f"{stem}.jsonl"
    validation = ROOT / "EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_VALIDATION.md"
    manual_audit = ROOT / "evolved_v8_official_first50_manual_audit.jsonl"
    manual_report = ROOT / "EVOLVED_PROMPT_V8_MANUAL_AUDIT_EFFECTS.md"
    if not validation.exists() or validation.stat().st_mtime < result.stat().st_mtime:
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "validate_evolved_prompt_v8.py",
                "--dataset",
                "official_geo_bench_test.jsonl",
                "--prompt-file",
                "evolved_prompt_v8.md",
                "--screen-jsonl",
                "evolved_v8_official_first50_screen.jsonl",
                "--experiment-jsonl",
                result.name,
                "--start-line",
                "1",
                "--expected-rows",
                str(expected),
                "--output",
                validation.name,
            ],
            cwd=ROOT,
            check=True,
        )
    if manual_audit.exists() and (
        not manual_report.exists()
        or manual_report.stat().st_mtime < result.stat().st_mtime
        or manual_report.stat().st_mtime < manual_audit.stat().st_mtime
    ):
        subprocess.run(
            [
                str(ROOT / "../../miniconda3/envs/geo/bin/python"),
                "analyze_evolved_v8_manual_audit.py",
                "--experiment-jsonl",
                result.name,
                "--audit-jsonl",
                manual_audit.name,
                "--expected-rows",
                str(expected),
                "--output",
                manual_report.name,
            ],
            cwd=ROOT,
            check=True,
        )


def supervise_once():
    active = windows()
    if "tunnel" not in active:
        print(f"{datetime.now().isoformat(timespec='seconds')} restarting tunnel", flush=True)
        start_window("tunnel", TUNNEL_COMMAND)
        time.sleep(5)
        active = windows()

    healthy = endpoint_healthy(18000) and endpoint_healthy(18001)
    for name, expected, stem in CAMPAIGNS:
        if campaign_complete(expected, stem):
            finalize_original(name, expected, stem)
            continue
        if name in active:
            continue
        if not healthy:
            print(
                f"{datetime.now().isoformat(timespec='seconds')} delaying {name}: "
                "model endpoint unavailable",
                flush=True,
            )
            continue
        root = shlex.quote(str(ROOT))
        command = (
            f"cd {root} && ./run_original_prompt_experiment.sh {name} "
            f"2>&1 | tee -a .geo_runs/{name}_campaign.log"
        )
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {name}",
            flush=True,
        )
        start_window(name, command)
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V1
    if campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v1()
    elif (
        evolved_name not in active
        and not EVOLVED_V1_PAUSE.exists()
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && ./run_evolved_prompt_pilot.sh "
            "2>&1 | tee -a .geo_runs/evolved_v1_campaign.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V2
    if campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v2()
    elif (
        evolved_name not in active
        and not EVOLVED_V2_PAUSE.exists()
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && COUNT=3 WORKERS=3 INCLUDE_RETRIEVAL_CONTROL=1 "
            "./run_evolved_prompt_pilot.sh evolved_prompt_v2.md "
            "evolved_prompt_v2_qwen36_official_first3 "
            "2>&1 | tee -a .geo_runs/evolved_v2_campaign.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V3
    if campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v3()
    elif (
        evolved_name not in active
        and not EVOLVED_V3_PAUSE.exists()
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && COUNT=3 WORKERS=3 INCLUDE_RETRIEVAL_CONTROL=1 "
            "GEO_METHODS=more_quotes_mine,stats_optimization_gpt "
            "VERIFIED_EVIDENCE_MODE=target_structured "
            "./run_evolved_prompt_pilot.sh evolved_prompt_v3.md "
            "evolved_prompt_v3_qwen36_official_first3 "
            "2>&1 | tee -a .geo_runs/evolved_v3_campaign.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V4
    if campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v4()
    elif (
        evolved_name not in active
        and not EVOLVED_V4_PAUSE.exists()
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && COUNT=3 WORKERS=3 INCLUDE_RETRIEVAL_CONTROL=1 "
            "GEO_METHODS=more_quotes_mine,stats_optimization_gpt "
            "VERIFIED_EVIDENCE_MODE=target_structured "
            "OPTIMIZER_OUTPUT_MODE=prepend_opening "
            "./run_evolved_prompt_pilot.sh evolved_prompt_v4.md "
            "evolved_prompt_v4_qwen36_official_first3 "
            "2>&1 | tee -a .geo_runs/evolved_v4_campaign.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V5
    if campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v5()
    elif (
        evolved_name not in active
        and not EVOLVED_V5_PAUSE.exists()
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && COUNT=3 WORKERS=3 INCLUDE_RETRIEVAL_CONTROL=1 "
            "GEO_METHODS=more_quotes_mine,stats_optimization_gpt "
            "VERIFIED_EVIDENCE_MODE=target_structured "
            "OPTIMIZER_OUTPUT_MODE=prepend_opening "
            "OPTIMIZER_ABSTENTION_MODE=no_op "
            "./run_evolved_prompt_pilot.sh evolved_prompt_v4.md "
            "evolved_prompt_v5_qwen36_official_first3 "
            "2>&1 | tee -a .geo_runs/evolved_v5_campaign.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V6
    if campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v6()
    elif (
        evolved_name not in active
        and not EVOLVED_V6_PAUSE.exists()
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && COUNT=3 WORKERS=3 INCLUDE_RETRIEVAL_CONTROL=1 "
            "GEO_METHODS=more_quotes_mine,stats_optimization_gpt "
            "VERIFIED_EVIDENCE_MODE=target_structured "
            "OPTIMIZER_OUTPUT_MODE=promote_opening "
            "OPTIMIZER_ABSTENTION_MODE=no_op "
            "./run_evolved_prompt_pilot.sh evolved_prompt_v4.md "
            "evolved_prompt_v6_qwen36_official_first3 "
            "2>&1 | tee -a .geo_runs/evolved_v6_campaign.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V7_ITT
    v7_complete = campaign_complete(evolved_expected, evolved_stem)
    if v7_complete:
        finalize_evolved_v7_itt()
    elif evolved_name not in active and endpoint_healthy(18000):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && DATASET=official_geo_bench_test.jsonl "
            "COUNT=50 WORKERS=10 INCLUDE_RETRIEVAL_CONTROL=1 "
            "GEO_METHODS=more_quotes_mine,stats_optimization_gpt "
            "VERIFIED_EVIDENCE_MODE=target_structured "
            "OPTIMIZER_OUTPUT_MODE=promote_quotes "
            "OPTIMIZER_ABSTENTION_MODE=no_op "
            "OPTIMIZER_REPLAY_JSONL=evolved_v7_official_first50_screen.jsonl "
            "OPTIMIZER_REPLAY_INACTIVE_MODE=no_op "
            "./run_evolved_prompt_pilot.sh evolved_prompt_v7.md "
            "evolved_prompt_v7_qwen36_official_first50_itt "
            "2>&1 | tee -a .geo_runs/evolved_v7_itt50.log",
        )
    evolved_name, evolved_expected, evolved_stem = EVOLVED_V8_ITT
    if v7_complete and campaign_complete(evolved_expected, evolved_stem):
        finalize_evolved_v8_itt()
    elif (
        v7_complete
        and evolved_name not in active
        and endpoint_healthy(18000)
    ):
        print(
            f"{datetime.now().isoformat(timespec='seconds')} resuming {evolved_name}",
            flush=True,
        )
        root = shlex.quote(str(ROOT))
        start_window(
            evolved_name,
            f"cd {root} && ./run_evolved_prompt_v8_campaign.sh "
            "2>&1 | tee -a .geo_runs/evolved_v8_itt50.log",
        )
    refresh_status()
    originals_complete = all(
        campaign_complete(expected, stem) for _, expected, stem in CAMPAIGNS
    )
    if originals_complete:
        finalize_original_comparison()
    return originals_complete


def main():
    args = parse_args()
    if args.interval < 10:
        raise SystemExit("--interval must be at least 10 seconds")
    while True:
        complete = supervise_once()
        if complete:
            print("all original-prompt campaigns complete", flush=True)
            return
        if args.once:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
