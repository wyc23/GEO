#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

cd "$root"
"$python_bin" run_evolved_prompt_v8_experiment.py \
  --phase all \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v8.md \
  --base-url "${ANSWER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --model "${ANSWER_MODEL:-qwen3.6-27b}" \
  --start-line 1 \
  --count 50 \
  --workers "${V8_WORKERS:-10}" \
  --answer-temperature 0.5 \
  --num-completions 5 \
  --answer-max-tokens 4096 \
  --optimizer-max-tokens 1024 \
  --adaptive-max-tokens 32768 \
  --max-evidence-chars 1200 \
  --verifier-repeats 2 \
  --retries 5 \
  --timeout "${V8_TIMEOUT:-1200}" \
  --resume \
  --screen-jsonl evolved_v8_official_first50_screen.jsonl \
  --screen-md EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_SCREEN.md \
  --output-jsonl evolved_prompt_v8_qwen36_official_first50.jsonl \
  --output-md EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_REPORT.md

"$python_bin" validate_evolved_prompt_v8.py \
  --dataset official_geo_bench_test.jsonl \
  --prompt-file evolved_prompt_v8.md \
  --screen-jsonl evolved_v8_official_first50_screen.jsonl \
  --experiment-jsonl evolved_prompt_v8_qwen36_official_first50.jsonl \
  --start-line 1 \
  --expected-rows 50 \
  --output EVOLVED_PROMPT_V8_OFFICIAL_FIRST50_VALIDATION.md

"$python_bin" analyze_evolved_v8_manual_audit.py \
  --experiment-jsonl evolved_prompt_v8_qwen36_official_first50.jsonl \
  --audit-jsonl evolved_v8_official_first50_manual_audit.jsonl \
  --expected-rows 50 \
  --output EVOLVED_PROMPT_V8_MANUAL_AUDIT_EFFECTS.md
