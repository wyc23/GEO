# GEO Experiment Validation

- Artifact: `evolved_prompt_v7_qwen36_quote_multi_replay_dev10.jsonl`
- Rows: `10/10`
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
| `identity` | 10/10 | 0/10 |
| `query_relevance_control` | 0/10 | 0/10 |
| `more_quotes_mine` | 0/10 | 0/10 |
| `stats_optimization_gpt` | 4/10 | 0/10 |
