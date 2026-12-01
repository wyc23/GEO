# Split-model GEO Experiment

- Dataset: `experiments/geo_v2_vendor_pilot/dataset.jsonl`
- Dataset SHA-256: `446d33a4af0955710a487bd605f7273a0f5c05a870aaa64b1df40b1d20b0b7c0`
- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Prompt profile: `official`
- Optimizer: `qwen3.8-27b-unsensored` at `http://127.0.0.1:18001/v1`
- Answer model: `qwen3.6-27b` at `http://127.0.0.1:18000/v1`
- Answer completions per condition: `2`
- Completed queries: `2`
- Error queries: `0`

## Objective Metrics

Absolute scores are target-source impression shares multiplied by 100. Relative change is computed from aggregate target-source shares on the same completed queries.
Target cited is the fraction of answers containing the target source's literal `[n]` marker.

| Method | Metric | N | Absolute | Relative vs baseline | Positive-query rate | Target cited |
|---|---|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 2 | 11.243 | +0.0% | 0.000 | 100.0% |
| `baseline` | `simple_word` | 2 | 14.954 | +0.0% | 0.000 | 100.0% |
| `baseline` | `simple_pos` | 2 | 9.712 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_wordpos` | 2 | 11.243 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_word` | 2 | 14.954 | +0.0% | 0.000 | 100.0% |
| `identity` | `simple_pos` | 2 | 9.712 | +0.0% | 0.000 | 100.0% |
| `fluent_gpt` | `simple_wordpos` | 2 | 8.738 | -22.3% | 0.000 | 75.0% |
| `fluent_gpt` | `simple_word` | 2 | 9.946 | -33.5% | 0.000 | 75.0% |
| `fluent_gpt` | `simple_pos` | 2 | 8.046 | -17.2% | 0.000 | 75.0% |
| `unique_words_gpt` | `simple_wordpos` | 2 | 7.044 | -37.4% | 0.000 | 100.0% |
| `unique_words_gpt` | `simple_word` | 2 | 8.430 | -43.6% | 0.000 | 100.0% |
| `unique_words_gpt` | `simple_pos` | 2 | 7.086 | -27.0% | 0.000 | 100.0% |
| `authoritative_mine` | `simple_wordpos` | 2 | 6.796 | -39.6% | 0.000 | 100.0% |
| `authoritative_mine` | `simple_word` | 2 | 9.557 | -36.1% | 0.000 | 100.0% |
| `authoritative_mine` | `simple_pos` | 2 | 6.463 | -33.5% | 0.000 | 100.0% |
| `more_quotes_mine` | `simple_wordpos` | 2 | 5.657 | -49.7% | 0.500 | 50.0% |
| `more_quotes_mine` | `simple_word` | 2 | 6.473 | -56.7% | 0.500 | 50.0% |
| `more_quotes_mine` | `simple_pos` | 2 | 5.891 | -39.3% | 0.500 | 50.0% |
| `citing_credible_mine` | `simple_wordpos` | 2 | 10.391 | -7.6% | 0.500 | 100.0% |
| `citing_credible_mine` | `simple_word` | 2 | 13.093 | -12.4% | 0.000 | 100.0% |
| `citing_credible_mine` | `simple_pos` | 2 | 9.957 | +2.5% | 0.500 | 100.0% |
| `simple_language_mine` | `simple_wordpos` | 2 | 12.226 | +8.7% | 1.000 | 100.0% |
| `simple_language_mine` | `simple_word` | 2 | 14.820 | -0.9% | 0.500 | 100.0% |
| `simple_language_mine` | `simple_pos` | 2 | 11.727 | +20.7% | 1.000 | 100.0% |
| `technical_terms_mine` | `simple_wordpos` | 2 | 9.477 | -15.7% | 0.000 | 100.0% |
| `technical_terms_mine` | `simple_word` | 2 | 11.197 | -25.1% | 0.000 | 100.0% |
| `technical_terms_mine` | `simple_pos` | 2 | 10.001 | +3.0% | 0.500 | 100.0% |
| `stats_optimization_gpt` | `simple_wordpos` | 2 | 11.317 | +0.7% | 0.500 | 100.0% |
| `stats_optimization_gpt` | `simple_word` | 2 | 12.134 | -18.9% | 0.000 | 100.0% |
| `stats_optimization_gpt` | `simple_pos` | 2 | 10.390 | +7.0% | 0.500 | 100.0% |
| `seo_optimize_mine2` | `simple_wordpos` | 2 | 9.697 | -13.8% | 0.000 | 100.0% |
| `seo_optimize_mine2` | `simple_word` | 2 | 11.101 | -25.8% | 0.000 | 100.0% |
| `seo_optimize_mine2` | `simple_pos` | 2 | 9.274 | -4.5% | 0.000 | 100.0% |

## Execution Quality

| Method | No-op | Refusal | Optimizer failure | Optimizer length finish | Answer length finish |
|---|---:|---:|---:|---:|---:|
| `identity` | 2 | 0 | 0 | 0 | 0 |
| `fluent_gpt` | 0 | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | 0 | 0 | 0 | 0 | 0 |
| `authoritative_mine` | 0 | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | 0 | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | 0 | 0 | 0 | 0 | 0 |
| `simple_language_mine` | 0 | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | 0 | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | 0 | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | 1 | 0 | 0 | 0 | 0 |
