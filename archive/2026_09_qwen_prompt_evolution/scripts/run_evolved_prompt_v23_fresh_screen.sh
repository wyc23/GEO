#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
actual_prompt_sha="$($python_bin - <<'PY'
from hashlib import sha256
from pathlib import Path

print(sha256(Path("evolved_prompt_v23.md").read_bytes()).hexdigest())
PY
)"
expected_prompt_sha="92381c98777126c38e3e50a78a72b86a6d7c8aa46acd8de1946b08204e21d5cf"
if [[ "$actual_prompt_sha" != "$expected_prompt_sha" ]]; then
  printf 'Refusing fresh run: prompt SHA-256 is %s, expected %s\n' \
    "$actual_prompt_sha" "$expected_prompt_sha" >&2
  exit 1
fi

"$python_bin" screen_evolved_prompt_v23_action_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v23.md \
  --start-line 501 \
  --count 50 \
  --selection-label untouched_official_fresh \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V23_WORKERS:-8}" \
  --contract-max-tokens 1024 \
  --selector-max-tokens 1536 \
  --compactor-max-tokens 1536 \
  --auditor-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 500 \
  --max-ids 24 \
  --max-bundle-chars 12000 \
  --retries 5 \
  --timeout "${V23_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v23_robust_official_fresh50_screen.jsonl \
  --output-md EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FRESH50_SCREEN.md

"$python_bin" validate_evolved_prompt_v23_action_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v23.md \
  --screen-jsonl evolved_v23_robust_official_fresh50_screen.jsonl \
  --start-line 501 \
  --count 50 \
  --selection-label untouched_official_fresh \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --contract-max-tokens 1024 \
  --selector-max-tokens 1536 \
  --compactor-max-tokens 1536 \
  --auditor-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 500 \
  --max-ids 24 \
  --max-bundle-chars 12000 \
  --retries 5 \
  --timeout "${V23_TIMEOUT:-1200}" \
  --output EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_FRESH50_VALIDATION.md
