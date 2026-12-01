#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" screen_evolved_prompt_v15_utility.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v15.md \
  --start-line 101 \
  --count 20 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V15_WORKERS:-5}" \
  --optimizer-max-tokens 2048 \
  --adaptive-max-tokens 8192 \
  --max-unit-chars 900 \
  --max-target-chars 1600 \
  --retries 5 \
  --timeout "${V15_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v15_utility_official_dev20_screen.jsonl \
  --output-md EVOLVED_PROMPT_V15_UTILITY_OFFICIAL_DEV20_SCREEN.md

"$python_bin" validate_evolved_prompt_v15_utility.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v15.md \
  --screen-jsonl evolved_v15_utility_official_dev20_screen.jsonl \
  --start-line 101 \
  --count 20 \
  --optimizer-max-tokens 2048 \
  --adaptive-max-tokens 8192 \
  --max-unit-chars 900 \
  --max-target-chars 1600 \
  --output EVOLVED_PROMPT_V15_UTILITY_OFFICIAL_DEV20_SCREEN_VALIDATION.md
