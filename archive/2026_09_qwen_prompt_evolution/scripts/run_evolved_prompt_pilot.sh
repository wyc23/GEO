#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
prompt_file="${1:-evolved_prompt_v1.md}"
stem="${2:-evolved_prompt_v1_qwen36_official_first10}"
count="${COUNT:-10}"
workers="${WORKERS:-4}"
dataset="${DATASET:-official_geo_bench_test.jsonl}"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"
extra_args=()
if [[ "${INCLUDE_RETRIEVAL_CONTROL:-0}" == "1" ]]; then
  extra_args+=(--include-retrieval-control)
fi
if [[ -n "${GEO_METHODS:-}" ]]; then
  extra_args+=(--methods "$GEO_METHODS")
fi
if [[ -n "${OPTIMIZER_REPLAY_JSONL:-}" ]]; then
  extra_args+=(--optimizer-replay-jsonl "$OPTIMIZER_REPLAY_JSONL")
  extra_args+=(--optimizer-replay-inactive-mode "${OPTIMIZER_REPLAY_INACTIVE_MODE:-keep}")
fi

cd "$root"
"$python_bin" run_geo_split_model_parallel.py \
  --dataset "$dataset" \
  --count "$count" \
  --workers "$workers" \
  --work-dir ".geo_runs/$stem" \
  --output-jsonl "$stem.jsonl" \
  --output-md "${stem^^}.md" \
  --answer-base-url "${ANSWER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --answer-model "${ANSWER_MODEL:-qwen3.6-27b}" \
  --optimizer-base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --optimizer-model "${OPTIMIZER_MODEL:-qwen3.6-27b}" \
  --prompt-profile refined \
  --prompt-file "$prompt_file" \
  --verified-evidence-mode "${VERIFIED_EVIDENCE_MODE:-target_raw}" \
  --answer-temperature 0.5 \
  --optimizer-temperature 0 \
  --optimizer-output-mode "${OPTIMIZER_OUTPUT_MODE:-full_source}" \
  --optimizer-abstention-mode "${OPTIMIZER_ABSTENTION_MODE:-keep_output}" \
  --answer-max-tokens 4096 \
  --optimizer-max-tokens 8192 \
  --num-completions 5 \
  --retries 5 \
  --timeout 600 \
  --poll-seconds 60 \
  "${extra_args[@]}"

if [[ "$prompt_file" == "evolved_prompt_v1.md" && "$count" == "10" ]]; then
  "$python_bin" analyze_prompt_evolution.py \
    --experiment refined_v0=official_geo_refined_qwen36_first10_diagnostics.jsonl \
    --experiment "evolved_v1=$stem.jsonl" \
    --output EVOLVED_PROMPT_V1_REPORT.md
fi
