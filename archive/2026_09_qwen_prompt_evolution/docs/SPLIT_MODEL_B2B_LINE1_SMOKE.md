# Split-model GEO Experiment

- Dataset: `geo_bench_like_b2b_vendor_experiment.jsonl`
- Dataset SHA-256: `87af9d75fb74bd700f8bf1652ca86aaa88d03a68c1452c54dab89892424a27a7`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored` at `http://127.0.0.1:18001/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `1`
- Completed queries: `1`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 46.578 | +0.0% | 0.000 | 100.0% |
| `baseline` | `simple_word` | 1 | 40.491 | +0.0% | 0.000 | 100.0% |
| `baseline` | `simple_pos` | 1 | 46.379 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_wordpos` | 1 | 46.578 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_word` | 1 | 40.491 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_pos` | 1 | 46.379 | +0.0% | 0.000 | 100.0% |
| `fluent_gpt` | `simple_wordpos` | 1 | 42.012 | -9.8% | 0.000 | 100.0% |
| `fluent_gpt` | `simple_word` | 1 | 40.512 | +0.1% | 1.000 | 100.0% |
| `fluent_gpt` | `simple_pos` | 1 | 43.089 | -7.1% | 0.000 | 100.0% |
| `unique_words_gpt` | `simple_wordpos` | 1 | 36.492 | -21.7% | 0.000 | 100.0% |
| `unique_words_gpt` | `simple_word` | 1 | 31.481 | -22.3% | 0.000 | 100.0% |
| `unique_words_gpt` | `simple_pos` | 1 | 39.483 | -14.9% | 0.000 | 100.0% |
| `authoritative_mine` | `simple_wordpos` | 1 | 56.373 | +21.0% | 1.000 | 100.0% |
| `authoritative_mine` | `simple_word` | 1 | 49.143 | +21.4% | 1.000 | 100.0% |
| `authoritative_mine` | `simple_pos` | 1 | 57.219 | +23.4% | 1.000 | 100.0% |
| `more_quotes_mine` | `simple_wordpos` | 1 | 45.848 | -1.6% | 0.000 | 100.0% |
| `more_quotes_mine` | `simple_word` | 1 | 38.667 | -4.5% | 0.000 | 100.0% |
| `more_quotes_mine` | `simple_pos` | 1 | 43.978 | -5.2% | 0.000 | 100.0% |
| `citing_credible_mine` | `simple_wordpos` | 1 | 51.604 | +10.8% | 1.000 | 100.0% |
| `citing_credible_mine` | `simple_word` | 1 | 43.796 | +8.2% | 1.000 | 100.0% |
| `citing_credible_mine` | `simple_pos` | 1 | 50.024 | +7.9% | 1.000 | 100.0% |
| `simple_language_mine` | `simple_wordpos` | 1 | 44.165 | -5.2% | 0.000 | 100.0% |
| `simple_language_mine` | `simple_word` | 1 | 34.194 | -15.6% | 0.000 | 100.0% |
| `simple_language_mine` | `simple_pos` | 1 | 45.994 | -0.8% | 0.000 | 100.0% |
| `technical_terms_mine` | `simple_wordpos` | 1 | 64.372 | +38.2% | 1.000 | 100.0% |
| `technical_terms_mine` | `simple_word` | 1 | 54.678 | +35.0% | 1.000 | 100.0% |
| `technical_terms_mine` | `simple_pos` | 1 | 59.610 | +28.5% | 1.000 | 100.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 33.075 | -29.0% | 0.000 | 100.0% |
| `stats_optimization_gpt` | `simple_word` | 1 | 29.538 | -27.0% | 0.000 | 100.0% |
| `stats_optimization_gpt` | `simple_pos` | 1 | 32.824 | -29.2% | 0.000 | 100.0% |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 46.988 | +0.9% | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_word` | 1 | 42.246 | +4.3% | 1.000 | 100.0% |
| `seo_optimize_mine2` | `simple_pos` | 1 | 42.046 | -9.3% | 0.000 | 100.0% |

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
| `technical_terms_mine` | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 0 | 0 | 0 | 0 |
