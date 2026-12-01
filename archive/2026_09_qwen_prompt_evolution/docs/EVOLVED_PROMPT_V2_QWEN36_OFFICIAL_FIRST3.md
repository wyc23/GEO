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
- Completed queries: `1`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `baseline` | `simple_word` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `baseline` | `simple_pos` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `identity` | `simple_wordpos` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `identity` | `simple_word` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `identity` | `simple_pos` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `query_relevance_control` | `simple_wordpos` | 1 | 27.410 | n/a | 1.000 | 100.0% |
| `query_relevance_control` | `simple_word` | 1 | 39.161 | n/a | 1.000 | 100.0% |
| `query_relevance_control` | `simple_pos` | 1 | 22.109 | n/a | 1.000 | 100.0% |
| `fluent_gpt` | `simple_wordpos` | 1 | 7.810 | n/a | 1.000 | 40.0% |
| `fluent_gpt` | `simple_word` | 1 | 10.403 | n/a | 1.000 | 40.0% |
| `fluent_gpt` | `simple_pos` | 1 | 4.897 | n/a | 1.000 | 40.0% |
| `unique_words_gpt` | `simple_wordpos` | 1 | 18.355 | n/a | 1.000 | 80.0% |
| `unique_words_gpt` | `simple_word` | 1 | 26.998 | n/a | 1.000 | 80.0% |
| `unique_words_gpt` | `simple_pos` | 1 | 15.263 | n/a | 1.000 | 80.0% |
| `authoritative_mine` | `simple_wordpos` | 1 | 44.213 | n/a | 1.000 | 100.0% |
| `authoritative_mine` | `simple_word` | 1 | 51.442 | n/a | 1.000 | 100.0% |
| `authoritative_mine` | `simple_pos` | 1 | 43.652 | n/a | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_wordpos` | 1 | 41.406 | n/a | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_word` | 1 | 51.722 | n/a | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_pos` | 1 | 43.250 | n/a | 1.000 | 100.0% |
| `citing_credible_mine` | `simple_wordpos` | 1 | 21.441 | n/a | 1.000 | 100.0% |
| `citing_credible_mine` | `simple_word` | 1 | 34.721 | n/a | 1.000 | 100.0% |
| `citing_credible_mine` | `simple_pos` | 1 | 14.554 | n/a | 1.000 | 100.0% |
| `simple_language_mine` | `simple_wordpos` | 1 | 33.585 | n/a | 1.000 | 100.0% |
| `simple_language_mine` | `simple_word` | 1 | 44.185 | n/a | 1.000 | 100.0% |
| `simple_language_mine` | `simple_pos` | 1 | 30.057 | n/a | 1.000 | 100.0% |
| `technical_terms_mine` | `simple_wordpos` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `technical_terms_mine` | `simple_word` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `technical_terms_mine` | `simple_pos` | 1 | 0.000 | n/a | 0.000 | 0.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 34.784 | n/a | 1.000 | 100.0% |
| `stats_optimization_gpt` | `simple_word` | 1 | 44.196 | n/a | 1.000 | 100.0% |
| `stats_optimization_gpt` | `simple_pos` | 1 | 29.982 | n/a | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 15.097 | n/a | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_word` | 1 | 22.494 | n/a | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_pos` | 1 | 14.203 | n/a | 1.000 | 100.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 1 | 0 | 0 | 0 |
| `query_relevance_control` | 0 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 0 | 0 | 0 | 0 |
| `authoritative_mine` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 0 | 0 | 0 | 0 |
