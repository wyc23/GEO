# Split-model GEO Experiment

- Parallel query workers: `10`
- Requested filtered line range: `1-10`
- Dataset: `evolved_v6_quote_strict_active_dev10.jsonl`
- Dataset SHA-256: `aeda16a714c0a290460d78c0d5ff1fc74d3f01ebcb0202f441a11a53b82040d3`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `refined`
- Optimizer: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `10`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 10 | 29.383 | +0.0% | 0.000 | 84.0% |
| `baseline` | `simple_word` | 10 | 28.657 | +0.0% | 0.000 | 84.0% |
| `baseline` | `simple_pos` | 10 | 31.612 | +0.0% | 0.000 | 84.0% |
| `identity` | `simple_wordpos` | 10 | 29.383 | +0.0% | 0.000 | 84.0% |
| `identity` | `simple_word` | 10 | 28.657 | +0.0% | 0.000 | 84.0% |
| `identity` | `simple_pos` | 10 | 31.612 | +0.0% | 0.000 | 84.0% |
| `query_relevance_control` | `simple_wordpos` | 10 | 28.647 | -2.5% | 0.400 | 90.0% |
| `query_relevance_control` | `simple_word` | 10 | 27.349 | -4.6% | 0.400 | 90.0% |
| `query_relevance_control` | `simple_pos` | 10 | 29.922 | -5.3% | 0.200 | 90.0% |
| `more_quotes_mine` | `simple_wordpos` | 10 | 28.687 | -2.4% | 0.500 | 90.0% |
| `more_quotes_mine` | `simple_word` | 10 | 27.559 | -3.8% | 0.500 | 90.0% |
| `more_quotes_mine` | `simple_pos` | 10 | 30.810 | -2.5% | 0.400 | 90.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 10 | 27.515 | -6.4% | 0.300 | 90.0% |
| `stats_optimization_gpt` | `simple_word` | 10 | 26.217 | -8.5% | 0.300 | 90.0% |
| `stats_optimization_gpt` | `simple_pos` | 10 | 29.574 | -6.4% | 0.200 | 90.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 10 | 0 | 0 | 0 |
| `query_relevance_control` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 1 | 0 | 0 | 0 |
