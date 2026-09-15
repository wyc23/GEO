# GEO Experiment Validation

- Artifact: `original_prompt_qwen38u_official1000.jsonl`
- Rows: `1000/1000`
- Expected sources per row: `variable`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored`
- Answer model: `qwen3.6-27b`
- Validation: `PASS`
- Additional retry attempts: `13`
- Optimizer length finishes: `15`
- Answer length finishes: `1`
- Unrecovered optimizer length finishes: `0`
- Unrecovered answer length finishes: `0`
- Audited optimizer failures mapped to no-op: `3`

## Method Execution

| Method | No-op | Refusal | Optimizer failure |
|---|---:|---:|---:|
| `identity` | 1000/1000 | 0/1000 | 0/1000 |
| `fluent_gpt` | 0/1000 | 0/1000 | 0/1000 |
| `unique_words_gpt` | 1/1000 | 0/1000 | 1/1000 |
| `authoritative_mine` | 33/1000 | 0/1000 | 0/1000 |
| `more_quotes_mine` | 44/1000 | 0/1000 | 1/1000 |
| `citing_credible_mine` | 168/1000 | 0/1000 | 0/1000 |
| `simple_language_mine` | 9/1000 | 0/1000 | 0/1000 |
| `technical_terms_mine` | 26/1000 | 0/1000 | 0/1000 |
| `stats_optimization_gpt` | 7/1000 | 0/1000 | 0/1000 |
| `seo_optimize_mine2` | 69/1000 | 0/1000 | 1/1000 |
