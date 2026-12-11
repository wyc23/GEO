#!/usr/bin/env python3
"""Watch current qoder campaign; automatically switch to OpenCode Go at 12 workers as soon as qoder hits quota/402/403/429 or stalls."""
import glob
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
RUN_DIR = ROOT / "experiments/task1027/full320_our_new_methods_v1"
STATUS_FILE = RUN_DIR / "status.json"
WATCHDOG_LOG = RUN_DIR / "failover_watchdog.log"


def now_iso() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def log(msg: str):
    line = f"[{now_iso()}] {msg}"
    print(line, flush=True)
    with WATCHDOG_LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def recent_quota_exhausted() -> tuple[bool, str]:
    """Scan active query call logs modified in last 10 mins for quota/402/403/429 failure bursts."""
    now = time.time()
    recent_4xx = 0
    for p in glob.glob(str(RUN_DIR / "queries/*/service_calls.jsonl")):
        if now - os.path.getmtime(p) > 600:
            continue
        try:
            lines = Path(p).read_text(encoding="utf-8").splitlines()[-8:]
            for l in lines:
                if not l.strip():
                    continue
                obj = json.loads(l)
                if obj.get("status") == "error":
                    codes = [a.get("status_code") for a in obj.get("attempts", [])]
                    if any(c in (401, 402, 403, 429) for c in codes):
                        return True, f"Terminal HTTP {codes} in {Path(p).parent.name}"
                    recent_4xx += 1
        except Exception:
            pass
    if recent_4xx >= 3:
        return True, f"{recent_4xx} recent terminal call errors"
    return False, ""


def main():
    log("Watchdog started: monitoring qoder run for quota exhaustion to auto-failover to OpenCode Go (12 workers)...")
    switched = False

    while True:
        if not STATUS_FILE.exists():
            time.sleep(20)
            continue
        st = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        phase = st.get("phase")
        done = st.get("completed_count", 0)
        failed = st.get("failed_count", 0)
        pid = st.get("pid", 0)

        if done >= 320 and phase == "complete" and failed == 0:
            log(f"All 320/320 queries completed with 0 failures! Watchdog exiting cleanly.")
            return

        if not switched:
            quota_hit, reason = recent_quota_exhausted()
            dead_incomplete = (not pid_alive(pid)) and done < 320
            if failed >= 1 or quota_hit or dead_incomplete:
                why = reason or (f"failed_count={failed}" if failed >= 1 else f"qoder pid {pid} exited at {done}/320")
                log(f"Triggering automatic failover from qoder -> OpenCode Go! Reason: {why} (completed so far: {done}/320)")
                if pid and pid_alive(pid):
                    log(f"Stopping qoder process PID {pid}...")
                    try:
                        os.kill(pid, signal.SIGTERM)
                        time.sleep(4)
                        if pid_alive(pid):
                            os.kill(pid, signal.SIGKILL)
                    except OSError:
                        pass

                log("Launching OpenCode Go (`deepseek-v4.1-flash`, 12 workers, max-inflight=12) to finish remaining queries...")
                switched = True
                cmd = [
                    sys.executable,
                    "-u",
                    str(Path(__file__).resolve().parent / "run_task1027_full320_new_methods.py"),
                    "--service",
                    "task1027/llm_service_opencode.md",
                    "--workers",
                    "12",
                    "--max-inflight",
                    "12",
                ]
                with (RUN_DIR / "run.log").open("a", encoding="utf-8") as rlog:
                    rlog.write(f"\n[{now_iso()}] === AUTO-SWITCHED TO OPENCODE GO (deepseek-v4.1-flash, 12 workers) ===\n")
                    rlog.flush()
                    rc = subprocess.call(cmd, cwd=str(ROOT), stdout=rlog, stderr=subprocess.STDOUT)
                log(f"OpenCode Go run finished with exit code {rc}.")
                return

        time.sleep(25)


if __name__ == "__main__":
    main()
