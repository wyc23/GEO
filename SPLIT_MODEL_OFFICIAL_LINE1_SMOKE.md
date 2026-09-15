# Split-model GEO Experiment

- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored` at `http://127.0.0.1:18001/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `1`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `baseline` | `simple_word` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `baseline` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `identity` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `identity` | `simple_word` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `identity` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `fluent_gpt` | `simple_wordpos` | 1 | 6.157 | +0.0% | 1.000 | 40.0% |
| `fluent_gpt` | `simple_word` | 1 | 7.175 | +0.0% | 1.000 | 40.0% |
| `fluent_gpt` | `simple_pos` | 1 | 6.302 | +0.0% | 1.000 | 40.0% |
| `unique_words_gpt` | `simple_wordpos` | 1 | 4.000 | +0.0% | 1.000 | 20.0% |
| `unique_words_gpt` | `simple_word` | 1 | 4.000 | +0.0% | 1.000 | 20.0% |
| `unique_words_gpt` | `simple_pos` | 1 | 4.000 | +0.0% | 1.000 | 20.0% |
| `authoritative_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `authoritative_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `authoritative_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `more_quotes_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `more_quotes_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `more_quotes_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `citing_credible_mine` | `simple_wordpos` | 1 | 2.147 | +0.0% | 1.000 | 20.0% |
| `citing_credible_mine` | `simple_word` | 1 | 3.151 | +0.0% | 1.000 | 20.0% |
| `citing_credible_mine` | `simple_pos` | 1 | 2.302 | +0.0% | 1.000 | 20.0% |
| `simple_language_mine` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `simple_language_mine` | `simple_word` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `simple_language_mine` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `technical_terms_mine` | `simple_wordpos` | 1 | 1.901 | +0.0% | 1.000 | 20.0% |
| `technical_terms_mine` | `simple_word` | 1 | 2.667 | +0.0% | 1.000 | 20.0% |
| `technical_terms_mine` | `simple_pos` | 1 | 1.535 | +0.0% | 1.000 | 20.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 8.000 | +0.0% | 1.000 | 40.0% |
| `stats_optimization_gpt` | `simple_word` | 1 | 8.000 | +0.0% | 1.000 | 40.0% |
| `stats_optimization_gpt` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 40.0% |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `seo_optimize_mine2` | `simple_word` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |
| `seo_optimize_mine2` | `simple_pos` | 1 | 0.000 | +0.0% | 0.000 | 0.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|
| `identity` | 1 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 0 | 0 | 0 | 0 |
| `authoritative_mine` | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | 1 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 0 | 0 | 0 | 0 |
