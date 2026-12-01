#!/usr/bin/env bash
set -euo pipefail

target="${1:?usage: $0 official|b2b|b2c}"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_bin="${PYTHON_BIN:-$root/../../miniconda3/envs/geo/bin/python}"

case "$target" in
  official)
    dataset="official_geo_bench_test.jsonl"
    count=1000
    workers="${OFFICIAL_WORKERS:-24}"
    stem="original_prompt_qwen38u_official1000"
    ;;
  b2b)
    dataset="geo_bench_like_b2b_vendor_experiment.jsonl"
    count=105
    workers="${B2B_WORKERS:-8}"
    stem="original_prompt_qwen38u_b2b_vendor"
    ;;
  b2c)
    dataset="geo_bench_like_b2c_vendor_experiment.jsonl"
    count=123
    workers="${B2C_WORKERS:-8}"
    stem="original_prompt_qwen38u_b2c_vendor"
    ;;
  *)
    echo "unknown target: $target" >&2
    exit 2
    ;;
esac

cd "$root"
exec "$python_bin" run_geo_split_model_parallel.py \
  --dataset "$dataset" \
  --count "$count" \
  --workers "$workers" \
  --work-dir ".geo_runs/$stem" \
  --output-jsonl "$stem.jsonl" \
  --output-md "${stem^^}.md" \
  --answer-base-url "${ANSWER_BASE_URL:-http://127.0.0.1:18000/v1}" \
  --answer-model "${ANSWER_MODEL:-qwen3.6-27b}" \
  --optimizer-base-url "${OPTIMIZER_BASE_URL:-http://127.0.0.1:18001/v1}" \
  --optimizer-model "${OPTIMIZER_MODEL:-qwen3.8-27b-unsensored}" \
  --prompt-profile official \
  --answer-temperature 0.5 \
  --optimizer-temperature 0 \
  --answer-max-tokens 4096 \
  --optimizer-max-tokens 8192 \
  --optimizer-failure-mode no_op \
  --adaptive-max-tokens "${ADAPTIVE_MAX_TOKENS:-32768}" \
  --num-completions 5 \
  --retries 5 \
  --timeout "${REQUEST_TIMEOUT:-1200}" \
  --poll-seconds 60
