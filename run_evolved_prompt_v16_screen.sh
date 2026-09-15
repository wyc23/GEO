#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" screen_evolved_prompt_v11_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v16.md \
  --start-line 151 \
  --count 50 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V16_WORKERS:-8}" \
  --optimizer-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 900 \
  --max-bundle-chars 2400 \
  --retries 5 \
  --timeout "${V16_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v16_answerable_official_dev50_screen.jsonl \
  --output-md EVOLVED_PROMPT_V16_ANSWERABLE_OFFICIAL_DEV50_SCREEN.md \
  --report-title "Evolved Prompt v16 Answerable-Target Development Screen"

"$python_bin" validate_evolved_prompt_v11_ids.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v16.md \
  --screen-jsonl evolved_v16_answerable_official_dev50_screen.jsonl \
  --start-line 151 \
  --count 50 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --optimizer-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --max-unit-chars 900 \
  --max-bundle-chars 2400 \
  --output EVOLVED_PROMPT_V16_ANSWERABLE_OFFICIAL_DEV50_SCREEN_VALIDATION.md \
  --report-title "Evolved Prompt v16 Answerable-Target Screen Validation"
