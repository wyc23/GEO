# Split-model GEO Experiment

- Parallel query workers: `10`
- Requested filtered line range: `1-10`
- Dataset: `evolved_v6_quote_active_dev10.jsonl`
- Dataset SHA-256: `53e7182a83195e1246d082ca1157d5d4e5b42fbff206a4f3d1f2a3c980fc9658`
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
| `baseline` | `simple_wordpos` | 10 | 27.616 | +0.0% | 0.000 | 100.0% |
| `baseline` | `simple_word` | 10 | 26.368 | +0.0% | 0.000 | 100.0% |
| `baseline` | `simple_pos` | 10 | 28.043 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_wordpos` | 10 | 27.616 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_word` | 10 | 26.368 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_pos` | 10 | 28.043 | +0.0% | 0.000 | 100.0% |
| `query_relevance_control` | `simple_wordpos` | 10 | 26.850 | -2.8% | 0.600 | 100.0% |
| `query_relevance_control` | `simple_word` | 10 | 25.289 | -4.1% | 0.500 | 100.0% |
| `query_relevance_control` | `simple_pos` | 10 | 26.327 | -6.1% | 0.500 | 100.0% |
| `more_quotes_mine` | `simple_wordpos` | 10 | 23.357 | -15.4% | 0.300 | 96.0% |
| `more_quotes_mine` | `simple_word` | 10 | 23.092 | -12.4% | 0.300 | 96.0% |
| `more_quotes_mine` | `simple_pos` | 10 | 24.039 | -14.3% | 0.300 | 96.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 10 | 25.677 | -7.0% | 0.300 | 100.0% |
| `stats_optimization_gpt` | `simple_word` | 10 | 25.058 | -5.0% | 0.400 | 100.0% |
| `stats_optimization_gpt` | `simple_pos` | 10 | 25.123 | -10.4% | 0.200 | 100.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 10 | 0 | 0 | 0 |
| `query_relevance_control` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 3 | 0 | 0 | 0 |
