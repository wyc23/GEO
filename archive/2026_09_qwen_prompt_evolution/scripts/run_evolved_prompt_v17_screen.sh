#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" screen_evolved_prompt_v17_contract_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v17.md \
  --start-line 201 \
  --count 50 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V17_WORKERS:-8}" \
  --contract-max-tokens 768 \
  --selector-max-tokens 1536 \
  --auditor-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 500 \
  --max-ids 6 \
  --max-bundle-chars 2400 \
  --retries 5 \
  --timeout "${V17_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v17_contract_official_dev50_screen.jsonl \
  --output-md EVOLVED_PROMPT_V17_CONTRACT_OFFICIAL_DEV50_SCREEN.md

"$python_bin" validate_evolved_prompt_v17_contract_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v17.md \
  --screen-jsonl evolved_v17_contract_official_dev50_screen.jsonl \
  --start-line 201 \
  --count 50 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --contract-max-tokens 768 \
  --selector-max-tokens 1536 \
  --auditor-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 500 \
  --max-ids 6 \
  --max-bundle-chars 2400 \
  --retries 5 \
  --timeout "${V17_TIMEOUT:-1200}" \
  --output EVOLVED_PROMPT_V17_CONTRACT_OFFICIAL_DEV50_VALIDATION.md
