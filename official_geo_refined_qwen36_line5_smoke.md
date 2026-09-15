# Official GEO + Qwen Reproduction

- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Answer model: `qwen3.6-27b`
- Answer base URL: `http://127.0.0.1:18001/v1`
- Optimizer model: `qwen3.6-27b`
- Optimizer base URL: `http://127.0.0.1:18001/v1`
- Improvement prompt profile: `refined`
- Verified evidence mode: `target_raw`
- Completed queries: 1
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 23.127 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_word` | 1 | 28.220 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_pos` | 1 | 23.568 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_wordpos` | 1 | 23.127 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_word` | 1 | 28.220 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_pos` | 1 | 23.568 | +0.0% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_wordpos` | 1 | 17.052 | -26.3% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 1 | 18.223 | -35.4% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 1 | 19.729 | -16.3% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 1 | 21.938 | -5.1% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 1 | 27.047 | -4.2% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 1 | 18.654 | -20.9% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 1 | 17.516 | -24.3% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 1 | 21.083 | -25.3% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 1 | 15.209 | -35.5% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 1 | 22.397 | -3.2% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_word` | 1 | 28.026 | -0.7% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_pos` | 1 | 21.042 | -10.7% | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 1 | 14.281 | -38.3% | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 1 | 20.696 | -26.7% | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 1 | 12.546 | -46.8% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 1 | 18.800 | -18.7% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_word` | 1 | 25.269 | -10.5% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 1 | 18.212 | -22.7% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 1 | 14.998 | -35.2% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 1 | 19.674 | -30.3% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 1 | 12.323 | -47.7% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 20.872 | -9.8% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 1 | 26.015 | -7.8% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 1 | 20.587 | -12.6% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 20.872 | -9.8% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 1 | 26.015 | -7.8% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 1 | 20.587 | -12.6% | 0 | 0 | 0 | 0 |
