#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" run_evolved_prompt_v20_answers.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v20.md \
  --screen-jsonl evolved_v20_resilient_official_dev50_screen.jsonl \
  --manual-audit evolved_v20_resilient_official_dev50_manual_audit.jsonl \
  --start-line 351 \
  --count 50 \
  --base-url "${ANSWER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${ANSWER_MODEL:-qwen3.6-27b}" \
  --workers "${V20_ANSWER_WORKERS:-10}" \
  --answer-temperature 0.5 \
  --num-completions 5 \
  --answer-max-tokens 4096 \
  --adaptive-max-tokens 32768 \
  --retries 5 \
  --timeout "${V20_ANSWER_TIMEOUT:-1200}" \
  --bootstrap-samples 20000 \
  --resume \
  --output-jsonl evolved_v20_qwen36_official_dev50_answers.jsonl \
  --output-md EVOLVED_PROMPT_V20_QWEN36_OFFICIAL_DEV50_REPORT.md

"$python_bin" validate_evolved_prompt_v20_answers.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v20.md \
  --screen-jsonl evolved_v20_resilient_official_dev50_screen.jsonl \
  --manual-audit evolved_v20_resilient_official_dev50_manual_audit.jsonl \
  --experiment-jsonl evolved_v20_qwen36_official_dev50_answers.jsonl \
  --start-line 351 \
  --expected-rows 50 \
  --base-url "${ANSWER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${ANSWER_MODEL:-qwen3.6-27b}" \
  --answer-temperature 0.5 \
  --num-completions 5 \
  --answer-max-tokens 4096 \
  --adaptive-max-tokens 32768 \
  --output EVOLVED_PROMPT_V20_QWEN36_OFFICIAL_DEV50_VALIDATION.md
