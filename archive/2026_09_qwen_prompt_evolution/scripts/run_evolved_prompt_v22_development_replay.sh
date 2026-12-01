#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" screen_evolved_prompt_v22_action_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v22.md \
  --start-line 401 \
  --count 50 \
  --selection-label audited_v21_replay \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V22_WORKERS:-8}" \
  --contract-max-tokens 1024 \
  --selector-max-tokens 1536 \
  --compactor-max-tokens 1536 \
  --auditor-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 500 \
  --max-ids 24 \
  --max-bundle-chars 12000 \
  --retries 5 \
  --timeout "${V22_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v22_calibrated_v21_audited_replay50.jsonl \
  --output-md EVOLVED_PROMPT_V22_CALIBRATED_V21_AUDITED_REPLAY50.md

"$python_bin" validate_evolved_prompt_v22_action_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v22.md \
  --screen-jsonl evolved_v22_calibrated_v21_audited_replay50.jsonl \
  --start-line 401 \
  --count 50 \
  --selection-label audited_v21_replay \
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
  --timeout "${V22_TIMEOUT:-1200}" \
  --output EVOLVED_PROMPT_V22_CALIBRATED_V21_AUDITED_REPLAY50_VALIDATION.md
