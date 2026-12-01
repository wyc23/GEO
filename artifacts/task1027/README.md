# Versioned `task1027` Experiment Results (`artifacts/task1027/`)

This directory stores Zstandard-compressed (`.jsonl.zst`) complete raw experiment outputs (including every `optimized_target` webpage rewrite, all 5 sampled answers per condition, and deterministic metric evaluations) needed to reproduce [`TASK1027_FINAL_REPORT_CN.md`](../../TASK1027_FINAL_REPORT_CN.md).

Run from repository root to restore all files to their exact `experiments/task1027/...` paths and verify SHA-256 checksums:

```bash
./restore_task1027_results.sh
```

| Archive | Restored Path | Rows | Compressed Size | Uncompressed SHA-256 | Description |
|---|---|---:|---:|---|---|
| `targets_all_reselected_v1.jsonl.zst` | `experiments/task1027/full_dataset_audit_v1/targets_all_reselected_v1.jsonl` | 320 | `0.03 MB` | `de842fe66b779317...` | 320 queries reselected target pairs & quality tiers |
| `audit_results_320q_3200sources.jsonl.zst` | `experiments/task1027/full_dataset_audit_v1/audit_results.jsonl` | 320 | `0.51 MB` | `38effdf89894c449...` | 320 queries / 3,200 sources full LLM+deterministic audit |
| `full320_8methods_objective_results.jsonl.zst` | `experiments/task1027/full320_8methods_objective_v1/results.jsonl` | 5760 | `19.68 MB` | `81a07cc0ae93bd7b...` | 320 queries × 8 legacy GEO methods × A/B (5,760 rows) |
| `full320_our_new_methods_results.jsonl.zst` | `experiments/task1027/full320_our_new_methods_v1/results.jsonl` | 1920 | `8.06 MB` | `6b44b8d216710f46...` | 320 queries × 2 novel GEO methods × A/B (1,920 rows) |
| `fast_iter32_new_methods_results.jsonl.zst` | `experiments/task1027/fast_iter32_new_methods_v1/results.jsonl` | 320 | `1.84 MB` | `f41f58cc6710facf...` | 32 queries fenced legacy fixes + 2 novel methods iteration |
| `validation_5sources_vs_10sources_16q_results.jsonl.zst` | `experiments/task1027/validation_5sources_vs_10sources_32q_v1/results.jsonl` | 352 | `0.86 MB` | `12eca5d6c2748d6e...` | 16 representative queries 5-source controlled validation (352 rows) |
| `validation_short_answer_120w_16q_results.jsonl.zst` | `experiments/task1027/validation_answer_len_and_source_trim_16q_v1/short_answer_120w/results.jsonl` | 352 | `0.46 MB` | `55de3fee2f23e599...` | 16 representative queries short-answer (~109w) validation (352 rows) |
| `validation_trim_lowrel_sources_16q_results.jsonl.zst` | `experiments/task1027/validation_answer_len_and_source_trim_16q_v1/trim_lowrel_sources/results.jsonl` | 352 | `0.95 MB` | `cb61c81dc14f539f...` | 16 representative queries trimmed low-relevance sources validation (352 rows) |
