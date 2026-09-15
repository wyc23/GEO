# GEO Experiment Validation

- Artifact: `evolved_prompt_v7_qwen36_official_first50_itt.jsonl`
- Rows: `50/50`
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
- Audited optimizer failures mapped to no-op: `0`

## Method Execution

| Method | No-op | Refusal | Optimizer failure |
|---|---:|---:|---:|
| `identity` | 50/50 | 0/50 | 0/50 |
| `query_relevance_control` | 28/50 | 0/50 | 0/50 |
| `more_quotes_mine` | 36/50 | 0/50 | 0/50 |
| `stats_optimization_gpt` | 43/50 | 0/50 | 0/50 |
