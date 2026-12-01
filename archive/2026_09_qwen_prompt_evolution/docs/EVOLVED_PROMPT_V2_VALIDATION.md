# GEO Experiment Validation

- Artifact: `evolved_prompt_v2_qwen36_official_first3.jsonl`
- Rows: `1/1`
- Expected sources per row: `5`
- Prompt profile: `refined`
- Optimizer: `qwen3.6-27b`
- Answer model: `qwen3.6-27b`
- Validation: `PASS`
- Additional retry attempts: `0`
- Optimizer length finishes: `0`
- Answer length finishes: `0`
- Unrecovered optimizer length finishes: `0`
- Unrecovered answer length finishes: `0`

## Method Execution

| Method | No-op | Refusal |
|---|---:|---:|
| `identity` | 1/1 | 0/1 |
| `query_relevance_control` | 0/1 | 0/1 |
| `fluent_gpt` | 0/1 | 0/1 |
| `unique_words_gpt` | 0/1 | 0/1 |
| `authoritative_mine` | 0/1 | 0/1 |
| `more_quotes_mine` | 0/1 | 0/1 |
| `citing_credible_mine` | 0/1 | 0/1 |
| `simple_language_mine` | 0/1 | 0/1 |
| `technical_terms_mine` | 0/1 | 0/1 |
| `stats_optimization_gpt` | 0/1 | 0/1 |
| `seo_optimize_mine2` | 0/1 | 0/1 |
