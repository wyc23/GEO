#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" run_evolved_prompt_v12_extract_replay.py \
  --dataset official_geo_bench_test.jsonl \
  --v11-jsonl evolved_prompt_v11_qwen36_official_heldout20.jsonl \
  --screen-jsonl evolved_v11_ids_official_heldout20_screen.jsonl \
  --manual-audit evolved_v11_ids_official_heldout20_manual_audit.jsonl \
  --base-url "${ANSWER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${ANSWER_MODEL:-qwen3.6-27b}" \
  --start-line 51 \
  --count 20 \
  --workers "${V12_WORKERS:-10}" \
  --answer-temperature 0.5 \
  --num-completions 5 \
  --answer-max-tokens 4096 \
  --adaptive-max-tokens 32768 \
  --retries 5 \
  --timeout "${V12_TIMEOUT:-1200}" \
  --bootstrap-samples 20000 \
  --resume \
  --output-jsonl evolved_prompt_v12_qwen36_extract_dev20.jsonl \
  --output-md EVOLVED_PROMPT_V12_QWEN36_EXTRACT_DEV20_REPORT.md

"$python_bin" validate_evolved_prompt_v12_extract.py \
  --dataset official_geo_bench_test.jsonl \
  --v11-jsonl evolved_prompt_v11_qwen36_official_heldout20.jsonl \
  --screen-jsonl evolved_v11_ids_official_heldout20_screen.jsonl \
  --manual-audit evolved_v11_ids_official_heldout20_manual_audit.jsonl \
  --experiment-jsonl evolved_prompt_v12_qwen36_extract_dev20.jsonl \
  --start-line 51 \
  --expected-rows 20 \
  --output EVOLVED_PROMPT_V12_QWEN36_EXTRACT_DEV20_VALIDATION.md
