# Split-model GEO Experiment

- Parallel query workers: `10`
- Requested filtered line range: `1-50`
- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `refined`
- Optimizer: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `50`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 50 | 16.979 | +0.0% | 0.000 | 61.6% |
| `baseline` | `simple_word` | 50 | 17.720 | +0.0% | 0.000 | 61.6% |
| `baseline` | `simple_pos` | 50 | 17.429 | +0.0% | 0.000 | 61.6% |
| `identity` | `simple_wordpos` | 50 | 16.979 | +0.0% | 0.000 | 61.6% |
| `identity` | `simple_word` | 50 | 17.720 | +0.0% | 0.000 | 61.6% |
| `identity` | `simple_pos` | 50 | 17.429 | +0.0% | 0.000 | 61.6% |
| `query_relevance_control` | `simple_wordpos` | 50 | 18.199 | +7.2% | 0.240 | 62.4% |
| `query_relevance_control` | `simple_word` | 50 | 18.687 | +5.5% | 0.220 | 62.4% |
| `query_relevance_control` | `simple_pos` | 50 | 18.646 | +7.0% | 0.260 | 62.4% |
| `more_quotes_mine` | `simple_wordpos` | 50 | 17.015 | +0.2% | 0.140 | 62.4% |
| `more_quotes_mine` | `simple_word` | 50 | 17.331 | -2.2% | 0.120 | 62.4% |
| `more_quotes_mine` | `simple_pos` | 50 | 17.718 | +1.7% | 0.160 | 62.4% |
| `stats_optimization_gpt` | `simple_wordpos` | 50 | 16.828 | -0.9% | 0.040 | 60.0% |
| `stats_optimization_gpt` | `simple_word` | 50 | 17.535 | -1.0% | 0.060 | 60.0% |
| `stats_optimization_gpt` | `simple_pos` | 50 | 17.228 | -1.2% | 0.040 | 60.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 50 | 0 | 0 | 0 |
| `query_relevance_control` | 28 | 0 | 0 | 0 |
| `more_quotes_mine` | 36 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 43 | 0 | 0 | 0 |
