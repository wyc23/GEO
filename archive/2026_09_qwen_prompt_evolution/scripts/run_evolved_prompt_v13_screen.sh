#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" screen_evolved_prompt_v13_direct_answers.py \
  --dataset official_geo_bench_test.jsonl \
  --v11-screen evolved_v11_ids_official_heldout20_screen.jsonl \
  --v11-manual evolved_v11_ids_official_heldout20_manual_audit.jsonl \
  --prompt-file evolved_prompt_v13.md \
  --start-line 51 \
  --count 20 \
  --base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --workers "${V13_WORKERS:-8}" \
  --optimizer-max-tokens 1024 \
  --adaptive-max-tokens 4096 \
  --retries 5 \
  --timeout "${V13_TIMEOUT:-1200}" \
  --resume \
  --output-jsonl evolved_v13_direct_answer_dev20_screen.jsonl \
  --output-md EVOLVED_PROMPT_V13_DIRECT_ANSWER_DEV20_SCREEN.md

"$python_bin" validate_evolved_prompt_v13_direct_answers.py \
  --dataset official_geo_bench_test.jsonl \
  --v11-screen evolved_v11_ids_official_heldout20_screen.jsonl \
  --v11-manual evolved_v11_ids_official_heldout20_manual_audit.jsonl \
  --prompt-file evolved_prompt_v13.md \
  --screen-jsonl evolved_v13_direct_answer_dev20_screen.jsonl \
  --start-line 51 \
  --expected-rows 20 \
  --output EVOLVED_PROMPT_V13_DIRECT_ANSWER_DEV20_SCREEN_VALIDATION.md
