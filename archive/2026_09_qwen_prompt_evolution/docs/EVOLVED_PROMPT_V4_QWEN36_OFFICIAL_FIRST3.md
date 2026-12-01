# Split-model GEO Experiment

- Parallel query workers: `3`
- Requested filtered line range: `1-3`
- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `refined`
- Optimizer: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `3`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 3 | 6.753 | +0.0% | 0.000 | 33.3% |
| `baseline` | `simple_word` | 3 | 6.094 | +0.0% | 0.000 | 33.3% |
| `baseline` | `simple_pos` | 3 | 7.358 | +0.0% | 0.000 | 33.3% |
| `identity` | `simple_wordpos` | 3 | 6.753 | +0.0% | 0.000 | 33.3% |
| `identity` | `simple_word` | 3 | 6.094 | +0.0% | 0.000 | 33.3% |
| `identity` | `simple_pos` | 3 | 7.358 | +0.0% | 0.000 | 33.3% |
| `query_relevance_control` | `simple_wordpos` | 3 | 8.251 | +22.2% | 0.667 | 40.0% |
| `query_relevance_control` | `simple_word` | 3 | 8.177 | +34.2% | 0.667 | 40.0% |
| `query_relevance_control` | `simple_pos` | 3 | 8.210 | +11.6% | 0.667 | 40.0% |
| `more_quotes_mine` | `simple_wordpos` | 3 | 10.336 | +53.1% | 1.000 | 46.7% |
| `more_quotes_mine` | `simple_word` | 3 | 11.316 | +85.7% | 1.000 | 46.7% |
| `more_quotes_mine` | `simple_pos` | 3 | 10.367 | +40.9% | 1.000 | 46.7% |
| `stats_optimization_gpt` | `simple_wordpos` | 3 | 7.429 | +10.0% | 0.333 | 33.3% |
| `stats_optimization_gpt` | `simple_word` | 3 | 6.852 | +12.4% | 0.333 | 33.3% |
| `stats_optimization_gpt` | `simple_pos` | 3 | 7.537 | +2.4% | 0.333 | 33.3% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 3 | 0 | 0 | 0 |
| `query_relevance_control` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 |
