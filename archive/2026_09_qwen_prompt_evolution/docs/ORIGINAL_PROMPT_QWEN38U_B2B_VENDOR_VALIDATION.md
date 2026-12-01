# GEO Experiment Validation

- Artifact: `original_prompt_qwen38u_b2b_vendor.jsonl`
- Rows: `105/105`
- Expected sources per row: `10`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored`
- Answer model: `qwen3.6-27b`
- Validation: `PASS`
- Additional retry attempts: `0`
- Optimizer length finishes: `0`
- Answer length finishes: `0`
- Unrecovered optimizer length finishes: `0`
- Unrecovered answer length finishes: `0`
- Audited optimizer failures mapped to no-op: `0`

## Method Execution

| Method | No-op | Refusal | Optimizer failure |
|---|---:|---:|---:|
| `identity` | 105/105 | 0/105 | 0/105 |
| `fluent_gpt` | 0/105 | 0/105 | 0/105 |
| `unique_words_gpt` | 0/105 | 0/105 | 0/105 |
| `authoritative_mine` | 0/105 | 0/105 | 0/105 |
| `more_quotes_mine` | 1/105 | 0/105 | 0/105 |
| `citing_credible_mine` | 0/105 | 0/105 | 0/105 |
| `simple_language_mine` | 0/105 | 0/105 | 0/105 |
| `technical_terms_mine` | 2/105 | 0/105 | 0/105 |
| `stats_optimization_gpt` | 0/105 | 0/105 | 0/105 |
| `seo_optimize_mine2` | 1/105 | 0/105 | 0/105 |
