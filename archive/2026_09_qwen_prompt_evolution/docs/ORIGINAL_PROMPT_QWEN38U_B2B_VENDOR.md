# Split-model GEO Experiment

- Parallel query workers: `8`
- Requested filtered line range: `1-105`
- Dataset: `geo_bench_like_b2b_vendor_experiment.jsonl`
- Dataset SHA-256: `87af9d75fb74bd700f8bf1652ca86aaa88d03a68c1452c54dab89892424a27a7`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored` at `http://127.0.0.1:18001/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `5`
- Completed queries: `105`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 105 | 14.716 | +0.0% | 0.000 | 69.9% |
| `baseline` | `simple_word` | 105 | 14.061 | +0.0% | 0.000 | 69.9% |
| `baseline` | `simple_pos` | 105 | 14.528 | +0.0% | 0.000 | 69.9% |
| `identity` | `simple_wordpos` | 105 | 14.716 | +0.0% | 0.000 | 69.9% |
| `identity` | `simple_word` | 105 | 14.061 | +0.0% | 0.000 | 69.9% |
| `identity` | `simple_pos` | 105 | 14.528 | +0.0% | 0.000 | 69.9% |
| `fluent_gpt` | `simple_wordpos` | 105 | 15.326 | +4.1% | 0.524 | 72.6% |
| `fluent_gpt` | `simple_word` | 105 | 14.664 | +4.3% | 0.543 | 72.6% |
| `fluent_gpt` | `simple_pos` | 105 | 15.146 | +4.3% | 0.562 | 72.6% |
| `unique_words_gpt` | `simple_wordpos` | 105 | 13.801 | -6.2% | 0.381 | 67.6% |
| `unique_words_gpt` | `simple_word` | 105 | 13.427 | -4.5% | 0.400 | 67.6% |
| `unique_words_gpt` | `simple_pos` | 105 | 13.936 | -4.1% | 0.390 | 67.6% |
| `authoritative_mine` | `simple_wordpos` | 105 | 15.127 | +2.8% | 0.533 | 70.1% |
| `authoritative_mine` | `simple_word` | 105 | 14.686 | +4.4% | 0.533 | 70.1% |
| `authoritative_mine` | `simple_pos` | 105 | 14.922 | +2.7% | 0.543 | 70.1% |
| `more_quotes_mine` | `simple_wordpos` | 105 | 15.926 | +8.2% | 0.600 | 71.4% |
| `more_quotes_mine` | `simple_word` | 105 | 15.427 | +9.7% | 0.610 | 71.4% |
| `more_quotes_mine` | `simple_pos` | 105 | 15.666 | +7.8% | 0.600 | 71.4% |
| `citing_credible_mine` | `simple_wordpos` | 105 | 14.510 | -1.4% | 0.476 | 71.2% |
| `citing_credible_mine` | `simple_word` | 105 | 13.989 | -0.5% | 0.495 | 71.2% |
| `citing_credible_mine` | `simple_pos` | 105 | 14.435 | -0.6% | 0.505 | 71.2% |
| `simple_language_mine` | `simple_wordpos` | 105 | 13.749 | -6.6% | 0.438 | 67.6% |
| `simple_language_mine` | `simple_word` | 105 | 13.153 | -6.5% | 0.448 | 67.6% |
| `simple_language_mine` | `simple_pos` | 105 | 13.628 | -6.2% | 0.410 | 67.6% |
| `technical_terms_mine` | `simple_wordpos` | 105 | 15.352 | +4.3% | 0.514 | 71.4% |
| `technical_terms_mine` | `simple_word` | 105 | 14.761 | +5.0% | 0.476 | 71.4% |
| `technical_terms_mine` | `simple_pos` | 105 | 15.354 | +5.7% | 0.533 | 71.4% |
| `stats_optimization_gpt` | `simple_wordpos` | 105 | 16.448 | +11.8% | 0.629 | 72.2% |
| `stats_optimization_gpt` | `simple_word` | 105 | 15.804 | +12.4% | 0.610 | 72.2% |
| `stats_optimization_gpt` | `simple_pos` | 105 | 16.336 | +12.4% | 0.600 | 72.2% |
| `seo_optimize_mine2` | `simple_wordpos` | 105 | 15.005 | +2.0% | 0.524 | 71.0% |
| `seo_optimize_mine2` | `simple_word` | 105 | 14.514 | +3.2% | 0.533 | 71.0% |
| `seo_optimize_mine2` | `simple_pos` | 105 | 15.000 | +3.2% | 0.543 | 71.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer failure | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|---:|
| `identity` | 105 | 0 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 0 | 0 | 0 | 0 | 0 |
| `authoritative_mine` | 0 | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 1 | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | 0 | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 0 | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | 2 | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 1 | 0 | 0 | 0 | 0 |
