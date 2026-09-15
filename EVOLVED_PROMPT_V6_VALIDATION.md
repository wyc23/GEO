# GEO Experiment Validation

- Artifact: `evolved_prompt_v6_qwen36_official_first3.jsonl`
- Rows: `3/3`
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
| `identity` | 3/3 | 0/3 |
| `query_relevance_control` | 2/3 | 0/3 |
| `more_quotes_mine` | 2/3 | 0/3 |
| `stats_optimization_gpt` | 2/3 | 0/3 |
