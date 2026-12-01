# Official GEO + Qwen Reproduction

- Official code commit: `c9e985f2bc4b539a01e8e9d226ff2a3d8d29a888`
- Official dataset SHA-256: `33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6`
- Answer model: `qwen3.6-27b`
- Answer base URL: `http://127.0.0.1:18001/v1`
- Optimizer model: `qwen3.8-27b-uncensored`
- Optimizer base URL: `http://127.0.0.1:18002/v1`
- Improvement prompt profile: `official`
- Verified evidence mode: `None`
- Completed queries: 1
- Skipped malformed queries: 0
- Error queries: 0
- Answer completions per condition: 5
- Answer temperature: 0.5

## Absolute Impression

Scores are mean target-source shares multiplied by 100, matching the scale of paper Table 1.

| Method | Metric | N | Absolute | Relative vs Baseline | Refusals | No-ops | Answer Length Finishes | Optimizer Length Finishes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | `simple_wordpos` | 1 | 19.408 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_word` | 1 | 24.014 | +0.0% | 0 | 0 | 0 | 0 |
| `baseline` | `simple_pos` | 1 | 17.235 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_wordpos` | 1 | 19.408 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_word` | 1 | 24.014 | +0.0% | 0 | 0 | 0 | 0 |
| `identity` | `simple_pos` | 1 | 17.235 | +0.0% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_wordpos` | 1 | 20.656 | +6.4% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_word` | 1 | 31.264 | +30.2% | 0 | 0 | 0 | 0 |
| `fluent_gpt` | `simple_pos` | 1 | 19.197 | +11.4% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_wordpos` | 1 | 3.113 | -84.0% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_word` | 1 | 5.176 | -78.4% | 0 | 0 | 0 | 0 |
| `unique_words_gpt` | `simple_pos` | 1 | 2.832 | -83.6% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_wordpos` | 1 | 19.311 | -0.5% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_word` | 1 | 22.650 | -5.7% | 0 | 0 | 0 | 0 |
| `authoritative_mine` | `simple_pos` | 1 | 17.256 | +0.1% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_wordpos` | 1 | 23.465 | +20.9% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_word` | 1 | 28.088 | +17.0% | 0 | 0 | 0 | 0 |
| `more_quotes_mine` | `simple_pos` | 1 | 20.645 | +19.8% | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | `simple_wordpos` | 1 | 24.556 | +26.5% | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | `simple_word` | 1 | 31.153 | +29.7% | 0 | 0 | 0 | 0 |
| `citing_credible_mine` | `simple_pos` | 1 | 24.939 | +44.7% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_wordpos` | 1 | 21.374 | +10.1% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_word` | 1 | 27.875 | +16.1% | 0 | 0 | 0 | 0 |
| `simple_language_mine` | `simple_pos` | 1 | 19.654 | +14.0% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_wordpos` | 1 | 12.530 | -35.4% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_word` | 1 | 17.183 | -28.4% | 0 | 0 | 0 | 0 |
| `technical_terms_mine` | `simple_pos` | 1 | 10.115 | -41.3% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_wordpos` | 1 | 20.506 | +5.7% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_word` | 1 | 26.640 | +10.9% | 0 | 0 | 0 | 0 |
| `stats_optimization_gpt` | `simple_pos` | 1 | 18.426 | +6.9% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_wordpos` | 1 | 20.912 | +7.7% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_word` | 1 | 25.452 | +6.0% | 0 | 0 | 0 | 0 |
| `seo_optimize_mine2` | `simple_pos` | 1 | 19.723 | +14.4% | 0 | 0 | 0 | 0 |
