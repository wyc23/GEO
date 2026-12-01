# Split-model GEO Experiment

- Parallel query workers: `8`
- Requested filtered line range: `1-123`
- Dataset: `geo_bench_like_b2c_vendor_experiment.jsonl`
- Dataset SHA-256: `66085579c5a24eec57aa8bf039e0f5782a9bc77ab48dbd15864336d564d0cdd7`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored` at `http://127.0.0.1:18001/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `120`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 120 | 10.422 | +0.0% | 0.000 | 67.0% |
| `baseline` | `simple_word` | 120 | 10.074 | +0.0% | 0.000 | 67.0% |
| `baseline` | `simple_pos` | 120 | 10.311 | +0.0% | 0.000 | 67.0% |
| `identity` | `simple_wordpos` | 120 | 10.422 | +0.0% | 0.000 | 67.0% |
| `identity` | `simple_word` | 120 | 10.074 | +0.0% | 0.000 | 67.0% |
| `identity` | `simple_pos` | 120 | 10.311 | +0.0% | 0.000 | 67.0% |
| `fluent_gpt` | `simple_wordpos` | 120 | 11.839 | +13.6% | 0.533 | 71.5% |
| `fluent_gpt` | `simple_word` | 120 | 11.517 | +14.3% | 0.575 | 71.5% |
| `fluent_gpt` | `simple_pos` | 120 | 11.933 | +15.7% | 0.592 | 71.5% |
| `unique_words_gpt` | `simple_wordpos` | 120 | 9.434 | -9.5% | 0.350 | 63.0% |
| `unique_words_gpt` | `simple_word` | 120 | 9.063 | -10.0% | 0.358 | 63.0% |
| `unique_words_gpt` | `simple_pos` | 120 | 9.536 | -7.5% | 0.358 | 63.0% |
| `authoritative_mine` | `simple_wordpos` | 120 | 11.189 | +7.4% | 0.533 | 69.7% |
| `authoritative_mine` | `simple_word` | 120 | 10.861 | +7.8% | 0.500 | 69.7% |
| `authoritative_mine` | `simple_pos` | 120 | 11.261 | +9.2% | 0.525 | 69.7% |
| `more_quotes_mine` | `simple_wordpos` | 120 | 13.036 | +25.1% | 0.667 | 75.2% |
| `more_quotes_mine` | `simple_word` | 120 | 12.572 | +24.8% | 0.658 | 75.2% |
| `more_quotes_mine` | `simple_pos` | 120 | 12.842 | +24.5% | 0.633 | 75.2% |
| `citing_credible_mine` | `simple_wordpos` | 120 | 11.149 | +7.0% | 0.592 | 71.0% |
| `citing_credible_mine` | `simple_word` | 120 | 10.747 | +6.7% | 0.575 | 71.0% |
| `citing_credible_mine` | `simple_pos` | 120 | 11.081 | +7.5% | 0.608 | 71.0% |
| `simple_language_mine` | `simple_wordpos` | 120 | 10.832 | +3.9% | 0.492 | 67.3% |
| `simple_language_mine` | `simple_word` | 120 | 10.702 | +6.2% | 0.500 | 67.3% |
| `simple_language_mine` | `simple_pos` | 120 | 10.737 | +4.1% | 0.508 | 67.3% |
| `technical_terms_mine` | `simple_wordpos` | 120 | 10.456 | +0.3% | 0.400 | 63.3% |
| `technical_terms_mine` | `simple_word` | 120 | 10.134 | +0.6% | 0.400 | 63.3% |
| `technical_terms_mine` | `simple_pos` | 120 | 10.311 | +0.0% | 0.408 | 63.3% |
| `stats_optimization_gpt` | `simple_wordpos` | 120 | 12.368 | +18.7% | 0.633 | 73.3% |
| `stats_optimization_gpt` | `simple_word` | 120 | 12.111 | +20.2% | 0.675 | 73.3% |
| `stats_optimization_gpt` | `simple_pos` | 120 | 12.408 | +20.3% | 0.633 | 73.3% |
| `seo_optimize_mine2` | `simple_wordpos` | 120 | 10.856 | +4.2% | 0.492 | 69.2% |
| `seo_optimize_mine2` | `simple_word` | 120 | 10.572 | +4.9% | 0.492 | 69.2% |
| `seo_optimize_mine2` | `simple_pos` | 120 | 10.941 | +6.1% | 0.492 | 69.2% |

## Execution Quality

| Method | No-op | Refusal | Optimizer failure | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|---:|
| `identity` | 120 | 0 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 0 | 0 | 0 | 0 | 0 |
| `authoritative_mine` | 0 | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | 2 | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 0 | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | 2 | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 1 | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 3 | 0 | 0 | 0 | 0 |
