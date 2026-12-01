# Split-model GEO Experiment

- Parallel query workers: `10`
- Requested filtered line range: `1-10`
- Dataset: `evolved_v7_quote_multi_active_dev10.jsonl`
- Dataset SHA-256: `5dbb1474f48dc11b16a2e22b6658c62b281dc774ae1ebfc4bdda87732fe3e9b9`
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
| `baseline` | `simple_wordpos` | 10 | 24.736 | +0.0% | 0.000 | 96.0% |
| `baseline` | `simple_word` | 10 | 24.934 | +0.0% | 0.000 | 96.0% |
| `baseline` | `simple_pos` | 10 | 25.128 | +0.0% | 0.000 | 96.0% |
| `identity` | `simple_wordpos` | 10 | 24.736 | +0.0% | 0.000 | 96.0% |
| `identity` | `simple_word` | 10 | 24.934 | +0.0% | 0.000 | 96.0% |
| `identity` | `simple_pos` | 10 | 25.128 | +0.0% | 0.000 | 96.0% |
| `query_relevance_control` | `simple_wordpos` | 10 | 28.477 | +15.1% | 0.800 | 98.0% |
| `query_relevance_control` | `simple_word` | 10 | 28.343 | +13.7% | 0.900 | 98.0% |
| `query_relevance_control` | `simple_pos` | 10 | 28.709 | +14.3% | 0.900 | 98.0% |
| `more_quotes_mine` | `simple_wordpos` | 10 | 26.804 | +8.4% | 0.600 | 96.0% |
| `more_quotes_mine` | `simple_word` | 10 | 26.237 | +5.2% | 0.500 | 96.0% |
| `more_quotes_mine` | `simple_pos` | 10 | 28.083 | +11.8% | 0.700 | 96.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 10 | 25.177 | +1.8% | 0.500 | 98.0% |
| `stats_optimization_gpt` | `simple_word` | 10 | 25.376 | +1.8% | 0.500 | 98.0% |
| `stats_optimization_gpt` | `simple_pos` | 10 | 25.858 | +2.9% | 0.500 | 98.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 10 | 0 | 0 | 0 |
| `query_relevance_control` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 4 | 0 | 0 | 0 |
