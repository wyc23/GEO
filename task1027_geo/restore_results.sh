#!/usr/bin/env bash
set -euo pipefail

PKG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$PKG_DIR/.." && pwd)"
cd "$ROOT_DIR"

declare -A RESTORE_MAP=(
  ["targets_all_reselected_v1.jsonl.zst"]="experiments/task1027/full_dataset_audit_v1/targets_all_reselected_v1.jsonl"
  ["audit_results_320q_3200sources.jsonl.zst"]="experiments/task1027/full_dataset_audit_v1/audit_results.jsonl"
  ["full320_8methods_objective_results.jsonl.zst"]="experiments/task1027/full320_8methods_objective_v1/results.jsonl"
  ["full320_our_new_methods_results.jsonl.zst"]="experiments/task1027/full320_our_new_methods_v1/results.jsonl"
  ["fast_iter32_new_methods_results.jsonl.zst"]="experiments/task1027/fast_iter32_new_methods_v1/results.jsonl"
  ["validation_5sources_vs_10sources_16q_results.jsonl.zst"]="experiments/task1027/validation_5sources_vs_10sources_32q_v1/results.jsonl"
  ["validation_short_answer_120w_16q_results.jsonl.zst"]="experiments/task1027/validation_answer_len_and_source_trim_16q_v1/short_answer_120w/results.jsonl"
  ["validation_trim_lowrel_sources_16q_results.jsonl.zst"]="experiments/task1027/validation_answer_len_and_source_trim_16q_v1/trim_lowrel_sources/results.jsonl"
)

for zname in "${!RESTORE_MAP[@]}"; do
  dst="${RESTORE_MAP[$zname]}"
  mkdir -p "$(dirname "$dst")"
  zstd --decompress --force "$PKG_DIR/artifacts/$zname" -o "$dst"
done

sha256sum --check "$PKG_DIR/artifacts/SHA256SUMS"
