# Split-model GEO Experiment

- Parallel query workers: `24`
- Requested filtered line range: `1-1000`
- Dataset: `official_geo_bench_test.jsonl`
- Dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored` at `http://127.0.0.1:18001/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `1000`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.
Target cited is the fraction of answers containing the target source's literal `[n]` marker.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1000 | 19.777 | +0.0% | 0.000 | 76.8% |
| `baseline` | `simple_word` | 1000 | 19.884 | +0.0% | 0.000 | 76.8% |
| `baseline` | `simple_pos` | 1000 | 19.735 | +0.0% | 0.000 | 76.8% |
| `identity` | `simple_wordpos` | 1000 | 19.777 | +0.0% | 0.000 | 76.8% |
| `identity` | `simple_word` | 1000 | 19.884 | +0.0% | 0.000 | 76.8% |
| `identity` | `simple_pos` | 1000 | 19.735 | +0.0% | 0.000 | 76.8% |
| `fluent_gpt` | `simple_wordpos` | 1000 | 21.026 | +6.3% | 0.524 | 78.5% |
| `fluent_gpt` | `simple_word` | 1000 | 21.119 | +6.2% | 0.522 | 78.5% |
| `fluent_gpt` | `simple_pos` | 1000 | 20.943 | +6.1% | 0.517 | 78.5% |
| `unique_words_gpt` | `simple_wordpos` | 1000 | 18.084 | -8.6% | 0.363 | 74.0% |
| `unique_words_gpt` | `simple_word` | 1000 | 18.386 | -7.5% | 0.379 | 74.0% |
| `unique_words_gpt` | `simple_pos` | 1000 | 18.075 | -8.4% | 0.373 | 74.0% |
| `authoritative_mine` | `simple_wordpos` | 1000 | 20.331 | +2.8% | 0.491 | 78.0% |
| `authoritative_mine` | `simple_word` | 1000 | 20.322 | +2.2% | 0.485 | 78.0% |
| `authoritative_mine` | `simple_pos` | 1000 | 20.236 | +2.5% | 0.480 | 78.0% |
| `more_quotes_mine` | `simple_wordpos` | 1000 | 21.985 | +11.2% | 0.563 | 80.5% |
| `more_quotes_mine` | `simple_word` | 1000 | 22.284 | +12.1% | 0.587 | 80.5% |
| `more_quotes_mine` | `simple_pos` | 1000 | 22.032 | +11.6% | 0.580 | 80.5% |
| `citing_credible_mine` | `simple_wordpos` | 1000 | 20.751 | +4.9% | 0.471 | 80.2% |
| `citing_credible_mine` | `simple_word` | 1000 | 20.903 | +5.1% | 0.473 | 80.2% |
| `citing_credible_mine` | `simple_pos` | 1000 | 20.789 | +5.3% | 0.458 | 80.2% |
| `simple_language_mine` | `simple_wordpos` | 1000 | 20.216 | +2.2% | 0.486 | 78.6% |
| `simple_language_mine` | `simple_word` | 1000 | 20.403 | +2.6% | 0.491 | 78.6% |
| `simple_language_mine` | `simple_pos` | 1000 | 20.135 | +2.0% | 0.494 | 78.6% |
| `technical_terms_mine` | `simple_wordpos` | 1000 | 19.944 | +0.8% | 0.453 | 77.9% |
| `technical_terms_mine` | `simple_word` | 1000 | 20.108 | +1.1% | 0.457 | 77.9% |
| `technical_terms_mine` | `simple_pos` | 1000 | 19.977 | +1.2% | 0.464 | 77.9% |
| `stats_optimization_gpt` | `simple_wordpos` | 1000 | 22.594 | +14.2% | 0.623 | 81.2% |
| `stats_optimization_gpt` | `simple_word` | 1000 | 22.819 | +14.8% | 0.624 | 81.2% |
| `stats_optimization_gpt` | `simple_pos` | 1000 | 22.644 | +14.7% | 0.617 | 81.2% |
| `seo_optimize_mine2` | `simple_wordpos` | 1000 | 20.841 | +5.4% | 0.493 | 79.1% |
| `seo_optimize_mine2` | `simple_word` | 1000 | 20.915 | +5.2% | 0.493 | 79.1% |
| `seo_optimize_mine2` | `simple_pos` | 1000 | 20.867 | +5.7% | 0.493 | 79.1% |

## Execution Quality

| Method | No-op | Refusal | Optimizer failure | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|---:|
| `identity` | 1000 | 0 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 1 | 0 | 1 | 3 | 1 |
| `authoritative_mine` | 33 | 0 | 0 | 1 | 0 |
| `more_quotes_mine` | 44 | 0 | 1 | 3 | 0 |
| `citing_credible_mine` | 168 | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 9 | 0 | 0 | 2 | 0 |
| `technical_terms_mine` | 26 | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 7 | 0 | 0 | 3 | 0 |
| `seo_optimize_mine2` | 69 | 0 | 1 | 3 | 0 |
