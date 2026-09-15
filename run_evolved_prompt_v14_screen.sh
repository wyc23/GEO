#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" screen_evolved_prompt_v14_contrastive.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v14.md \
  --start-line 71 \
  --count 10 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V14_WORKERS:-5}" \
  --optimizer-max-tokens 2048 \
  --adaptive-max-tokens 8192 \
  --max-unit-chars 900 \
  --max-target-chars 1600 \
  --retries 5 \
  --timeout "${V14_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v14_contrastive_official_dev10_screen.jsonl \
  --output-md EVOLVED_PROMPT_V14_CONTRASTIVE_OFFICIAL_DEV10_SCREEN.md

"$python_bin" validate_evolved_prompt_v14_contrastive.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v14.md \
  --screen-jsonl evolved_v14_contrastive_official_dev10_screen.jsonl \
  --start-line 71 \
  --count 10 \
  --optimizer-max-tokens 2048 \
  --adaptive-max-tokens 8192 \
  --max-unit-chars 900 \
  --max-target-chars 1600 \
  --output EVOLVED_PROMPT_V14_CONTRASTIVE_OFFICIAL_DEV10_SCREEN_VALIDATION.md
