# Evolved Prompt v23 Full Development Audit

## Scope

- Prompt: `evolved_prompt_v23.md`
- Frozen SHA-256: `92381c98777126c38e3e50a78a72b86a6d7c8aa46acd8de1946b08204e21d5cf`
- Dataset: `official_geo_bench_test.jsonl`
- Fully audited development rows: `401-500`
- Untouched fresh rows reserved after this decision: `501-550`
- Optimizer: Qwen3.6, temperature zero
- Answer-model calls: `0`

The 100-row result is the union of two independently reconstructed and validated
50-row screens. Keeping the split artifacts avoids rewriting or duplicating the
large raw prompt/response records.

## Combined Result

| Measure | Result |
|---|---:|
| Completed rows | `100/100` |
| Machine-active selections | `64` |
| Manually answerable targets | `70` |
| Valid active selections | `63` |
| Active incomplete or inapplicable selections | `1` |
| Answerable targets missed by the final gate | `7` |
| Precision | `98.4%` |
| Recall | `90.0%` |
| F1 | `94.0%` |
| Selection compaction repairs / rounds | `4 / 4` |
| Successful API batches | `341` |
| Request / length / final constraint failures | `0 / 0 / 0` |

Active failure: line `407` selected only a paragraph saying an unnamed company
sells and markets PEZ products. It omitted the adjacent paragraph that names PEZ
Candy, Inc. and did not establish manufacturing.

Answerable misses: lines `407`, `434`, `446`, `447`, `458`, `484`, and `500`.
The remaining errors are dominated by conservative abstention or auditor rejection,
not malformed output, truncation, or unsupported active execution.

## Split Artifacts

| Rows | Screen | Manual audit | Reconstruction validation | Audit report |
|---|---|---|---|---|
| `401-450` | `evolved_v23_robust_official_dev401_450_screen.jsonl` | `evolved_v23_robust_official_dev401_450_manual_audit.jsonl` | `EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_DEV401_450_VALIDATION.md` | `EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_DEV401_450_AUDIT.md` |
| `451-500` | `evolved_v23_robust_official_dev50_screen.jsonl` | `evolved_v23_robust_official_dev50_manual_audit.jsonl` | `EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_DEV50_VALIDATION.md` | `EVOLVED_PROMPT_V23_ROBUST_OFFICIAL_DEV50_AUDIT.md` |

Both reconstruction validators pass with zero failed checks: `3769/3769` for
401-450 and `3744/3744` for 451-500.

## Frozen Decision

All development gates pass: precision is at least 90%, recall is at least 70%,
there are at least ten valid active selections, and the execution-failure counts
are all zero. The prompt hash above is frozen without editing the prompt file.
Run one screen on untouched official rows 501-550 next. Do not call the answer
model until that fresh screen is independently reconstructed, manually audited,
and passes the same gate.
